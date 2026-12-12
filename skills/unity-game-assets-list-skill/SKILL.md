---
name: unity-game-assets-list-skill
description: Open a private package size website for any Unity project, list build inputs by scene or Addressables, look up a scene GUID, or audit shipped assets in an APK, AAB or IPA.
---

# Game Assets List

**Project rules come first.** Follow the game's registered build workflow. Use the [standalone CLI gate](../unity-code-skill/references/unity-cli.md#standalone-cli) when permitted and no project or registered shared owner governs Unity CLI.

Use the directory containing this `SKILL.md` as `<skill>`. Keep generated inventories and galleries with their authorized owner. Run Unity and test commands from a [tagged workspace](../unity-code-skill/references/unity-cli.md#unity-cli-and-recording-output-locations).

For a size discrepancy, identify whether the question concerns source files, potential build inputs or bytes in one shipped archive. Preserve that distinction when an asset appears in more than one scene or bundle.

## Choose the size evidence

| Question | Evidence |
| --- | --- |
| Which saved Unity source files are inputs to the next build? | Use the Player input inventory for the active target. Filter by confirmed scene references and count original file bytes once per source path. |
| What can Unity code report during a build? | Read the build's `BuildReport.packedAssets` and each `PackedAssetInfo.packedSize` for Unity's packed data. Use the final mobile archive for delivery bytes. |
| How large is the actual game package? | Measure the selected IPA, AAB or APK. Build only when the user needs a new artifact. Reconcile the file size with compressed ZIP members and archive structure. |
| How much does each shipped asset occupy? | Use asset records resolved from that exact package. Measure Unity object and stream ranges for the payload view. Assign compressed bytes to an asset when its ZIP members are independently attributable. |

See [the measurement contract](references/evidence.md#measure-asset-sizes) for shared bundles, multiple physical copies, store delivery and unitemized bytes.

## Choose an operation

- [Open the standalone asset website](#open-the-standalone-asset-website) to browse any local project, saved Unity inventory or mobile package.
- [Inventory the current Unity build inputs](#inventory-the-current-unity-build-inputs) for the website or a source asset size review.
- [Find a scene and its assets by ID](#find-a-scene-and-its-assets-by-id) when the user supplies an ID from the scene toolbar.
- [Build and review a fresh package](#build-and-review-a-fresh-package) when the task requires final compressed bytes from a new archive.
- [Run the local audit](#run-the-local-package-audit) or [open the gallery](#inspect-a-package) for an explicitly selected existing package.
- [Refresh an existing gallery](#refresh-a-gallery) with its saved inventory.
- [Read the size and optimization evidence](references/evidence.md) or [replay the Gold Panner case](references/gold-panner.md).
- Use [Unity Tech Explain](../unity-tech-explain-skill/SKILL.md) for technical explanations, [review affected runtime costs](../unity-performance-skill/SKILL.md#review-every-unity-task) before completion and [share verified improvements](../unity-code-skill/references/contributing.md#submit-a-skill-change) through the package owner.

## Open the standalone asset website

Use [the offline website commands](references/player-build-inputs.md#open-the-standalone-asset-website) to create a private HTML file. For a named game, prefer an isolated Unity scan with previews. Open the page and verify a large file, a scene and an unassigned or shared input when present. Report source totals separately from package bytes. For nested objects in a specific build, [inspect its archive](#inspect-a-package).

## Inventory the current Unity build inputs

[Choose the export command](references/player-build-inputs.md#choose-the-export-command) for the saved target and profile. Use an isolated scan for new or changed Addressables inputs. Check the returned issues and [reconcile scene totals](references/player-build-inputs.md#reconcile-project-and-scene-sizes) using distinct source paths.

## Find a scene and its assets by ID

[Resolve the supplied GUID](references/player-build-inputs.md#scene-id-lookup) against the saved inventory. Use the registered YoFaAssets lookup for a project-qualified ID or the packaged [standalone reader](scripts/scene_assets.py) for a local report. Verify the returned scene path, asset rows and source bytes.

## Build and review a fresh package

Use [review_package.py](scripts/review_package.py) when the user requests the final bytes for a new artifact. Install the pack and reader dependencies using the [first-run guide](references/build-and-review.md). Pass the requested package format and a new work directory. The standalone Android route uses the project's saved inputs and a selected Build Profile when provided. Registered projects and IPA exports use the project's existing build command.

Review the exact archive bytes and SHA-256 printed at the end. Read `report/index.html` for the gallery and `report/game-assets.json` for the grouped list in code. The build must succeed and produce the requested file before inspection begins. Keep the audit of an existing package for a request that names that artifact.

## Run the local package audit

[Audit the selected archive](references/package-inspection.md#run-the-local-package-audit) for ranked game assets, CSV export, duplicate textures or lossless candidates. Check [what each finding proves](references/evidence.md#read-the-audit-findings) before changing import settings.

### Verify a YoFaPublisher package

[Match the artifact to its receipt](references/package-inspection.md#verify-a-yofapublisher-package) by target, bytes and SHA-256 before using the frozen source revision.

## Inspect a package

[Build an offline gallery](references/package-inspection.md#inspect-a-package) from the selected archive. Verify coverage, grouped asset ownership and shared compressed entries. Report incomplete extraction explicitly.

## Refresh a gallery

[Render the saved inventory](references/package-inspection.md#refresh-a-gallery) and verify the menu, asset groups and size modes. Rescan the original artifact if evidence is missing.

## Embed the verified viewer

[Integrate the viewer](references/package-inspection.md#embed-the-verified-viewer) with the host page and verify its dependencies and archive identity.
