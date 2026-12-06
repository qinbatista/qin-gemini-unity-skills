---
name: unity-performance-skill
description: Review runtime cost on every Unity task, including requests that omit performance. Install adaptive mobile frame pacing with iOS and Android device signals. Select, create and run behavioral optimization cases. Use for C# hot paths, pooling, asset loading and release, 2D simulation architecture, ECS and Jobs, physics, shader cost, reusable VFX and matched performance measurements.
---

# Unity Performance

**Project rules come first.** Follow the project's rules and registered workflows. Use the [standalone CLI gate](../unity-code-skill/references/unity-cli.md#standalone-cli) when permitted and no project or registered shared owner governs Unity CLI.

Use [Unity Tech Explain](../unity-tech-explain-skill/SKILL.md) when explaining how a Unity Skill, feature or code path works.

Use the [completion review](#review-every-unity-task) for every Unity request. For a linked game, use the registered `game-code-logic` and applicable `game-effect` or `unity-game-testing` workflow. Select a method that fits the receiving game and [share reusable improvements](../unity-code-skill/references/contributing.md#submit-a-skill-change).

## Integrate mobile frame pacing

Use the [mobile project installer](references/mobile-frame-pacing.md#integrate-into-the-selected-game) with `--create` as the default Qin entry for a new iOS or Android game. For an existing mobile game runtime integration, run it against the selected project. It adds the embedded detector, policy and four FPS tiers when the game lacks a pacing owner. Bind the detector, game policy and single setter to the game's real mode changes. Choose the initial tier and whether persistent pressure steps down one tier at a time.

## Review every Unity task

For each asset addition or replacement, [establish its production or authoring use](../unity-assets-skill/SKILL.md#establish-who-uses-each-asset). For a full mobile game audit, use the [mobile content review](references/mobile-content-review.md). It covers packed contents, highest-use pixel sizing, independent scene and page loading, Addressables lifetimes, repeatable art, atlases and low-memory playback.

For every new or replaced image that also appears in a catalog, save or shared group, follow the [persisted and shared artwork review](references/mobile-content-review.md#trace-persisted-and-shared-artwork). Verify the feature that requests the image, the appearance drawn by a restored save and the exact signed package membership.

1. Trace the change from its entry through the helpers, callbacks, data, presentation and teardown it activates. Check runtime cost even when the request mentions only a feature, bug or visual change. For a documentation or Editor-only task, establish whether it changes the running game. If the runtime path is untouched, record that and finish.
2. Consider each cost that can arise on that path: per-frame or fixed-step work, peak population, allocations and object churn, load and release, shared simulation data, contacts, presentation and GPU work. Include costs introduced by the proposed fix, such as retained pool memory or a Job completion wait. Select each applicable family in the [casebook](references/performance-cases.md#select-cases-from-the-change). Trace additional project-specific costs in the same way.
3. Give each applicable cost a case: input and load, existing behavior, proposed change, an observable cost, and a failure or lifecycle boundary. Reuse a maintained case when it proves that contract. For an uncovered path, create a case through the receiving project's actual entry. Exercise normal play, a representative peak, and applicable cancellation, reentry or exhaustion. Run each case, inspect its actual output, and repair failures within the requested edit scope.
4. Fix evidenced waste with the smallest change that preserves gameplay authority, timing, ordering and appearance. A small bounded loop or an occasional spawn may already fit. For a read-only review, report the finding and use permitted simulations. If the real target is unavailable, report which simulations passed and exactly which target behavior or cost still needs proof.
5. Record each case with its workload, decision, result and evidence. Use a [matched comparison](references/measure-and-verify.md#compare-the-same-workload) for a speed or memory claim. The [installed replay](references/performance-cases.md#run-the-installed-casebook) exercises portable examples. Apply the same method to the receiving game's implementation before claiming its behavior or performance. Before publishing an optimization, run a representative example and ship the inputs, measured result and a way to replay it. For a visual change, show the source art and native output together, as in the [woodland examples](https://github.com/qinbatista/qin-unity-skills/tree/master/examples/image-optimization). Follow [Unity CLI and recording output locations](../unity-code-skill/references/unity-cli.md#unity-cli-and-recording-output-locations): write all profiler traces, replay folders, screenshots, and videos into `<project>/Cache/temp-<task>/` unless another destination is explicitly declared—never into `Delivery/` or `Deliver/`—and clean them up immediately on delivery.

## Choose an operation

| When reviewing | Read |
| --- | --- |
| Large mobile package, memory termination, menu art in gameplay or a full content audit | [Mobile content review](references/mobile-content-review.md) |
| A group seems too large for the visible choices, or the user asks whether every shipped asset is used | [Reconcile shipped bytes and prove use](references/mobile-content-review.md#reconcile-shipped-bytes-and-prove-use) |
| SO startup, file stalls, cloud receipt queues or bursts of replicated fields | [Storage costs and measured workloads for all six modes](../unity-code-skill/references/so-data-controller.md#audit-storage-cost-by-mode). |
| Add or configure adaptive FPS for an iOS or Android game | [Mobile frame pacing](references/mobile-frame-pacing.md) |
| An `Update` loop scans every actor, or managed allocations recur | [Frame work and managed allocations](references/runtime-code.md#frame-work-and-managed-allocations) |
| Frequent spawns, destruction, or a pool that keeps growing | [Spawn and retire](references/runtime-code.md#spawn-and-retire) |
| Loading stalls, Addressables instantiation, or memory left after scene exit | [Load and release content](references/runtime-code.md#load-and-release-content) |
| Many similar objects, followers or characters | [Choose the simulation owner](references/simulation-and-effects.md#choose-the-simulation-owner) |
| Objects affect each other, hit a player or need pickup behavior | [Choose a collision model](references/simulation-and-effects.md#choose-a-collision-model) or [simplify a ground pickup](references/simulation-and-effects.md#simplify-a-ground-pickup) |
| Concurrent explosions, expensive shaders or particle overdraw | [Reuse an impact effect](references/simulation-and-effects.md#reuse-an-impact-effect) or [reduce shader and VFX cost](references/simulation-and-effects.md#reduce-shader-and-vfx-cost) |
| Repeated world art, resizable UI or a large sprite import | [Replay the image optimization examples](references/performance-cases.md#replay-the-image-optimization-examples). |
| A frame spike has no known cause, or a proposed improvement needs proof | [Compare the same workload](references/measure-and-verify.md#compare-the-same-workload) |
