# Inspect a Unity package

Use the exact artifact selected by the user or produced by the requested build. Set `<skill>` to the absolute directory containing this Skill's `SKILL.md`. Use the [reader environment](build-and-review.md#install-the-tools) for the audit and initial gallery generation. A refresh from a complete saved inventory only needs Python. Keep generated reports and previews with the requesting game or the authorized output folder.

## Run the local package audit

Use the [audit command](../scripts/audit_package.py) when the request names an existing archive or requires ranked terminal output after a fresh review. The command shows the largest shipped game assets and supported findings for the supplied artifact.

~~~text
python -B "<skill>/scripts/audit_package.py" --package "<release.aab>"
~~~

Use `--find M155` to match an asset name, project path or archive path. Use `--sort archive` to rank by itemized package bytes, `--top 0` to print every selected item, or `--csv "<report>/asset-audit.csv"` to save all matching items with display values and exact bytes. The default displays 20 items ordered by Unity data size. With a matching YoFaPublisher receipt and project, pass `--build-result` and `--project`, and optionally `--player-log`, to bind source sizes and recover project paths. The audit reads an existing build and either prints to the terminal or writes the selected CSV.

The audit flags a tested lossless texture opportunity when its decoded pixels match and its stored texture bytes decrease. It highlights identical encoded texture data stored in multiple package files and reports any physically shipped SDK samples separately. Confirm dependencies and target behavior before changing an import or bundle. Shared ZIP entries show their full compressed size in `File total`. Exit code 0 means the package was read, 1 means input or output failed, and 2 means the inventory or Unity measurements are incomplete.

### Verify a YoFaPublisher package

From the registered Publisher checkout, use `python -B Core/yofapublisher.py paths --project <ProjectKey> --platform <ios|android> --run <RunId>` to locate a retained artifact. Check the successful run and immutable `result.json`. Match the package name, platform, bytes and SHA-256. For source lookup, use the Unity export log from that run and the game checkout containing its frozen commit.

~~~text
python -B "<skill>/scripts/audit_package.py" --package "<exact artifact>" --build-result "<run>/result.json" --player-log "<run>/logs/<mode>-unity.log" --project "<game checkout>"
~~~

Compare the artifact size and SHA-256 with the Publisher result. Inspect a dedicated ZIP entry and a shared bundle. Use a task-owned scratch directory for audit CSVs and readbacks. This check uses the retained artifact and its receipt.

## Inspect a package

1. For an existing artifact review, select the exact APK, AAB or IPA and its target. Use the physical archive as the membership authority. An AAB size covers all modules in the bundle. Device-specific download and installed sizes require separate delivery evidence.
2. Run [the inventory command](../scripts/inventory.py) with the reader environment. Choose a new output directory in the user's report destination, outside Unity's runtime inputs. The command never writes to the package or game checkout.

   ~~~text
   python "<skill>/scripts/inventory.py" --package "<release.aab>" --out "<report>" --title "Game name"
   ~~~

3. For a YoFaPublisher release, add the matching `--build-result <run>/result.json`, `--player-log <run>/logs/release-unity.log` and `--project <game>`. The tool verifies the package digest, reads the same run's source revision, and consults that Git tree. For other builds, optional `--project` and `--revision` provide lookup hints. Use `--language zh` for a Chinese gallery. Add `--compare-aab` to compare a local lossless AAB copy and link it from the package total when it saves bytes.
4. Open the generated `index.html`. For the same game asset list in code, read `game-assets.json` and iterate `items`. Its package SHA-256 identifies the build. Each item's `recordIds` identifies the contributing objects or files in `inventory.json`. Use this lower-level inventory for byte accounting and source investigation.
5. The [grouping rules](evidence.md#game-asset-membership-and-groups) combine related physical records into one item per owner, with scene evidence for game membership. The actual package total stays fixed when switching the asset measurement. The compressed view shows bytes attributable to complete ZIP entries. Shared compressed files have their totals in asset details. The payload view shows deduplicated object and stream ranges. Compare the measured subtotal and its coverage before comparing categories. MB means 1,000,000 bytes.
6. Read back the package byte reconciliation and the extraction issues. An unreadable container remains visible and produces exit code 2. Keep generated galleries and previews with the requesting game or in the requested local report folder. Only the reusable viewer and measured example belong in the public pack.

## Refresh a gallery

The YoFaAssets embed uses the host workspace palette through `data-workspace-appearance` and its `--glass-*` tokens. Keep the hosted background transparent, align the summary controls with the host toolbar, and verify the embedded report and its narrow layout. Standalone reports retain their own palette and remain usable offline.

Run the [standalone renderer](../scripts/gallery.py) against an existing `inventory.json` to update its adjacent webpage and `game-assets.json`. Supply `--display-title` for a localized game name. Standard Python suffices. For an older inventory, rescan the release with its matching project revision and publisher receipt to recover stream offsets, serialized file lengths, source sizes, compiled stylesheet bindings, layer manifests and controller links. Missing measurement evidence stays unitemized.

~~~text
python "<skill>/scripts/gallery.py" "<report>/inventory.json" --display-title "Game name"
~~~

Check the menu counts against `game-assets.json`. Open a PSD and a frame group, follow a constituent to its physical file and compare its Unity size with its distinct serialized and stream byte ranges. Check a dedicated ZIP entry and a shared bundle in both size modes. Scroll through a batch boundary and switch categories. See [size measurements](evidence.md#measure-asset-sizes).

## Embed the verified viewer

YoFaAssets opens the selected game's Unity input receipt with verified `player-assets.html` and `player-assets.js`. It takes the title, source total, target and filters from the viewer and presents them in one toolbar. Mount cards in batches and limit preview reads to the viewport. Direct archive audit URLs identify an exact package digest and use `package_attribution(inventory)` from the verified release. When changing `asset_groups.py` or `payload_sizes.py`, update the corresponding SHA-256 in `VIEW_DEPENDENCIES` and run the archive viewer case.
