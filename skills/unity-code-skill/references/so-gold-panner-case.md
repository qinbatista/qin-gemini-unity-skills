# Gold Panner ScriptableObject Case Study

Gold Panner uses one runtime player SO for the HUD and gameplay. This case applies the [startup restore](so-data-controller.md#restore-server-backed-sos-once-per-binding) and [transaction outcome](so-data-controller.md#reconcile-writes-by-their-outcome) rules to its two Cloud Save domains and separate paid-cash ledger.

## Data owners and storage modes

| Owner | Storage | Responsibility |
| --- | --- | --- |
| `PlayerData.asset` and `GoldRushPlayerData` | `DirectAccessOnline` gameplay coin key and a separate gameplay progress file | The coin key owns the spendable star-coin balance. The progress file owns stamina and recovery, Camp stock and loadout, inventory and Codex, appraisal and harvest receipts, river selection and the saved auction board. |
| `PlayerTransactions.asset` and `GoldRushDeviceProgressData` | `DirectAccess` encrypted device save | Restores the runtime SO on cold launch and durably records local edits, synchronization state and pending operations. |
| `EconomyConfig.asset`, `GameplayConfig.asset` and catalogs | Authored SOs | Supply game rules and content locally. |
| `GoldRushWallet` | Unity Cloud Code ledger | Owns paid cash and verifies store purchases. `ReadBalances` reads it. `ExchangeCash` and `BuyFieldTool` settle cash-funded gameplay exchanges by operation ID. The runtime SO caches the acknowledged cash for display. |

## Startup and follow-up sync

1. Bootstrap opens Camp while Unity Services initializes. The device save supplies first paint and local gameplay. Camp, Merchant and River share `GoldRushPlayerData.Shared` and its `Changed` event.
2. The authenticated service opens `GoldRushPlayerData.OpenGameplayCloudAsync`. After the device binding is durable, it starts one coin-key read and one full progress restore concurrently. Repeated callbacks join the same work. A failed read keeps that domain's device values. Successful reads stay applied.
3. The wallet's account path handles the paid cash balance independently and projects it through `AlignServerCashBalance`. Merge each accepted gameplay result through the device write queue before publishing it to views.
4. Camp tabs, Merchant, River and other views reuse the runtime SO when revisited. Edits or recovery dispatch only the owning domain. The explicit Settings refresh calls `RefreshGameplayCloudAsync`. Overlapping refresh requests share the same work.

## Optimistic cash exchanges

`CampResourceShopController` submits through `GoldRushCoinPurchaseController`. `GoldRushPlayerData.BeginOptimisticCashExchange` records the order, applies the provisional cash debit and gameplay grant, and updates views. After the pending order reaches disk, the controller sends one logical Cloud Code operation. On acceptance it persists the authoritative receipt. On definitive rejection the SO reverses every provisional change from that order, including stamina timing, a field tool grant or the affected appraisal deadline. A lost or inconclusive response restores the visible baseline and retains the original order for recovery.

Ordinary gameplay saves retain committed local data through a provider failure. They retry with the owning domain's pending operation and revision.

## Verification boundary

- Drive the real binding in `Assets/Tests/Economy/Editor/GoldRushProgressSyncTests.cs`. Hold one read open, confirm both domains started exactly once, repeat the binding and enter each affected view. Fail each read separately to confirm that only its domain retries and the local snapshot remains usable.
- Use `Assets/Tests/Economy/Editor/GoldRushHostedProgressTests.cs` for a cold restore against UGS Stage. Read back the coin key, complete progress and independent Cash snapshot with a disposable test player. Keep this provider evidence separate from controlled channels.
- Use `Assets/Tests/Economy/Editor/GoldRushCoinMigrationTests.cs` for wallet acceptance, full rollback on rejection and cold recovery of the retained order. Use `skills/testing-skill/tests/run_full_ui.py` for mounted navigation and HUD checks.
