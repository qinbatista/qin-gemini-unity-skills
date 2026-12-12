---
name: unity-testing-skill
description: Run Unity Editor, Play Mode, Player and device tests. Diagnose crashes, frame spikes or memory growth and verify test builds.
---

# Unity Testing

**Project rules come first.** Follow the project's rules and registered workflows. Use the [standalone CLI gate](../unity-code-skill/references/unity-cli.md#standalone-cli) when permitted and no project or registered shared owner governs Unity CLI.

Use [Unity Tech Explain](../unity-tech-explain-skill/SKILL.md) when explaining how a Unity Skill, feature or code path works.

Treat the Skill's methods as adaptable defaults. Use the approach that best fits the task and [share reusable improvements](../unity-code-skill/references/contributing.md#submit-a-skill-change). Before finishing Unity work, [review the affected runtime costs](../unity-performance-skill/SKILL.md#review-every-unity-task).

Read the selected headings by link or [section reader](../unity-code-skill/scripts/read_topic.py). Audit any Unity image touched via [Assets](../unity-assets-skill/SKILL.md#admit-artwork-and-textures).

For linked work use `explain unity-game-testing` and the project's test map, runner and acceptance boundary. Bind the source, expected result and applicable runtime. Documentation uses saved source and resolved link readback. For an actual run apply [runtime selection](#prepare-and-run) and [evidence delivery](#interpret-and-deliver).

Reproduce the reported failure at the lowest layer that can observe it. If the missing behavior depends on platform callbacks, carry the same case to the Player or device and report the last confirmed step.

## Choose an operation

| Requested proof | Route |
| --- | --- |
| Editor compile, Edit Mode logic, Play Mode interaction or teardown | [Inputs and runner](references/runtime-and-artifact-evidence.md#verify-the-actual-inputs-and-runner). Select the smallest native case that reaches the actual consumer. |
| Replace an asset in a test fixture or verify a permanent asset replacement | [Replace an asset and delete the old version](../unity-assets-skill/SKILL.md#replace-an-asset-and-delete-the-old-version). |
| Scene loading or transition readiness | [Inputs, readiness and reentry](references/runtime-and-artifact-evidence.md#verify-the-actual-inputs-and-runner). |
| Whole-game UI coverage or a repeat audit | [Register the production inventory, run the native cases and verify coverage](../unity-ui-skill/references/layout-and-input.md#run-whole-game-ui-verification). Choose complete, focused or changed scope before replay. |
| Display, input or motion | [Playable scene review](references/runtime-and-artifact-evidence.md#playable-scene-review). Exercise the affected state and reentry at the actual viewport. |
| iPhone Duo inner batch, one live fold, then outer batch, including cold launch and native touch | [Unity iPhone Duo](../unity-iphone-duo-skill/SKILL.md). |
| A moving effect may conceal a frozen component | Use the [section reader](../unity-code-skill/scripts/read_topic.py) with `effects references/rendering-and-verification.md#verify-local-motion-per-object` for isolated native renders and selective freeze controls. |
| Frame spikes, cold/warm timing, GC or retained memory | [Frame pacing and memory](references/runtime-and-artifact-evidence.md#frame-pacing-and-memory). Compare matched workloads before selecting the implementation owner. |
| In-app purchase, test and retail routing, or durable grant | [Verify the purchase environment](references/runtime-and-artifact-evidence.md#verify-the-purchase-environment) using the registered Player, store order and authoritative wallet. |
| Device crash, simulator or provider callback | [Observe the native runtime](references/runtime-and-artifact-evidence.md#observe-the-native-runtime). For installation or a provider claim bind the [exact package and environment](references/runtime-and-artifact-evidence.md#preserve-and-verify-package-identity). |
| New test build or an existing package | [Test packaging](#test-packaging) for a new artifact. Start at [package identity](references/runtime-and-artifact-evidence.md#preserve-and-verify-package-identity) for one already produced. |
| macOS batch startup failure | [Batch startup recovery](references/runtime-and-artifact-evidence.md#macos-batch-startup). |
| A test ended, failed or was interrupted | [Close the tagged run and check for earlier leftovers](../unity-code-skill/references/unity-cli.md#close-a-unity-task-and-recover-interrupted-runs). |

## Prepare and run

Start preparation and the runner in a [tagged Cache workspace](../unity-code-skill/references/unity-cli.md#unity-cli-and-recording-output-locations). Stage test-only images and scripts under the tag in the copied project's `Assets`. Run temporary substitutions in the isolated fixture. For a user-confirmed replacement, complete deletion of the superseded asset in the authorized fixture or game. Teardown restores borrowed test inputs and preserves accepted replacements in the game.

Keep automation with its Editor-only or external owner. Follow the tester’s or receiving game’s selected runtime and host for each platform. For subsequent iOS tasks, resolve the tester’s saved physical device through the local device preference and verify its model and installed build in the current run. When the runtime is unspecified, prefer an available authorized physical device, then a compatible emulator or simulator. Do not download, create, or retain local iOS Simulator runtimes/devices (`~/Library/Developer/CoreSimulator`) or Android AVD images unless explicitly requested. Shut down and delete any disposable task Simulator device and its caches immediately at task finish. When the host is unspecified and its local ABI cannot run the case, use the configured compatible host. Preserve package identity and effective defaults.

## Test packaging

Resolve the requested artifact before allocating a build workspace.

### Existing test package

Use the [package identity check](references/runtime-and-artifact-evidence.md#preserve-and-verify-package-identity) on the supplied artifact and the installed application. Run the requested case on that exact package.

### New test package

When the requested verification needs a new package, [select the packaging owner before allocating a run](references/runtime-and-artifact-evidence.md#isolated-test-packaging). The ordinary Unity test build uses a fresh copy of the selected saved inputs in the game's `Cache/temp-*` and starts there as soon as the copy is verified. A requested or project-declared YoFaPublisher route takes precedence for source preparation, configuration, native builds and submission. Read back the [produced package identity](references/runtime-and-artifact-evidence.md#preserve-and-verify-package-identity) before installation or handoff. Both routes release consumed task resources at completion.

## Interpret and deliver

Report the actual scene, runtime, result and evidence type. Attribute Editor, device, simulator, fake or test-network provider, and store results to their own runs. [Close the run](../unity-code-skill/references/unity-cli.md#close-a-unity-task-and-recover-interrupted-runs) on every exit. Verify removal of test-only files and their `.meta` files, logs, frames, recordings, isolated copies, worktrees and task-created native resources. Report the cleanup result with the test result. At the start of each new task, check for earlier tagged runs whose cleanup was interrupted, including ones from the same day.
