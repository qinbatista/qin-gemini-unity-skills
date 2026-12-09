using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Newtonsoft.Json;

public sealed class SODataRecord
{
    public string Value { get; }
    public string Revision { get; }
    public DateTime? ModifiedUtc { get; }

    public SODataRecord(string value, string revision) : this(value, revision, null) { }

    public SODataRecord(string value, string revision, DateTime? modifiedUtc)
    {
        ModifiedUtc = modifiedUtc;
        Value = value ?? throw new ArgumentNullException(nameof(value));
        Revision = !string.IsNullOrEmpty(revision) ? revision : throw new ArgumentException("Missing storage revision.");
    }
}

public sealed class SODataConflictException : InvalidOperationException
{
    public SODataConflictException(string message) : base(message) { }
}

public interface ISODataKeyStore
{
    Task<SODataRecord> ReadAsync(string scope, string key, CancellationToken cancellation);
    Task<SODataRecord> WriteAsync(string scope, string key, string value, string expectedRevision, CancellationToken cancellation);
}

internal class SODirectAccessOnlineMode : SOStorageMode
{
    private sealed class LocalCacheEnvelope
    {
        public string Value;
        public string Revision;
        public string PendingOperationId;
        public string PendingValue;
    }

    private sealed class Entry
    {
        public SODataRecord Accepted;
        public int Received;
        public bool Loaded;
        public bool Pending;
        public string Desired;
        public string PendingOperationId;
        public Task Tail = Task.CompletedTask;
        public Task LocalTail = Task.CompletedTask;
        public Exception Error;
    }

    private readonly Dictionary<SOStoredField, Entry> _entries = new Dictionary<SOStoredField, Entry>();
    private readonly CancellationTokenSource _lifetime = new CancellationTokenSource();
    private readonly ISODataKeyStore _channel;
    private readonly bool _realtime;
    private readonly string _cacheRoot;
    private Task _refreshing = Task.CompletedTask;
    protected readonly string Scope;
    protected bool Closed { get; private set; }

    internal SODirectAccessOnlineMode(SODataController owner, string scope, ISODataKeyStore channel, bool realtime = false) : base(owner)
    {
#if SO_DATA_UNITY_CLOUD_SAVE
        if (channel == null && !realtime) channel = new UnityCloudSaveKeyStore();
#endif
        _channel = channel ?? throw new ArgumentException("Supply the signed-in storage channel.");
        if (channel is ISOMatchSessionStore && !realtime) throw new ArgumentException("A match channel cannot store persistent account data.");
        _realtime = realtime;
        _cacheRoot = realtime ? null : SOLocalFileMode.Root;
        Scope = scope;
    }

    private string CachePath(string key) =>
        Path.Combine(_cacheRoot, "SOData", "online", SOFileEnvelope.Revision(Encoding.UTF8.GetBytes(Scope + "\0" + key)) + ".record");

    internal override async Task OpenAsync(CancellationToken token)
    {
        using CancellationTokenSource opening = CancellationTokenSource.CreateLinkedTokenSource(token, _lifetime.Token);
        SOStoredField[] fields = Fields;
        foreach (SOStoredField field in fields)
            if (!_entries.ContainsKey(field)) _entries.Add(field, new Entry());
        if (!_realtime)
        {
            // Hydrate the local encrypted copy first so UI never waits for a cold remote round-trip.
            foreach (SOStoredField field in fields)
                await HydrateLocalCacheAsync(field, opening.Token);
        }
        using SemaphoreSlim readers = new SemaphoreSlim(4);
        await Task.WhenAll(fields.Select(async field =>
        {
            await readers.WaitAsync(opening.Token);
            try
            {
                await LoadAsync(field, opening.Token);
                Entry entry = _entries[field];
                entry.Loaded = true;
                if (!_realtime) await entry.LocalTail;
                if (entry.Desired != null) StartWrite(field, entry);
            }
            finally { readers.Release(); }
        }));
    }

    private async Task HydrateLocalCacheAsync(SOStoredField field, CancellationToken token)
    {
        string path = CachePath(field.Key);
        LocalCacheEnvelope cached;
        try
        {
            cached = await SOFileStorage.RunAsync(path, () =>
            {
                string raw = SOFileStorage.Read(path, false, out _);
                return raw == null ? null : JsonConvert.DeserializeObject<LocalCacheEnvelope>(raw);
            }, token);
        }
        catch (Exception) when (!Closed)
        {
            // Startup remote alignment will overwrite a corrupt or unreadable local cache.
            return;
        }
        if (Closed || cached == null || string.IsNullOrEmpty(cached.Value)) return;
        Entry entry = _entries[field];
        if (entry.Received != 0 || entry.Pending || entry.Desired != null || !Owner.IsCurrent(this)) return;
        if (field.Visible != cached.Value)
        {
            field.Apply(cached.Value);
            Owner.Changed(field.Key);
        }
    }

    protected virtual async Task LoadAsync(SOStoredField field, CancellationToken token)
    {
        int received = _entries[field].Received;
        SODataRecord record = await _channel.ReadAsync(Scope, field.Key, token);
        if (received == _entries[field].Received) Receive(field, record, true);
    }

    protected void Receive(SOStoredField field, SODataRecord record, bool notify)
    {
        if (Closed) return;
        Entry entry = _entries[field];
        if (entry.Error != null && entry.Tail.IsCompleted && entry.Desired == null)
        {
            entry.Error = null;
            entry.Tail = Task.CompletedTask;
            if (_entries.Values.All(value => value.Error == null) && Owner.IsCurrent(this)) Owner.ClearStorageError();
        }
        if (entry.Received != 0 && entry.Accepted?.Revision == record?.Revision) return;
        entry.Accepted = record;
        entry.Received++;
        string wire = record?.Value ?? field.Initial;
        if (!_realtime) QueueLocalCache(field, entry, wire, record?.Revision, entry.PendingOperationId, entry.Desired);
        if (entry.Pending || entry.Desired != null || !Owner.IsCurrent(this)) return;
        if (field.Visible == wire) return;
        field.Apply(wire);
        if (notify) Owner.Changed(field.Key);
    }

    protected override void Save(SOStoredField field, string wire)
    {
        if (!_entries.TryGetValue(field, out Entry entry)) _entries.Add(field, entry = new Entry());
        entry.Desired = wire;
        entry.PendingOperationId = Guid.NewGuid().ToString("N");
        if (!_realtime)
            QueueLocalCache(field, entry, entry.Accepted?.Value ?? field.Initial, entry.Accepted?.Revision, entry.PendingOperationId, wire);
        if (entry.Loaded) StartWrite(field, entry);
    }

    private void QueueLocalCache(SOStoredField field, Entry entry, string committedValue, string revision, string pendingOpId, string pendingValue)
    {
        if (_realtime || Closed) return;
        string path = CachePath(field.Key);
        string payload = JsonConvert.SerializeObject(new LocalCacheEnvelope
        {
            Value = committedValue,
            Revision = revision,
            PendingOperationId = pendingOpId,
            PendingValue = pendingValue
        });
        Task previous = entry.LocalTail;
        entry.LocalTail = WriteLocalCacheAsync(previous, path, payload);
        Task work = entry.LocalTail;
        work.GetAwaiter().OnCompleted(() => { if (work.IsFaulted) work.Exception.Handle(error => true); });
    }

    private async Task WriteLocalCacheAsync(Task previous, string path, string payload)
    {
        try { await previous; }
        catch (Exception) { }
        if (Closed) return;
        await SOFileStorage.RunAsync(path, () => SOFileStorage.Commit(path, payload, null, false, false, CancellationToken.None), CancellationToken.None);
    }

    private void StartWrite(SOStoredField field, Entry entry)
    {
        if (!entry.Tail.IsCompleted || Closed) return;
        entry.Tail = SendAsync(field, entry);
        Task work = entry.Tail;
        work.GetAwaiter().OnCompleted(() => { if (work.IsFaulted) work.Exception.Handle(error => true); });
    }

    private async Task SendAsync(SOStoredField field, Entry entry)
    {
        await Task.Yield();
        while (!Closed && entry.Desired != null)
        {
            string wire = entry.Desired;
            entry.Desired = null;
            entry.Pending = true;
            try
            {
                if (entry.Error != null)
                {
                    int refresh = entry.Received;
                    SODataRecord current = await _channel.ReadAsync(Scope, field.Key, _lifetime.Token);
                    if (refresh == entry.Received) { entry.Accepted = current; entry.Received++; }
                }
                int received = entry.Received;
                SODataRecord accepted = entry.Accepted?.Value == wire ? entry.Accepted : await _channel.WriteAsync(Scope, field.Key, wire, entry.Accepted?.Revision, _lifetime.Token);
                if (Closed) return;
                if (accepted == null) throw new InvalidOperationException("Missing storage acknowledgement.");
                if (received == entry.Received) { entry.Accepted = accepted; entry.Received++; }
                entry.Error = null;
                if (entry.Desired == null) entry.PendingOperationId = null;
                if (!_realtime)
                {
                    QueueLocalCache(field, entry, entry.Accepted?.Value ?? field.Initial, entry.Accepted?.Revision, entry.PendingOperationId, entry.Desired);
                    await entry.LocalTail;
                }
            }
            catch (Exception error)
            {
                entry.Error = error;
                if (!Closed)
                {
                    if (error is SODataConflictException)
                    {
                        try
                        {
                            int refresh = entry.Received;
                            SODataRecord current = await _channel.ReadAsync(Scope, field.Key, _lifetime.Token);
                            if (refresh == entry.Received) { entry.Accepted = current; entry.Received++; }
                        }
                        catch (Exception) { }
                    }
                    // Roll back all unconfirmed value changes when server synchronization fails.
                    if (entry.Desired == null)
                    {
                        entry.PendingOperationId = null;
                        string rollback = entry.Accepted?.Value ?? field.Initial;
                        if (!_realtime)
                        {
                            QueueLocalCache(field, entry, rollback, entry.Accepted?.Revision, null, null);
                            try { await entry.LocalTail; }
                            catch (Exception) { }
                        }
                        if (field.Visible == wire && Owner.IsCurrent(this) && field.Visible != rollback)
                        {
                            field.Apply(rollback);
                            Owner.Changed(field.Key);
                        }
                    }
                    if (Owner.IsCurrent(this)) Owner.Failed(error);
                }
                throw;
            }
            finally { entry.Pending = false; }
            if (entry.Desired == null && Owner.IsCurrent(this))
            {
                field.Apply(entry.Accepted?.Value ?? field.Initial);
                Owner.ClearStorageError();
                Owner.Changed(field.Key);
            }
        }
    }

    internal override async Task FlushAsync()
    {
        foreach (KeyValuePair<SOStoredField, Entry> pair in _entries)
            if (pair.Value.Desired != null) StartWrite(pair.Key, pair.Value);
        await Task.WhenAll(_entries.Values.Select(entry => entry.Tail));
        if (!_realtime) await Task.WhenAll(_entries.Values.Select(entry => entry.LocalTail));
    }

    internal override Task RefreshAsync()
    {
        if (!_refreshing.IsCompleted) return _refreshing;
        _refreshing = RefreshFieldsAsync();
        return _refreshing;
    }

    private async Task RefreshFieldsAsync()
    {
        await Task.Yield();
        using SemaphoreSlim readers = new SemaphoreSlim(4);
        await Task.WhenAll(_entries.Keys.ToArray().Select(async field =>
        {
            await readers.WaitAsync(_lifetime.Token);
            try
            {
                await LoadAsync(field, _lifetime.Token);
                if (!_realtime) await _entries[field].LocalTail;
            }
            finally { readers.Release(); }
        }));
    }

    public override void Dispose()
    {
        Closed = true;
        _lifetime.Cancel();
        _lifetime.Dispose();
    }
}
