---
name: unity-assets-skill
description: Import, move, replace or remove Unity assets while preserving references. Tune sprite scale, atlases and texture compression.
---

# Unity Assets

**Project rules come first.** Follow the project's rules and registered workflows. Use the [standalone CLI gate](../unity-code-skill/references/unity-cli.md#standalone-cli) when permitted and no project or registered shared owner governs Unity CLI.

Use [Unity Tech Explain](../unity-tech-explain-skill/SKILL.md) when explaining how a Unity Skill, feature or code path works.

Treat the Skill's methods as adaptable defaults. Use the approach that best fits the task and [share reusable improvements](../unity-code-skill/references/contributing.md#submit-a-skill-change). Before finishing Unity work, [review the affected runtime costs](../unity-performance-skill/SKILL.md#review-every-unity-task).

Read the selected headings by link or [section reader](../unity-code-skill/scripts/read_topic.py).

Bind the receiving project's declared asset owner, existing paths and consumers. For linked layout use `explain unity-project`. For linked image work use `explain texture-compression`. For proposed feature trees use the [existing-game architecture workflow](../unity-code-skill/references/unity-cli.md#existing-game-architecture).

For every image read, received, generated, edited or reused for Unity, audit its exact scope under the [project's import rules](references/texture-intake.md#select-the-workflow-and-scope). Apply verified improvements within the task's write scope. For a read-only request report the result and eligible changes.

For a missing reference, compare the asset GUID and subasset file ID with the serialized consumer before reimporting. A retained GUID can still point to a different sprite after slicing.

## Choose an operation

| Operation | Read for this task |
| --- | --- |
| Add game art or clean unused assets from an existing project | [Establish who uses each asset](#establish-who-uses-each-asset). |
| Edit or replace any Unity asset, including AI updates and test assets | [Replace an asset and delete the old version](#replace-an-asset-and-delete-the-old-version). |
| Place a Prefab, scene or tool | [Place by owner](#place-by-owner). |
| Move, rename or remove an asset | [Move with identity](#move-with-identity). |
| Generate, extract or crop artwork to match existing game assets | Size world art or select **Size UI artwork** from the `ui` domain menu. [World sizing](references/texture-intake.md#size-new-world-art) · [Crop verification](references/texture-intake.md#verify-generated-and-cropped-dimensions) |
| Decide world Sprite PPU or change existing geometry | [Size new world art](references/texture-intake.md#size-new-world-art) or [migrate an existing Sprite](references/texture-intake.md#migrate-an-existing-sprite). For new world art without a project convention, 1000 pixels = 1 Unity unit = 1 meter at effective scale 1. For a change [verify imported world size](references/texture-intake.md#verify-imported-world-size). |
| Resize ground, trees or other repeatable art without baking a larger Sprite | [Build resizable world Sprites](references/texture-intake.md#build-resizable-world-sprites) and [select atlas membership](references/texture-intake.md#pack-sprites-that-load-together). |
| Identify a source, atlas, material or consumer | [Bind source and receiver](references/texture-intake.md#bind-source-and-receiver). |
| Choose settings for pixel art, UI, normal maps or other texture styles | [Settings by texture role](references/texture-intake.md#settings-by-texture-role). For a size cap or streamed mips use [resolution and mip streaming](references/texture-intake.md#resolution-and-mip-streaming). |
| Compare platform compression, ASTC, ETC, BC or Crunch | [Target formats and Crunch](references/texture-intake.md#target-formats-and-crunch). |
| Import or optimize actual artwork | Bind source and consumer, [check world Sprite scale](references/texture-intake.md#world-sprite-scale) when applicable, [choose settings by use and target](references/texture-intake.md#choose-settings-by-use-and-target), then [apply, reimport and verify](references/texture-intake.md#execute-and-verify-the-import). |

## Establish who uses each asset

Apply this decision to additions, [replacements](#replace-an-asset-and-delete-the-old-version), and removal of unused assets.

1. Identify the production scene, page, prefab, effect, sound, locale or saved selection that uses the asset. Follow the actual load key or serialized reference from a reachable entry. Check indirect dependencies, subassets, atlases, generated paths, labels, localization tables and supported older saves. A catalog entry, importer, metadata record or folder name alone establishes no gameplay use.
2. Put content with a verified player use in its runtime owner. Give a Unity editor tool or test fixture its own Editor-only owner and exclude it from build scenes, Addressables, Resources, StreamingAssets and asset-copy steps. Keep design masters used outside Unity in the project's source-art owner outside Assets. Route an unresolved submission to its authoring owner until its runtime use can be demonstrated.
3. When the last player use ends, identify any remaining authoring, test, regeneration or licensed-package consumer. Move its input with its GUID and repair path-based tools. If the build consumes a texture-review ledger, rebind stale paths only after the original GUID and content digest match. Preserve the recorded decision and rerun the owning packager's handoff validation. A changed image or use requires the applicable visual review. Remove obsolete project-owned assets and their metadata once both runtime and tooling checks are clear. A duplicate can be removed after its remaining consumers use the canonical asset and the import settings and sprite identities agree.
4. Reimport, exercise the affected production entry and any retained tool or test, and inspect the actual packed Player and Addressables output for the retired content and implicit copies. Check existing saves or rare selections when those routes supply the key. For package-wide cleanup follow the [Unity performance review](../unity-performance-skill/SKILL.md#review-every-unity-task).

For UI images, trace the bound element through parent visibility, page mounting, layout variants and runtime image replacement. Use this [hidden-layer review](../unity-performance-skill/references/mobile-content-review.md#trace-a-ui-image-to-painted-output) when a shipping prefab retains an old image. Keep artwork needed by a standalone test player in a diagnostic group with an explicit release exclusion. Preserve its GUID and verify the diagnostic loader after a move.

## Replace an asset and delete the old version

Apply this to all Unity assets, including artwork, models, audio, Prefabs, scenes, materials, shaders, animation, ScriptableObjects, scripts, and test fixtures. Edit in place when that satisfies the request. The user's instruction to replace an identified asset authorizes deletion of its old version. Complete that deletion in the same task, including AI updates and replacements during testing.

1. Identify the exact old asset and its approved replacement. Record their paths, GUIDs and referenced subasset file IDs where applicable, and trace their [actual consumers](#establish-who-uses-each-asset). An asset can have serialized and path-based consumers, including Addressables, Resources, build routes, tools, and supported saves. Limit deletion to the selected asset and its obsolete metadata. Replace an importer-owned subasset through its source or importer and preserve its siblings. Preserve independent source masters, shared dependencies, and explicit holds.
2. For a compatible replacement at the same path, overwrite the old contents and preserve the existing `.meta`, GUID, and required subasset file IDs. Verify that the new contents import and the expected objects still resolve. Use existing version history for recovery and remove any superseded copies created by the task.
3. When replacement requires a different asset, import it and migrate or remove the old asset's remaining consumers. Verify the updated bindings and loaders, then delete the superseded asset and its `.meta` through the receiving project's Unity workflow. Remove stale catalog, atlas, and build entries that belonged to it. Delete the old asset even if it was already disabled, excluded from the build, or moved to a backup folder. If a required consumer cannot be migrated within scope, report the exact blocker and the pending deletion.
4. After Unity refreshes, reopen the affected prefab, scene, or other real consumer and verify it uses the replacement. For a new identity, check that the former file and `.meta` are gone and the former asset no longer loads. If the replacement reuses that path, verify the replacement GUID and contents there. Unity can retain GUID mappings for deleted assets until the Editor closes. Use `AssetPathToGUIDOptions.OnlyExistingAssets` with `AssetDatabase.AssetPathToGUID` to query current assets. For a same-path overwrite, verify the new contents and absence of separate superseded copies. If packaging is part of the task, check the affected Player or Addressables output too. [Unity asset GUID lookup](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/AssetDatabase.AssetPathToGUID.html)

## Place by owner

- Place shared runtime in the project's declared script owner. Keep a Prefab's exclusive code, artwork, clips, materials, UI and effects with the object package where the project defines that ownership. Reference shared assets from their existing owners.
- Keep dedicated effect preview and test scenes with their effect owner. Keep integrated gameplay scenes, Editor tools, and test fixtures in the project's declared locations and assemblies.
- Preserve native loading and assembly locations, project settings and vendor structures. Create folders only for actual consumers.

## Move with identity

1. Bind old and new paths, `.meta` GUIDs and relevant subasset IDs. Trace serialized bindings, path literals, Addressables, `Resources`, assembly boundaries, build routes and tools.
2. Move with the original `.meta` and update the affected path consumers. Reimport and reopen the saved asset. Check native bindings, overrides, loaded dependencies and the affected entry. Check Player inclusion when the move affects shipping.

Use the same consumer inventory before removing an unused asset, including retained tests.

## Admit artwork and textures

Select the matching image operation in the [asset menu](#choose-an-operation). For generated or cropped art, [measure against the receiving game before intake](references/texture-intake.md#verify-generated-and-cropped-dimensions). For an import or optimization bind the [source and receiver](references/texture-intake.md#bind-source-and-receiver), apply project and role settings, then [reimport and verify](references/texture-intake.md#execute-and-verify-the-import). Use the receiving project's declared native workflow. In a standalone project this Skill performs the complete import and optimization through Unity CLI.

## Review saved and shared artwork

On addition or replacement, admit an image through the feature or supported saved appearance that actually displays it. Trace the issued key, serialized binding and relevant historical writer. Inspect each shared image from a shipping root outside its own group. Keep unused authoring images with their Editor owner, and verify the signed build omits their dependencies. Use the [Unity performance review](../unity-performance-skill/SKILL.md#review-every-unity-task) for the full review.
