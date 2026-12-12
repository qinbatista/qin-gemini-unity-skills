# Unity Skill routing

Apply project rules first. For a linked game read the registered YoFaAssets task entry, matching workflow and mandatory sources.

The Skill library offers adaptable defaults. Use the approach that best solves the task and verify it against the receiving project's requirements. When the shared guidance falls short, [improve it and submit the change](contributing.md#submit-a-skill-change).

## Choose by task

Pick the result below, open its domain menu, then read the linked headings for that operation. Direct Skill calls start at their domain menu. Open [Unity Tech Explain](../../unity-tech-explain-skill/SKILL.md) whenever the user asks for a Unity explanation, including when another domain supplies the technical answer. Before finishing a Unity task, [review the affected runtime costs](../../unity-performance-skill/SKILL.md#review-every-unity-task).

| Requested result | Start here |
| --- | --- |
| Explain how a Unity Skill, concept, code path or Editor workflow works and how to use it | [Unity Tech Explain](../../unity-tech-explain-skill/SKILL.md#write-the-answer) |
| Implement, fix or review C#, gameplay ownership, Jobs, GC, SDKs or serialization | [Code](../SKILL.md) |
| Install Unity or add Windows, Android, iOS or other Build Support | [Install only required Unity packages](unity-cli.md#install-only-required-unity-packages) |
| Connect a server, change a backend endpoint or apply server-sent gameplay values | [Choose the owner for server data](so-data-controller.md#choose-the-owner-for-server-data) |
| Design ScriptableObject data, share values across Controllers or evolve a save schema | [SO contracts and old-format replay](scriptableobject-data-contracts.md#design-and-review-a-data-owner) |
| Read or assign a property on an SO, enforce UI-direct SO interaction with local persistence and rollback, or review the Gold Panner case study | [UI-direct SO rules and rollback](so-data-controller.md#ui-direct-so-interaction-local-persistence-and-server-rollback) · [SODataController modes](so-data-controller.md#choose-one-mode-per-domain) · [Gold Panner case study](so-gold-panner-case.md) · [Run the pickup walkthrough](so-data-controller.md#run-the-pickup-walkthrough) |
| Repeated whole-file writes or uploads after small gameplay edits | [Dirty LocalFile checkpoints, backup notifications and measured I/O](so-data-controller.md#batch-whole-file-saves) |
| Back up an offline-first save to an optional cloud provider | [Choose the data owner](so-data-controller.md#choose-the-owner-for-server-data), then follow [local-first cloud saves](local-first-cloud-saves.md#implement-a-local-first-save) for that save's backup. |
| Review a fresh APK, Android App Bundle or IPA, inspect an existing package, or list upcoming Player inputs and Addressables | [Game Assets List](../../unity-game-assets-list-skill/SKILL.md) |
| Place or move assets, or inspect, import or compress an image, including 2D Sprites, 3D textures and UI art | [Assets](../../unity-assets-skill/SKILL.md) |
| Edit or replace any Unity asset, including during AI updates or testing | [Replace an asset and delete the old version](../../unity-assets-skill/SKILL.md#replace-an-asset-and-delete-the-old-version) |
| Generate or crop art at the game's size, right-size a world Sprite at 1000 PPU, or resize repeatable art | [World sprites](../../unity-assets-skill/SKILL.md#choose-an-operation) · [UI artwork](../../unity-ui-skill/SKILL.md#choose-an-operation) · [Replay the image examples](../../unity-performance-skill/references/performance-cases.md#replay-the-image-optimization-examples) |
| Build or repair a UI Toolkit screen, use the common screen record, or reflow a portrait game into landscape | [Unity UI](../../unity-ui-skill/SKILL.md) for layout, artwork, localization and input |
| Adapt or test iPhone Duo outer and inner displays, cold launch, live folding or physical touch | [Unity iPhone Duo](../../unity-iphone-duo-skill/SKILL.md) |
| Author motion, fix a jittering gait or sliding foot, or change Animator, 2D rig, Spine or 3D clip playback | [Animation](../../unity-animation-skill/SKILL.md) |
| Create or verify 2D water flow, a water spell, a waterfall or fluid collisions | [Effects operations for simulated water](../../unity-effects-skill/SKILL.md#choose-an-operation) |
| Preview a star field, aurora or explicitly requested animated material study | [Effects operations for material studies](../../unity-effects-skill/SKILL.md#choose-an-operation) |
| Create a 2D Sprite Lit shader or a 3D mesh shader | [Effects shader operations](../../unity-effects-skill/SKILL.md#choose-an-operation) |
| Change particles, VFX Graph, Shader Graph, material lighting, emission, overdraw or motion inside an effect | [Effects](../../unity-effects-skill/SKILL.md) |
| Reproduce a fault, choose a runner, profile a frame or verify runtime behavior | [Testing](../../unity-testing-skill/SKILL.md) |
| Create a mobile game with frame pacing by default, restore a mobile receiver, or choose FPS tiers from thermal, memory, power or frame timing | [Mobile frame pacing](../../unity-performance-skill/SKILL.md#integrate-mobile-frame-pacing) |
| Choose a simulation or physics model, remove recurring work, reuse effects, or manage asset lifetimes | [Performance](../../unity-performance-skill/SKILL.md) |
| Diagnose CPU, GC, GPU time, texture size or an unexplained frame spike | [Optimization by cost](#optimize-by-cost) |
| Build a Player for testing, or verify a package already produced | [Build](../../unity-testing-skill/SKILL.md#test-packaging) or [inspect an existing package](../../unity-testing-skill/SKILL.md#existing-test-package) |
| Configure scene lighting, a 2D or 3D system, Player Settings or release distribution | [Project settings and release](#project-settings-and-release) |

Add a second domain for an actual dependency, change or proof. Apply the asset replacement procedure whenever work in any domain supersedes an existing Unity asset. Audit any Unity image touched through Assets. Launch CLI, tests and capture tools from a [tagged project Cache workspace](unity-cli.md#unity-cli-and-recording-output-locations). [Remove task-owned files and review earlier runs](unity-cli.md#close-a-unity-task-and-recover-interrupted-runs) when finishing or recovering work. A lookup ends at the rule. A change includes prerequisites and verification at the real consumer. Follow the headings or pass a menu fragment such as `"#optimize-by-cost"` to the [section reader](#read-one-section).

## Optimize by cost

During feature implementation and whole-game audits, follow the [mobile content review](../../unity-performance-skill/SKILL.md#review-every-unity-task) for projected resolution, scene residency, reuse, atlas batching and device measurements.

Use [Unity Performance](../../unity-performance-skill/SKILL.md#choose-an-operation) for runtime code and architecture decisions. Pick the measured symptom. For a change bind the workload, target and acceptance metric, then replay under the same conditions.

| Evidence or question | Next operation |
| --- | --- |
| Slow frame with unknown cause, cold start or growth on scene reentry | Use [Testing](../../unity-testing-skill/SKILL.md#choose-an-operation) for frame pacing and memory first. Use the observed CPU, GPU, loading or residency evidence to select one owner. |
| Managed allocations, Job scheduling, recurring CPU work or unreleased leases | Use [Code](../SKILL.md#choose-an-operation) for the allocating operation, Job boundary or resource lifetime. Calibrate an allocation claim. |
| Repeated SO instances, whole-file saves, queued cloud writes or match updates | [Audit storage cost by mode](so-data-controller.md#audit-storage-cost-by-mode). Count changed and unchanged assignments separately at the file, provider or remote consumer. |
| Texture download size, GPU format, atlas residency or Crunch | Use [Assets](../../unity-assets-skill/SKILL.md#choose-an-operation) for the target format and actual consumer. Measure delivery bytes and residency separately. |
| Shader cost, transparent overdraw, particles or concurrent effect load | Use [Effects](../../unity-effects-skill/SKILL.md#choose-an-operation) for the actual renderer and matched native load. |

## Project settings and release

Select the owner of the setting in the receiving project. For scene lights, Light2D or 3D light baking, use its lighting and render-pipeline workflow. For model import, physics or 2D/3D system configuration, resolve the project's importer, system or settings owner. For Player Settings, signing, store submission and release distribution, use the declared configuration or publishing workflow. A test build has its own [packaging route](../../unity-testing-skill/SKILL.md#test-packaging).

Use the installed Unity or package version's official guidance for uncovered engine behavior. A material shading change, Sprite import or rig task can start at its existing Effects, Assets or Animation operation.

## Read one section

Run the [reader](../scripts/read_topic.py) without arguments for the task menu or pass a menu fragment such as `"#optimize-by-cost"`. For any Skill in the menu, pass its installed name or the part between `unity-` and `-skill`. For example, `iphone-duo`, `unity-iphone-duo-skill` and `qin-unity-skills:unity-iphone-duo-skill` open the same operations.

Add a quoted link from the Skill entry to read a section with its prerequisites. A bare Markdown reference lists headings. Open linked data, code or artwork directly when required. Resolve `<pack>` to the installed group or the plugin's `skills` directory.

```text
macOS/Linux: python3 -B "<pack>/unity-code-skill/scripts/read_topic.py" assets "references/texture-intake.md#size-new-world-art"
Windows PowerShell: py -3 -B "<pack>/unity-code-skill/scripts/read_topic.py" assets "references/texture-intake.md#size-new-world-art"
Scene lookup: python3 -B "<pack>/unity-code-skill/scripts/read_topic.py" game-assets-list "#find-a-scene-and-its-assets-by-id"
```

## Require routing across projects

To check Unity leftovers whenever a new Codex task starts, include the following in the user's global `AGENTS.md`. It applies to tasks that use the grouped installation.

```text
At the start of every new local task, check for leftover Unity CLI and test runs before allocating scratch or applying general Cache cleanup. Check the current project and any exact project roots with outstanding Unity runs identified in recent task receipts, including when starting work in a different project. When the Qin Unity Skills are installed, run ~/.agents/skills/qin-unity-skills/unity-code-skill/scripts/unity_task_workspace.py with Python 3, -B and the arguments review --project "<absolute project root>" for each such root that has a Cache directory. For any tagged runs it finds, follow the installed unity-code-skill/references/unity-cli.md cleanup procedure. Close confirmed finished runs and verify their removal. Preserve active consumers, held inputs and authored assets.
```

For a standalone installation, append this paragraph to your Codex user `developer_instructions`.

```text
For Unity or C# work, follow the current project's startup and source-owner rules, then read ~/.agents/skills/qin-unity-skills/unity-code-skill/references/global-skill-routing.md and open the domain entry and sections for the task. Before completing any Unity task, follow the runtime cost review in unity-performance-skill. Use the specialist sections that fit the affected path.

Whenever the user asks to explain a Unity Skill, concept, code, feature, or Editor workflow, read ~/.agents/skills/qin-unity-skills/unity-tech-explain-skill/SKILL.md and apply its three-section answer format. This applies even when the user does not name a Skill or the explanation is part of a larger request. Use an explicitly requested format when provided.
```

If the general Qin pack already routes Unity work here, append only the explanation paragraph. Verify it in a fresh Codex session with an ordinary Unity explanation request. Use the general pack's Code and Verify entries for shared writing and evidence standards.
