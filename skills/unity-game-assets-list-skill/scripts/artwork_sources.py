"""Resolve shipped artwork through its compiled references and the verified build revision."""

import hashlib
import json
import posixpath
import re
import subprocess
from collections import defaultdict
from pathlib import PurePosixPath
from urllib.parse import unquote


def git(project, *args):
    return subprocess.check_output(["git", "-C", str(project), *args],
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def referenced_path(parent, value):
    value = unquote(value.split("?", 1)[0]).replace("\\", "/").removeprefix("project://database/")
    path = posixpath.normpath(value if value.startswith(("Assets/", "Packages/")) else str(parent / value))
    return path if path.startswith(("Assets/", "Packages/")) else ""


def bind_styles(rows, files, read):
    candidates = defaultdict(set)
    declaration = re.compile(r"""\s*([\w-]+)\s*:\s*url\(\s*['"]?([^)'"]+)['"]?\s*\)\s*;\s*""")
    for row in rows:
        source = row.get("source")
        if not row.get("styleAssetRefs") or source not in files:
            continue
        lines = read(source).decode("utf-8-sig").splitlines()
        for line, name, asset_id in row["styleAssetRefs"]:
            if not 1 <= line <= len(lines):
                continue
            match = declaration.fullmatch(lines[line - 1])
            if not match or (name and match[1] != name):
                continue
            path = referenced_path(PurePosixPath(source).parent, match[2].strip())
            if path in files:
                candidates[asset_id].add(path)
    for asset_id, paths in candidates.items():
        target = rows[asset_id]
        if not target.get("source") and len(paths) == 1:
            target.update(source=next(iter(paths)), sourceEvidence="compiled USS asset pointer and build revision")
            target.pop("sourceHints", None)


def photoshop_exports(manifest, data):
    """Yield declared outputs individually, including alternate PSDs within the same folder."""
    parent = PurePosixPath(manifest).parent
    overrides = data.get("sourceOverrides") or {}

    def sections(section, label):
        if not isinstance(section, dict):
            return
        source = section.get("sourcePsd") or section.get("source")
        named_document = isinstance(source, str) and source.casefold().endswith((".psd", ".psb"))
        digest = section.get("sourcePsdSha256") or section.get("psdSha256")
        if not digest and (named_document or "psd" in manifest.casefold() or "psd" in str(data.get("schema", "")).casefold()):
            digest = section.get("sourceSha256") or (section.get("sha256") if named_document else None)
        if isinstance(digest, str) and re.fullmatch("[0-9a-fA-F]{64}", digest):
            artwork = list(section["artwork"]) if isinstance(section.get("artwork"), list) else []
            art = section.get("art", {})
            if isinstance(art, dict):
                artwork.extend({**item, "file": name + ".png"} for name, item in art.items()
                               if isinstance(item, dict) and item.get("layers"))
            if manifest.lower().endswith("layerlayout.json"):
                artwork.extend({"file": "Layers/" + item["name"] + ".png"} for item in section.get("layers", [])
                               if isinstance(item, dict) and isinstance(item.get("name"), str))
            for item in artwork:
                if not isinstance(item, dict):
                    continue
                file = item.get("runtimeFile") or item.get("file")
                if not isinstance(file, str):
                    continue
                owner = digest
                title = source if named_document else label
                output_hash = item.get("runtimeSha256") or item.get("sha256")
                if item.get("sourceOverride"):
                    override = overrides.get(item["sourceOverride"], {}) if isinstance(overrides, dict) else {}
                    if not isinstance(override, dict):
                        continue
                    title = override.get("input", "")
                    owner = override.get("sourceSha256", "")
                    output_hash = override.get("runtimeSha256") or output_hash
                    if (not isinstance(title, str) or not title.lower().endswith((".psd", ".psb"))
                            or not isinstance(owner, str) or not re.fullmatch("[0-9a-fA-F]{64}", owner)):
                        continue
                yield referenced_path(parent, file), owner.lower(), title, output_hash
        for key, child in section.items():
            if isinstance(child, dict) and key != "sourceOverrides" and "artwork" in child:
                yield from sections(child, parent.name + " / " + key)

    yield from sections(data, parent.name)


def bind_artwork_sources(rows, project, revision):
    if not re.fullmatch("[0-9a-fA-F]{40,64}", revision):
        raise ValueError("Artwork ownership requires the verified build revision")
    files = set(git(project, "ls-tree", "-rz", "--name-only", revision, "--", "Assets", "Packages")
                .decode("utf-8").split("\0"))

    def read(path):
        return git(project, "show", revision + ":" + path)

    bind_styles(rows, files, read)
    packed_paths = {r.get("source") for r in rows if r.get("source")}
    claims = defaultdict(dict)
    hashes = {}
    for path in sorted(files):
        name = PurePosixPath(path).name.lower()
        if name != "source.json" and not name.endswith("layerlayout.json"):
            continue
        try:
            data = json.loads(read(path).decode("utf-8-sig"))
        except (UnicodeError, json.JSONDecodeError):
            continue
        if not isinstance(data, dict):
            continue
        for output, digest, title, expected in photoshop_exports(path, data):
            if output in packed_paths and output in files:
                if expected:
                    if output not in hashes:
                        hashes[output] = hashlib.sha256(read(output)).hexdigest()
                    if hashes[output] != expected:
                        continue
                claims[output][digest] = {"sha256": digest, "name": title, "manifest": path}
    return {path: next(iter(owners.values())) for path, owners in sorted(claims.items()) if len(owners) == 1}
