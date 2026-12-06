# Unity workflow and precedence

## Project rules and shared workflows

Start with the receiving project's `AGENTS.md` and follow its declared order for project Skills and shared sources. Within their scope, project rules take precedence over this global pack. Keep the game's gameplay rules, architecture, asset paths and bindings, versions, platform defaults, and acceptance criteria with their project owners. Use global guidance for decisions those sources leave open.

For YoFaAssets-linked work, resolve the registered owner and read `explain task-entry`, the current catalog and the selected topic with its required references. That owner defines the shared CLI and update workflow. The game selects the concrete runner, settings, fixtures and evidence. The linked daily check runs on the first eligible Unity CLI command of the local day under the registered workflow. A source-only lookup or documentation task in a linked project uses source and reference readback without an additional version probe. If a required owner is unreadable, report the exact source failure and follow the registered workflow's recovery rules.

## Existing-game architecture

For a folder layout or code structure question, resolve the intended or named reference game from the request, conversation or registered workspace, including when the working directory contains only this Skill pack. Follow that game's project rules and registered shared source. For a YoFaAssets-linked game, read `unity-project`, `game-code-logic` and the applicable game feature Skill.

Show the verified Assets roots and trace the closest existing feature through its Prefab package, shared code, authored configuration and serialized bindings. Identify proposed files as new and place them with the existing owners. If the intended game remains unclear after checking context, ask for its name or path before giving a project-specific tree. Use a standalone template for an explicitly standalone or project-independent request.

## Install only required Unity packages

Check the project's required Editor version and the host architecture. Inventory the installed Editor, Build Support modules and relevant toolchain components. Reuse compatible installs. Install missing components from official Unity release packages for that Editor version and host. Use the project's declared installer or select individual packages through the [Unity CLI](https://docs.unity.com/en-us/unity-cli/reference/editor-project-commands) or [Unity Download Archive](https://unity.com/releases/editor/archive).

Select platform packages only when the user requests that target or the current operation requires its Build Support. If setup has no build target, install only the base Editor when needed. Add Build Support on demand. Leave unrelated platforms, optional tooling and bulk module selection off.

| Build target | Select when missing |
| --- | --- |
| Windows | Windows Build Support for the selected scripting backend. Reuse support already included in the Editor. |
| Android | Android Build Support and any missing Android SDK & NDK Tools or OpenJDK packages required by the selected toolchain. |
| iOS | iOS Build Support. |

With Unity CLI, use `unity install <version>` for the base Editor. Add explicit `--module <id>` selections when a target is already needed. For an existing Editor, use `unity install-modules --editor-version <version> --module <id>`. Resolve IDs for the selected release, list required child modules explicitly and pass `--no-child-modules` to skip automatic child selection. Review the resolved package list with `--dry-run` when supported. The Android SDK & NDK Tools bundle can expand to several SDK versions even with that flag. Select individual tool IDs when the task needs only part of the bundle.

After installation, read back the Editor version and module status with `unity editors --installed` and `unity modules <version>` or the selected installer's equivalent.

## Standalone CLI

When an Editor or build module is missing, apply the [per-package installation rule](#install-only-required-unity-packages).

When the project permits Unity CLI execution and neither it nor a registered shared owner supplies a CLI workflow, run the version command at the start of each Unity Skill invocation, including source-only work. First [allocate and tag the task workspace](#unity-cli-and-recording-output-locations). Resolve `<workspace>` to [unity_task_workspace.py](../scripts/unity_task_workspace.py) and `<launcher>` to [unity_cli_daily.py](../scripts/unity_cli_daily.py). A project or user instruction that excludes Unity execution also excludes the version probe. For an explicit CLI pin or no-update instruction, use the selected CLI in the workspace with `--non-interactive` and `UNITY_NO_UPDATE_CHECK=1` where execution is permitted.

```text
macOS/Linux: python3 -B "<workspace>" exec --project "<project>" --run "<run>" -- python3 -B "<launcher>" version --non-interactive --no-pager --format json
Windows PowerShell: py -3 -B "<workspace>" exec --project "<project>" --run "<run>" -- py -3 -B "<launcher>" version --non-interactive --no-pager --format json
```

The first invocation on each local calendar day checks the installed `unity` executable for updates. The launcher applies available updates without prompting and verifies the result. A current version or a verified update records success. Later invocations skip the network check for that executable for the rest of the day across Skills, projects and chats. This launcher shares the existing success record with the YoFaAssets launcher. Capture and report check or update failures. Failed checks remain eligible for retry.

Use the same launcher for the remaining standalone Unity commands. Its successful receipt satisfies the day's update check.

## Background-only Unity operations

- Use the project-selected CLI runner for Unity control. For the standalone route, pass `--non-interactive --no-pager` to the CLI. Agents, tools and background workers bind the exact project and configured Editor version and capture stdout, stderr and the exit status.
- Use native batch commands such as `run`, `test` and `build`, or connect to an already running instance of the exact project without bringing it forward. Use the CLI's documented background mode. Retain graphics when a test needs rendered frames.
- Opening, activating or focusing the Editor or Hub is prohibited, including `unity open`, `unity projects open` and `recompile --focus`. Desktop automation and manual handoffs are prohibited. This includes asking the user to open Unity, dismiss a dialog, sign in through a browser, click a menu or perform any other Unity operation. A window already open for the user stays under their control.
- If an operation needs a visible window, a dialog or manual input, look for a supported non-interactive CLI route. Report the exact blocked step if the CLI cannot perform it silently. Finish independent work in the background.

## Unity CLI and recording output locations

Use a fresh, ignored `<project>/Cache/temp-<task>/` as the **working directory** for every Unity CLI or test invocation, including setup, child scripts and capture tools. Pass the selected Unity project, runner, logs and results by absolute path. Keep copied projects, their `Library`, test XML, build outputs, profiler traces, raw frames and recordings in the run. A declared final destination applies only to the requested deliverable. Keep scratch out of `Assets`, the project root, `Delivery/`, `Deliver/`, `Outputs/`, `Recordings/` and `Documentation/GameplayReview/`.

1. At task start, [review earlier runs](#close-a-unity-task-and-recover-interrupted-runs) before allocating scratch. With Workflow, run `task_artifact_paths.py --project-root "<project>" --task-id "<task>" --create` and use the returned `task_root` as `<run>`. Standalone, verify the project's Cache is ignored and create a new unique direct child named `temp-<task>-<unique-id>`. Use the absolute paths throughout. On Windows use `py -3 -B` for the Python examples.
2. Before the first payload, run the packaged [workspace helper](../scripts/unity_task_workspace.py). Its `begin` command also checks for earlier tagged runs. It emits any findings on stderr and returns the new receipt on stdout. Use the same cleanup procedure for those findings. The receipt in `<run>/unity-task.json` records the project, task ID, local start date and a unique `asset_tag`. Use `exec` for the project-selected runner and its setup tools. It sets the child's working directory, OS temporary directory and UPM cache inside the run. A native process that changes into its Unity project should target a disposable copy inside the run. Pass native log, capture and build paths explicitly.

```text
python3 -B "<workspace>" begin --project "<project>" --run "<run>" --task "<task>"
python3 -B "<workspace>" exec --project "<project>" --run "<run>" -- python3 -B "<launcher>" test "<run>/receiver" --mode EditMode --output "<run>/tests.xml" --non-interactive --no-pager -- -logFile "<run>/editor.log"
```

3. Keep requested game images, scripts, scenes and their hand-authored or imported `.meta` files with the receiving project. Put test-only imports under `<run>/receiver/Assets/<asset_tag>/`. The directory tags its contents without changing the source or its GUID. The launcher also exposes the tag as `UNITY_TEST_ASSET_TAG`. Record any task-only installation, simulator, player data, worktree or other resource outside the run in the receipt's `external` list before creating it. Include its native owner, exact path or identifier, and the creation evidence needed to release it.
4. When a case genuinely requires a new fixture in the live project, reserve a new `Assets/<asset_tag>/` directory. First verify the directory and its sibling `.meta` are absent. In `external`, record the exact new directory, files and expected file and folder `.meta` paths before writing. Record hashes and Unity GUIDs as they become available. Keep existing user edits and production assets out of that inventory. A new member, changed bytes, a reused GUID or a production reference requires review before removal.

## Close a Unity task and recover interrupted runs

On success, failure, timeout or cancellation, finish cleanup in the same task as soon as the last consumer exits. A closed chat or an unacknowledged result can be cleaned up using the same ownership evidence. Read the test result, hand off requested final files and verify them at their destination. Stop only jobs started by the task and confirm exit. Use native owners to uninstall task-only packages, remove disposable devices and retire detached worktrees. Reconcile the receipt's external entries first. For a live fixture, verify the recorded paths, identities and references, remove only the confirmed test assets with their file and folder `.meta` files, and read back their absence. Keep a changed or unverified item and its ownership record for the next review. Verify production assets, GUIDs and pre-existing working-tree changes against their starting state.

Clear each external entry only after reading back its release. Leave the run before deletion. The workspace helper refuses to close a run with outstanding entries, a live `Assets/<asset_tag>` folder or its sibling `.meta`. It passes the original task ID and exact run to Workflow's delivery checkpoint. Verify `requested_complete: true`, which checks both directory and registration absence. Before a Git commit also run `task_cache_cleanup.py audit-staged --project-root "<project>"`. For a run originally allocated standalone, use `close --check-only`, recheck the exact original run and its consumers, remove that one disposable directory and read back its absence. Report any pending path or native resource and the reason.

```text
python3 -B "<workspace>" close --project "<project>" --run "<run>"
```

If a later test leaves an unrecorded file or a runner writes outside Cache, trace it to the producer, correct the owning runner or Skill, and replay the case. [Share a verified correction](contributing.md#submit-a-skill-change) when it applies across projects.

At the start of each new task, run `python3 -B "<workspace>" review --project "<project>"` for the current project before allocating scratch or applying general Cache cleanup. Check any exact outstanding Unity runs identified by the existing recent-task review in their owning project. This read-only check includes same-day and older receipts and works when the previous chat has closed. Match each receipt to its original task outcome, live processes, worktrees, explicit holds and current consumers. Close a confirmed finished run immediately through the same procedure. An active, changed or uncertain run stays pending with its exact reason. Register the receipt as a Workflow recovery input while it is needed to release an external resource. The date records when the work started. The new task triggers the check.

If Workflow was already removing a run when interrupted, the Unity receipt may have been deleted. Use the task ID and exact run path from the prior checkpoint. Resume that verified deletion through Workflow's original registration and deletion proof, then read back absence.
