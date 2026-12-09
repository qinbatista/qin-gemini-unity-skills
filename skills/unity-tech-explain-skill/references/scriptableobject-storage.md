# ScriptableObject storage example

## Brief explanation

This example creates a client-writable account wallet for a game that has no wallet yet. Its `Coins` property uses DirectAccessOnline. When a game already owns its balance, follow that wallet's public API. For server-issued money, keep its validated grant command and show how the confirmed balance reaches the display. [Choose the owner for server data](../../unity-code-skill/references/so-data-controller.md#choose-the-owner-for-server-data)

## Concrete code

```csharp
// SOCurrencyData.cs
public sealed class SOCurrencyData : SODataController
{
    [SerializeField, FormerlySerializedAs("coins")] private int _coins;
    public override SODataMode? RequiredMode => SODataMode.DirectAccessOnline;
    public int Coins { get => Read(ref _coins); set => Write(ref _coins, value); }
}
```

In this client-writable example, UI and gameplay interact directly with the SO without waiting for server receipts. On startup the SO loads any encrypted local copy, aligns all fields with remote state and saves the aligned copy locally. When the pickup assigns `wallet.Coins += 3`, memory settles immediately, the pending mutation is recorded locally, and background sync starts immediately. On confirmation the SO saves the server's authoritative value and raises `DataChanged`; on sync failure it rolls back all unconfirmed value changes to the last confirmed baseline and notifies UI. For coin/cash purchase exchanges, run the exchange settlement inside Unity Cloud Code via one request returning the authoritative final settled data. [Wallet source](../../unity-code-skill/assets/script/SODataController/Examples/SOCurrencyData.cs)

## Detailed explanation and steps

```text
Startup: load local encrypted SO -> align all fields with server -> save local copy (37)
Mutation: wallet.Coins += 3 -> local memory settles immediately (40, zero UI wait) -> record pending mutation -> sync immediately
  ├─ sync succeeded → apply server authoritative value (40) -> save local copy -> DataChanged("coins")
  └─ sync failed → roll back all value changes to confirmed baseline (37) -> save local copy -> DataChanged("coins") + StorageFailed
```
