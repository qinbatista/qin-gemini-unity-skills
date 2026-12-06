# Mobile frame pacing

Use this package when the selected Unity game needs mobile frame rate control. It includes the detector, tier policy, Unity frame rate setter and iOS bridge. Android reads the OS through Unity's Java bridge. The package declares the built-in Android JNI module dependency so a blank receiver can compile the Android provider. The embedded package supports Unity 2022.3 and later. A mobile Player starts one controller before the first scene. The controller persists across scene loads.

## Integrate into the selected game

Create new local mobile games through the same installer. It runs Unity's project creation command, then installs the package before returning. Use the chosen Unity template and installed Editor version. An existing game uses its current project settings.

```text
python3 -B "<skill>/scripts/ensure_mobile_frame_pacing.py" --create --project-root "<parent>/<new game>" --template 2d --editor-version <version> --work-dir "<task-run>"
```

In the Player, the package starts before the first scene on iOS and Android. A default game needs no scene component. The iOS export sets `CADisableMinimumFrameDurationOnPhone` so an eligible iPhone can honor high-rate requests from a fresh template. An existing game keeps its own activity transitions.

Follow the game's current rules and mobile runtime scope. Use the installer from the installed Skill. Pass the exact game root and an existing task Cache run on the same volume. The same command checks current ownership and installs a missing package without editing scenes, prefabs, the package manifest or build profiles.

```text
macOS/Linux: python3 -B "<skill>/scripts/ensure_mobile_frame_pacing.py" --project-root "<game>" --work-dir "<task-run>"
Windows PowerShell: py -3 -B "<skill>\scripts\ensure_mobile_frame_pacing.py" --project-root "<game>" --work-dir "<task-run>"
```

`installed` places the package in `Packages/com.qin.mobile-frame-pacing`. An unchanged repeat reports `already-installed`. An unmodified 1.0.0 installation reports `needs-update` during inspection and `updated` after synchronization. The installer recognizes the published and stepwise 1.0.0 files and can resume a partial stock update. Customized packages report `existing-package` and keep their files. An incomplete or misidentified package reports its missing files or identity. Resolve those inputs at their actual owner before retrying.

A game that uses this package as an explicit dependency can declare `"com.qin.mobile-frame-pacing": "file:com.qin.mobile-frame-pacing"` in its Unity manifest. The installer can then restore its missing embedded directory alongside the game's existing mode adapter. Other package sources retain ownership.

`existing-owner` reports an existing pacing setter, detector class or Adaptive Performance dependency. Inspect its active scenes and settings before filling a missing capability within that owner. If the only hit is an Adaptive Performance dependency, inspect the effective frame-rate scaler in the intended profiles. When it is disabled, rerun the installer with `--inactive-adaptive-framerate`. Runtime-writer detection still applies. Keep one writer for the Unity frame rate. The installer scans runtime source and local packages. Check compiled plugins and build-profile settings separately when they supply pacing. In a Player, the controller yields if another writer already owns a target or takes over at runtime. Add `--check` for a read-only result.

## Choose the game's policy

| Tier | Requested target |
| --- | --- |
| `DeviceMaximum` | Maximum supported FPS on the active display, rounded up. The fallback uses the active mode or 60 when both readings are unavailable. |
| `Fps120` | 120 FPS |
| `Fps60` | 60 FPS |
| `Fps30` | 30 FPS |

The default begins at `DeviceMaximum`. Mild heat caps it at 120. High thermal or memory pressure or power saving caps it at 60. Continuous slow frames step down through the tiers. Critical pressure requests 30 immediately. A reduced tier lasts for the current mode.

For a game that lowers one tier at a time, keep one `StepwiseFrameRatePolicy` in the game's lifecycle owner. Call the mode entry only when the activity changes. Set the initial tier from the actual game mode and reset the pressure timer on mode entry and application pause. A persistent OS signal qualifies for one step after the configured interval. Confirmed slow-frame pressure already contains three observation windows and qualifies immediately. Receiving games choose this policy or supply their own delegate.

```csharp
using Qin.Unity.FramePacing;
using UnityEngine;

// Members on the game's existing lifecycle component.
private readonly StepwiseFrameRatePolicy pressurePolicy = new(3d);

private FrameRateTier SelectTier(FrameRateTier current, DevicePressure pressure) =>
    pressurePolicy.Select(current, pressure, Time.realtimeSinceStartupAsDouble);

private void EnterMode(FrameRateTier firstTier)
{
    pressurePolicy.Reset();
    MobileFramePacing.BeginMode(firstTier, selectTier: SelectTier);
}

// At the actual mode transitions use EnterMode(FrameRateTier.Fps60) for a
// 60 FPS menu and EnterMode(FrameRateTier.DeviceMaximum) for maximum-rate play.
```

Gold Panner remembers the selected river tier through overlays and starts a fresh sequence on the next visit. A game using a named assembly definition adds a reference to `Qin.Unity.FramePacing`. Where a detector or writer already exists, integrate the missing capability at its owner and verify one writer.

The detector, both reusable policies, the limiter and the lifecycle component live in one [managed file](../assets/mobile-frame-pacing/Runtime/MobileFramePacing.cs). The [iOS bridge](../assets/mobile-frame-pacing/Runtime/Plugins/iOS/QinDevicePerformance.mm) reads the supported screen maximum. Android uses Unity JNI to read the fastest display mode at the current physical resolution (API 23+). Fixed tiers write their numeric targets. On a 120 Hz panel the maximum tier and the 120 FPS tier request the same number. Count frames to measure the actual rate. Unity's mobile render default of -1 targets 30 FPS. [Unity target frame rate](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Application-targetFrameRate.html)

## Read device pressure

| Signal | Source and cadence |
| --- | --- |
| Thermal | iOS `NSProcessInfo.thermalState` through the iOS-only bridge. Android `PowerManager.getCurrentThermalStatus()` on API 29 and later. Polled once a second. An unavailable reading is null. |
| Power saving | iOS `NSProcessInfo.isLowPowerModeEnabled` and Android `PowerManager.isPowerSaveMode()`. Polled once a second. An unavailable reading is null. |
| Memory | Unity 6's `Application.memoryUsageChanged` supplies high and critical warnings where the platform exposes them. iOS reports critical warnings. Unity 2022.3 uses `Application.lowMemory` as a critical warning. The highest recent warning stays active for 30 seconds. |
| Frame overload | Compare unscaled frame intervals with the estimated cadence for the current tier. At least half the frames in each of three consecutive one-second windows must exceed 120% of the budget. Samples reset when pacing changes or the player resumes. |

`CurrentPressure` exposes each signal. `DevicePerformanceMonitor` also supports a caller-owned sampler. Call `Sample` on the main thread with monotonic elapsed time, frame duration and an expected budget. A zero budget disables frame sampling. Dispose the monitor at the end of its owner and clear the frame window when the workload changes.

## Verify the receiving game

Reopen the installed package through the project's Unity CLI. Check one startup owner and exercise the game's real menu and gameplay commands. Record the requested tier at each transition. Cover isolated hitches, sustained slow frames, thermal or memory escalation, pause/resume, reentry and an existing writer. Compare expected cadence with measured frames only on the actual runtime and display.

For platform checks, verify that the iOS Objective-C++ source appears in the export and links to the managed bridge. Run the Android Player against a supported device or emulator to read the available OS signals. Treat controlled pressure inputs and actual OS notifications as separate evidence. Use the test owner's platform and native cleanup rules.
