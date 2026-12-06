# Gold Panner

The Android 1.0.0 Release 78 AAB provided the physical inventory. Its publisher receipt identifies the source revision `dd4f09bfb7bd9786ed7b28641a1c156636ca2085` and the package SHA-256 `b3a7a3c66ff475a908de3bb85233e35ae0834a5d91e727d21d25c31496bf9252`.

| Measured boundary | Result |
| --- | ---: |
| Original Android App Bundle | 768.401398 MB |
| Physical files in the ZIP directory | 743 |
| Local Addressables bundles | 555 |
| Serialized Unity objects | 11,785 |
| Scenes | Bootstrap, Main, Game |
| Texture2D / Sprite / AudioClip | 1,432 / 1,504 / 87 |
| Physical media records / logical gallery items | 4,807 / 3,095 |
| Paths in the same-build Player log | 4,603 |

All 3,095 items have a measured Unity payload. Their distinct physical ranges total 2,532.056875 MB before container compression. The release’s ZIP directory gives 492 items an independent compressed cost, totaling 276.357147 MB. Other items expose their containing files. The ZIP structure accounts for 0.235388 MB. Use the [renderer](../scripts/gallery.py) to refresh the grouped JSON and webpage from the saved manifest.

The `OrdinaryStone/M155.png` source in the release tree occupies 3.264201 MB. Its Sprite object is 0.040080 MB. Its Texture2D object contributes 0.000204 MB and its referenced texture stream contributes 21.559460 MB. Together they occupy 21.599744 MB before container compression. Both belong to one dedicated bundle whose compressed ZIP entry occupies 6.478110 MB, including bundle metadata.

At 1280 × 720, the built-in browser displayed 18 columns and 180 fully visible cards, up from 10 columns and 100 cards in version 3.4.0. At 390 × 740, the same gallery displayed five columns and 50 complete cards, up from three columns and 33 cards. Both measurements start at the top of the all-assets view.

The [local audit](../SKILL.md#run-the-local-package-audit) read all 3,095 asset groups from this AAB. It found seven distinct repeated texture payloads and two smaller lossless texture candidates. The 483 × 135 RGBA32 payload used by `bid-title` and `CounterApron` appears in two ZIP entries, with 260,820 native texture bytes in each. An `--find M155` run reports both shipped source variants. For `OrdinaryStone/M155.png` the terminal shows 3.26MB for the source, 21.60MB for Unity data and 6.48MB for the compressed package entry.

The 45 packed records for the Camp Photoshop export share one card and occupy 115.205900 MB before compression. Its shared ZIP entry measures 57.221922 MB for all contents. The auction export folder contains several separately identified source documents. The four native sprite-frame animations each have one card. The two packed copies of `AuctionCanceledBear` reference the same 160 distinct sprites. Its single group includes both clips, both exclusive controllers and the texture, for 165 charged records. Their measured Unity payload is 5.977860 MB. Its compressed data resides in three shared files.

The scene bundles contain the named native payloads for Main and Game. The Player contains Bootstrap in `level0`. The same-revision tree contains four Apple and Unity Analytics sample scenes under `Packages/` and one LevelPlay sample under `OptionalPackages/`. All five are absent from the release's three scene payloads. Music files resolve through bundle container keys. Recreate the local gallery with the [Skill command](../SKILL.md#inspect-a-package) and the Release 78 publisher run.

The four-format pixel comparison reviewed 1,152 packed textures. Of those, 1,150 already used a smallest exact encoding. The `FlowShapeCarrier` and `WaterShapes` textures in `Assets/Prefabs/River/Preview/WaterShapes.asset` can preserve all channels at 16 bits per pixel. Their combined single-mip texel data goes from 2,304 to 1,152 bytes. Both RGBA4444 payloads were encoded and decoded again. Their RGBA8 hashes matched their originals. The gallery links each candidate from its texture card.

A separate ZIP-level comparison of the existing AAB reduced the file from 768,401,398 to 768,254,984 bytes. All 743 expanded members matched byte-for-byte by SHA-256. Android bundletool validated the result and jarsigner verified the existing JAR signature. The original release remains the source of the inventory.
