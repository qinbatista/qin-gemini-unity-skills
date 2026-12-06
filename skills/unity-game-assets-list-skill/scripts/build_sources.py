"""Optional source paths tied to the publisher's verified package receipt."""

import hashlib
import io
import json
import re
import subprocess
from collections import defaultdict
from pathlib import PurePosixPath


def sha_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build_source_sizes(rows, project, revision):
    """Read only confirmed source paths from the receipt's Git tree, including LFS sizes."""
    wanted = {row["source"] for row in rows if row.get("source")}
    git = ["git", "-C", str(project)]
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    tree = subprocess.check_output([*git, "ls-tree", "-rlz", revision, "--", "Assets", "Packages"],
                                   creationflags=flags)
    sizes, small = {}, defaultdict(list)
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        fields, path = entry.split(b"\t", 1)
        mode, _, oid, length = fields.split()
        path = path.decode("utf-8")
        if path not in wanted or mode not in {b"100644", b"100755"}:
            continue
        sizes[path] = int(length)
        if int(length) <= 1024:
            small[oid].append(path)
    if small:
        result = subprocess.run([*git, "cat-file", "--batch"], input=b"\n".join(small) + b"\n",
                                capture_output=True, check=True, creationflags=flags)
        stream = io.BytesIO(result.stdout)
        for oid, paths in small.items():
            actual, kind, length = stream.readline().split()
            if actual != oid or kind != b"blob":
                raise ValueError("Invalid Git blob size response")
            body = stream.read(int(length))
            if stream.read(1) != b"\n":
                raise ValueError("Truncated Git blob size response")
            if body.startswith(b"version https://git-lfs.github.com/spec/v1"):
                lines = body.splitlines()
                size = next((int(line[5:]) for line in lines if re.fullmatch(rb"size [0-9]+", line)), None)
                valid = any(re.fullmatch(rb"oid sha256:[a-f0-9]{64}", line) for line in lines)
                for path in paths:
                    if valid and size is not None:
                        sizes[path] = size
                    else:
                        del sizes[path]
    return sizes


def player_sources(log):
    marker = "Used Assets and files from the Resources folder, sorted by uncompressed size:"
    pattern = re.compile(r"^\s*([\d.]+)\s*(bytes?|b|[kmgt]b)\s+[\d.]+%\s+(.+?)\s*$", re.I)
    records = []
    in_table = False
    seen = False
    with log.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if marker in line:
                if seen:
                    raise ValueError("Multiple Player build tables in one log")
                in_table = True
                seen = True
                continue
            if in_table:
                match = pattern.match(line)
                if match:
                    records.append({"path": match[3], "reportedSize": f"{match[1]} {match[2]}"})
                elif records:
                    in_table = False
    if not records:
        raise ValueError("No used-asset table in the selected Unity Player build log")
    return records


def load_evidence(receipt, log, package, digest):
    if not receipt:
        if log:
            raise ValueError("--player-log requires the matching publisher --build-result")
        return {}, []
    result = json.loads(receipt.read_bytes())
    if (result.get("status") != "successful" or result.get("packageSha256") != digest
            or result.get("packageSizeBytes") != package.stat().st_size):
        raise ValueError("Release receipt does not match the selected package bytes")
    native = json.loads((receipt.parent / "run.json").read_bytes())
    if not result.get("runId") or native.get("runId") != result["runId"]:
        raise ValueError("Source receipt belongs to a different build run")
    revision = native.get("sourceExport", {}).get("sourceRevision", {}).get("commit", "")
    facts = {"runId": result["runId"], "sourceRevision": revision, "receiptSha256": sha_file(receipt)}
    if not log:
        return facts, []
    if log.resolve().parent != (receipt.parent / "logs").resolve():
        raise ValueError("Select the player log owned by the verified build run")
    facts["playerLogSha256"] = sha_file(log)
    return facts, player_sources(log)


SOURCE_TYPES = {
    "Texture2D": {".png", ".tga", ".jpg", ".jpeg", ".psd", ".psb", ".tif", ".exr"},
    "Sprite": {".png", ".tga", ".jpg", ".jpeg", ".psd", ".psb"}, "AudioClip": {".wav", ".ogg", ".mp3", ".aiff"},
    "AnimationClip": {".anim", ".fbx"}, "AnimatorController": {".controller"},
    "Material": {".mat"}, "Mesh": {".fbx", ".asset", ".obj"}, "MonoScript": {".cs"},
    "Font": {".ttf", ".otf"}, "Shader": {".shader", ".shadergraph"},
    "MonoBehaviour": {".asset", ".prefab"}, "TextAsset": {".txt", ".json", ".csv", ".bytes"},
}


def source_hints(rows, project, revision, reported):
    found = {item["path"] for item in reported}
    if project:
        if not re.fullmatch(r"[0-9a-fA-F]{40,64}", revision):
            raise ValueError("--project source lookup needs a full --revision or a matching build result")
        options = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}
        command = ["git", "-C", str(project), "ls-tree", "-rz", "--name-only", revision, "--", "Assets", "Packages"]
        tree = subprocess.run(command, check=True, capture_output=True, **options)
        found.update(tree.stdout.decode("utf-8").rstrip("\0").split("\0"))
    names, by_resource = defaultdict(list), defaultdict(list)
    for path in sorted(found):
        pp = PurePosixPath(path)
        names[pp.stem.casefold()].append(path)
        normalized = path.casefold()
        if "/resources/" in normalized:
            resource = normalized.rsplit("/resources/", 1)[1]
            by_resource[str(PurePosixPath(resource).with_suffix(""))].append(path)
    for row in rows:
        if row.get("source"):
            continue
        matches = set()
        for key in row.get("resourceKeys", ()):
            matches.update(by_resource.get(key.casefold(), ()))
        allowed = SOURCE_TYPES.get(row["type"], set())
        matches = {p for p in matches if PurePosixPath(p).suffix.lower() in allowed}
        if len(matches) == 1:
            row.update(source=matches.pop(), sourceEvidence="serialized Resources key and build source")
        elif allowed:
            hints = [p for p in names.get(row.get("name", "").casefold(), [])
                     if PurePosixPath(p).suffix.lower() in allowed]
            if hints:
                row["sourceHints"] = hints
