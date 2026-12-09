# DirectAccessOnline with Unity Cloud Save

## Connect the template

Copy the [one Unity Cloud Save channel](../assets/script/SODataController/Proviers/UnityCloudSaveKeyStore.cs). Link the receiving Unity project to its UGS project and environment. Install `com.unity.services.cloudsave` (fixture version 3.4.2), reference `Unity.Services.CloudSave`, `Unity.Services.Authentication` and `Unity.Services.Core`, and define `SO_DATA_UNITY_CLOUD_SAVE` in the assembly containing the template and channel. Project credentials belong to the receiving game.

After initialization and authentication, open the shared runtime SO with `await data.OpenAsync(slot)`. The cloud mode hydrates any existing encrypted local copy immediately so UI never blocks, aligns all fields with the remote server on startup, and persists the aligned copy locally. To use a different service pass its `ISODataKeyStore` instance in that same call. Gameplay and UI assign `data.value = 5` directly on the SO: local memory settles immediately, the pending mutation is recorded locally, and sync starts immediately. On success the server's authoritative value is confirmed and saved locally; on sync failure all unconfirmed changes roll back to the last confirmed baseline and notify UI via `DataChanged` and `StorageFailed`. Coin/cash purchase exchanges execute remotely inside Unity Cloud Code via one request that returns the authoritative final settled data. On slot exit await `data.CloseAsync()`.

## Verify the service boundary

The adapter scopes keys by slot and domain, validates the authenticated identity and uses the SDK write lock. Creation uses an account fence so two concurrent first writers cannot silently win. A lost acknowledgement or conflict requires reading the service again. The SDK fixture checks request contents and fresh reads against a simulated account. For a live receiver verify its real authenticated test account independently.

## Whole-file backups

For a new file-backed domain, select [LocalFileOnline](so-data-controller.md#localfileonline) and the [Unity file wrapper](../assets/script/SODataController/Proviers/UnityCloudSaveFileStore.cs). The local snapshot and acknowledgement remain encrypted. Cloud Save Files holds the portable JSON bytes and Player Data holds the conditional head. A restore creates an encrypted local copy on the receiving device. The same wrapper accepts binary files through `ISODataFileStore`.

Cloud key-mode writes and file backups return asynchronous receipts. The property setter keeps the newest local state while a request is pending. Shared SDK clients bound concurrent key mutations. First-time writes retry a creation-fence conflict only while their own target remains absent. A competing write to the same key still produces a conflict.
