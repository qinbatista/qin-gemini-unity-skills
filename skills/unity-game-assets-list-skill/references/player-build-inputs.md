# Player build input evidence

The exporter uses the saved active build target and Build Profile scene list, or the shared Build Settings scene list when there is no active profile. Unity's native Player dependency API resolves runtime object references from enabled scenes. Unity supplies importable runtime objects in `Resources` and their dependencies. Preloaded and graphics settings contribute their assigned asset roots. Unity copies project files under `Assets/StreamingAssets`. Ignore metadata and hidden files.

## Open the standalone asset website

[Generate one local HTML file](../scripts/player_gallery.py) and open it directly in a browser. The page works offline without YoFaAssets or a server. Keep it private because a populated report includes game paths and embedded artwork. Use the installed Skill directory as `<skill>` and a private destination outside Unity inputs as `<report>`. Use `--language zh` for Chinese.

For a reusable page without game data, run the following with Python 3.11 or newer.

~~~text
python -B "<skill>/scripts/player_gallery.py" --empty --out "<report>/Unity Assets.html"
~~~

**Open** selects local files for the current browser tab. **Choose folder** reads the Assets directory of a Unity project, including unused files, and skips hidden paths and metadata. **Choose package** reads the ZIP directory of a selected APK, AAB or IPA. Click the package size for exact compressed member bytes and archive structure. A member can contain many Unity assets. Use [full package inspection](package-inspection.md#inspect-a-package) for nested objects, streams, ZIP64, or an unsupported directory. The browser reads ordinary single-volume UTF-8 ZIP directories up to 64 MiB. It does not verify signing or decode bundled objects.

For a named Unity project, use the [reader environment](build-and-review.md#install-the-tools) and the game's tagged task workspace. Preserve the game's required isolation variables. Choose one of these commands. The first runs a new isolated scan in a fresh work directory and leaves its inventory there. The second reads a complete saved inventory without starting Unity.

~~~text
python -B "<skill>/scripts/player_gallery.py" --project "<game>" --work "<task-cache>/capture" --out "<report>/index.html"
python -B "<skill>/scripts/player_gallery.py" --project "<game>" --inventory "<inventory.json>" --out "<report>/index.html"
~~~

For a registered capture, add `--unity-policy "<registered-unity-cli-launcher>"`. Pass `--build-target Android` or `--build-target iOS` only when the registered launcher accepts that option and the project selects that target. Otherwise the scan uses saved settings. For a saved inventory, omit `--project` to read the original snapshot with type icons when the matching project is unavailable. A project fingerprint mismatch stops thumbnail generation. Failed or incomplete scans leave a previous page intact.

The standalone page follows the YoFaAssets toolbar, scene selection and compact asset sections. Keep the project and target, source total, native scene selector and ID in one row. Pass `--project-id <registered-game-id>` to prefix copied GUIDs. **Open** also searches the current selection by path. The scene menu includes **All files**, **Shared** and **No scene linked** when applicable. Click a card for its path, measured bytes and inclusion reasons. A green border indicates shared use. Click the source total for the type breakdown and [scene reconciliation](#reconcile-project-and-scene-sizes).

For a fresh scan with one matching Unity v3 Content Directory layout, **Textures before compression** ranks local Addressables texture data by source. To recover this view from a saved inventory, supply `--content-work <original-work-directory>` while the isolated capture still exists. The exporter matches the native report, platform, manifest and staged output. It counts each texture once, keeping ambiguous ownership separate. The package dialog lists the physical `content*.archive` total separately. Neither measurement includes the whole app. Keep source sizes in all other views and use the final mobile archive to measure delivery bytes.

When a retained IPA is unavailable, a matching YoFaPublisher `--testflight "<testflight.json>"` can show the recorded size of the last completed iOS upload beside the scan. Supply `--project` for the project key and bundle ID check. The receipt identifies an earlier artifact by version, build number and SHA-256. It cannot establish the current package size or the compressed cost of individual source files.

## Choose the export command

Run the [Player input exporter](../scripts/player_assets.py) from the tagged task workspace with the game's Unity 6 Editor. Set `<skill>` to the absolute directory containing this Skill's `SKILL.md`, `<task-cache>` to the tagged run and `<report>` to the inventory destination. For `--unity-policy`, pass the registered Python launcher or the [standalone launcher](../../unity-code-skill/references/unity-cli.md#standalone-cli) when applicable. Choose one command per fresh work directory.

Use `--in-project` to export JSON from the existing Unity project. This route uses its saved target, scenes, settings and existing Library. Close that project in the Editor before starting the batch run. For Addressables, append `--addressables-receipt "<prior-inventory.json>"` with a complete native receipt from the same saved inputs.

~~~text
python -B "<skill>/scripts/player_assets.py" --in-project --project "<game>" --work "<task-cache>/capture" --out "<report>/inventory.json" --unity-policy "<registered-unity-cli-launcher>"
~~~

For a first Addressables capture or changed Addressables inputs, use the isolated input scan to run the configured content builder away from the original project. Supported Packed Mode builders can provide native Addressables membership before bundle serialization. The output is an inventory and the temporary scan workspace can be released.

~~~text
python -B "<skill>/scripts/player_assets.py" --project "<game>" --work "<task-cache>/capture" --out "<report>/inventory.json" --unity-policy "<registered-unity-cli-launcher>"
~~~

Read `target`, `profile`, `scenes` and `issues` before interpreting `assets`. The manifest declares `sizeBasis: "source-file"`. Unity resolves which project files belong to the current input list. The [native exporter](../scripts/UnityPlayerAssetReport.cs) reads each admitted file's length once. A failed scan keeps the previous output and reports the native cause. Follow [refresh and recovery](#refresh-a-saved-inventory) for an incomplete scan.

## Export in the existing Unity project

Use `player_assets.py --in-project` for an inventory produced in the actual game project. The CLI temporarily compiles the two exporter scripts there, invokes the Editor in batch mode and removes the temporary scripts and their metadata. The working directory owns the report and log. Unity identifies the result as `captureMode: "in-project"`. The source list uses the active target and build profile and can be read directly from the JSON file.

For projects with Addressables, `--addressables-receipt` accepts a complete prior native receipt whose source fingerprint matches the saved project. Unity checks the receipt's Editor version, target and profile. It adds the confirmed local Addressables paths to the native scene and source scan and records the receipt's SHA-256 in `addressablesReceiptSha256`. The direct path reads that evidence without invoking the project's content builder. If the project has Addressables and the receipt is missing, generate a fresh isolated inventory first. A supplied receipt that fails validation stops the export.

## Refresh a saved inventory

Reuse the same `--out` path and allocate a fresh `--work` directory for each scan. The CLI replaces the output atomically after Unity returns a complete inventory for the same saved inputs. Exit code 2 identifies incomplete coverage or changed inputs. Read the diagnostic on standard error and the full Unity log in `--work`. After a saved input changes during the run, capture it again. For a native Addressables validation failure, repair the game-owned configuration referenced by the diagnostic and export a fresh isolated inventory.

On macOS the isolated scan can clone saved project inputs and matching registry packages on the same volume. It can also clone Unity import caches from a closed project. Unity checks the copied cache against the saved inputs and imports the changes. An unavailable cache starts a fresh import. The batch run allows up to 45 minutes for large projects.

## Capture a new Addressables packing plan

For Addressables, run the configured Player content builder in the disposable Unity project. Supported Packed Mode builds read Unity's post-packing write data. Resolve the selected bundle paths against the Player's Addressables staging directory. Read the explicit roots and packed object GUIDs from those bundles, then end the capture before bundle serialization. This preserves the active builder's group exclusions, including custom group filters. The report records `addressablesEvidence: "packing-plan"`. For other supported builders, join completed bundle results with the configured StreamingAssets staging paths and native layout. For a local Content Directory, match the successful build report's exact session and manifest hash to `ContentLayout.json`. Completed output evidence is marked `"staged-files"`. Remote-only and disabled groups contribute through independently evidenced roots when applicable.

In `unity-player-assets/1`, `sizeBasis: "source-file"` specifies the measurement. Earlier receipts of this schema use the same measurement. The `assets[].path` field identifies a distinct file under `Assets/` or `Packages/`. The `includedBy` field records Unity's evidence and `bytes` is the original length reported by `FileInfo.Length`. Sum `assets[].bytes` for the project source total. A file contributes the same byte count once when several scenes or other roots use it. MB means 1,000,000 bytes.

The scene index uses the enabled scenes followed by additional locally staged scenes in `addressableScenes`. Each file's `sceneIndices` points into that list. The exporter adds a staged scene reference to a file already admitted by verified build input evidence. The saved-input fingerprint binds the report to the staged project inputs. Library build profile files contribute their contents, so rewriting identical profile settings keeps the same input identity. Callers retain the last complete report when `sourceChangedDuringCapture` is true or `issues` is nonempty. Record the target and profile alongside any comparison.

Native scene dependencies provide the first set of scene references. The exporter also reads serialized `AssetReference` GUIDs from referenced ScriptableObjects and prefab components. It follows a resolved reference and its Player dependencies within the verified local Addressables membership. Each link starts at a runtime object identified by its GUID and local file ID. Scene-loading references stop at the scene boundary. String addresses assembled at runtime, unrelated entries in a shared bundle, and paths outside the confirmed local membership require their own evidence for scene attribution.

## Reconcile project and scene sizes

The build input size dialog splits the project source total into files referenced by exactly one scene, files shared across multiple scenes, and admitted files with no confirmed scene. This partition counts each source file once and reconciles to the project total. A scene's menu value includes each distinct file referenced by that scene. Adding scene menu values counts a shared file in every referencing scene and leaves out the unassigned files. Review the largest unassigned files by inclusion evidence before attempting further attribution.

The scene menu measures original source bytes. For example, an imported texture contributes the length of its source image to this report. Unity's serialized and streamed payload measurements come from the matching build evidence. The exact compressed package size comes from the completed APK, AAB or IPA.

Use this receipt as the website and code interface for the current saved project. Unity importer settings, stripping and build callbacks can change the objects and sizes emitted by a later build. When comparing the same asset, bind the Unity `BuildReport` and final archive report to the same build. Unity packed ranges describe serialized and streamed payload. An actual APK's compressed bytes come from its ZIP directory and package structure. See [archive measurements](evidence.md#measure-asset-sizes).

Run the exporter with the registered Unity CLI and check a real enabled scene, a local Addressable and an excluded case for each supported builder. Verify that the website opens the current-game inventory both with and without an indexed archive. A failed or unsupported Addressables capture records `addressables-incomplete`. Preserve the last complete report when this diagnostic occurs. Use completed build evidence for custom Player callbacks, store delivery splits and archived byte measurements.

YoFaAssets opens the current inventory from its Unity Assets card or game page, including for games with existing releases. It refreshes the inventory when the saved inputs or exporter change. The header shows the full project source size. Cards without a usable thumbnail show an asset type icon. Font cards show their format. Hover or focus a card to read its filename, type, exact bytes and path.

The scene menu ranks confirmed scenes by the sum of original bytes in their distinct referenced files, from largest to smallest. Each referencing scene includes a shared file in its own total once. The initial selection follows Unity's recorded scene order and opens the first scene with previewable images, or the first populated scene when previews are unavailable. The viewer displays one section per asset type present in the selected scene. Images come first. Files within a section appear by descending source size, with previewable images ahead of the remaining image files. A green border marks files referenced by multiple scenes. Files with unknown scene membership remain in the receipt and project total with their native inclusion evidence. A runtime lookup by string or another indirect mechanism may require separate evidence to identify its consumers. A legacy receipt supports a scene filter when it names exactly one enabled Player scene and contains no other confirmed staged scene. Entries with scene inclusion evidence belong to that scene.

## Scene ID lookup

The Unity exporter records `sceneGuids` in the order of `scenes` followed by `addressableScenes`, using the same scene indices as each asset. A YoFaAssets copy includes the registered game ID and the full Unity GUID. A rename changes the path recorded by subsequent inventories while the GUID continues to identify the scene. Legacy inventories can resolve scene GUIDs from the matching saved Unity project paths.

Copy the ID beside the scene size in YoFaAssets. Only the registered YoFaAssets checkout supplies the following command. Run it there to read the saved inventory.

~~~text
python -B bin/yofa_assets.py scene-id "<game>:<scene GUID>"
~~~

For a standalone inventory, run [scene_assets.py](../scripts/scene_assets.py) with `--inventory "<inventory.json>"` and the copied ID or bare Unity GUID. Supply `--project "<Unity project>"` for a legacy inventory whose scene GUIDs must be read from saved `.meta` files. Read the returned `scenePath` in Unity and use `assets` for the exact source paths and byte counts in that saved scene inventory. For example, resolve a bare GUID with the installed Skill directory as `<skill>`.

~~~text
python -B "<skill>/scripts/scene_assets.py" "<scene GUID>" --inventory "<inventory.json>"
~~~
