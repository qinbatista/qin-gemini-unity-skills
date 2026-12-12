"""Build a private, offline asset website from a Unity Player inventory."""

import argparse
import base64
from collections import Counter, defaultdict
from io import BytesIO
import json
from pathlib import Path
import re
import sys

from gallery import json_script, write_text_atomic
from player_assets import capture, publish_complete_report, source_fingerprint
from scene_assets import scene_paths, scene_guids


ART = Path(__file__).resolve().parents[1] / "assets"
IMAGES = {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".psd", ".tga", ".tif", ".tiff", ".webp"}


def last_ipa(project, path):
    """Keep only public build facts from the last completed TestFlight upload."""
    config = json.loads(path.read_bytes())
    identity = config["identity"]
    settings = (project / "ProjectSettings/ProjectSettings.asset").read_text(encoding="utf-8")
    bundle = re.search(r"^    iPhone: (\S+)$", settings, re.MULTILINE)
    if (config.get("documentType") != "app-store-connect-testflight" or identity["projectKey"] != project.name
            or identity["platform"] != "IOS" or not bundle or identity["bundleId"] != bundle[1]):
        raise ValueError("The TestFlight record does not match the selected project and bundle ID.")
    numbers = config["buildNumbers"]
    matches = [item for item in numbers["reservations"].values()
               if item.get("status") == "complete" and item.get("buildNumber") == numbers["lastUploaded"]]
    if len(matches) != 1:
        raise ValueError("Expected one completed receipt for the last uploaded build.")
    item = matches[0]
    if (not item["packagePath"].endswith(".ipa") or not re.fullmatch(r"[0-9a-f]{64}", item["packageSha256"])
            or type(item["packageSizeBytes"]) is not int or item["packageSizeBytes"] <= 0):
        raise ValueError("The completed receipt has no valid IPA identity.")
    return {"version": item["marketingVersion"], "build": item["buildNumber"], "date": item["reservedAt"][:10],
            "bytes": item["packageSizeBytes"], "sha256": item["packageSha256"]}


def thumbnail(path, length):
    if path.suffix.lower() not in IMAGES:
        return None
    from PIL import Image
    try:
        if path.resolve(strict=True) != path or not path.is_file() or path.stat().st_size != length:
            return None
        with Image.open(path) as image:
            dimensions = list(image.size)
            image.thumbnail((240, 180))
            output = BytesIO()
            image.convert("RGBA").save(output, format="WEBP", quality=82)
        return {"dimensions": dimensions,
                "preview": "data:image/webp;base64," + base64.b64encode(output.getvalue()).decode("ascii")}
    except (OSError, ValueError, Image.DecompressionBombError):
        return None


def project_view(report, project, title, language):
    if (not isinstance(report, dict) or report.get("schema") != "unity-player-assets/1"
            or report.get("sizeBasis", "source-file") != "source-file"
            or report.get("issues") != [] or report.get("sourceChangedDuringCapture", False) is not False):
        raise ValueError("Select a complete Unity Player source inventory.")
    fingerprint = report.get("sourceInputsFingerprint")
    if project and (not fingerprint or source_fingerprint(project, direct=True) != fingerprint):
        raise ValueError("The project no longer matches this inventory. Capture it again or omit --project.")
    paths = scene_paths(report)
    if (not isinstance(report.get("assets"), list)
            or any(not isinstance(report.get(key), str) for key in ("target", "profile", "editorVersion", "capturedAt"))):
        raise ValueError("Invalid Unity Player inventory header.")
    view = {key: report[key] for key in ("target", "profile", "editorVersion", "capturedAt", "scenes", "issues")}
    if "addressableScenes" in report:
        view["addressableScenes"] = report["addressableScenes"]
    view.update(title=title, locale=language, standalone=True, sceneGuids=scene_guids(report, project),
                addressablesEvidence=report.get("addressablesEvidence", ""), assets=[])
    seen = set()
    for row in report["assets"]:
        path = row["path"]
        if (not isinstance(path, str) or not path.startswith(("Assets/", "Packages/")) or path in seen
                or any(part in ("", ".", "..") for part in path.split("/")) or re.search(r"[\\:\x00-\x1f]", path)
                or type(row["bytes"]) is not int or row["bytes"] < 0 or not isinstance(row["type"], str)
                or not isinstance(row["includedBy"], list) or not row["includedBy"]
                or not all(isinstance(reason, str) for reason in row["includedBy"])):
            raise ValueError("Invalid or duplicate asset in the Unity inventory.")
        seen.add(path)
        asset = {key: row[key] for key in ("path", "type", "bytes", "includedBy")}
        if "addressableScenes" in report:
            indices = row["sceneIndices"]
            if (not isinstance(indices, list) or any(type(i) is not int or not 0 <= i < len(paths) for i in indices)
                    or len(indices) != len(set(indices))):
                raise ValueError("Invalid scene references in the Unity inventory.")
            asset["sceneIndices"] = indices
        if project and path.startswith("Assets/"):
            asset.update(thumbnail(project / path, asset["bytes"]) or {})
        view["assets"].append(asset)
    if project and source_fingerprint(project, direct=True) != fingerprint:
        raise ValueError("The project changed while reading previews. Capture it again.")
    return view


def content_sizes(report, work):
    """Read a single matching local Content Directory from the isolated capture."""
    raw = json.loads((work / "player-assets.json").read_bytes())
    extra = {"sourceFingerprint", "sourceInputsFingerprint", "sourceChangedDuringCapture"}
    if raw != {k: v for k, v in report.items() if k not in extra}:
        raise ValueError("The content directory belongs to a different scan.")
    if report.get("addressablesEvidence") != "staged-files" or report.get("captureMode") != "isolated":
        return None
    library = work / "Project/Library"
    layouts = list(library.glob("BuildHistory/*/ContentLayout.json"))
    if len(layouts) != 1:
        return None
    path = layouts[0]
    if not path.resolve().is_relative_to(library):
        return None
    try:
        return layout_sizes(report, library, path)
    except (OSError, KeyError, ValueError, TypeError):
        # A missing or incompatible optional layout does not invalidate the source inventory.
        return None


def layout_sizes(report, library, path):
    layout = json.loads(path.read_bytes())
    summary = json.loads((path.parent / "BuildReportSummary.json").read_bytes())
    output = Path(summary["OutputPath"]).resolve(strict=True)
    manifest = layout["BuildManifestHash"]
    if (layout.get("Version") != 3 or summary["BuildTypeName"] != "ContentDirectory"
            or summary["BuildResultName"] != "Succeeded" or summary["TotalErrors"] != 0
            or summary["PlatformName"] != report["target"] or summary["BuildManifestHash"] != manifest
            or not re.fullmatch(r"[0-9a-f]{32}", manifest) or manifest == "0" * 32
            or not output.is_relative_to(library / "com.unity.addressables/aa")
            or (output / "BuildManifestHash.txt").read_text().strip() != manifest):
        return None
    artifacts = layout["BinaryArtifacts"]
    textures = {}
    for i, item in enumerate(artifacts):
        if item["Index"] != i or type(item["Size"]) is not int or item["Size"] < 0:
            return None
        if item["Category"] == "texture":
            textures[i] = item
    if not textures or len({item["ContentHash"] for item in textures.values()}) != len(textures):
        return None
    # One texture can be referenced by more than one serialized file. Charge it
    # only once and only if every reference resolves to the same source.
    owners = defaultdict(set)
    for record in layout["SerializedFiles"]:
        index = record["ArtifactIndex"]
        if index == -1:
            continue
        if type(index) is not int or not 0 <= index < len(artifacts):
            return None
        for ref in artifacts[index].get("ArtifactReferences", []):
            if ref in textures:
                owners[ref].update(record.get("SourceAssets") or [None])
    local = {a["path"] for a in report["assets"] if "local-addressables" in a["includedBy"]}
    sizes = Counter()
    for i, paths in owners.items():
        if len(paths) == 1 and paths <= local:
            sizes[next(iter(paths))] += textures[i]["Size"]
    if not sizes:
        return None
    total = sum(t["Size"] for t in textures.values())
    archives = [p for p in output.iterdir() if re.fullmatch(r"content[0-9]+\.archive", p.name)
                and not p.is_symlink() and p.is_file()]
    return {"textureBytes": total, "unassignedBytes": total - sum(sizes.values()),
            "archiveBytes": sum(p.stat().st_size for p in archives), "byPath": sizes}


def write_site(report, output, *, project=None, title=None, language="en", testflight=None, project_id=None,
               content_work=None):
    if output.suffix.lower() != ".html":
        raise ValueError("Select an HTML output file.")
    if project and any(output.is_relative_to(project / name) for name in ("Assets", "Packages", "ProjectSettings")):
        raise ValueError("Keep the website outside Unity inputs.")
    if project_id and not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", project_id):
        raise ValueError("Invalid registered project ID.")
    view = project_view(report, project, title or (project.name if project else "Unity"), language)
    view["projectId"] = project_id
    if content_work:
        evidence = content_sizes(report, content_work)
        if evidence:
            sizes = evidence.pop("byPath")
            view["content"] = evidence
            for asset in view["assets"]:
                if asset["path"] in sizes:
                    asset["textureBytes"] = sizes[asset["path"]]
    if testflight:
        if not project:
            raise ValueError("Supply --project to verify the TestFlight record.")
        view["ipa"] = last_ipa(project, testflight)

    render_page(output, view)
    return len(view["assets"]), sum(asset["bytes"] for asset in view["assets"])


def render_page(output, view):
    def read(name):
        return (ART / name).read_text(encoding="utf-8")

    slots = {
        "/*__GALLERY_CSS__*/": read("gallery.css") + "\n" + read("project-browser.css"),
        "/*__PLAYER_ASSET_JS__*/": "\n".join(read(name) for name in (
            "player-assets.js", "package-members.js", "project-browser.js")),
        "__PLAYER_ASSET_JSON__": json_script(view),
        "<head>": """<head>
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data: blob:; style-src 'unsafe-inline'; script-src 'unsafe-inline'">""",
    }
    page = re.sub("|".join(map(re.escape, slots)), lambda match: slots[match[0]], read("player-assets.html"))
    output.parent.mkdir(parents=True, exist_ok=True)
    write_text_atomic(output, page)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--empty", action="store_true", help="Create a reusable browser without any game data")
    mode.add_argument("--inventory", type=Path, help="Use an existing Unity Player input JSON")
    mode.add_argument("--work", type=Path, help="Capture in a new directory under a tagged Unity run")
    parser.add_argument("--project", type=Path, help="Unity project for native capture and thumbnail generation")
    parser.add_argument("--unity-policy", type=Path, help="Registered project launcher for a fresh scan")
    parser.add_argument("--build-target", choices=("Android", "iOS"), help="For registered launchers accepting --build-target")
    parser.add_argument("--testflight", type=Path, help="Optional Publisher testflight.json for this game")
    parser.add_argument("--content-work", type=Path, help="Original isolated work directory for a saved inventory")
    parser.add_argument("--title")
    parser.add_argument("--project-id", help="Registered game prefix for copied scene IDs")
    parser.add_argument("--language", choices=("en", "zh"), default="en")
    parser.add_argument("--out", type=Path, required=True, help="Private destination ending in .html")
    args = parser.parse_args()
    if args.content_work and not args.inventory:
        parser.error("--content-work requires --inventory")
    if args.empty:
        if args.project or args.testflight or args.unity_policy or args.build_target or args.project_id:
            parser.error("--empty does not take game inputs")
        if args.out.suffix.lower() != ".html":
            parser.error("Select an HTML output file")
        render_page(args.out, dict(standalone=True, empty=True, title=args.title or "Unity", locale=args.language,
                                    target="", capturedAt="", scenes=[], issues=[], assets=[]))
        print(f"Open {args.out.resolve()}")
        return
    if args.inventory and (args.unity_policy or args.build_target):
        parser.error("Capture options require --work")
    if args.work and not args.project:
        parser.error("--work requires --project")
    if args.build_target and not args.unity_policy:
        parser.error("--build-target requires a registered launcher supporting that option")
    try:
        project = args.project.resolve(strict=True) if args.project else None
        if args.inventory:
            report = json.loads(args.inventory.read_bytes())
            work = args.content_work.resolve(strict=True) if args.content_work else None
        else:
            policy = args.unity_policy or ART.parents[1] / "unity-code-skill/scripts/unity_cli_daily.py"
            launcher = [sys.executable, "-B", str(policy.resolve(strict=True))]
            if args.build_target:
                launcher.extend(["--build-target", args.build_target])
            work = args.work.resolve()
            work.mkdir()
            report = capture(project, work, launcher)
            if args.build_target and report["target"] != args.build_target:
                raise ValueError(f"Unity selected {report['target']} instead of {args.build_target}.")
            publish_complete_report(work / "inventory.json", report)
        count, size = write_site(report, args.out.resolve(), project=project, title=args.title,
                                 language=args.language, testflight=args.testflight, project_id=args.project_id,
                                 content_work=work)
        print(f"{count} files, {size} source bytes. Open {args.out.resolve()}")
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, ImportError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
