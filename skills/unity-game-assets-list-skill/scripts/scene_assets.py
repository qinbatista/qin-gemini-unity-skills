"""Resolve a Unity scene GUID against the build inputs in a saved inventory."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys


GUID = re.compile(r"[0-9a-f]{32}")
SCENE_ID = re.compile(r"(?:(?P<game>[a-z0-9][a-z0-9_-]*):)?(?P<guid>[0-9a-fA-F]{32})")
META_GUID = re.compile(rb"^guid:[ \t]*([0-9a-f]{32})[ \t]*\r?$", re.MULTILINE)


def parse_scene_id(identifier):
    match = SCENE_ID.fullmatch(identifier.strip())
    if match is None or match["guid"] == "0" * 32:
        raise ValueError("Use a Unity scene GUID or a project-qualified scene ID.")
    return match["game"], match["guid"].lower()


def scene_paths(receipt):
    player = receipt.get("scenes")
    addressable = receipt.get("addressableScenes", [])
    if not isinstance(player, list) or not isinstance(addressable, list):
        raise ValueError("The inventory has no valid scene paths.")
    paths = player + addressable
    if any(not isinstance(path, str) for path in paths) or len(set(paths)) != len(paths):
        raise ValueError("The inventory has invalid or repeated scene paths.")
    return paths


def _meta_guid(project, scene_path):
    parts = scene_path.split("/")
    if (parts[0] not in {"Assets", "Packages"} or not scene_path.lower().endswith(".unity")
            or any(part in {"", ".", ".."} for part in parts)
            or any(character in scene_path for character in ("\\", ":", "\0"))):
        return None
    path = project.joinpath(*parts)
    meta = path.with_name(path.name + ".meta")
    try:
        if (meta.resolve(strict=True) != meta or path.resolve(strict=True) != path
                or not path.is_file() or not meta.is_file()):
            return None
        with meta.open("rb") as stream:
            contents = stream.read(16_385)
    except (OSError, RuntimeError, ValueError):
        return None
    matches = META_GUID.findall(contents) if len(contents) <= 16_384 else []
    return matches[0].decode("ascii") if len(matches) == 1 and matches[0] != b"0" * 32 else None


def scene_guids(receipt, project=None):
    paths = scene_paths(receipt)
    if "sceneGuids" in receipt:
        guids = receipt["sceneGuids"]
        if (not isinstance(guids, list) or len(guids) != len(paths)
                or any(not isinstance(guid, str) or not GUID.fullmatch(guid) or guid == "0" * 32 for guid in guids)
                or len(set(guids)) != len(guids)):
            raise ValueError("The inventory has invalid or repeated scene GUIDs.")
        return guids
    if project is None:
        return [None] * len(paths)
    project = Path(project).resolve()
    guids = [_meta_guid(project, path) for path in paths]
    counts = Counter(guids)
    return [guid if counts[guid] == 1 else None for guid in guids]


def lookup_scene(receipt, identifier, project=None):
    game, guid = parse_scene_id(identifier)
    if (not isinstance(receipt, dict) or receipt.get("schema") != "unity-player-assets/1"
            or receipt.get("issues") != [] or receipt.get("sizeBasis", "source-file") != "source-file"):
        raise ValueError("Use a complete Unity Player input inventory.")
    paths = scene_paths(receipt)
    guids = scene_guids(receipt, project)
    if guid not in guids:
        raise ValueError("The scene ID is absent from this inventory. Supply the Unity project for a legacy inventory.")
    index = guids.index(guid)
    rows = receipt.get("assets")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("The inventory has invalid asset records.")
    if "addressableScenes" in receipt:
        assets = [row for row in rows if index in row["sceneIndices"]]
    elif len(paths) == 1 and not any(
        "local-addressables" in row["includedBy"] and row["path"] != paths[0] and row["path"].lower().endswith(".unity")
        for row in rows
    ):
        assets = [row for row in rows if "scene" in row["includedBy"]]
    else:
        raise ValueError("This inventory has no verified per-scene asset references.")
    if (any(not isinstance(row.get("path"), str) or type(row.get("bytes")) is not int or row["bytes"] < 0 for row in assets)
            or len({row["path"] for row in assets}) != len(assets)):
        raise ValueError("The inventory has invalid or repeated scene assets.")
    return {
        "sceneId": f"{game}:{guid}" if game else guid,
        "sceneGuid": guid,
        "scenePath": paths[index],
        "target": receipt["target"],
        "capturedAt": receipt["capturedAt"],
        "sizeBasis": "source-file",
        "bytes": sum(row["bytes"] for row in assets),
        "count": len(assets),
        "assets": sorted(assets, key=lambda row: (-row["bytes"], row["path"])),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene_id")
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--project", type=Path, help="Read scene metadata for an inventory without captured GUIDs.")
    args = parser.parse_args()
    try:
        receipt = json.loads(args.inventory.read_bytes())
        result = lookup_scene(receipt, args.scene_id, args.project)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
