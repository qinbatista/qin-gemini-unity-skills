"""Run Unity tools in tagged project Cache and verify cleanup at the end of a task."""

import argparse
from datetime import date
import json
import os
from pathlib import Path
import re
import socket
import stat
import subprocess
import sys
import uuid

from hidden_process import hidden_process_options


RECEIPT = "unity-task.json"


def require_type(path, predicate):
    info = path.lstat()
    if not predicate(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f"Expected an ordinary filesystem entry: {path}")


def check_run(project, run):
    if not run.is_absolute() or run.parent != project / "Cache" or not run.name.startswith("temp-") or run.name == "temp-":
        raise ValueError(f"Expected an allocated direct child of {project / 'Cache'} named temp-<run>")
    require_type(run.parent, stat.S_ISDIR)
    require_type(run, stat.S_ISDIR)


def read_receipt(project, run):
    path = run / RECEIPT
    require_type(path, stat.S_ISREG)
    record = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(record, dict) or record.get("project") != str(project) or record.get("run") != run.name:
        raise ValueError(f"Unity task ownership does not match {run}")
    if not isinstance(record.get("task"), str) or not record["task"].strip():
        raise ValueError(f"Missing task owner in {path}")
    tag = record.get("asset_tag", "")
    if not isinstance(tag, str) or not re.fullmatch(r"UnityTest_[0-9a-f]{32}", tag):
        raise ValueError(f"Invalid asset tag in {path}")
    if not isinstance(record.get("external"), list):
        raise ValueError(f"Missing external resource inventory in {path}")
    date.fromisoformat(record["started"])
    return record


def begin(project, run, task):
    if not task.strip():
        raise ValueError("Supply the task ID used to allocate the run")
    path = run / RECEIPT
    if path.exists() or path.is_symlink():
        record = read_receipt(project, run)
        if record["task"] != task:
            raise ValueError(f"Run already belongs to {record['task']}: {run}")
        return record
    for entry in run.iterdir():
        if entry.name == "tmp":
            require_type(entry, stat.S_ISDIR)
            if not any(entry.iterdir()):
                continue
        raise ValueError(f"Tag a fresh run before writing any test inputs: {entry}")
    record = dict(project=str(project), run=run.name, task=task, started=date.today().isoformat(),
                  asset_tag=f"UnityTest_{uuid.uuid4().hex}", external=[])
    with path.open("x", encoding="utf-8") as output:
        json.dump(record, output, indent=2)
        output.write("\n")
    return record


def temporary_path(directory):
    if sys.platform != "darwin" or len(os.fsencode(directory)) <= 60:
        return directory
    info = directory.stat()
    alias = Path("/.vol") / str(info.st_dev) / str(info.st_ino)
    if not alias.is_dir() or not alias.samefile(directory):
        return directory
    name = f"ipc-{uuid.uuid4().hex}"
    with socket.socket(socket.AF_UNIX) as probe:
        probe.bind(str(alias / name))
        try:
            if not (directory / name).is_socket():
                raise ValueError(f"Native IPC did not resolve inside {directory}")
        finally:
            (alias / name).unlink()
    return alias


def native_temp_environment(environment):
    run = environment.get("UNITY_TASK_RUN")
    if sys.platform != "darwin" or not run:
        return {}
    directory = Path(run) / "tmp"
    if os.path.normpath(environment.get("TMPDIR", "")) != str(directory):
        return {}
    temporary = str(temporary_path(directory)) + os.sep
    return {key: temporary for key in ("TMPDIR", "TMP", "TEMP")}


def execute(project, run, command, native_ipc):
    record = read_receipt(project, run)
    if not command or command[0] != "--" or len(command) == 1:
        raise ValueError("Supply -- followed by the project runner and its arguments")
    for directory in (run / "tmp", run / "upm"):
        directory.mkdir(exist_ok=True)
        require_type(directory, stat.S_ISDIR)
    temporary = str(run / "tmp") + os.sep
    environment = dict(os.environ, TMPDIR=temporary, TEMP=temporary, TMP=temporary,
                       UPM_CACHE_ROOT=str(run / "upm"), PYTHONDONTWRITEBYTECODE="1",
                       UNITY_TASK_RUN=str(run), UNITY_TEST_ASSET_TAG=record["asset_tag"])
    if native_ipc:
        environment.update(native_temp_environment(environment))
    if os.name == "posix":
        # Preserve the supervised process ID and signal delivery to the selected runner.
        os.chdir(run)
        os.execvpe(command[1], command[1:], environment)
    return subprocess.run(command[1:], cwd=run, env=environment, **hidden_process_options()).returncode


def earlier_runs(project, current_run=None):
    cache = project / "Cache"
    if not cache.exists() and not cache.is_symlink():
        return []
    require_type(cache, stat.S_ISDIR)
    records = []
    for run in sorted(cache.glob("temp-*")):
        if run == current_run:
            continue
        try:
            check_run(project, run)
        except (FileNotFoundError, ValueError):
            continue
        except OSError as error:
            records.append({"run": run.name, "pending": str(error)})
            continue
        try:
            records.append(read_receipt(project, run))
        except FileNotFoundError:
            continue
        except (OSError, ValueError, KeyError, TypeError) as error:
            records.append({"run": run.name, "pending": str(error)})
    return records


def close(project, run, cleanup_tool, check_only):
    record = read_receipt(project, run)
    if record["external"]:
        raise ValueError(f"Release and verify outstanding external resources in {run / RECEIPT}")
    live_tag = project / "Assets" / record["asset_tag"]
    for path in (live_tag, live_tag.with_suffix(".meta")):
        try:
            path.lstat()
        except FileNotFoundError:
            continue
        raise ValueError(f"Review the live test fixture before closing its run: {path}")
    if check_only:
        print(json.dumps({"run": str(run), "external_released": True}))
        return 0
    if not cleanup_tool.is_file():
        raise ValueError(f"Workflow cleanup helper unavailable: {cleanup_tool}. Restore the registered owner, "
                         "or use --check-only for a run originally allocated standalone.")
    result = subprocess.run([sys.executable, "-B", str(cleanup_tool.resolve()), "checkpoint",
                             "--project-root", str(project), "--task-id", record["task"],
                             "--current-run", str(run), "--phase", "delivery", "--requested-only", "--apply"],
                            cwd=project, **hidden_process_options())
    if result.returncode == 0 and os.path.lexists(run):
        raise ValueError(f"The cleanup checkpoint left the run on disk: {run}")
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    operations = parser.add_subparsers(dest="operation", required=True)
    for operation in ("begin", "exec", "review", "close"):
        sub = operations.add_parser(operation)
        sub.add_argument("--project", type=Path, required=True, help="Owning project root")
        if operation != "review":
            sub.add_argument("--run", type=Path, required=True, help="Absolute path to the allocated run")
        if operation == "begin":
            sub.add_argument("--task", required=True, help="Original task or Workflow registration ID")
        if operation == "exec":
            sub.add_argument("--native-ipc", action="store_true", help="Use short macOS IPC paths for a native Unity process")
            sub.add_argument("command", nargs=argparse.REMAINDER)
        if operation == "close":
            sub.add_argument("--check-only", action="store_true", help="Check the external inventory and live asset tag")
            sub.add_argument("--cleanup-tool", type=Path,
                             default=Path.home() / ".agents/skills/qin-codex-skills/workflow-skill/scripts/task_cache_cleanup.py")
    args = parser.parse_args()
    try:
        project = args.project.resolve(strict=True)
        if args.operation == "review":
            print(json.dumps(earlier_runs(project), indent=2))
            return 0
        check_run(project, args.run)
        if args.operation == "exec":
            return execute(project, args.run, args.command, args.native_ipc)
        if args.operation == "close":
            return close(project, args.run, args.cleanup_tool, args.check_only)
        previous = earlier_runs(project, current_run=args.run)
        if previous:
            print(json.dumps({"previous_unity_runs": previous}, indent=2), file=sys.stderr)
        print(json.dumps(begin(project, args.run, args.task), indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    sys.exit(main())
