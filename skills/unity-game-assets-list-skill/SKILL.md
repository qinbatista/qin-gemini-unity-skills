---
name: unity-game-assets-list-skill
description: List shipped Unity game assets from an APK, Android App Bundle or IPA. Group PSD artwork, sprite sheets and frame animations, exclude SDK sample scenes, and show measured compressed and native payload sizes in decimal MB.
---

# Game Assets List

**Project rules come first.** Follow the game's registered build workflow. Use the [standalone CLI gate](../unity-code-skill/references/unity-cli.md#standalone-cli) when permitted and no project or registered shared owner governs Unity CLI.

## Choose an operation

- [Run the local package audit](#run-the-local-package-audit).
- [Inspect a built package](#inspect-a-package) or [refresh an existing gallery](#refresh-a-gallery).
- [Read the size and optimization evidence](references/evidence.md) or [replay the Gold Panner case](references/gold-panner.md).
- Use [Unity Tech Explain](../unity-tech-explain-skill/SKILL.md) for technical explanations, [review affected runtime costs](../unity-performance-skill/SKILL.md#review-every-unity-task) for importer changes and [share verified improvements](../unity-code-skill/references/contributing.md#submit-a-skill-change) through the package owner.

## Run the local package audit

Use Python 3.11+ with the [reader dependencies](scripts/requirements.txt). Install them once in a local Python environment. Run the [audit command](scripts/audit_package.py) after each build to read the finished archive and show its largest shipped game assets and supported findings in the terminal.

~~~text
python -m pip install -r "<skill>/scripts/requirements.txt"
python -B "<skill>/scripts/audit_package.py" --package "<release.aab>"
~~~

Use `--find M155` to match an asset name, project path or archive path. Use `--sort archive` to rank by itemized package bytes, `--top 0` to print every selected item, or `--csv "<report>/asset-audit.csv"` to save all matching items with display values and exact bytes. The default displays 20 items ordered by Unity data size. With a matching YoFaPublisher receipt and project, pass `--build-result` and `--project`, and optionally `--player-log`, to bind source sizes and recover project paths. The audit reads an existing build and either prints to the terminal or writes the selected CSV.

The audit flags a tested lossless texture opportunity when its decoded pixels match and its stored texture bytes decrease. It highlights identical encoded texture data stored in multiple package files and reports any physically shipped SDK samples separately. Confirm dependencies and target behavior before changing an import or bundle. Shared ZIP entries show their full compressed size in `File total`. Exit code 0 means the package was read, 1 means input or output failed, and 2 means the inventory or Unity measurements are incomplete.

## Inspect a package

1. Select the exact APK, AAB or IPA and its target. Use the physical archive as the membership authority. Remote catalog entries, project folder contents and source file sizes cannot establish inclusion. AAB size covers all modules in the bundle. Device-specific download and installed sizes require separate delivery evidence.
2. Install [the reader dependencies](scripts/requirements.txt) with Python 3.11+ in an isolated environment. Run [the inventory command](scripts/inventory.py) with that interpreter. Choose a new output directory in the user's report destination, outside Unity's runtime inputs. The command never writes to the package or game checkout.

   ~~~text
   python -m pip install -r "<skill>/scripts/requirements.txt"
   python "<skill>/scripts/inventory.py" --package "<release.aab>" --out "<report>" --title "Game name"
   ~~~

3. For a YoFaPublisher release, add the matching `--build-result <run>/result.json`, `--player-log <run>/logs/release-unity.log` and `--project <game>`. The tool verifies the package digest, reads the same run's source revision, and consults that Git tree. For other builds, optional `--project` and `--revision` provide lookup hints. Use `--language zh` for a Chinese gallery. Add `--compare-aab` to compare a local lossless AAB copy and link it from the package total when it saves bytes.
4. Open the generated `index.html`. For the same game asset list in code, read `game-assets.json` and iterate `items`. Its package SHA-256 identifies the build. Each item's `recordIds` identifies the contributing objects or files in `inventory.json`. Use this lower-level inventory for byte accounting and source investigation.
5. The [grouping rules](references/evidence.md#game-asset-membership-and-groups) combine an imported Photoshop document, its proven exported artwork, or a native frame animation into one item per owner. The game list excludes SDK samples and requires scene payloads in the package. The default shows the measured compressed size of independently stored files in decimal MB (1 MB = 1,000,000 bytes), formatted to two decimal places, such as 9.99MB. Shared files open their measured container size in details. The size selector also shows each asset’s Unity payload before compression. Counts and size subtotals follow the selected measure. Scroll to load more items. Each compact card centers the package size above the preview and the image dimensions below it. Assets without dimensions show only their size and preview. Select it for its name, verified source file size, package location and constituent records. The package total opens the full accounting.
6. Read back the package byte reconciliation and the extraction issues. An unreadable container remains visible and produces exit code 2. Keep generated galleries and previews with the requesting game or in the requested local report folder. Only the reusable viewer and measured example belong in the public pack.

## Refresh a gallery

The YoFaAssets embed uses the host workspace palette through `data-workspace-appearance` and its `--glass-*` tokens. Keep the hosted background transparent, align the summary controls with the host toolbar, and verify the embedded report and its narrow layout. Standalone reports retain their own palette and remain usable offline.

Run the [standalone renderer](scripts/gallery.py) against an existing `inventory.json` to update its adjacent webpage and `game-assets.json`. Supply `--display-title` for a localized game name. Standard Python suffices. For an older inventory, rescan the release with its matching project revision and publisher receipt to recover stream offsets, serialized file lengths, source sizes, compiled stylesheet bindings, layer manifests and controller links. Missing measurement evidence stays unitemized.

~~~text
python "<skill>/scripts/gallery.py" "<report>/inventory.json" --display-title "Game name"
~~~

Check the menu counts against `game-assets.json`. Open a PSD and a frame group, follow a constituent to its physical file and compare its Unity size with its distinct serialized and stream byte ranges. Check a dedicated ZIP entry and a shared bundle in both size modes. Scroll through a batch boundary and switch categories. See [size measurements](references/evidence.md#measure-asset-sizes).

## Embed the verified viewer

YoFaAssets loads the release's renderer and web assets into its Package Size page. Its Python entry calls `package_attribution(inventory)` for the current viewer data. The renderer verifies both companion script digests from its own release and loads them in a private namespace. When changing `asset_groups.py` or `payload_sizes.py`, update the corresponding SHA-256 in `VIEW_DEPENDENCIES` and run the embedded-viewer case. Check the live page with one object-level report and one archive-only build after installing the verified release.
