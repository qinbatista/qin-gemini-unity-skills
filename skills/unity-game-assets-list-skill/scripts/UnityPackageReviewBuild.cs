using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Qin.UnityAssets
{
    internal static class UnityPackageReviewBuild
    {
        public static void Run()
        {
            var arguments = Environment.GetCommandLineArgs();
            var index = Array.IndexOf(arguments, "-buildOutput");
            if (!Application.isBatchMode || index < 0 || index + 1 >= arguments.Length)
                throw new BuildFailedException("Run the review build through Unity CLI with an explicit output path.");

            var output = arguments[index + 1];
            var extension = Path.GetExtension(output);
            if (!Path.IsPathRooted(output) || (extension != ".apk" && extension != ".aab"))
                throw new BuildFailedException("Select an absolute APK or AAB output path.");
            if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android)
                throw new BuildFailedException("The active target must be Android.");

            var scenes = EditorBuildSettings.scenes.Where(scene => scene.enabled).Select(scene => scene.path).ToArray();
            if (scenes.Length == 0)
                throw new BuildFailedException("Save at least one enabled Player scene or select the game's Build Profile.");

            EditorUserBuildSettings.exportAsGoogleAndroidProject = false;
            EditorUserBuildSettings.buildAppBundle = extension == ".aab";
            var options = BuildOptions.DetailedBuildReport;
            if (EditorUserBuildSettings.development)
            {
                options |= BuildOptions.Development;
                if (EditorUserBuildSettings.allowDebugging)
                    options |= BuildOptions.AllowDebugging;
            }

            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = scenes,
                target = BuildTarget.Android,
                locationPathName = output,
                options = options,
            });
            if (report.summary.result != BuildResult.Succeeded)
                throw new BuildFailedException($"Unity Player build finished with {report.summary.result}.");
            WritePackedAssets(report, Path.Combine(Path.GetDirectoryName(output), "player-packed-assets.json"));
        }

        private static void WritePackedAssets(BuildReport report, string path)
        {
            var files = report.packedAssets.Select(packed => new PackedFile
            {
                file = packed.shortPath,
                assets = packed.contents.Select(asset => new PackedAsset
                {
                    source = asset.sourceAssetPath,
                    packedBytes = checked((long)asset.packedSize),
                }).ToArray(),
            }).ToArray();
            File.WriteAllText(path, JsonUtility.ToJson(new PackedReport { files = files }));
        }

        [Serializable]
        private sealed class PackedReport
        {
            public PackedFile[] files;
        }

        [Serializable]
        private sealed class PackedFile
        {
            public string file;
            public PackedAsset[] assets;
        }

        [Serializable]
        private sealed class PackedAsset
        {
            public string source;
            public long packedBytes;
        }
    }
}
