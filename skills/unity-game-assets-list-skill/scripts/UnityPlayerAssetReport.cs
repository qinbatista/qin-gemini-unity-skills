using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.Build.Content;
using UnityEditor.Build.Profile;
using UnityEngine;
using UnityEngine.Rendering;

namespace Qin.UnityAssets
{
    public static class UnityPlayerAssetReport
    {
        [Serializable]
        private sealed class Inventory
        {
            public string schema = "unity-player-assets/1";
            public string sizeBasis = "source-file";
            public string captureMode;
            public string editorVersion = Application.unityVersion;
            public string target;
            public string profile;
            public string capturedAt = DateTime.UtcNow.ToString("o");
            public string[] scenes;
            public string[] addressableScenes;
            public string[] sceneGuids;
            public string addressablesEvidence;
            public string addressablesDiagnostic;
            public string[] issues;
            public Asset[] assets;
        }

        [Serializable]
        private sealed class Asset
        {
            public string path;
            public string type;
            public long bytes; // Original bytes of this unique project file.
            public string[] includedBy;
            public int[] sceneIndices;
        }

        private sealed class AssetEvidence
        {
            public readonly HashSet<string> Sources = new HashSet<string>(StringComparer.Ordinal);
            public List<int> SceneIndices;
        }

        [Serializable]
        private sealed class AddressablesReceipt
        {
            public string editorVersion;
            public string target;
            public string profile;
            public string addressablesEvidence;
            public string[] localAddressables;
        }

        private static readonly HashSet<string> CompilerInputs = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            ".meta", ".cs", ".dll", ".asmdef", ".asmref", ".hlsl", ".cginc", ".rsp"
        };

        private const string LocalAddressables = "local-addressables";

        public static void Run()
        {
            var output = Environment.GetEnvironmentVariable("QIN_PLAYER_ASSETS_OUTPUT");
            if (!Application.isBatchMode || string.IsNullOrEmpty(output) || !Path.IsPathRooted(output))
                throw new InvalidOperationException("Run this exporter in Unity batch mode with an absolute output path.");

            var requestedProject = Environment.GetEnvironmentVariable("QIN_PLAYER_ASSETS_PROJECT");
            bool inProject = !string.IsNullOrEmpty(requestedProject);
            if (inProject && Path.GetRelativePath(requestedProject, Path.GetFullPath(Path.Combine(Application.dataPath, ".."))) != ".")
                throw new InvalidOperationException("Unity opened a different project from the requested export.");

            var target = EditorUserBuildSettings.activeBuildTarget;
            var profile = BuildProfile.GetActiveBuildProfile();
            var settings = new BuildSettings { target = target, group = BuildPipeline.GetBuildTargetGroup(target) };
            Dictionary<string, AssetEvidence> paths = new Dictionary<string, AssetEvidence>(StringComparer.Ordinal);
            var issues = new List<string>();
            using var usage = new BuildUsageTagSet();
            using var cache = new BuildUsageCache();

            var scenes = (profile != null ? profile.GetScenesForBuild() : EditorBuildSettings.scenes)
                .Where(scene => scene.enabled).Select(scene => scene.path).Distinct(StringComparer.Ordinal).ToArray();
            AddObjectRoots(paths, PlayerSettingAssets(), target, "player-settings");

            foreach (var path in AssetDatabase.GetAllAssetPaths())
            {
                if (!IsProjectAsset(path) || !path.Contains("/Resources/") || AssetDatabase.IsValidFolder(path))
                    continue;
                var guid = AssetDatabase.GUIDFromAssetPath(path);
                var objects = ContentBuildInterface.GetPlayerObjectIdentifiersInAsset(guid, target);
                if (objects.Length == 0)
                    continue;
                Add(paths, path, "resources");
                RecordObjects(paths, ContentBuildInterface.GetPlayerDependenciesForObjects(objects, target, null), "resources");
            }

            var streaming = Application.streamingAssetsPath;
            if (Directory.Exists(streaming))
            {
                foreach (var file in Directory.EnumerateFiles(streaming, "*", SearchOption.AllDirectories))
                {
                    var relative = Path.GetRelativePath(streaming, file).Replace('\\', '/');
                    if (!relative.Split('/').Any(part => part.StartsWith(".", StringComparison.Ordinal)) &&
                        !relative.EndsWith(".meta", StringComparison.OrdinalIgnoreCase))
                        Add(paths, "Assets/StreamingAssets/" + relative, "streaming-assets");
                }
            }

            string addressablesDiagnostic = "";
            string addressablesEvidence = inProject
                ? ReadAddressablesReceipt(target, profile != null ? profile.name : "", paths, issues)
                : AddressablesPlayerAssetReport.Collect(path => Add(paths, path, LocalAddressables), issues, out addressablesDiagnostic);
            if (inProject && issues.Contains("addressables-incomplete"))
                addressablesDiagnostic = "Export a complete isolated inventory and pass it with --addressables-receipt.";
            var localAssets = paths.Where(pair => pair.Value.Sources.Contains(LocalAddressables))
                .Select(pair => pair.Key).ToHashSet(StringComparer.Ordinal);
            var linksByFile = new Dictionary<string, Dictionary<long, string[]>>(StringComparer.Ordinal);
            var dependenciesByAddress = new Dictionary<string, ObjectIdentifier[]>(StringComparer.Ordinal);
            string[] addressableScenes = localAssets.Where(IsScene)
                .Except(scenes, StringComparer.Ordinal).OrderBy(path => path, StringComparer.Ordinal).ToArray();
            for (var i = 0; i < scenes.Length; i++)
                RecordScene(scenes[i], i, isPlayerScene: true);
            for (var i = 0; i < addressableScenes.Length; i++)
                RecordScene(addressableScenes[i], scenes.Length + i, isPlayerScene: false);

            var inventory = new Inventory
            {
                captureMode = inProject ? "in-project" : "isolated",
                target = target.ToString(),
                profile = profile != null ? profile.name : "",
                scenes = scenes,
                addressableScenes = addressableScenes,
                sceneGuids = scenes.Concat(addressableScenes)
                    .Select(path => AssetDatabase.GUIDFromAssetPath(path).ToString()).ToArray(),
                addressablesEvidence = addressablesEvidence,
                addressablesDiagnostic = addressablesDiagnostic,
                issues = issues.ToArray(),
                assets = paths.OrderBy(pair => pair.Key, StringComparer.Ordinal)
                    .Select(pair => Describe(pair.Key, pair.Value)).Where(asset => asset != null).ToArray()
            };
            File.WriteAllText(output, JsonUtility.ToJson(inventory), new UTF8Encoding(false));

            void RecordScene(string scene, int index, bool isPlayerScene)
            {
                if (AssetDatabase.LoadAssetAtPath<SceneAsset>(scene) == null)
                    throw new InvalidOperationException("Admitted scene is missing: " + scene);

                SceneDependencyInfo dependencies = ContentBuildInterface.CalculatePlayerDependenciesForScene(scene, settings, usage, cache);
                var scenePaths = dependencies.referencedObjects.Select(item => item.guid).Distinct()
                    .Select(guid => AssetDatabase.GUIDToAssetPath(guid)).Append(scene).ToHashSet(StringComparer.Ordinal);
                if (localAssets.Count > 0)
                    FollowLocalReferences(dependencies.referencedObjects, scenePaths, localAssets, target,
                        linksByFile, dependenciesByAddress);
                foreach (string path in scenePaths)
                {
                    if (isPlayerScene) Add(paths, path, "scene");

                    // Staged Addressable scenes can attribute files already admitted by the report.
                    if (!string.IsNullOrEmpty(path) && paths.TryGetValue(path, out AssetEvidence evidence))
                    {
                        evidence.SceneIndices ??= new List<int>();
                        evidence.SceneIndices.Add(index);
                    }
                }
            }
        }

        private static bool IsScene(string path) => path.EndsWith(".unity", StringComparison.OrdinalIgnoreCase);

        private static void FollowLocalReferences(
            IEnumerable<ObjectIdentifier> roots,
            HashSet<string> scenePaths,
            HashSet<string> localAssets,
            BuildTarget target,
            Dictionary<string, Dictionary<long, string[]>> linksByFile,
            Dictionary<string, ObjectIdentifier[]> dependenciesByAddress)
        {
            var pending = new Queue<ObjectIdentifier>(roots);
            var visited = new HashSet<ObjectIdentifier>();
            var visitedAddresses = new HashSet<string>(StringComparer.Ordinal);
            while (pending.Count > 0)
            {
                var source = pending.Dequeue();
                if (!visited.Add(source))
                    continue;
                string file = AssetDatabase.GUIDToAssetPath(source.guid);
                if (!IsProjectAsset(file))
                    continue;
                if (!linksByFile.TryGetValue(file, out var links))
                    linksByFile.Add(file, links = ReadAssetReferences(file));
                if (!links.TryGetValue(source.localIdentifierInFile, out var references))
                    continue;
                foreach (string address in references)
                {
                    // A scene address is a transition, separate from this scene's asset graph.
                    if (!localAssets.Contains(address) || IsScene(address) || !visitedAddresses.Add(address))
                        continue;
                    scenePaths.Add(address);
                    if (!dependenciesByAddress.TryGetValue(address, out var objects))
                    {
                        var identifiers = ContentBuildInterface.GetPlayerObjectIdentifiersInAsset(AssetDatabase.GUIDFromAssetPath(address), target);
                        var dependencies = identifiers.Length > 0
                            ? ContentBuildInterface.GetPlayerDependenciesForObjects(identifiers, target, null)
                            : Array.Empty<ObjectIdentifier>();
                        objects = identifiers.Concat(dependencies)
                            .Where(item => localAssets.Contains(AssetDatabase.GUIDToAssetPath(item.guid))).Distinct().ToArray();
                        dependenciesByAddress.Add(address, objects);
                    }
                    foreach (var item in objects)
                    {
                        string dependency = AssetDatabase.GUIDToAssetPath(item.guid);
                        if (IsScene(dependency))
                            continue;
                        scenePaths.Add(dependency);
                        pending.Enqueue(item);
                    }
                }
            }
        }

        private static Dictionary<long, string[]> ReadAssetReferences(string path)
        {
            var links = new Dictionary<long, string[]>();
            foreach (var source in SerializableReferenceOwners(path))
            {
                if (source == null || !AssetDatabase.TryGetGUIDAndLocalFileIdentifier(source, out string _, out long localId))
                    continue;
                using var serialized = new SerializedObject(source);
                using var property = serialized.GetIterator();
                var addresses = new HashSet<string>(StringComparer.Ordinal);
                const string guidField = "m_AssetGUID";
                while (property.Next(true))
                {
                    if (property.propertyType != SerializedPropertyType.String || property.name != guidField ||
                        string.IsNullOrEmpty(property.stringValue))
                        continue;
                    string prefix = property.propertyPath.Substring(0, property.propertyPath.Length - guidField.Length);
                    // AssetReference stores the GUID as a string beside its sub-object name.
                    using var subObjectName = serialized.FindProperty(prefix + "m_SubObjectName");
                    if (subObjectName?.propertyType != SerializedPropertyType.String)
                        continue;
                    string asset = AssetDatabase.GUIDToAssetPath(property.stringValue);
                    if (!string.IsNullOrEmpty(asset))
                        addresses.Add(asset);
                }
                if (addresses.Count > 0)
                    links[localId] = addresses.ToArray();
            }
            return links;
        }

        private static IEnumerable<UnityEngine.Object> SerializableReferenceOwners(string path)
        {
            if (path.EndsWith(".prefab", StringComparison.OrdinalIgnoreCase))
            {
                var root = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                return root != null ? root.GetComponentsInChildren<MonoBehaviour>(true) : Array.Empty<UnityEngine.Object>();
            }
            var type = AssetDatabase.GetMainAssetTypeAtPath(path);
            return type != null && (typeof(ScriptableObject).IsAssignableFrom(type) || path.EndsWith(".asset", StringComparison.OrdinalIgnoreCase))
                ? AssetDatabase.LoadAllAssetsAtPath(path).OfType<ScriptableObject>()
                : Array.Empty<UnityEngine.Object>();
        }

        private static string ReadAddressablesReceipt(BuildTarget target, string profile, Dictionary<string, AssetEvidence> paths, List<string> issues)
        {
            var filename = Environment.GetEnvironmentVariable("QIN_PLAYER_ASSETS_ADDRESSABLES_RECEIPT");
            if (string.IsNullOrEmpty(filename))
            {
                bool hasAddressables = AppDomain.CurrentDomain.GetAssemblies()
                    .Any(item => item.GetName().Name == "Unity.Addressables.Editor");
                if (hasAddressables && AssetDatabase.FindAssets("t:AddressableAssetSettings").Length != 0)
                    issues.Add("addressables-incomplete");
                return "";
            }

            var receipt = JsonUtility.FromJson<AddressablesReceipt>(File.ReadAllText(filename));
            if (receipt == null || receipt.target != target.ToString() || receipt.profile != profile ||
                receipt.editorVersion != Application.unityVersion ||
                receipt.addressablesEvidence is not ("packing-plan" or "staged-files"))
                throw new InvalidOperationException("Addressables evidence does not match the Unity version, target and build profile.");

            foreach (var path in receipt.localAddressables)
                Add(paths, path, LocalAddressables);
            return receipt.addressablesEvidence;
        }

        private static void AddObjectRoots(Dictionary<string, AssetEvidence> paths, UnityEngine.Object[] roots, BuildTarget target, string source)
        {
            if (roots.Length == 0)
                return;
            foreach (var root in roots)
                Add(paths, AssetDatabase.GetAssetPath(root), source);
            RecordObjects(paths, ContentBuildInterface.GetPlayerDependenciesForObjects(roots, target, null), source);
        }

        private static UnityEngine.Object[] PlayerSettingAssets()
        {
            var assets = new List<UnityEngine.Object>(PlayerSettings.GetPreloadedAssets());
            assets.Add(GraphicsSettings.defaultRenderPipeline);
            var graphics = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset").FirstOrDefault();
            if (graphics != null)
            {
                using var settings = new SerializedObject(graphics);
                foreach (var field in new[] { "m_AlwaysIncludedShaders", "m_PreloadedShaders" })
                {
                    var entries = settings.FindProperty(field);
                    if (entries == null)
                        continue;
                    for (var i = 0; i < entries.arraySize; i++)
                        assets.Add(entries.GetArrayElementAtIndex(i).objectReferenceValue);
                }
            }
            return assets.Where(asset => asset != null).Distinct().ToArray();
        }

        private static void RecordObjects(Dictionary<string, AssetEvidence> paths, IEnumerable<ObjectIdentifier> objects, string source)
        {
            foreach (var guid in objects.Select(item => item.guid).Distinct())
                Add(paths, AssetDatabase.GUIDToAssetPath(guid), source);
        }

        private static bool IsProjectAsset(string path)
        {
            if (string.IsNullOrEmpty(path) ||
                !(path.StartsWith("Assets/", StringComparison.Ordinal) || path.StartsWith("Packages/", StringComparison.Ordinal)))
                return false;

            return !path.Split('/').Any(part => part.Equals("Editor", StringComparison.OrdinalIgnoreCase) ||
                part.Equals("Editor Default Resources", StringComparison.OrdinalIgnoreCase)) &&
                !CompilerInputs.Contains(Path.GetExtension(path));
        }

        private static void Add(Dictionary<string, AssetEvidence> paths, string path, string source)
        {
            if (source != "streaming-assets" && !IsProjectAsset(path))
                return;
            if (!paths.TryGetValue(path, out AssetEvidence evidence))
            {
                evidence = new AssetEvidence();
                paths.Add(path, evidence);
            }
            evidence.Sources.Add(source);
        }

        private static Asset Describe(string path, AssetEvidence evidence)
        {
            var absolute = path;
            if (path.StartsWith("Packages/", StringComparison.Ordinal))
            {
                var package = UnityEditor.PackageManager.PackageInfo.FindForAssetPath(path);
                if (package == null || !path.StartsWith(package.assetPath + "/", StringComparison.Ordinal))
                    return null;
                absolute = Path.Combine(package.resolvedPath, path.Substring(package.assetPath.Length + 1));
            }
            var sourceFile = new FileInfo(absolute);
            if (!sourceFile.Exists)
                return null;
            return new Asset
            {
                path = path,
                type = AssetDatabase.GetMainAssetTypeAtPath(path)?.Name ?? "File",
                bytes = sourceFile.Length,
                includedBy = evidence.Sources.OrderBy(source => source, StringComparer.Ordinal).ToArray(),
                sceneIndices = evidence.SceneIndices?.ToArray() ?? Array.Empty<int>()
            };
        }
    }
}
