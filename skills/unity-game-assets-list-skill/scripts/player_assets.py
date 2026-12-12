"""Capture the current Unity Player asset inputs without producing a release package."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
from uuid import uuid4


INPUT_DIRS = ("Assets", "Packages", "ProjectSettings")
PROFILE_INPUTS = ("EditorUserBuildSettings.asset", "BuildProfileContext.asset", "BuildProfiles")
EDITOR_SOURCES = ("UnityPlayerAssetReport.cs", "AddressablesPlayerAssetReport.cs")
IMPORT_DATABASE = ("ArtifactDB", "SourceAssetDB", "DataStore")
OPTIONAL_IMPORT_CACHE = ("Artifacts", "ScriptAssemblies", "ShaderCache", "ShaderCache.db", "SpriteAtlasDatabase.asset")
CAPTURE_TIMEOUT_SECONDS = 2700


class SourceInputsChanged(RuntimeError):
    """The saved project changed before the staged files were ready."""


def source_fingerprint(project, *, direct=False):
    """Bind the capture to the current input file identities and active profile."""
    digest = hashlib.sha256(os.fsencode(project))
    for directory in INPUT_DIRS:
        parent = project / directory
        if not parent.is_dir() or parent.is_symlink():
            raise ValueError(f"Missing Unity input directory: {directory}")
        for root, dirs, files in os.walk(parent):
            dirs[:] = sorted(name for name in dirs if name != ".git")
            for name in (*dirs, *sorted(files)):
                update_fingerprint(digest, project, Path(root) / name, direct)
    for name in PROFILE_INPUTS:
        path = project / "Library" / name
        if path.exists():
            update_fingerprint(digest, project, path, direct)
            if path.is_dir():
                for file in sorted(path.rglob("*")):
                    update_fingerprint(digest, project, file, direct)
    return digest.hexdigest()


def update_fingerprint(digest, project, path, direct):
    if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
        raise ValueError(f"Linked Unity input is unsupported: {path.relative_to(project)}")
    info = path.stat()
    relative = path.relative_to(project)
    digest.update(os.fsencode(relative.as_posix()))
    if direct and stat.S_ISDIR(info.st_mode):
        digest.update(b"\0directory\n")
        return
    if direct and relative.parts[0] == "Library":
        digest.update(hashlib.sha256(path.read_bytes()).digest())
        return
    digest.update(f"\0{info.st_size}:{info.st_mtime_ns}:{info.st_ctime_ns}\n".encode())


def copy_project_inputs(project, receiver):
    receiver.mkdir()
    for name in INPUT_DIRS:
        copy_inventory_tree(project / name, receiver / name, exclude_git=True)
    library = receiver / "Library"
    library.mkdir()
    for name in PROFILE_INPUTS:
        source = project / "Library" / name
        if source.is_dir():
            copy_inventory_tree(source, library / name)
        elif source.is_file():
            shutil.copy2(source, library / name)


def copy_inventory_tree(source, destination, *, exclude_git=False):
    """Stage an independent tree, using a same-volume clone on macOS when possible."""
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(str(destination))
    if (sys.platform == "darwin" and not source.is_symlink()
            and source.stat().st_dev == destination.parent.stat().st_dev):
        contains_git = exclude_git and any(".git" in folders or ".git" in files for _, folders, files in os.walk(source))
        if not contains_git:
            try:
                subprocess.run(["/bin/cp", "-cRpP", str(source), str(destination)], check=True, timeout=45,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
                if destination.is_symlink():
                    destination.unlink()
                elif destination.is_dir():
                    shutil.rmtree(destination)
    ignore = shutil.ignore_patterns(".git") if exclude_git else None
    shutil.copytree(source, destination, ignore=ignore, symlinks=True)


def stage(project, receiver, editor_sources):
    copy_project_inputs(project, receiver)
    seed_import_cache(project, receiver)
    embed_resolved_packages(project, receiver / "Packages")
    editor = receiver / "Assets" / "QinPlayerAssetReport" / "Editor"
    editor.mkdir(parents=True)
    for name in EDITOR_SOURCES:
        (editor / name).write_bytes(editor_sources[name])


def seed_import_cache(project, receiver):
    """Copy Unity's import cache into the isolated macOS project when it is idle."""
    if sys.platform != "darwin":
        return
    source = project / "Library"
    destination = receiver / "Library"
    lock = project / "Temp" / "UnityLockfile"
    database = [source / name for name in IMPORT_DATABASE]
    staging = destination / ".inventory-import-cache"
    promoted = []

    def database_state():
        return [(info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
                for info in (path.stat() for path in database)]

    try:
        if (lock.exists() or not all(path.exists() and not path.is_symlink() for path in database)
                or source.stat().st_dev != destination.stat().st_dev):
            return
        paths = database + [source / name for name in OPTIONAL_IMPORT_CACHE
                            if (source / name).exists() and not (source / name).is_symlink()]
        originals = database_state()
        staging.mkdir()
        subprocess.run(["/bin/cp", "-cRpP", *map(str, paths), str(staging)], check=True, timeout=45,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if (lock.exists() or originals != database_state()
                or any(path.is_symlink() for path in staging.rglob("*"))):
            return
        for path in staging.iterdir():
            target = destination / path.name
            path.rename(target)
            promoted.append(target)
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        # Unity can recreate the caches if the disposable copy is unavailable.
        for copied in promoted:
            if copied.is_dir():
                shutil.rmtree(copied)
            else:
                copied.unlink(missing_ok=True)
    finally:
        if staging.is_dir():
            shutil.rmtree(staging)


def embed_resolved_packages(project, destination):
    """Use matching registry package contents as offline inputs in the disposable project."""
    locked = project / "Packages" / "packages-lock.json"
    installed = project / "Library" / "PackageCache"
    if not locked.is_file() or not installed.is_dir():
        return
    packages = json.loads(locked.read_bytes())["dependencies"]
    for candidate in sorted(installed.iterdir()):
        name, sep, _ = candidate.name.partition("@")
        package = packages.get(name, {})
        if not sep or package.get("source") != "registry" or (destination / name).exists() or not (candidate / "package.json").is_file():
            continue
        metadata = json.loads((candidate / "package.json").read_bytes())
        if metadata.get("name") == name and metadata.get("version") == package.get("version"):
            copy_inventory_tree(candidate, destination / name)


def capture(project, work, launcher, *, editor_sources=None):
    fingerprint = source_fingerprint(project)
    input_fingerprint = source_fingerprint(project, direct=True)
    receiver = work / "Project"
    if editor_sources is None:
        editor_sources = {name: Path(__file__).resolve().with_name(name).read_bytes() for name in EDITOR_SOURCES}
    stage(project, receiver, editor_sources)
    if source_fingerprint(project, direct=True) != input_fingerprint:
        raise SourceInputsChanged("Saved Unity inputs changed while preparing the inventory.")
    report = run_export(receiver, work, launcher)
    report["sourceFingerprint"] = fingerprint
    report["sourceInputsFingerprint"] = input_fingerprint
    report["sourceChangedDuringCapture"] = source_fingerprint(project, direct=True) != input_fingerprint
    return report


def prepare_addressables_receipt(source, work, fingerprint, input_fingerprint):
    raw = source.read_bytes()
    receipt = json.loads(raw)
    if not isinstance(receipt, dict):
        raise ValueError("Addressables receipt must be a Unity inventory object.")
    same_inputs = (receipt["sourceInputsFingerprint"] == input_fingerprint if "sourceInputsFingerprint" in receipt
                   else receipt.get("sourceFingerprint") == fingerprint)
    if (receipt.get("schema") != "unity-player-assets/1"
            or receipt.get("sizeBasis", "source-file") != "source-file"
            or not same_inputs
            or receipt.get("sourceChangedDuringCapture") is not False
            or receipt.get("addressablesEvidence") not in ("packing-plan", "staged-files")
            or receipt.get("issues") != []
            or not isinstance(receipt.get("assets"), list)
            or not all(isinstance(receipt.get(key), str) for key in ("editorVersion", "target", "profile"))):
        raise ValueError("Addressables evidence must come from a complete native receipt for these saved inputs.")
    paths = set()
    for row in receipt["assets"]:
        if not isinstance(row, dict) or not isinstance(row.get("includedBy"), list):
            raise ValueError("Addressables receipt has an invalid asset record.")
        if "local-addressables" not in row["includedBy"]:
            continue
        path = row.get("path")
        if (not isinstance(path, str) or not path.startswith(("Assets/", "Packages/")) or "\\" in path or ":" in path
                or any(part in {"", ".", ".."} for part in path.split("/"))):
            raise ValueError("An Addressables receipt path is outside the Unity inputs.")
        paths.add(path)
    previous = work / "addressables-receipt.json"
    previous.write_text(json.dumps({
        key: receipt[key] for key in ("editorVersion", "target", "profile", "addressablesEvidence")
    } | {"localAddressables": sorted(paths)}, ensure_ascii=False), encoding="utf-8")
    return previous, hashlib.sha256(raw).hexdigest()


@contextmanager
def temporary_editor_sources(project):
    assets = project / "Assets"
    existing_editor = assets / "Editor"
    root = (existing_editor if existing_editor.is_dir() else assets) / ("QinPlayerAssetReport_" + uuid4().hex)
    editor = root if root.parent == existing_editor else root / "Editor"
    root.mkdir()
    written = {}
    try:
        if editor != root:
            editor.mkdir()
        for name in EDITOR_SOURCES:
            path = editor / name
            content = Path(__file__).with_name(name).read_bytes()
            with path.open("xb") as handle:
                handle.write(content)
            written[path] = content
        yield
    finally:
        if (project / "Temp" / "UnityLockfile").exists():
            raise RuntimeError(f"Unity is still using the temporary exporter at {root}")
        metas = [path.with_suffix(path.suffix + ".meta") for path in (root, editor, *written)]
        if any(path.is_symlink() or (path.exists() and not path.is_file()) for path in metas):
            raise ValueError(f"Unexpected Unity metadata in the temporary exporter at {root}")
        if any(path.is_symlink() or path.read_bytes() != content for path, content in written.items()):
            raise ValueError(f"Temporary exporter files changed at {root}")
        for path in {*metas, *written}:
            path.unlink(missing_ok=True)
        if editor != root and editor.exists():
            editor.rmdir()
        root.rmdir()


def capture_in_project(project, work, launcher, addressables_receipt=None):
    if (project / "Temp" / "UnityLockfile").exists():
        raise ValueError("Close this Unity project before running its headless exporter.")
    baseline = source_fingerprint(project, direct=True)
    environment = {"QIN_PLAYER_ASSETS_PROJECT": str(project)}
    receipt_sha = None
    if addressables_receipt is not None:
        previous, receipt_sha = prepare_addressables_receipt(addressables_receipt, work, source_fingerprint(project), baseline)
        environment["QIN_PLAYER_ASSETS_ADDRESSABLES_RECEIPT"] = str(previous)
    with temporary_editor_sources(project):
        report = run_export(project, work, launcher, environment)
    if report.get("captureMode") != "in-project":
        raise ValueError("Unity did not confirm execution in the requested project.")
    if source_fingerprint(project, direct=True) != baseline:
        raise SourceInputsChanged("Saved Unity inputs changed during the direct export.")
    report["sourceFingerprint"] = source_fingerprint(project)
    report["sourceInputsFingerprint"] = baseline
    report["sourceChangedDuringCapture"] = False
    if receipt_sha is not None:
        report["addressablesReceiptSha256"] = receipt_sha
    return report


def run_export(project, work, launcher, extra_environment=None):
    tmp = work / "tmp"
    tmp.mkdir(exist_ok=True)
    temporary = tmp
    process_options = {}
    needs_short_ipc_path = sys.platform == "darwin" and len(os.fsencode(tmp)) > 60
    if sys.platform == "win32" or needs_short_ipc_path:
        helper_root = Path(__file__).resolve().parents[2] / "unity-code-skill" / "scripts"
        sys.path.insert(0, str(helper_root))
        try:
            if sys.platform == "win32":
                from hidden_process import hidden_process_options
                process_options = hidden_process_options()
            else:
                from unity_task_workspace import temporary_path
                temporary = temporary_path(tmp)
        finally:
            sys.path.pop(0)

    output = work / "player-assets.json"
    environment = dict(os.environ, TMP=str(temporary), TEMP=str(temporary), TMPDIR=str(temporary),
                       UPM_CACHE_ROOT=str(work / "upm"), DOTNET_EnableDiagnostics="0",
                       QIN_PLAYER_ASSETS_OUTPUT=str(output), PYTHONDONTWRITEBYTECODE="1")
    for name in ("QIN_PLAYER_ASSETS_PROJECT", "QIN_PLAYER_ASSETS_ADDRESSABLES_RECEIPT"):
        environment.pop(name, None)
    environment.update(extra_environment or {})
    command = [*launcher, "run", str(project), "--timeout", str(CAPTURE_TIMEOUT_SECONDS), "--no-tail", "--non-interactive",
               "--log-file", str(work / "unity.log"), "--", "-nographics",
               "-executeMethod", "Qin.UnityAssets.UnityPlayerAssetReport.Run"]
    launcher_log = work / "launcher.log"
    with launcher_log.open("wb") as log:
        result = subprocess.run(command, cwd=work, env=environment, stdout=log, stderr=subprocess.STDOUT,
                                **process_options)
    if result.returncode:
        with launcher_log.open("rb") as log:
            log.seek(max(0, launcher_log.stat().st_size - 4096))
            error = log.read().lower()
        if b"timed out" in error or b"timeout exceeded" in error:
            raise RuntimeError(f"Unity exceeded the {CAPTURE_TIMEOUT_SECONDS // 60}-minute inventory limit.")
        raise RuntimeError(f"Unity batch exited with code {result.returncode}. See {work / 'unity.log'}.")
    report = json.loads(output.read_bytes())
    if report.get("schema") != "unity-player-assets/1":
        raise ValueError("The Unity batch run did not return a Player asset inventory.")
    return report


def publish_complete_report(output, report):
    """Preserve the previous output unless Unity captured complete, stable inputs."""
    if report["sourceChangedDuringCapture"]:
        raise SourceInputsChanged("Saved Unity inputs changed during the scan. Capture them again.")
    if report["issues"]:
        diagnostic = report.get("addressablesDiagnostic") or ", ".join(report["issues"])
        raise ValueError(f"Unity input inventory is incomplete. {diagnostic}")
    temporary = output.with_name(f".{output.name}.{uuid4().hex}.tmp")
    try:
        with temporary.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, ensure_ascii=False, separators=(",", ":"))
            stream.write("\n")
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path, help="New child of the allocated task Cache run")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--unity-policy", type=Path, help="Registered project's Unity CLI launcher")
    parser.add_argument("--in-project", action="store_true", help="Run the exporter in the existing Unity project")
    parser.add_argument("--addressables-receipt", type=Path, help="Complete native Addressables receipt for the same inputs")
    args = parser.parse_args()
    if args.addressables_receipt and not args.in_project:
        parser.error("--addressables-receipt requires --in-project")
    project = args.project.resolve(strict=True)
    work = args.work.resolve()
    launcher = [sys.executable, "-B", str(args.unity_policy.resolve(strict=True))] if args.unity_policy else ["unity"]
    try:
        work.mkdir()
        if args.in_project:
            report = capture_in_project(project, work, launcher, args.addressables_receipt)
        else:
            report = capture(project, work, launcher)
    except SourceInputsChanged as error:
        parser.exit(2, f"{error}\n")
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")
    try:
        publish_complete_report(args.out, report)
    except (SourceInputsChanged, ValueError) as error:
        parser.exit(2, f"{error}\n")
    except OSError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
