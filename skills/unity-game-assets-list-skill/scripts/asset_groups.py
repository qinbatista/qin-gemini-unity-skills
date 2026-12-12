"""Build a non-overlapping game asset list from physical Unity package records."""

import re
from collections import defaultdict
from pathlib import PurePosixPath as Path

from payload_sizes import PackedSizes


MEDIA = ("images", "sceneArt", "animation", "audio", "video", "scenes", "fonts", "materials", "models")
PICTURES = {"Texture2D", "Sprite", "Image"}
RASTERS = {".png", ".psd", ".psb", ".jpg", ".jpeg", ".webp", ".tga", ".tif", ".tiff", ".bmp", ".gif", ".exr"}
SAMPLE_PARTS = {"sample", "samples", "demo", "demos", "example", "examples", "examples & extras",
                "sample scenes", "samplescenes", "demo scenes", "demoscenes"}


def sdk_sample(path):
    parts = Path(path.replace("\\", "/").casefold()).parts
    if any(parts[i:i + 2] == ("assets", "samples") for i in range(len(parts))):
        return True
    vendor = any(p in {"packages", "plugins", "thirdparty", "third-party", "third party", "standard assets",
                        "textmesh pro", "vendor", "vendors"} or p.endswith(("sdk", "sdks"))
                 or ".sdk" in p or p.startswith("sdk") for p in parts[:-1])
    sample = any(p.rstrip("~") in SAMPLE_PARTS for p in parts[:-1])
    leaf = Path(path.replace("\\", "/"))
    scene = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", leaf.stem)
    words = set(re.findall(r"[a-z]+", scene.lower()))
    return vendor and (sample or (leaf.suffix.lower() == ".unity" and bool(words & {"demo", "sample", "example",
                                                                                   "demoscene", "samplescene"})))


def scene_payloads(members, rows):
    files = [{f["name"].casefold() for f in m.get("serializedFiles", []) if f.get("objectCount", 0) > 0}
             for m in members]
    locations = {m.get("logicalPath", m["path"]).casefold(): m["id"] for m in members}
    legacy = defaultdict(set)
    for r in rows:
        if r["type"] == "Scene" and r.get("file", "").casefold().endswith(".sharedassets"):
            legacy[r.get("member"), r["file"].casefold()].update(r.get("keys", []))
    found = {}
    for pos, r in enumerate(rows):
        if r["type"] != "Scene" or not any(k.lower().endswith(".unity") for k in r.get("keys", [])):
            continue
        owner = r.get("member")
        if not isinstance(owner, int) or not 0 <= owner < len(files):
            continue
        payload = r.get("file", "").casefold()
        if payload.endswith(".sharedassets"):
            if len(legacy[owner, payload]) != 1:
                continue
            payload = payload.removesuffix(".sharedassets")
        if payload not in files[owner]:
            if not re.fullmatch(r"level\d+", payload):
                continue
            owner = locations.get(str(Path(members[owner]["path"]).parent / payload).casefold())
        if owner is not None and payload in files[owner]:
            found[pos] = (owner, payload)
    return files, found


def physical_media(report):
    members = report["members"]
    files, scenes = scene_payloads(members, report["assets"])
    scene_owners = defaultdict(set)
    kept, excluded = {}, {}
    for pos, row in enumerate(report["assets"]):
        if row["category"] not in MEDIA:
            continue
        index = row.get("member")
        rid = row["id"]
        if not isinstance(index, int) or not 0 <= index < len(members):
            excluded[rid] = "unverified-package-record"
            continue
        member = members[index]
        native = row.get("file", "").casefold()
        paths = [p for p in [row.get("source"), *row.get("keys", [])]
                 if p and p.replace("\\", "/").casefold().startswith(("assets/", "packages/"))]
        loose = "zipBytes" in row and row["zipBytes"] == member["zipBytes"]
        sample = bool(paths) and all(sdk_sample(p) for p in paths)
        if row["type"] == "Scene":
            valid = pos in scenes
            if valid:
                scene_owners[scenes[pos]].add(sample or sdk_sample(member["path"]))
        else:
            valid = loose or (native in files[index] and row.get("pathId") not in (None, "", "0", 0)
                              and row.get("serializedBytes") is not None)
        if not valid:
            excluded[rid] = "unverified-package-record"
        elif sample or sdk_sample(member["path"]):
            excluded[rid] = "sdk-sample"
        else:
            kept[rid] = row
    private = {locator for locator, flags in scene_owners.items() if flags == {True}}
    # Shared scene data can be imported by other bundles. Only hide a companion whose
    # complete package dependency tables prove it has no consumer outside sample scenes.
    serialized = [(m["id"], f) for m in members for f in m.get("serializedFiles", [])]
    if serialized and all("externalFiles" in f for _, f in serialized):
        external_users = defaultdict(set)
        member_paths = {m.get("logicalPath", m["path"]).casefold(): m["id"] for m in members}
        for mid, f in serialized:
            for dependency in f["externalFiles"]:
                external_users[dependency.casefold()].add((mid, f["name"].casefold()))
        for mid, name in list(private):
            companion = (f"sharedassets{name[5:]}.assets" if re.fullmatch(r"level\d+", name)
                         else name + ".sharedassets")
            owner = mid
            if companion not in files[mid]:
                sibling = str(Path(members[mid]["path"]).parent / companion).casefold()
                owner = member_paths.get(sibling)
            if owner is not None and companion in files[owner]:
                locator = (owner, companion)
                if not (external_users[companion] - private - {locator}):
                    private.add(locator)
    for rid, row in list(kept.items()):
        if (row["member"], row.get("file", "").casefold()) in private:
            excluded[rid] = "sdk-sample-scene-payload"
            del kept[rid]
    return kept, excluded


def frame_sequence(path):
    file = Path(path)
    if not any(part.casefold() in {"frame", "frames", "animation", "animations", "flipbook", "flipbooks"}
               for part in file.parent.parts):
        return None
    match = re.fullmatch(r"(.*?)(\d+)", file.stem)
    if not match:
        return None
    return (str(file.parent), match[1], file.suffix.casefold()), int(match[2])


def animation_art_folder(path):
    parent = Path(path).parent
    if (parent.name.casefold() in {"sprites", "layers"}
            and parent.parent.parent.name.casefold() in {"animation", "animations"}):
        return str(parent.parent)
    return None


def texture_checked(row, raw):
    receipt = row.get("optimization") or raw.get(row.get("textureId"), {}).get("optimization") or {}
    return receipt.get("checked", False)


def game_asset_list(report, sizes=None):
    raw, excluded = physical_media(report)
    if sizes is None:
        _, scenes = scene_payloads(report["members"], report["assets"])
        sizes = PackedSizes(report, scenes)
    artwork = report.get("artworkSources", {})
    paths = {}
    sprites = defaultdict(list)
    for rid, row in raw.items():
        if row["type"] not in PICTURES:
            continue
        path = row.get("source") or (report["members"][row["member"]]["path"] if "zipBytes" in row else "")
        if path and Path(path).suffix.casefold() in RASTERS:
            paths[rid] = path
        if row["type"] == "Sprite" and row.get("textureId") in raw:
            sprites[row["textureId"]].append(rid)
    # Recover an imported image's owner from its sprites only when their sources agree.
    for tid, children in sprites.items():
        origins = {paths.get(i) for i in children}
        if tid not in paths and len(origins) == 1 and None not in origins:
            paths[tid] = origins.pop()
        if tid in paths and all(p is None or p == paths[tid] for p in origins):
            for child in children:
                paths.setdefault(child, paths[tid])

    owners, labels, references = {}, {}, defaultdict(set)
    clips, uses, clip_order = {}, defaultdict(set), {}
    for rid, row in raw.items():
        frames = tuple(dict.fromkeys(i for i in row.get("frameAssetIds", []) if i in raw and raw[i]["type"] == "Sprite"))
        if row["type"] != "AnimationClip" or not frames:
            continue
        name = row.get("name") or Path(row.get("source", "")).stem or "AnimationClip"
        key = ("clip", row["source"], name) if row.get("source") else ("clip", name, frames)
        clip_order.setdefault(key, rid)
        owners[rid] = key
        clips.setdefault(key, set()).update(frames)
        labels[key] = ("animation", name, row.get("source", ""))
        for fid in frames:
            uses[fid].add(key)
            references[key].add(fid)
            tid = raw[fid].get("textureId")
            if tid in raw:
                references[key].add(tid)

    for rid, row in raw.items():
        ids = row.get("controllerClipIds", [])
        if ids and all(i in owners for i in ids):
            targets = {owners[i] for i in ids}
            if len(targets) == 1:
                owners[rid] = targets.pop()

    sequences, art_folders = defaultdict(set), defaultdict(set)
    for path in set(paths.values()):
        sequence = frame_sequence(path)
        if sequence:
            sequences[sequence[0]].add(sequence[1])
        folder = animation_art_folder(path)
        if folder:
            art_folders[folder].add(path)
    sequences = {key for key, numbers in sequences.items() if any(n + 1 in numbers for n in numbers)}
    for rid, row in raw.items():
        if rid in owners:
            continue
        path = paths.get(rid, "")
        doc = artwork.get(path)
        if doc or (path and Path(path).suffix.casefold() in {".psd", ".psb"}):
            key = ("psd-export", doc["sha256"]) if doc else ("psd", path)
            labels[key] = ("photoshop", doc["name"] if doc else Path(path).name, doc["manifest"] if doc else path)
        elif rid in uses:
            key = min(uses[rid], key=clip_order.get)
        elif rid in sprites and all(s in uses for s in sprites[rid]):
            key = min((k for s in sprites[rid] for k in uses[s]), key=clip_order.get)
        elif path:
            sequence = frame_sequence(path)
            if sequence and sequence[0] in sequences:
                folder, prefix, extension = sequence[0]
                key = ("sequence", folder, prefix, extension)
                labels[key] = ("sequence", prefix.rstrip("_- .") or Path(folder).name, folder)
            elif len(art_folders.get(animation_art_folder(path), ())) > 1:
                folder = animation_art_folder(path)
                key = ("animation-art", folder)
                labels[key] = ("animation-art", Path(folder).name, folder)
            else:
                key = ("image", path)
                labels[key] = ("image", Path(path).name, path)
        elif row["type"] == "Sprite" and row.get("textureId") in raw and row["textureId"] not in paths:
            key = ("record", row["textureId"])
        else:
            key = ("record", rid)
        owners[rid] = key

    buckets = defaultdict(list)
    for rid in sorted(owners):
        buckets[owners[rid]].append(rid)
    items = []
    for key, ids in buckets.items():
        records = [raw[i] for i in ids]
        primary = max(records, key=lambda r: (bool(r.get("preview")), r["type"] in {"Texture2D", "Image"},
                                              sizes.bytes[r["id"]] or 0, -r["id"]))
        kind, name, source = labels.get(key, ("asset", primary.get("name") or Path(primary.get("source", "")).name
                                               or primary["type"], primary.get("source", "")))
        linked = sorted(references[key] - set(ids))
        category = "animation" if kind in {"animation", "sequence", "animation-art"} else primary["category"]
        item = {"id": ids[0], "kind": kind, "name": name, "category": category, "recordIds": ids,
                "representativeId": primary["id"]}
        source_sizes = report.get("sourceFileBytes", {})
        sources = sorted({path for i in ids for path in (raw[i].get("source"), paths.get(i))
                          if path in source_sizes})
        if sources:
            item["sourceFiles"] = sources
        if source:
            item["source"] = source
        if key[0] == "psd-export":
            item["sourceSha256"] = key[1]
        if linked:
            item["referenceIds"] = linked
        if key in clips:
            item["frameCount"] = len(clips[key])
            frames = next(r["frameAssetIds"] for r in records if r.get("frameAssetIds"))
            frame_rows = [raw[i] for i in frames if i in raw]
            sized = next((row for row in frame_rows if row.get("width") and row.get("height")), primary)
            primary = next((row for row in frame_rows if row.get("preview")), sized)
        if kind == "sequence":
            item["frameCount"] = len({paths[i] for i in ids})
        for field in ("preview", "width", "height"):
            if primary.get(field):
                item[field] = primary[field]
        item["representativeId"] = primary["id"]
        item["checked"] = all(texture_checked(raw[i], raw) for i in [*ids, *linked])
        items.append(item)
    sizes.measure_groups(items)
    items.sort(key=lambda g: (-(g["packedBytes"] if g["packedBytes"] is not None else -1), g["id"]))
    totals = {key: sizes.summary([g for g in items if g["category"] == key]) for key in MEDIA}
    return {"schema": "game-asset-groups/2", "packageSha256": report["package"]["sha256"],
            "inventory": "inventory.json", "categories": totals, "totals": sizes.summary(items), "items": items,
            "excludedRecords": [{"id": i, "reason": why} for i, why in sorted(excluded.items())]}
