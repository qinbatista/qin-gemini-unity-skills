"""Generate a local package-backed Unity inventory and its offline gallery."""

import argparse
import json
import re
import shutil
import sys
import zipfile
from collections import defaultdict
from pathlib import Path, PurePosixPath

from UnityPy.helpers.ImportHelper import FileType, check_file_type

from artwork_sources import bind_artwork_sources
from asset_groups import scene_payloads
from build_sources import build_source_sizes, load_evidence, sha_file, source_hints
from compare_aab import NoSizeReduction, compare
from gallery import write_gallery
from media import loose_picture
from packed_objects import link_objects, read_bundle


CATEGORIES = ("sceneArt", "animation", "images", "audio", "video", "scenes", "materials", "models", "fonts",
              "data", "components", "files")
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".tga", ".bmp", ".tif", ".tiff", ".psd", ".psb"}
NATIVE_DATA = {"globalgamemanagers", "unity default resources", "unity_builtin_extra", "resources.assets"}
SPLIT_MEMBER = re.compile(r"(.+)\.split(\d+)$", re.I)


def native_container(name, signature):
    leaf = PurePosixPath(name).name.lower()
    return (signature.startswith((b"UnityFS\0", b"UnityRaw\0", b"UnityWeb\0"))
            or leaf in NATIVE_DATA or leaf.endswith((".bundle", ".unity3d", ".assets", ".sharedassets"))
            or re.fullmatch(r"level\d+", leaf) is not None)


def category(row):
    kind = row["type"]
    path = (row.get("source") or row.get("name", "")).lower()
    if kind in {"Texture2D", "Sprite", "Image", "Cubemap", "Texture2DArray", "SpriteAtlas", "Texture3D", "CubemapArray"}:
        if row.get("animationFrame") or re.search(r"/(?:animations?|frames?|flipbooks?)/|/[^/]*animation/", path):
            return "animation"
        if kind != "Image" and re.search(r"riverbed|/(?:scenes?|environments?|landscapes?|terrain|backgrounds?)/|scenery|backdrop", path):
            return "sceneArt"
        return "images"
    if kind in {"AudioClip", "Audio", "AudioMixer", "AudioMixerController"}:
        return "audio"
    if kind in {"Video", "VideoClip", "MovieTexture"}:
        return "video"
    if kind == "Scene":
        return "scenes"
    if kind in {"AnimationClip", "AnimatorController", "AnimatorOverrideController", "Avatar", "Motion"}:
        return "animation"
    if kind in {"Material", "Shader", "ComputeShader", "VisualEffectAsset", "ShaderVariantCollection"}:
        return "materials"
    if kind in {"Mesh", "MeshFilter", "SkinnedMeshRenderer"}:
        return "models"
    if kind == "Font":
        return "fonts"
    if kind in {"MonoScript", "TextAsset", "MonoBehaviour", "GameData"}:
        return "data"
    if kind == "PackageFile":
        return "files"
    return "components"


def loose_row(archive, info, member, out):
    path = PurePosixPath(info.filename)
    kind = "PackageFile"
    fields = {}
    if path.suffix.lower() in IMAGE_EXT:
        kind = "Image"
        try:
            fields = loose_picture(out, archive.read(info))
        except (OSError, ValueError) as error:
            fields["detailIssue"] = str(error)[:180]
    elif path.suffix.lower() in {".mp3", ".wav", ".ogg", ".aac", ".aiff"}:
        kind = "Audio"
    elif path.suffix.lower() in {".mp4", ".webm", ".mov", ".ogv"}:
        kind = "Video"
    elif path.suffix.lower() in {".ttf", ".otf"}:
        kind = "Font"
    return {"member": member["id"], "name": path.name, "type": kind, "zipBytes": info.compress_size, **fields}


def merge_sets(target, additions):
    for key, values in additions.items():
        target[key].update(values)


def logical_members(entries):
    files, fragments, ambiguous = {}, defaultdict(list), []
    for entry in entries:
        split = SPLIT_MEMBER.fullmatch(entry.filename)
        if split:
            fragments[split[1]].append((int(split[2]), entry))
        else:
            files[entry.filename] = [entry]
    for name, group in fragments.items():
        ordered = sorted(group, key=lambda part: part[0])
        parts = [entry for _, entry in ordered]
        if name in files or any(index != part[0] for index, part in enumerate(ordered)):
            ambiguous.extend(parts)
        else:
            files[name] = parts
    return files, ambiguous


def read_parts(archive, entries):
    return b"".join(archive.read(entry) for entry in entries)


def scan(package, out):
    members, rows, issues = [], [], []
    paths, resources = defaultdict(set), defaultdict(set)
    with zipfile.ZipFile(package) as archive:
        all_names = archive.namelist()
        if len(all_names) != len(set(all_names)):
            raise ValueError("Duplicate archive member names make this build ambiguous")
        entries = [entry for entry in archive.infolist() if not entry.is_dir()]
        for info in entries:
            ix = len(members)
            members.append({"id": ix, "path": info.filename, "zipBytes": info.compress_size,
                            "fileBytes": info.file_size, "crc32": f"{info.CRC:08x}"})
        by_path = {member["path"]: member for member in members}
        files, ambiguous = logical_members(entries)
        for part in ambiguous:
            member = by_path[part.filename]
            issues.append({"scope": "split container", "member": member["id"], "error": "Missing or ambiguous split parts"})
            rows.append(loose_row(archive, part, member, out))

        for name, parts in files.items():
            physical = [by_path[part.filename] for part in parts]
            member = physical[0]
            ix = member["id"]
            if name != member["path"]:
                member["logicalPath"] = name
                member["splitMemberIds"] = [part["id"] for part in physical]
            with archive.open(parts[0]) as source:
                signature = source.read(16)
            path = PurePosixPath(name)
            native = native_container(name, signature)
            content = None
            # Recent Players can emit serialized files named only by a content hash.
            if not native and path.parent.name.casefold() == "data" and re.fullmatch(r"[0-9a-f]{32}", path.name, re.I):
                content = read_parts(archive, parts)
                native = check_file_type(content)[0] in {FileType.AssetsFile, FileType.BundleFile}
            if not native:
                rows.extend(loose_row(archive, part, by_path[part.filename], out) for part in parts)
                continue
            kind = "addressables" if "/aa/" in "/" + name.lower() else "player/bundle"
            for part in physical:
                part["container"] = kind
            if content is None:
                content = read_parts(archive, parts)
            try:
                siblings = {str(path) + ".resS", str(path) + ".resource", str(path.with_suffix(".resource")),
                            str(path.with_suffix(".resS"))} & files.keys()
                sidecars = ((PurePosixPath(p).name, read_parts(archive, files[p])) for p in sorted(siblings))
                objects, keys, res = read_bundle(content, member, out, issues, sidecars)
                rows.extend(objects)
                merge_sets(paths, keys)
                merge_sets(resources, res)
            except Exception as error:
                issues.append({"scope": "container", "member": ix, "error": str(error)[:240]})
            del content
            if ix % 50 == 0:
                print(f"Read {ix + 1} package members", file=sys.stderr, flush=True)
        bad = archive.testzip()
        if bad:
            raise ValueError(f"Package member failed its CRC check: {bad}")
    _, scenes = scene_payloads(members, rows)
    rows = [row for n, row in enumerate(rows) if row["type"] != "Scene" or n in scenes]
    for index, row in enumerate(rows):
        row["id"] = index
    link_objects(rows, paths, resources)
    return members, rows, issues


def render(report, out):
    raw = json.dumps(report, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    (out / "inventory.json").write_text(raw + "\n", encoding="utf-8")
    write_gallery(report, out / "index.html")


def validate_package(package):
    if package.suffix.lower() not in {".apk", ".aab", ".ipa"}:
        raise ValueError("Select a packaged APK, AAB or IPA")


def read_inventory(args, out=None):
    """Read shipped assets. A preview destination enables media exports."""
    validate_package(args.package)
    before = args.package.stat()
    digest = sha_file(args.package)
    build, sources = load_evidence(args.build_result, args.player_log, args.package, digest)
    if args.revision and build.get("sourceRevision") and args.revision != build["sourceRevision"]:
        raise ValueError("Requested source revision differs from the verified package receipt")
    revision = build.get("sourceRevision") or args.revision or ""
    members, rows, issues = scan(args.package, out)
    source_hints(rows, args.project, revision, sources)
    verified_source = args.project and build.get("sourceRevision")
    artwork = bind_artwork_sources(rows, args.project, revision) if verified_source else {}
    source_sizes = build_source_sizes(rows, args.project, revision) if verified_source else {}
    for row in rows:
        row["category"] = category(row)
    after = args.package.stat()
    fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
    if any(getattr(before, key) != getattr(after, key) for key in fields):
        raise ValueError("Package changed during inspection. Retry with a completed build.")
    payload = sum(m["zipBytes"] for m in members)
    return {"schema": "game-assets-list/1", "title": args.title or args.package.stem, "locale": args.language,
            "package": {"name": args.package.name, "sha256": digest, "bytes": before.st_size,
                        "zipMemberBytes": payload, "zipStructureBytes": before.st_size - payload},
            "build": build, "categories": CATEGORIES, "members": members, "assets": rows,
            "playerSources": sources, "issues": issues, "artworkSources": artwork, "sourceFileBytes": source_sizes}


def generate(args):
    validate_package(args.package)
    if args.compare_aab and args.package.suffix.lower() != ".aab":
        raise ValueError("--compare-aab requires an Android App Bundle")
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Choose a new output directory for this build")
    (out / "previews").mkdir()
    candidate = out / (args.package.stem + "-lossless.aab")
    try:
        report = read_inventory(args, out)
        if args.compare_aab:
            try:
                comparison = compare(args.package, candidate)
                report["packageComparison"] = {**comparison, "file": candidate.name}
            except NoSizeReduction:
                report["packageComparison"] = {"status": "original-is-smaller-or-equal"}
        render(report, out)
        print(f"{len(report['members'])} package members, {len(report['assets'])} asset records, "
              f"{len(report['issues'])} coverage issues")
    except BaseException:
        # This invocation owns every generated child. Leave a pre-existing output root intact.
        candidate.unlink(missing_ok=True)
        shutil.rmtree(out / "previews")
        if (out / "candidates").is_dir():
            shutil.rmtree(out / "candidates")
        for name in ("index.html", "inventory.json", "game-assets.json"):
            (out / name).unlink(missing_ok=True)
        raise
    return 2 if report["issues"] else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--title")
    parser.add_argument("--language", choices=("en", "zh"), default="en")
    parser.add_argument("--build-result", type=Path)
    parser.add_argument("--player-log", type=Path)
    parser.add_argument("--project", type=Path)
    parser.add_argument("--revision")
    parser.add_argument("--compare-aab", action="store_true", help="Create a smaller member-identical AAB when possible")
    return generate(parser.parse_args())


if __name__ == "__main__":
    sys.exit(main())
