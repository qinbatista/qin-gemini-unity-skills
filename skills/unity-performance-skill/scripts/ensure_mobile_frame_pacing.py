#!/usr/bin/env python3
"""Add the embedded mobile frame pacing package when one project needs it."""

import argparse
import errno
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote


PACKAGE_NAME = "com.qin.mobile-frame-pacing"
TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "mobile-frame-pacing"
# Exact distributed 1.0.0 files, including the stepwise edition used by existing games.
PREVIOUS_FILES = {
    "package.json": {"a71a0d26fe7cb808efec09a3b054e720a985c9f863d86511a42cdc7dc225a772"},
    "Runtime/MobileFramePacing.cs": {
        "c4bf67d1dc1427a08487d18df1dbfe3dd3cc6972e8038a21bf0d9b15731a4c88",
        "ac9bc9cc81ae1481ca36ce2036ce0ef34e07653d9dd3bb3808fe558f2e8af07d",
    },
    "Runtime/Plugins/iOS/QinDevicePerformance.mm": {"a1b756f9556139bb7f845bbaadcb72337545e3a801f3ef4540822e88b1a222a1"},
}
SKIP_DIRECTORIES = {"Editor", "Tests", "Tests~", "Samples~", "Documentation~"}
SOURCE_EXTENSIONS = {".cs", ".java", ".kt", ".m", ".mm"}
NON_CODE = re.compile(r'//[^\r\n]*|/\*.*?\*/|@"(?:[^"]|"")*"|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', re.DOTALL)
PACING_OWNER = re.compile(
    r"\b(?:targetFrameRate|renderFrameInterval|preferredFramesPerSecond|preferredFrameRateRange)\s*=(?!=|>)"
    r"|\b(?:setFrameRate|setFrameRateWithChangeStrategy)\s*\("
    r"|\b(?:class|struct)\s+(?:DevicePerformanceMonitor|FrameRatePolicy|GoldRushFrameRateController)\b"
)


def read_json(path):
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path}.")
    return value


def check_project(project):
    version_file = project / "ProjectSettings" / "ProjectVersion.txt"
    manifest = project / "Packages" / "manifest.json"
    if not (project / "Assets").is_dir() or not version_file.is_file() or not manifest.is_file():
        raise ValueError("Select a Unity project containing Assets, ProjectSettings/ProjectVersion.txt and Packages/manifest.json.")
    version = re.search(r"^m_EditorVersion:\s*(\d+)\.(\d+)", version_file.read_text(encoding="utf-8-sig"), re.MULTILINE)
    if version is None or tuple(map(int, version.groups())) < (2022, 3):
        raise ValueError("The mobile frame pacing package requires Unity 2022.3 or later.")
    if manifest.parent.is_symlink():
        raise ValueError("The selected project's Packages directory is a symlink.")
    dependencies = read_json(manifest).get("dependencies", {})
    if not isinstance(dependencies, dict):
        raise ValueError("The project package manifest has invalid dependencies.")
    return dependencies


def existing_pacing_owner(project, dependencies, inactive_adaptive_framerate):
    # This receiver explicitly depends on this exact embedded directory.
    if dependencies.get(PACKAGE_NAME) == f"file:{PACKAGE_NAME}":
        return None
    for name in sorted(dependencies):
        if name == PACKAGE_NAME or (not inactive_adaptive_framerate and name.startswith("com.unity.adaptiveperformance")):
            return f"Packages/manifest.json ({name})"

    roots = [project / "Assets", project / "Packages"]
    for dependency in dependencies.values():
        if isinstance(dependency, str) and dependency.startswith("file:"):
            source = (project / "Packages" / unquote(dependency[5:])).resolve()
            if source.is_dir() and source not in roots:
                roots.append(source)

    visited = set()
    for root in roots:
        for directory, children, files in os.walk(root):
            folder = Path(directory)
            identity = folder.resolve()
            if identity in visited:
                children[:] = []
                continue
            visited.add(identity)
            children[:] = sorted(name for name in children if not name.startswith(".") and name not in SKIP_DIRECTORIES)
            for name in sorted(files):
                source = folder / name
                if source.suffix.lower() in SOURCE_EXTENSIONS:
                    code = NON_CODE.sub(" ", source.read_text(encoding="utf-8-sig"))
                    if PACING_OWNER.search(code):
                        return str(source.relative_to(project)) if source.is_relative_to(project) else str(source)
                elif not inactive_adaptive_framerate and name == "package.json" and folder != project / "Packages":
                    declared = read_json(source).get("name", "")
                    if isinstance(declared, str) and declared.startswith("com.unity.adaptiveperformance"):
                        return str(source.relative_to(project)) if source.is_relative_to(project) else str(source)
    return None


def inspect_embedded_package(destination, files):
    if not destination.exists() and not destination.is_symlink():
        return None
    if destination.is_symlink() or not destination.is_dir():
        raise ValueError(f"The embedded package destination already has a different owner: {destination}")
    missing = [path.as_posix() for path in files if not (destination / path).is_file()]
    if missing:
        raise ValueError(f"An existing frame pacing installation is incomplete: {', '.join(missing)}")
    if read_json(destination / "package.json").get("name") != PACKAGE_NAME:
        raise ValueError(f"The embedded package declares a different identity: {destination}")
    entries = list(destination.rglob("*"))
    if any(entry.is_symlink() for entry in entries):
        return "existing-package"
    if {entry.relative_to(destination) for entry in entries if entry.is_file()} != set(files):
        return "existing-package"
    status = "already-installed"
    for path in files:
        data = (destination / path).read_bytes()
        if data == (TEMPLATE / path).read_bytes():
            continue
        digest = hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()
        if digest not in PREVIOUS_FILES.get(path.as_posix(), ()):
            return "existing-package"
        status = "needs-update"
    return status


def ensure(project, check, work_directory, inactive_adaptive_framerate=False):
    dependencies = check_project(project)
    destination = project / "Packages" / PACKAGE_NAME
    files = sorted(path.relative_to(TEMPLATE) for path in TEMPLATE.rglob("*") if path.is_file())
    runtime = Path("Runtime")
    bridge = runtime / "Plugins/iOS/QinDevicePerformance.mm"
    required = {Path("package.json"), runtime / "MobileFramePacing.cs", runtime / "Qin.Unity.FramePacing.asmdef",
                bridge, bridge.with_suffix(".mm.meta")}
    if not required.issubset(files):
        raise ValueError("The installed Skill is missing files from its mobile frame pacing template.")
    manifest = read_json(TEMPLATE / "package.json")
    if manifest.get("name") != PACKAGE_NAME or not manifest.get("version"):
        raise ValueError("The frame pacing template has an invalid package identity.")
    result = {"package": PACKAGE_NAME, "path": str(destination), "version": manifest["version"]}

    installed = inspect_embedded_package(destination, files)
    if installed and (check or installed != "needs-update"):
        return {**result, "status": installed}
    if installed is None:
        owner = existing_pacing_owner(project, dependencies, inactive_adaptive_framerate)
        if owner:
            return {**result, "status": "existing-owner", "owner": owner}
        if check:
            return {**result, "status": "needs-install"}
    if work_directory is None or not work_directory.is_dir():
        raise ValueError("Pass --work-dir with an existing task Cache run on the same volume as the game.")
    if work_directory.stat().st_dev != destination.parent.stat().st_dev:
        raise ValueError("Use a task Cache run on the same volume so the package can be installed atomically.")

    with tempfile.TemporaryDirectory(prefix="mobile-frame-pacing-", dir=work_directory) as work:
        candidate = Path(work) / PACKAGE_NAME
        shutil.copytree(TEMPLATE, candidate)
        installed = inspect_embedded_package(destination, files)
        if installed == "needs-update":
            # Publish the bridge before its caller and the version last. A retry accepts
            # any mixture of these exact release files after an interrupted replacement.
            for path in sorted(files, key=lambda item: (item.name == "package.json", item.suffix == ".cs")):
                if (candidate / path).read_bytes() != (destination / path).read_bytes():
                    if inspect_embedded_package(destination, files) == "existing-package":
                        return {**result, "status": "existing-package"}
                    os.replace(candidate / path, destination / path)
            if inspect_embedded_package(destination, files) != "already-installed":
                raise ValueError("Updated files did not match the skill template.")
            return {**result, "status": "updated"}
        if installed is not None:
            return {**result, "status": installed}
        owner = existing_pacing_owner(project, check_project(project), inactive_adaptive_framerate)
        if owner:
            return {**result, "status": "existing-owner", "owner": owner}
        try:
            candidate.rename(destination)
        except OSError as error:
            if error.errno not in (errno.EEXIST, errno.ENOTEMPTY, errno.EACCES):
                raise
            if (installed := inspect_embedded_package(destination, files)) is None:
                raise
            return {**result, "status": installed}

    if inspect_embedded_package(destination, files) != "already-installed":
        raise ValueError("Installed package bytes did not match the skill template.")
    return {**result, "status": "installed"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--check", action="store_true", help="Report ownership and availability without installing.")
    parser.add_argument("--create", action="store_true", help="Create a local Unity game and include mobile pacing in the same operation.")
    parser.add_argument("--template", help="Unity project template for a new game, such as 2d or 3d.")
    parser.add_argument("--editor-version", help="An installed Unity Editor version for the new game.")
    parser.add_argument("--work-dir", type=Path, help="Existing isolated task Cache directory for atomic installation.")
    parser.add_argument("--inactive-adaptive-framerate", action="store_true",
                        help="The receiving game's selected profiles have disabled the Adaptive Performance frame-rate scaler.")
    args = parser.parse_args()

    project = args.project_root.resolve()
    if (args.create and args.check) or ((args.template or args.editor_version) and not args.create):
        parser.error("Use --create for project creation options and --check for read-only inspection.")
    try:
        if args.create and not project.exists():
            if args.work_dir is None or not args.work_dir.is_dir() or not project.parent.is_dir():
                raise ValueError("Select an existing project parent and an allocated --work-dir for creation.")
            if project.parent.stat().st_dev != args.work_dir.stat().st_dev:
                raise ValueError("Create the mobile game and its task workspace on the same volume.")
            launcher = Path(__file__).resolve().parents[2] / "unity-code-skill/scripts/unity_cli_daily.py"
            command = [sys.executable, "-B", str(launcher), "projects", "create", project.name,
                       "--output-dir", str(project.parent), "--no-cloud", "--non-interactive"]
            if args.template:
                command.extend(["--template", args.template])
            if args.editor_version:
                command.extend(["--editor-version", args.editor_version])
            # Keep the install receipt on stdout. The native CLI owns all project scaffolding.
            work = args.work_dir.resolve()
            temporary = work / "tmp"
            temporary.mkdir(exist_ok=True)
            environment = dict(os.environ, UNITY_TASK_RUN=str(work), TMPDIR=str(temporary),
                               TMP=str(temporary), TEMP=str(temporary), UPM_CACHE_ROOT=str(work / "upm"))
            subprocess.run(command, stdout=sys.stderr, check=True, env=environment,
                           creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        print(json.dumps(ensure(project, args.check, args.work_dir, args.inactive_adaptive_framerate), ensure_ascii=False))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(json.dumps({"status": "blocked", "reason": str(error)}, ensure_ascii=False))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
