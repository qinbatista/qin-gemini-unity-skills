# Reading the inventory

| Field | Evidence and use |
| --- | --- |
| `package.bytes`, `sha256` | Length and SHA-256 of the selected archive. The sum of compressed member lengths and `zipStructureBytes` reconciles to that length. |
| `members[id]` | Exact ZIP path, uncompressed bytes, compressed bytes and CRC. A packaged bundle is present even when its inner format is unsupported. `container` identifies Unity containers and the conventional local Addressables directory. |
| `assets[id]` | Each serialized object retains its member, serialized file, string-form 64-bit path ID, type and size. Scene records and loose files share this catalog. A duplicate in another member has a separate record. |
| `serializedBytes`, `objectOffset`, `streamBytes`, `streamRange` | Native object bytes and known referenced stream lengths, before container compression. A Sprite entry describes its geometry and metadata. Follow `textureId` for its pixel storage. Shared streams and compression prevent an exact independent ZIP cost per nested object. |
| `source`, `sourceEvidence`, `keys` | Direct serialized container keys, built-in scene paths, full-rect texture links or resolved Resources keys. When the original path was stripped, the package and object locator still identify the shipped bytes. `sourceHints` are candidates for investigation. |
| `frameAssetIds` | Distinct Sprite objects reached through the clip's serialized pointer curves. The gallery shows a representative frame when one resolves. Folder names also help group animated artwork. |
| `playerSources` | The Unity Player log's used-asset table from the matching verified publisher run. Values retain Unity's original rounded units. It is a supplementary source index with overlapping evidence. |
| `preview`, `audio` | Local thumbnails of decoded packed images and short excerpts from packed audio. A zero-pixel runtime font placeholder has no image payload. |
| `issues`, `detailIssue` | Unreadable containers or source maps appear in coverage. Individual codec or property failures retain the object, its size and its locator. |

## Game asset membership and groups

The [group builder](../scripts/asset_groups.py) takes membership from loose files in the archive and serialized objects in a packaged native file. A Player scene needs its numbered level payload. A streamed bundle scene needs the scene key and its serialized scene file. SDK sample, example and demo paths stay outside the game list. A scene's private payload also stays outside it. A shared scene file requires dependency evidence before it can be excluded. The raw physical ledger preserves any bytes that shipped.

- An imported PSD or PSB and its subobjects share a card. Separate PNG exports need a matching layer manifest from the verified build revision. The [source resolver](../scripts/artwork_sources.py) checks declared output hashes when present and distinguishes multiple documents or replacement artwork in the same folder. A compiled stylesheet pointer can identify a stripped texture through its property and URL in that revision.
- A frame clip owns its resolved sprites, their eligible pixel storage and controllers bound exclusively to that clip. Copies with the same name and ordered native frame identities share one group. Distinct clips retain their own identity when sharing frames. Numbered image sequences need distinct adjacent indices, a common filename pattern and a confirmed animation or frames path. A named animation's dedicated sprite or layer collection can also form one group.
- Each physical record contributes bytes once, including duplicate copies that actually shipped in different bundles. `referenceIds` links other groups' already-counted records. The preview uses a packed image or referenced frame. Its dimensions describe that image. `frameCount` counts distinct referenced sprites or sequence filenames. A group check requires a passing texture receipt for every owned and linked component.
- Use `game-assets.json` for logical items, measured sizes and counts. Trace IDs to `inventory.json` for exact member paths, object IDs and native sizes. The project file tree, catalog, source guesses and build-log table supply context only. Runtime playthrough coverage requires separate evidence.

## Measure asset sizes

Reconcile the artifact first. Its bytes on disk equal the sum of all ZIP member compressed lengths plus the remaining ZIP structure. The remaining bytes cover headers, directories, alignment, signing data and other archive overhead. Keep code, frameworks, SDK files and native engine data in the full ledger. Source and Unity payload totals use their own evidence and units.

Read integer byte counts from the package. The terminal and offline page display decimal MB to two places in both languages. Positive values below 10,000 bytes display as `<0.01MB`. Exact byte counts stay in the grouped and raw JSON and the audit CSV.

The reader decodes hashed Unity Player data files after checking their serialized format. Contiguous `.split0`, `.split1` and later members are reassembled for object parsing. The ledger keeps every physical member and sums its compressed bytes once. Missing or ambiguous fragments leave a coverage issue.

| Field in `game-assets.json` | Measurement |
| --- | --- |
| `archiveBytes` | Compressed size from the ZIP directory for loose files or complete files dedicated to this asset. It includes the dedicated bundle's internal metadata and padding. A shared compressed file has no independent byte count for its constituents. `null` keeps them unitemized. |
| `archiveMemberIds` | Physical files containing the owned records and validated streams. Details show their compressed lengths once per file. A whole shared file can appear in several detail views. |
| `packedBytes` | Union of serialized object ranges and validated stream ranges before container compression. A compiled scene uses the length of its serialized scene file. An independently shipped loose file uses its expanded member length. External streams require an in-package file, offset and length. |
| `sourceFiles` | Confirmed source paths with measured lengths in the receipt's Git tree. `inventory.json` holds their integer lengths in `sourceFileBytes`. Git LFS uses the declared payload length. The details identify how many source files contributed to a group. |

The [size reader](../scripts/payload_sizes.py) combines overlapping ranges once per physical file and preserves copies in different files. The gallery starts with the largest independently itemized compressed assets. Its menu labels partial subtotals and exposes measured counts alongside full category counts. Switching to Unity payload changes the ranking and totals together. Category and overall Unity totals merge their physical ranges. Incomplete evidence keeps the affected item unitemized. To reconcile the original package, sum every compressed ZIP entry and the ZIP structure. The [renderer](../scripts/gallery.py) writes the same measures into the page and its adjacent catalog. Unity documents the serialized and streamed sizes of assets and the compressed size of a bundle in the [Addressables Build Layout Report](https://docs.unity3d.com/Packages/com.unity.addressables@1.21/manual/BuildLayoutReport.html).

## Optimization check

A green check applies to a **single-mip, uncompressed color texture** whose current texel payload is already the smallest eligible encoding in the four-format review. Width, height and every decoded RGBA8 channel must be preserved. RGB24 and RGB565 require opaque alpha. RGB565 and RGBA4444 require exactly representable channel values. Each receipt records current and smallest native byte counts, exact candidate formats and the decoded pixel hash. A Sprite can display its linked texture’s check. Its details open that texture and identify the reviewed payload. Other formats, multiple mips, audio and unreviewed objects receive no check.

For an eligible smaller format the reader writes the native texels under `candidates/`, decodes them with the target reader and compares the complete RGBA8 digest. The asset card links those verified bytes. Accept a game change through its target importer, rendering and gameplay checks. Source PNG compression, an importer flag, a small preview or a compressed archive entry cannot earn a texture check. Turn to the [Gold Panner case](gold-panner.md) for measured asset and transport examples.

## Read the audit findings

- **Lossless texture** uses the four-format review and the target decoder. The saving measures native texels before bundle compression. The terminal mode verifies the candidate in memory.
- **Repeated texture payload** requires equal format, dimensions, mip count, byte length and SHA-256 of the packed texels. Each counted copy uses a separate validated storage range, and the finding spans multiple package entries. Inspect the listed bundle dependencies before deduplicating.
- **SDK sample records** point to sample, demo or example content found in the physical package. Those records stay outside the game asset CSV.

The CSV includes each selected asset's confirmed source when available, its containing ZIP paths and their compressed total, two-decimal display values, exact byte counts and the package digest. Deduplicate the containing paths before summing shared file totals across rows. For the full archive ledger, generate the [package gallery](../SKILL.md#inspect-a-package).

## Reproduce the package comparison

Use the [lossless AAB comparison](../scripts/compare_aab.py) on an Android App Bundle with a new output filename. It rewrites the ZIP encoding, reads back all expanded member bytes, preserves member order and refuses a larger result. Apply the Android SDK's `bundletool validate --bundle=<candidate>` and JDK's `jarsigner -verify <candidate>` to the resulting AAB. Keep the signed release and verified local candidate identifiable by their distinct SHA-256 values. APK signature blocks use a different format.

The [UnityPy reader](https://github.com/K0lb3/UnityPy) supplies serialized-file and native media decoding. Use the pinned reader version for reproducible comparisons.
