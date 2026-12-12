"""Build a fresh Unity mobile package and measure that exact artifact."""

import argparse
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
from types import SimpleNamespace
from zipfile import BadZipFile, ZipFile

from player_assets import INPUT_DIRS, copy_project_inputs, source_fingerprint


TOOLS = Path(__file__).resolve().parents[2] / "unity-code-skill" / "scripts"
sys.path.insert(0, str(TOOLS))
try:
    from hidden_process import hidden_process_options
    from unity_task_workspace import temporary_path
finally:
    sys.path.pop(0)


def unity_version(project):
    settings = project / "ProjectSettings/ProjectVersion.txt"
    for line in settings.read_text(encoding="utf-8").splitlines():
        key, _, value = line.partition(":")
        if key == "m_EditorVersion" and value.strip():
            return value.strip()
    raise ValueError(f"No Unity Editor version in {settings}")


def require_package(package):
    if not package.exists() or not stat.S_ISREG(package.lstat().st_mode):
        raise ValueError(f"The build did not produce the requested package: {package}")
    with ZipFile(package) as archive:
        names = archive.namelist()
    if package.suffix == ".apk":
        valid = "AndroidManifest.xml" in names
    elif package.suffix == ".aab":
        valid = {"BundleConfig.pb", "base/manifest/AndroidManifest.xml"}.issubset(names)
    else:
        paths = (PurePosixPath(name).parts for name in names)
        valid = any(len(parts) == 3 and parts[0] == "Payload" and parts[1].endswith(".app")
                    and parts[2] == "Info.plist" for parts in paths)
    if not valid:
        raise ValueError(f"The build output is missing the expected {package.suffix} package manifest: {package}")


def run_command(command, work, environment, log):
    with log.open("wb") as stream:
        result = subprocess.run(command, cwd=work, env=environment, stdin=subprocess.DEVNULL, stdout=stream, stderr=stream,
                                **hidden_process_options())
    if result.returncode:
        raise ValueError(f"Build command exited {result.returncode}. See {log}")


def android_command(args, project, work, package):
    if not shutil.which("unity"):
        raise ValueError("Install the Unity CLI and make 'unity' available on PATH.")
    version = unity_version(project)
    receiver = work / "Project"
    fingerprint = source_fingerprint(project)
    copy_project_inputs(project, receiver)
    if source_fingerprint(project) != fingerprint:
        raise ValueError("Unity source changed while copying the build inputs. Start a new review.")
    unity = [sys.executable, "-B", str(TOOLS / "unity_cli_daily.py"), "build", str(receiver),
             "--editor-version", version, "--timeout", str(args.timeout), "--no-tail", "--non-interactive", "--no-pager"]
    if args.profile:
        target = ["--profile", str(receiver / args.profile)]
    else:
        driver = receiver / "Assets" / "QinPackageReview" / "Editor"
        driver.mkdir(parents=True)
        shutil.copyfile(Path(__file__).with_name("UnityPackageReviewBuild.cs"), driver / "UnityPackageReviewBuild.cs")
        target = ["--target", "Android", "--execute-method", "Qin.UnityAssets.UnityPackageReviewBuild.Run"]
    return [*unity, *target, "--android-export-type", args.format, "--versioning-strategy", "none",
            "--output", str(package), "--log-file", str(work / "unity.log")]


def build_package(args, project, work, package):
    tmp = work / "tmp"
    tmp.mkdir()
    temporary = str(temporary_path(tmp)) + os.sep
    environment = dict(os.environ, TMP=temporary, TEMP=temporary, TMPDIR=temporary,
                       UPM_CACHE_ROOT=str(work / "upm"), DOTNET_EnableDiagnostics="0",
                       COMPlus_EnableDiagnostics="0", PYTHONDONTWRITEBYTECODE="1")
    log = work / "build-command.log"
    print(f"Building {args.format.upper()} for {project.name}. Build output log: {log}", flush=True)
    if args.builder:
        command = [token.replace("{project}", str(project)).replace("{package}", str(package))
                   for token in args.builder]
    else:
        environment.setdefault("GRADLE_USER_HOME", str(work / "gradle"))
        command = android_command(args, project, work, package)
    run_command(command, work, environment, log)
    require_package(package)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True, help="Unity project containing the saved build inputs")
    parser.add_argument("--format", choices=("apk", "aab", "ipa"), required=True)
    parser.add_argument("--work", type=Path, required=True, help="New review directory under the project's ignored task Cache")
    parser.add_argument("--profile", type=Path, help="Saved Android Build Profile asset under the Unity project's Assets")
    parser.add_argument("--timeout", type=int, default=1800, help="Native Unity CLI build timeout in seconds")
    parser.add_argument("--language", choices=("en", "zh"), default="en")
    parser.add_argument("builder", nargs=argparse.REMAINDER,
                        help="After --, pass a synchronous project build command that writes to {package}")
    args = parser.parse_args(argv)
    if args.builder:
        if args.builder[0] != "--" or not any("{package}" in token for token in args.builder[1:]):
            parser.error("Pass -- followed by a build command containing the {package} output placeholder.")
        if args.profile:
            parser.error("Pass profile arguments to the project build command after --.")
        args.builder = args.builder[1:]
    elif args.format == "ipa":
        parser.error("IPA requires the project's Xcode archive/export command after --, writing the IPA to {package}.")
    if args.timeout < 1:
        parser.error("--timeout must be at least one second.")

    try:
        from inventory import generate
    except ImportError as error:
        parser.exit(1, f"Install the package reader dependencies in this Python environment. "
                       f"See {Path(__file__).with_name('requirements.txt')}. {error}\n")

    try:
        project, work = args.project.resolve(strict=True), args.work.resolve()
        if any(not (project / name).is_dir() for name in INPUT_DIRS):
            raise ValueError(f"Expected a Unity project with Assets, Packages and ProjectSettings: {project}")
        if any(work.is_relative_to(project / name) for name in (*INPUT_DIRS, "Library", ".git")):
            raise ValueError("Place the fresh review directory outside Unity inputs and Library.")
        if args.profile:
            path = (project / args.profile).resolve(strict=True)
            if not path.is_relative_to(project / "Assets") or path.suffix != ".asset" or not path.is_file():
                raise ValueError(f"Expected a saved Build Profile asset inside the project's Assets: {path}")
            args.profile = path.relative_to(project)
        work.mkdir(parents=True)
        (work / "package").mkdir()
        package = work / "package" / f"{project.name}.{args.format}"
        build_package(args, project, work, package)
        report = work / "report"
        status = generate(SimpleNamespace(package=package, out=report, title=project.name, language=args.language,
                                          build_result=None, player_log=None, project=None, revision=None,
                                          compare_aab=False))
        measured = json.loads((report / "inventory.json").read_bytes())["package"]
        print(f"{measured['name']}: {measured['bytes']:,} bytes\nSHA-256: {measured['sha256']}\nReport: {report}")
        return status
    except (OSError, ValueError, BadZipFile) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    sys.exit(main())
