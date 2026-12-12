# Build and review from a fresh installation

Use this workflow for final package bytes. For a website or source size review, follow the [Unity input exporter](../SKILL.md#inventory-the-current-unity-build-inputs).

## Install the tools

1. Use the installed Game Assets List directory containing `SKILL.md` as `<skill>`. A native Codex plugin supplies it under `skills/unity-game-assets-list-skill/`. For a fresh grouped installation, use the [pack installer](https://github.com/qinbatista/qin-unity-skills#install-the-global-skill-pack) and resolve `~/.agents/skills/qin-unity-skills/unity-game-assets-list-skill/`.
2. Use the [tagged task workspace](../../unity-code-skill/references/unity-cli.md#unity-cli-and-recording-output-locations) as `<task>`. Create a Python 3.11 or newer environment there and use its interpreter for each command.

   | Host | Create the environment | Install the package reader |
   | --- | --- | --- |
   | macOS or Linux | `python3 -m venv "<task>/reader"` | `"<task>/reader/bin/python" -m pip install -r "<skill>/scripts/requirements.txt"` |
   | Windows PowerShell | `py -3 -m venv "<task>\reader"` | `& "<task>\reader\Scripts\python.exe" -m pip install -r "<skill>\scripts\requirements.txt"` |

## Prepare a new build

For a standalone Android build, install the [Unity CLI](https://docs.unity.com/en-us/unity-cli/reference/editor-project-commands), the Editor from the game's `ProjectSettings/ProjectVersion.txt`, a valid Unity license, and that Editor's Android Build Support, SDK, NDK, and OpenJDK. The [per-package Unity setup guide](../../unity-code-skill/references/unity-cli.md#install-only-required-unity-packages) covers module installation. The offline reader requires Python and its dependencies. A fresh build also requires the selected platform toolchain, the game's packages and assets, and its configured signing inputs where applicable.

## Review the current build

Select the game's intended target, configuration and Build Profile. If the game declares a build workflow, use that owner. For a standalone Unity 6 Android project, substitute the environment's interpreter for `python` and run one of these commands.

~~~text
python -B "<skill>/scripts/review_package.py" --project "<game>" --format apk --work "<task>/apk-review"
python -B "<skill>/scripts/review_package.py" --project "<game>" --format aab --work "<task>/aab-review"
~~~

Supply `--profile "Assets/Settings/Build Profiles/Android Release.asset"` when that saved profile defines the requested build. The tool copies saved Unity inputs to the review directory. Without a selected profile, the [batch build entry](../scripts/UnityPackageReviewBuild.cs) compiles the saved enabled scenes in that copy and selects the requested Android format. The build uses the required Editor and leaves versioning to the project's settings. For sibling local packages, custom signing, project-specific build setup, or an enrolled game, use the project's own build command.

For an IPA, use the existing macOS Xcode archive and IPA export workflow. The same command adapter accepts a game's own APK or AAB builder. Pass the command as separate arguments after `--`. On return it must have completed the requested build and written its artifact to the path provided by `{package}`. The runner also expands `{project}` to the selected game and starts the command from the review directory. Configure its signing and timeout through the build owner.

~~~text
python -B "<skill>/scripts/review_package.py" --project "<game>" --format ipa --work "<task>/ios-review" -- python "<game>/path/to/build.py" --project "{project}" --output "{package}"
~~~

Replace the example runner and its options with the project's real command. For a registered YoFaPublisher build, select the new successful run and use its [artifact and receipt check](../SKILL.md#verify-a-yofapublisher-package). A Publisher adapter can hand off that verified new archive at `{package}`.

## Verify and read the report

Use a new review directory each time. The runner waits for the build and checks that the file has the expected mobile package manifest. Errors stop before the reader runs. The command prints the file's measured bytes, SHA-256 and report path. A reader exit of 2 keeps the report with its gaps visible. See `build-command.log` and, for the standalone Android build, `unity.log` when diagnosing a build failure.

- Read `report/index.html` to browse the imported assets offline. Keep the report and its declared previews together.
- Read `report/game-assets.json` in code for grouped assets, measured sizes and counts. Match its `packageSha256` against `report/inventory.json` and the actual file in `package/`. Verify that compressed ZIP member bytes plus ZIP structure equals the archive's file length.
- The standalone Android batch build also writes `package/player-packed-assets.json` from Unity's BuildReport. It records source paths and Unity's packed data sizes per serialized file.
- Use the [Player input inventory](../SKILL.md#inventory-the-current-unity-build-inputs) to check the saved scene and Addressables inputs without producing a package. In a build callback, Unity's [PackedAssetInfo](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Build.Reporting.PackedAssetInfo.html) describes assets packed by that build. Use the [measurement contract](evidence.md#measure-asset-sizes) to interpret the final archive and its shared files.
