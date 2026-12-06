# Runtime and artifact evidence

## Capture the active display

On multi-display hardware, enumerate displays immediately before capture, select the active panel explicitly and compare the image dimensions and orientation with the running game window. A default screenshot can come from the inactive primary display. Open the image and confirm the expected game scene is visible. On iPhone Duo, finish the inner batch, capture the same mounted flow across one physical close, then finish the outer batch. Record opposite-direction and repeated transfers as local replay. Follow the [physical batch sequence](../../unity-iphone-duo-skill/SKILL.md#run-the-device-sequence). For an edge-to-edge toolbar, inspect the last row of the real pane for exposed scenery, including when the system reports a bottom inset. Record the distance between each adjacent pair of targets, the group center, each slot’s clearance and each icon’s painted height. Check them against the authored grouping at the current scale. Pick every slot in the running game and confirm its own tool view or action. Review the unobstructed Player frame and read diagnostic errors from its device log.

For physical XCTest interactions, wait for the game window to finish activation. An app-switcher thumbnail can contain readable game controls while XCTest already reports the app in the foreground. Compare the window bounds and display scale with the reviewed screen, then locate the visible control and anchor the touch to that window. Verify the expected page, modal or gameplay state after the touch. A sent event alone supplies no evidence that the player action reached its target.

On a device layout regression, pair before and after frames of the same scene, display and orientation. Record foreground rail clearance separately from background coverage. For a projected play object, measure its painted diameter in two gameplay stages and record an off-center input with its visible result. Use the receiving game's declared composition to select thresholds.

## Verify the actual inputs and runner

Record the source revision, Editor and package versions, scene and formal entry, fixture, platform and ABI, effective profile and observer. Bind a compiled observer or driver to the harness source that actually built it. Reopen serialized bindings or the real exported artifact before expensive replay. Reuse a warm environment only while its inputs still match. Sync changed allowed files, preserve unchanged identities and separate startup, import, test, rendering and evidence times.

Exercise the actual consumer path through normal startup, readiness, affected interaction and the relevant failure, retirement or reentry. Read the state produced by the action and actual visual output when in scope. Identify direct method calls, fixtures, scripted or virtual input, simulated geometry, and actual device touch with their corresponding evidence. For scene switching record each readiness milestone, including deferred content or subscenes, and verify teardown and another entry. Keep the task output, native harness and user data under their actual owners.

## Isolated test packaging

Use this workflow when the requested test needs a new Player package. For a requested or project-declared YoFaPublisher build, resolve `yofapublisher` through its installed `publisher-location.json` and follow the canonical checkout's named-game packaging and resource-cleanup references. Use the registered YoFaAssets source when applicable. Publisher determines its source/configuration staging, native build paths and provider handoff. Select that owner before creating a workspace so one request results in one build route.

For an ordinary local Unity test package, use the game's declared CLI builder and [Codex Workflow's project Cache lifecycle](https://github.com/qinbatista/qin-codex-skills/blob/master/workflow-skill/references/project-cache-artifact-policy.md#plan-before-producing-files).

1. Bind the platform, Editor, existing build profile and authorized saved source. Preflight the host tools, expected disk use and cleanup with Workflow. Allocate one fresh registered run in the game's ignored `Cache/temp-*`. Route temporary paths, Unity and native build outputs, vendor download and dependency caches, logs and runtime scratch to that run before launch. Use an existing compatible host by default. Provision a VM only when the user explicitly requests one.
2. Copy the required saved files into a new Unity project in that run. Include `Assets` and their `.meta` files, `Packages`, `ProjectSettings` and verified local dependency inputs. Include saved in-progress changes required by the case. Use independent file copies and keep writable dependencies inside the run. Skip `.git`, `Library`, `Cache`, `Temp`, `Logs`, previous builds and prior snapshots. Verify the selected input inventory and bytes against the copy. If selected files changed during copying, discard the inconsistent copy and freeze the inputs again without interrupting the original Editor or other writers.
3. Start the quiet build immediately from the verified copy when its platform prerequisites are ready. Reuse existing host tooling. For missing Editor or Build Support components, [install only the packages required for the selected target](../../unity-code-skill/references/unity-cli.md#install-only-required-unity-packages). Fetch other missing dependencies through their supported task-local paths. When another dependency requires a shared installation or writes outside the run, use a supported contained alternative or report that prerequisite as pending. Only the copied project receives build-time changes. Later source edits stay available to concurrent work and apply to a future run.
4. Read back and verify the exact produced package before installation or handoff. Run only the requested tests against that artifact. Record the artifact hash and observed result. Transfer only explicitly requested deliverables or minimum necessary recovery inputs to their existing owners, with fresh readback before releasing the run.
5. On success, failure, timeout or cancellation, [close the tagged run](../../unity-code-skill/references/unity-cli.md#close-a-unity-task-and-recover-interrupted-runs). Stop and verify the exit of owned processes, then release any task-only installation or runtime resources through their native owners. Use Workflow's delivery checkpoint to remove the copied project, downloads, tool caches, generated native projects, test packages and logs. Verify both path and registration are gone. Report the exact path and consumer of any resource still in use.

## Preserve and verify package identity

Use the game's selected profile and approved defaults for packages and isolated copies. Keep the actual platform identifier, company and product names, localized app names, icons, scenes, version and build settings, orientation, graphics and quality, SDK/service settings and signing choices. Resolve effective host, CLI and native overrides. Apply user-authorized settings exceptions to their exact scope. Isolate test data through an existing supported path that preserves the app identity.

Before delivery, read back the exact APK, AAB, IPA or other target artifact and its effective manifest or `Info.plist` where applicable. Verify names and authored icon bindings, then read installed identity when the test uses an installation. Record evidence from the exact artifact. Keep device or simulator twins, native store outcomes, test providers and built-but-unrun artifacts individually attributable. Use the actual startup, an applicable navigation round trip and the requested playable path when the receiving release requires a smoke test.

When a foldable display is affected, verify an ordinary cold launch on the already-open display and a display transfer in the same running process. Compare the visible application window with the active pane before checking painted bounds or touch coordinates. Record any compatibility window or letterboxing as a separate native result.

## Observe the native runtime

Follow the receiving game’s selected test target for each platform. For a task-owned Android virtual device, bind screenshots and interactions to its AVD, serial and installed build. After testing, stop and delete the guest and verify removal of its serial, writable disk and descriptor.

- Watch startup and the changed flow for frame and process continuity. Inspect bounded logs and distinguish managed exceptions, native crashes, OS termination, hangs and expected shutdown. Keep the first actionable diagnostic and rerun the real trigger after repair.
- Keep routine loop and callback logging quiet at its producer, including repeated formatting. Enable narrow diagnostics for a bounded case. Measure idle and active output and check the actual exported profile or installed settings. Restore diagnostic state and preserve useful lifecycle summaries and failures.
- For visual or input evidence inspect fresh native frames, scene geometry and the actual changed interaction. For moving evidence, check real decoded playback, duration, frame timing, action and target identity. Review captures without opening a visible player when the platform supports internal capture and decoding.

## Verify the purchase environment

Record the installed build, distribution channel, store account type, actual initialized backend environment and the provider environment of the verified transaction. Use the receiving game's named staging and production environments.

| Installed player | Backend to verify | Store and wallet evidence |
| --- | --- | --- |
| Debug on a development device | Configured staging backend | Apple development Sandbox or Google Play license-test purchase. Record the test order and its test grant. |
| Release distributed via TestFlight or exercised by App Review | Configured production backend | Apple Sandbox order and its isolated test grant in the production backend. |
| App Store release | Configured production backend | Available retail app and product in the selected territory, Apple Production order and retail grant. |
| Release distributed via Google Play | Configured production backend | Use the order's verified test classification or retail result and match its grant to the intended wallet. |

Exercise each purchase entry with an authenticated first-time buyer, an empty restore history and a localized price from the store. If the sheet needs user interaction to refresh credentials, use its ordinary retry control. Follow one purchase from store callback to verified order, one durable grant, store confirmation and the displayed balance after cold launch. Check that the other wallet has no grant for that order. Record an actual sandbox, retail or simulated result with its own evidence. Keep retail acceptance pending while the app or product awaits approval. [Apple sandbox testing](https://developer.apple.com/documentation/storekit/testing-in-app-purchases-with-sandbox) · [Google Play Billing tests](https://developer.android.com/google/play/billing/test)

Repeat the first purchase at the game's minimum supported OS version. On each configured backend, cover a store test order and the retail route, and record which routes received real provider evidence. On Google Play check the server's `testPurchaseContext` for the payment method. Restore a pending test purchase while the retail wallet is active. Verify its original grant once, then reopen the shop and check the retail balance after restart. [Apple receipt availability](https://developer.apple.com/documentation/foundation/bundle/appstorereceipturl) · [Google Play verified purchase fields](https://developers.google.com/android-publisher/api-ref/rest/v3/purchases.productsv2)

## Playable scene review

When asked to assess a playable scene, capture the actual Play Mode or Player state at the intended camera scale. Write all captured frames, videos, and logs inside the project's ignored `Cache/temp-<task>/` run unless another destination is explicitly declared (see [Unity CLI and recording output locations](../../unity-code-skill/references/unity-cli.md#unity-cli-and-recording-output-locations); never invent `Delivery/` or `Deliver/` folders), and clean up immediately after delivery. Use motion and input evidence for feedback, control response or stutter. Judge the scene against its genre, platform and brief.

- Check that the player, hazards, goals, interactables, pickups, projectiles and navigation cues stay readable. The camera should show upcoming action and keep important actors in frame.
- Read the HUD, meters, scores and prompts while moving. Buttons and overlays must leave the action visible. Check sprites, lighting, particles, environment and menus together for a consistent visual style.
- Trigger the action. Observe whether input, animation, hits, damage, transitions and audiovisual feedback communicate cause and effect. Check that effects preserve visibility and frame pacing during play.
- Exercise the menus, pause, loss, win and restart states covered by the brief. Confirm that input returns to the expected state after each transition.

## Frame pacing and memory

Resolve the project's real frame limit, active refresh rate, quality and runtime overrides in its declared Unity version and platform. Measure achieved timing separately from the requested setting. Inspect CPU/GPU time, stalls and loading boundaries with a recorded scene, workload, device, graphics settings and observation interval. Keep platform defaults and source-owned timing intact while diagnosing. Compare cold startup, first use, scene transitions and warm steady state separately.

For scene or memory cases, compare repeated entry and actual cleanup on the required Player. Read the relevant resource, lease or native object counts and ownership. Compare OS process, graphics, Unity allocated or reserved memory and managed allocation and collection on their own metrics. Verify that a snapshot completed on the intended target and account for profiling overhead. Attribute shared dependencies once and state whether the observed maximum covers the actual peak. Preserve the workload, visual quality and gameplay behavior during a before/after replay.

## macOS batch startup

Check Unity Bee's native IPC path budget. Use a shorter registered task path when it exceeds the socket limit. On APFS, `/.vol/<device>/<inode>` may address the same task temp directory. Verify the directory identity and bind a short Unix socket that appears inside task Cache before assigning the alias to the native process. Use the ordinary absolute Cache path for Python fixture and package tools that resolve directory ancestors. The standalone launcher applies the verified alias to Unity `run`, `test` and `build` inside a tagged workspace. For another direct native launcher, use the workspace helper's `exec --native-ipc`.

macOS can write application preferences in a user domain during the build or headless Player startup. The temporary directory and log flags do not select that domain. Use the project's process-scoped preference isolation and verify the exact user preference domains after the Editor and Player exit. Preserve preexisting preferences and the original bundle identity. If a stopped run still has an open native handle, reconcile the exact consumer and repeat Workflow's cleanup check before allocating the next run.
