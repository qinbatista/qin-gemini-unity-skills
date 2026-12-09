# Gold Panner ScriptableObject Case Study

This worked case shows how **Gold Panner** (`Unity-淘金热`) implements the universal Unity ScriptableObject rules: direct UI-to-SO interaction with zero server waits, mandatory local persistence with startup remote alignment for every server-interacting SO, optimistic local settlement with a recorded mutation journal and full rollback on sync failure, and server-authoritative coin/cash exchanges inside Unity Cloud Code.

## Data owners and storage modes

| Asset | Class | Mode | Role |
| --- | --- | --- | --- |
| `Assets/SOFiles/PlayerData.asset` | `GoldRushPlayerData` | `DirectAccessOnline` | Single runtime gameplay and currency SO for Coins, Stamina, locally aligned Cash, Inventory, Camp, Auction and pending transaction journals. |
| `Assets/SOFiles/PlayerTransactions.asset` | `GoldRushDeviceProgressData` | `DirectAccess` | Encrypted local device store (`head.record` + immutable Basin/Bag/Camp/Auction sections) backing `GoldRushPlayerData` so every server-interacting domain survives restarts and reads immediately on startup. |
| `Assets/SOFiles/EconomyConfig.asset`, `GameplayConfig.asset`, catalogs | Authored config SOs | `None` | Read-only game rules and authored content catalogs shared directly with UI and gameplay. |
| `GoldRushCloud/GoldRushWallet/` | `WalletLedger` (`ExchangeCash`, `BuyFieldTool`, `Fulfill`, `ReadBalances`) | Unity Cloud Code | Server-authoritative exchange and purchase settlement. Evaluates rates, debits Cash, records idempotent receipts and returns the real final settled balances. |

## Startup alignment and local persistence

1. At boot, `GoldRushPlayerData.InitializeShared()` instantiates one runtime copy of `PlayerData.asset` and binds its encrypted local slot (`PlayerTransactions.asset`) before any Camp or River UI opens.
2. UI mounts directly against `GoldRushPlayerData.Shared` (`Coins`, `Stamina`, `Cash`, `Inventory`, `CampAppraisals`, `CampOwned`) and subscribes to `GoldRushPlayerData.Shared.Changed`. First paint never stalls waiting for authentication or Cloud Code.
3. Once Unity Authentication succeeds, the sync owner runs startup alignment:
   - `OpenVisibleGameplayCloudAsync` aligns gameplay coins (`DirectAccessOnline`) and gameplay progress (`UnityCloudSaveFileStore`) with remote Cloud Save and persists the aligned state locally.
   - `GoldRushCoinPurchaseController` refreshes the authenticated `GoldRushWallet` snapshot and calls `GoldRushPlayerData.Shared.AlignServerCashBalance(userId, balance)` so the local SO holds and persists the server-aligned Cash balance.

## UI interaction, optimistic local settlement, and rollback

```text
UI click (Exchange Cash -> Coins / Stamina / Appraisal Rush / Field Tool)
  -> GoldRushPlayerData.TryExecuteLocalCashExchange(...)
     1. Validate locally (sufficient Cash, valid quote, no conflicting pending order)
     2. Record pending transaction + pre-change rollback snapshot in local SO journal
     3. Settle locally immediately (deduct Cash, credit Coins/Stamina/Tool/Appraisal)
     4. Save encrypted local record + fire Changed -> UI updates immediately (0 server wait)
  -> Background single Cloud Code request (GoldRushWallet.ExchangeCash / BuyFieldTool)
     - Server executes exchange math + atomic CAS in Unity Cloud and returns final settled data
     ├─ Sync succeeded:
     │    Confirm journal entry -> applied, reconcile Cash/grants to authoritative server response,
     │    persist aligned local SO, notify Changed if reconciled values differ
     └─ Sync failed (rejection, conflict, auth/network error):
          Roll back ALL local value changes from the recorded snapshot (restore Cash, revert Coins,
          revert Stamina + recovery timer, remove unconfirmed Tool, restore Appraisal finish),
          persist reverted local SO, fire Changed + rollback notification so UI snaps back cleanly
```

## Key Gold Panner call sites

- **HUD**: `Assets/Scripts/UI/common/SharedHudElement.cs` reads Cash, Coins and Stamina directly from `GoldRushPlayerData.Shared` and updates via `Changed`.
- **Coin & Stamina Exchange UI**: `Assets/Scripts/UI/main/CampResourceShopController.cs` invokes optimistic local settlement directly without showing a blocking server-wait dialog (`StaminaNotice.Processing`) or locking navigation (`BlocksResourceShopNavigation`).
- **Merchant & Appraisal Rush UI**: `Assets/Scripts/UI/main/CampLocalPageData.cs` mutates `GoldRushPlayerData` directly and returns immediately to the UI while local disk persistence and Cloud Code sync complete in the background.
- **River Field Tools**: `Assets/Scripts/GoldRushGame/GoldRushGame.FieldTools.cs` and `UIManager.FieldTools.cs` settle Cash-funded field tool restocks optimistically through the SO and sync once with `GoldRushWallet.BuyFieldTool`.
- **Unity Cloud Code Settlement**: `GoldRushCloud/GoldRushWallet/WalletCashExchange.cs` owns every exchange quote, balance check, atomic debit and authoritative final balance response.

## Verification boundary

- Verify `SODataController` local persistence, startup alignment and rollback-on-failure in `SOCloudProviderTests.cs`.
- Verify Gold Panner's local SO settlement, single-request Cloud Code reconciliation and rollback-on-failure in `Assets/Tests/Economy/Editor/GoldRushCoinMigrationTests.cs` and `GoldRushProgressSyncTests.cs`.
- Verify all rendered Camp, Merchant, Auction, Bag, Codex, Loadout, Stamina, Coin Exchange, Cash Shop and River UI flows through `skills/testing-skill/tests/run_full_ui.py` and `GoldRushCoinPurchaseBindingTests.cs`.
