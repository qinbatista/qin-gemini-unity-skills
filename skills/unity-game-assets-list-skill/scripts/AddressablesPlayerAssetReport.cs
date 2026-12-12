using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Qin.UnityAssets
{
    // Keep the Player scan usable in projects without Addressables.
    internal static class AddressablesPlayerAssetReport
    {
        private const BindingFlags Instance = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
        private const BindingFlags Static = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;

        [Serializable]
        private sealed class SerializedContentFile
        {
            public string[] SourceAssets;
        }

        [Serializable]
        private sealed class ContentLayoutReceipt
        {
            public string BuildManifestHash;
            public SerializedContentFile[] SerializedFiles;
        }

        internal static string Collect(Action<string> admit, List<string> issues, out string diagnostic)
        {
            diagnostic = "";
            var assembly = AppDomain.CurrentDomain.GetAssemblies()
                .FirstOrDefault(item => item.GetName().Name == "Unity.Addressables.Editor");
            if (assembly == null)
                return "";

            try
            {
                var defaults = assembly.GetType("UnityEditor.AddressableAssets.AddressableAssetSettingsDefaultObject", true);
                var settings = defaults.GetProperty("Settings", Static).GetValue(null);
                if (settings == null)
                    return "";

                var builder = Member(settings, "ActivePlayerDataBuilder");
                const string builders = "UnityEditor.AddressableAssets.Build.DataBuilders.";
                var packed = assembly.GetType(builders + "BuildScriptPackedMode", true);
                var schemaDriven = assembly.GetType(builders + "BuildScriptSchemaDriven");
                if (builder == null || !(packed.IsInstanceOfType(builder) || schemaDriven?.IsInstanceOfType(builder) == true))
                    throw new InvalidOperationException("The active Addressables builder has no supported native output contract.");

                var processor = assembly.GetTypes().Single(type => type.Name == "AddressablesPlayerBuildProcessor");
                if (processor.GetProperty("BuildAddressablesOverride", Static)?.GetValue(null) != null ||
                    !(bool)processor.GetMethod("ShouldBuildAddressablesForPlayerBuild", Static).Invoke(null, new[] { settings }))
                    throw new InvalidOperationException("This project uses custom or separately staged Addressables content.");

                ValidateBuildPaths(settings);

                var config = assembly.GetType("UnityEditor.AddressableAssets.Settings.ProjectConfigData", true);
                config.GetProperty("GenerateBuildLayout", Static).SetValue(null, true);
                var format = config.GetProperty("BuildLayoutReportFileFormat", Static);
                format.SetValue(null, Enum.Parse(format.PropertyType, "JSON"));

                var build = settings.GetType().GetMethods(Static).Single(method => method.Name == "BuildPlayerContent" &&
                    method.GetParameters().Length == 1 && method.GetParameters()[0].IsOut);
                var result = new object[] { null };
                var plan = BuildContent(assembly, settings, packed.IsInstanceOfType(builder), processor, build, result);
                string error = Member(result[0], "Error") as string;
                if (plan != null && error == "SBP ErrorCanceled")
                {
                    foreach (var path in plan)
                        admit(path);
                    return "packing-plan";
                }
                if (result[0] == null || !string.IsNullOrEmpty(error))
                    throw new InvalidOperationException("Addressables content build failed: " + error);

                var streamingPaths = ((IEnumerable)processor.GetMethod("GetStreamingAssetPaths", Static).Invoke(null, null))
                    .Cast<object>().Select(pair => WorkspacePath((string)Member(pair, "Key"))).ToArray();
                foreach (var path in BundleAssets(assembly, result[0], streamingPaths))
                    admit(path);
                foreach (var path in ContentDirectoryAssets(result[0], streamingPaths, issues))
                    admit(path);
                return "staged-files";
            }
            catch (Exception error)
            {
                string message = error.GetBaseException().Message;
                diagnostic = message.Substring(0, Math.Min(message.Length, 1000));
                issues.Add("addressables-incomplete");
                Debug.LogWarning("Addressables inventory is incomplete: " + diagnostic);
                return "";
            }
        }

        private static string[] BuildContent(Assembly assembly, object settings, bool packed, Type processor,
            MethodInfo build, object[] result)
        {
            // Packed Mode has resolved its final objects at PostPacking, before serializing
            // and compressing them. Run the actual builder so project-specific filters apply.
            var pipeline = Type.GetType("UnityEditor.Build.Pipeline.ContentPipeline, Unity.ScriptableBuildPipeline.Editor");
            var callbacks = pipeline?.GetField("BuildCallbacks", Static)?.GetValue(null);
            var postPacking = callbacks?.GetType().GetProperty("PostPackingCallback", Instance);
            var parameters = assembly.GetType("UnityEditor.AddressableAssets.Build.DataBuilders.AddressableAssetsBundleBuildParameters");
            var bundleGroups = parameters?.GetField("m_bundleToAssetGroup", Instance);
            var sharedGroup = settings.GetType().GetMethod("GetSharedBundleGroup", Instance, null, Type.EmptyTypes, null);
            var runtime = Type.GetType("UnityEngine.AddressableAssets.Addressables, Unity.Addressables");
            var stagingPath = runtime?.GetProperty("BuildPath", Static);
            var stagingFilter = processor.GetProperty("AddPathToStreamingAssets", Static);
            if (!packed || postPacking == null || bundleGroups == null || sharedGroup == null || stagingPath == null ||
                stagingFilter?.GetValue(null) != null)
            {
                build.Invoke(null, result);
                return null;
            }

            var previous = postPacking.GetValue(callbacks);
            var signature = postPacking.PropertyType.GetGenericArguments();
            var bind = typeof(AddressablesPlayerAssetReport).GetMethod(nameof(PackingCallback), Static);
            string[] plan = null;
            Func<object, object, bool> capture = (buildParameters, writeData) =>
            {
                if (!parameters.IsInstanceOfType(buildParameters) || !ReferenceEquals(Member(buildParameters, "m_settings"), settings))
                    return false;
                var stage = WorkspacePath((string)stagingPath.GetValue(null));
                plan = PlannedLocalAssets(assembly, settings, (IDictionary)bundleGroups.GetValue(buildParameters),
                    sharedGroup.Invoke(settings, null), stage, writeData);
                return true;
            };
            var callback = bind.MakeGenericMethod(signature).Invoke(null, new[] { previous, capture });
            postPacking.SetValue(callbacks, callback);
            try
            {
                build.Invoke(null, result);
            }
            finally
            {
                postPacking.SetValue(callbacks, previous);
            }
            return plan;
        }

        private static Func<TParameters, TDependencies, TWriteData, TResult> PackingCallback<TParameters, TDependencies, TWriteData, TResult>(
            Delegate previous, Func<object, object, bool> capture) where TResult : struct, Enum
        {
            var existing = (Func<TParameters, TDependencies, TWriteData, TResult>)previous;
            var canceled = (TResult)Enum.Parse(typeof(TResult), "Canceled");
            return (parameters, dependencies, writeData) =>
            {
                TResult result = existing == null ? default : existing(parameters, dependencies, writeData);
                return Convert.ToInt32(result) >= 0 && capture(parameters, writeData) ? canceled : result;
            };
        }

        private static string[] PlannedLocalAssets(Assembly assembly, object settings, IDictionary bundleGroups,
            object sharedGroup, string stage, object writeData)
        {
            var schemaType = assembly.GetType("UnityEditor.AddressableAssets.Settings.GroupSchemas.BundledAssetGroupSchema", true);
            var groupByGuid = Items(settings, "groups").Where(group => group != null)
                .ToDictionary(group => (string)Member(group, "Guid"), StringComparer.Ordinal);
            var localGroups = groupByGuid.Values.Where(group =>
            {
                var schema = Items(group, "Schemas").FirstOrDefault(schemaType.IsInstanceOfType);
                var reference = Member(schema, "BuildPath");
                if (reference == null)
                    return false;
                var path = (string)reference.GetType().GetMethod("GetValue", new[] { settings.GetType() }).Invoke(reference, new[] { settings });
                return IsWithin(stage, WorkspacePath(path));
            }).ToHashSet();

            var files = (IDictionary)Member(writeData, "FileToBundle");
            HashSet<string> localFiles = new HashSet<string>(StringComparer.Ordinal);
            foreach (DictionaryEntry pair in files)
            {
                var group = bundleGroups[pair.Value] is string guid ? groupByGuid[guid] : sharedGroup;
                if (localGroups.Contains(group))
                    localFiles.Add((string)pair.Key);
            }

            HashSet<string> guids = new HashSet<string>(StringComparer.Ordinal);
            var assetFiles = (IDictionary)Member(writeData, "AssetToFiles");
            foreach (DictionaryEntry pair in assetFiles)
            {
                if (localFiles.Contains(((IEnumerable)pair.Value).Cast<string>().First()))
                    guids.Add(pair.Key.ToString());
            }

            var objects = (IDictionary)Member(writeData, "FileToObjects");
            foreach (var file in localFiles)
            {
                if (objects[file] is not IEnumerable packedObjects)
                    continue;
                foreach (var item in packedObjects)
                    guids.Add(Member(item, "guid")?.ToString() ?? "");
            }
            return guids.Select(AssetDatabase.GUIDToAssetPath).Where(path => !string.IsNullOrEmpty(path)).ToArray();
        }

        private static void ValidateBuildPaths(object settings)
        {
            foreach (var group in Items(settings, "groups"))
            {
                foreach (var schema in Items(group, "Schemas"))
                {
                    var reference = Member(schema, "BuildPath");
                    if (reference == null)
                        continue;
                    var path = (string)reference.GetType().GetMethod("GetValue", new[] { settings.GetType() })
                        .Invoke(reference, new[] { settings });
                    WorkspacePath(path);
                }
            }
        }

        private static IEnumerable<string> BundleAssets(Assembly assembly, object result, string[] streamingPaths)
        {
            var local = new HashSet<string>(StringComparer.Ordinal);
            foreach (var bundle in Items(result, "AssetBundleBuildResults"))
            {
                var file = WorkspacePath((string)Member(bundle, "FilePath"));
                if (!streamingPaths.Any(root => IsWithin(root, file)))
                    continue;
                var name = (string)Member(bundle, "InternalBundleName");
                if (!File.Exists(file) || string.IsNullOrEmpty(name) || !local.Add(name))
                    throw new InvalidOperationException("A local Addressables bundle has no unique staged file.");
            }
            if (local.Count == 0)
                yield break;

            // The scratch Library starts without Addressables build receipts.
            var layout = Path.Combine("Library", "com.unity.addressables", "buildlayout.json");
            var type = assembly.GetType("UnityEditor.AddressableAssets.Build.Layout.BuildLayout", true);
            if (!File.Exists(layout))
                throw new InvalidOperationException("The content builder did not write its layout report.");
            var report = type.GetMethod("Open", Static).Invoke(null, new object[] { layout, true, true });
            if (report == null || !string.IsNullOrEmpty(Member(report, "BuildError") as string))
                throw new InvalidOperationException("The Addressables layout could not be read.");
            var bundles = Items(report, "Groups").SelectMany(group => Items(group, "Bundles"))
                .Concat(Items(report, "BuiltInBundles"));
            foreach (var bundle in bundles)
            {
                if (!local.Remove((string)Member(bundle, "InternalName")))
                    continue;
                foreach (var file in Items(bundle, "Files"))
                {
                    foreach (var asset in Items(file, "Assets").Concat(Items(file, "OtherAssets")))
                        yield return (string)Member(asset, "AssetPath");
                }
            }
            if (local.Count != 0)
                throw new InvalidOperationException("Some staged bundles are missing from the native layout.");
        }

        private static IEnumerable<string> ContentDirectoryAssets(object result, string[] streamingPaths, List<string> issues)
        {
            foreach (var directory in Items(result, "ContentDirectoryBuildResults"))
            {
                var contentPath = WorkspacePath((string)Member(directory, "ContentDirectoryPath"));
                if (!streamingPaths.Any(root => IsWithin(root, contentPath)))
                    continue;
                if (!Directory.Exists(contentPath))
                    throw new InvalidOperationException("The local Content Directory output is missing.");
                var reportPath = WorkspacePath((string)Member(directory, "BuildReportDirectory"));
                var session = Member(directory, "BuildSessionGUID")?.ToString();
                foreach (var path in ReadContentDirectoryAssets(reportPath, session, issues))
                    yield return path;
            }
        }

        internal static IEnumerable<string> ReadContentDirectoryAssets(string directory, string session, List<string> issues)
        {
            if (!Guid.TryParseExact(session, "N", out _))
                throw new InvalidOperationException("The local Content Directory has no native build session.");
            var filename = Path.Combine(directory, session + ".buildreport");
            if (!File.Exists(filename))
                filename = Path.Combine(directory, "LastBuild.buildreport");
            var report = BuildReport.LoadReport(filename);
            if (report == null || report.summary.result != BuildResult.Succeeded ||
                !string.Equals(report.summary.buildSessionGuid.ToString(), session, StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("The local Content Directory has no matching successful native build report.");
            if (report.summary.totalErrors > 0 && !issues.Contains("content-directory-build-errors"))
                issues.Add("content-directory-build-errors");

            // Content Directory builds write source ownership in their native content layout.
            var layoutPath = Path.Combine(directory, "ContentLayout.json");
            if (!File.Exists(layoutPath))
                throw new InvalidOperationException("The local Content Directory has no native source layout.");
            var layout = JsonUtility.FromJson<ContentLayoutReceipt>(File.ReadAllText(layoutPath));
            if (layout?.SerializedFiles == null || !string.Equals(layout.BuildManifestHash,
                    report.summary.buildManifestHash.ToString(), StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("The local Content Directory layout differs from the native build report.");
            return layout.SerializedFiles.SelectMany(file => file.SourceAssets ?? Array.Empty<string>());
        }

        private static string WorkspacePath(string value)
        {
            var root = Directory.GetCurrentDirectory();
            if (string.IsNullOrWhiteSpace(value) || value.Contains("[") || value.Contains("{"))
                throw new InvalidOperationException("An Addressables output path is unresolved.");
            var path = Path.GetFullPath(value);
            if (!IsWithin(root, path) || path == root)
                throw new InvalidOperationException("Addressables output must be inside the isolated project.");
            return path;
        }

        private static bool IsWithin(string root, string path)
        {
            var relative = Path.GetRelativePath(root, path);
            return !Path.IsPathRooted(relative) && relative != ".." && !relative.StartsWith(".." + Path.DirectorySeparatorChar, StringComparison.Ordinal);
        }

        private static object Member(object target, string name)
        {
            if (target == null)
                return null;
            var type = target.GetType();
            return type.GetProperty(name, Instance)?.GetValue(target) ?? type.GetField(name, Instance)?.GetValue(target);
        }

        private static IEnumerable<object> Items(object target, string name)
        {
            return Member(target, name) is IEnumerable items ? items.Cast<object>() : Enumerable.Empty<object>();
        }
    }
}
