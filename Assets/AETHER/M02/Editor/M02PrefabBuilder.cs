using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace Aether.M02.Editor
{
    /// <summary>
    /// Explicit, repeatable M02 material/remap/prefab generation after model import.
    /// Only outputs bearing this generator's ownership marker may be overwritten.
    /// </summary>
    public static class M02PrefabBuilder
    {
        private const string ModelsRoot = "Assets/AETHER/M02/Models";
        private const string MaterialsRoot = "Assets/AETHER/M02/Materials/Generated";
        private const string PrefabsRoot = "Assets/AETHER/M02/Prefabs";
        private const string ManifestPath = "Assets/AETHER/M02/Import/unity-manifest.json";
        private const string Owner = "AETHER.M02.Generated.v1:";
        private const int ExpectedAssetCount = 57;

        // Populated by JsonUtility, rather than C# assignments.
#pragma warning disable CS0649
        [Serializable]
        private sealed class ManifestMaterial
        {
            public string name;
            public float r, g, b, er, eg, eb, es;
        }

        [Serializable]
        private sealed class ManifestAssetSpec
        {
            public string name, kind;
            public float[] size;
            public int tris;
            public ManifestMaterial[] materials;
        }

        [Serializable]
        private sealed class Manifest { public ManifestAssetSpec[] assets; }
#pragma warning restore CS0649

        private static readonly StaticEditorFlags EnvironmentStatic =
            StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccluderStatic |
            StaticEditorFlags.OccludeeStatic | StaticEditorFlags.ContributeGI |
            StaticEditorFlags.ReflectionProbeStatic;

        [MenuItem("AETHER/M02/Build prefabs from models (rebuild ok)")]
        public static void BuildAllAndValidate()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Build M02 prefabs outside Play mode.");

            Manifest manifest = ReadManifest();
            Shader lit = Shader.Find("Universal Render Pipeline/Lit");
            if (lit == null) throw new InvalidOperationException("URP Lit shader unavailable.");

            // Fail on missing/extra models and unowned output paths BEFORE writing
            // materials or prefabs. A partial import must never report 57/57 success.
            Preflight(manifest);
            EnsureFolder(MaterialsRoot);
            EnsureFolder(PrefabsRoot);

            int pass = 0;
            foreach (ManifestAssetSpec spec in manifest.assets)
            {
                string modelPath = ModelPath(spec);
                // Also applies the scoped preprocessing settings to older imports.
                AssetDatabase.ImportAsset(modelPath,
                    ImportAssetOptions.ForceUpdate | ImportAssetOptions.ForceSynchronousImport);
                var importer = AssetImporter.GetAtPath(modelPath) as ModelImporter;
                if (importer == null) throw new InvalidOperationException("Not a model: " + modelPath);

                var sources = SourceMaterials(modelPath, importer);
                var specsByName = new Dictionary<string, ManifestMaterial>(StringComparer.Ordinal);
                foreach (ManifestMaterial materialSpec in spec.materials)
                    specsByName.Add(materialSpec.name, materialSpec);
                foreach (var source in sources)
                    if (!specsByName.ContainsKey(source.Key))
                        throw new InvalidOperationException($"{spec.name}: unknown source material '{source.Key}'.");

                var materials = new Dictionary<string, Material>(StringComparer.Ordinal);
                foreach (ManifestMaterial materialSpec in spec.materials)
                    materials.Add(materialSpec.name, CreateOrUpdateMaterial(spec, materialSpec, lit));

                var existingMap = importer.GetExternalObjectMap();
                bool changed = false;
                foreach (var source in sources)
                {
                    Material target = materials[source.Key];
                    if (existingMap.TryGetValue(source.Value, out Object previous) && previous == target)
                        continue;
                    if (previous != null)
                        throw new InvalidOperationException($"{modelPath}: refusing to replace unrelated remap '{source.Key}'.");
                    importer.AddRemap(source.Value, target);
                    changed = true;
                }
                if (changed)
                {
                    AssetDatabase.WriteImportSettingsIfDirty(modelPath);
                    AssetDatabase.ImportAsset(modelPath,
                        ImportAssetOptions.ForceUpdate | ImportAssetOptions.ForceSynchronousImport);
                }

                // Reacquire after reimport: previous model/subasset objects may be stale.
                var model = AssetDatabase.LoadAssetAtPath<GameObject>(modelPath);
                if (model == null) throw new InvalidOperationException("Cannot load model: " + modelPath);
                ValidateMaterials(model, materials);
                BuildPrefab(spec, model);
                pass++;
            }

            if (pass != ExpectedAssetCount)
                throw new InvalidOperationException($"M02 built only {pass}/{ExpectedAssetCount} prefabs.");
            Debug.Log($"M02 prefabs: {pass}/{ExpectedAssetCount} validated; source files unchanged.");
        }

        private static Manifest ReadManifest()
        {
            var text = AssetDatabase.LoadAssetAtPath<TextAsset>(ManifestPath);
            if (text == null) throw new InvalidOperationException("Missing imported manifest: " + ManifestPath);
            Manifest manifest = JsonUtility.FromJson<Manifest>(text.text);
            if (manifest?.assets == null || manifest.assets.Length != ExpectedAssetCount)
                throw new InvalidOperationException($"M02 manifest must contain exactly {ExpectedAssetCount} assets.");

            var names = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var outputPaths = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (ManifestAssetSpec spec in manifest.assets)
            {
                if (spec == null || string.IsNullOrWhiteSpace(spec.name) ||
                    Sanitize(spec.name) != spec.name || !names.Add(spec.name))
                    throw new InvalidOperationException("Invalid or duplicate M02 asset name.");
                if (spec.size == null || spec.size.Length != 3 ||
                    !Positive(spec.size[0]) || !Positive(spec.size[1]) || !Positive(spec.size[2]))
                    throw new InvalidOperationException(spec.name + ": invalid dimensions.");
                if (spec.kind != "terrain" && spec.kind != "prop" && spec.kind != "tree" && spec.kind != "decor")
                    throw new InvalidOperationException(spec.name + ": unsupported kind " + spec.kind);
                if (spec.materials == null || spec.materials.Length == 0)
                    throw new InvalidOperationException(spec.name + ": no material specifications.");

                var materialNames = new HashSet<string>(StringComparer.Ordinal);
                foreach (ManifestMaterial material in spec.materials)
                {
                    if (material == null || string.IsNullOrWhiteSpace(material.name) ||
                        !materialNames.Add(material.name) || !outputPaths.Add(MaterialPath(spec, material)))
                        throw new InvalidOperationException(spec.name + ": duplicate or invalid material name/path.");
                    foreach (float value in new[] { material.r, material.g, material.b,
                        material.er, material.eg, material.eb, material.es })
                        if (float.IsNaN(value) || float.IsInfinity(value) || value < 0f)
                            throw new InvalidOperationException(spec.name + ": invalid material color/intensity.");
                }
            }
            return manifest;
        }

        private static void Preflight(Manifest manifest)
        {
            var expected = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (ManifestAssetSpec spec in manifest.assets) expected.Add(ModelPath(spec));
            string[] modelGuids = AssetDatabase.FindAssets("t:Model", new[] { ModelsRoot });
            if (modelGuids.Length != ExpectedAssetCount)
                throw new InvalidOperationException($"Expected {ExpectedAssetCount} imported M02 models, found {modelGuids.Length}.");
            foreach (string guid in modelGuids)
                if (!expected.Contains(AssetDatabase.GUIDToAssetPath(guid)))
                    throw new InvalidOperationException("Unexpected M02 model: " + AssetDatabase.GUIDToAssetPath(guid));

            foreach (ManifestAssetSpec spec in manifest.assets)
            {
                string path = ModelPath(spec);
                if (AssetDatabase.LoadAssetAtPath<GameObject>(path) == null)
                    throw new InvalidOperationException("Missing model: " + path);
                AssertOwnedOrAbsent(PrefabPath(spec), Owner + "prefab:" + spec.name, typeof(GameObject));
                foreach (ManifestMaterial material in spec.materials)
                    AssertOwnedOrAbsent(MaterialPath(spec, material), MaterialOwner(spec, material), typeof(Material));

                var importer = AssetImporter.GetAtPath(path) as ModelImporter;
                if (importer == null) throw new InvalidOperationException("Invalid model importer: " + path);
                foreach (var pair in importer.GetExternalObjectMap())
                {
                    if (pair.Key.type != typeof(Material) || pair.Value == null) continue;
                    ManifestMaterial match = Array.Find(spec.materials, m => m.name == pair.Key.name);
                    if (match == null || AssetDatabase.GetAssetPath(pair.Value) != MaterialPath(spec, match))
                        throw new InvalidOperationException(path + ": existing unrelated material remap: " + pair.Key.name);
                }
            }
        }

        private static Dictionary<string, AssetImporter.SourceAssetIdentifier> SourceMaterials(
            string modelPath, ModelImporter importer)
        {
            // ModelImporter.sourceMaterials is INTERNAL in Unity 6000.0. Use the
            // public embedded subassets plus remap keys (needed on subsequent runs).
            var result = new Dictionary<string, AssetImporter.SourceAssetIdentifier>(StringComparer.Ordinal);
            foreach (Object asset in AssetDatabase.LoadAllAssetsAtPath(modelPath))
                if (asset is Material)
                    result[asset.name] = new AssetImporter.SourceAssetIdentifier(typeof(Material), asset.name);
            foreach (var pair in importer.GetExternalObjectMap())
                if (pair.Key.type == typeof(Material)) result[pair.Key.name] = pair.Key;
            if (result.Count == 0) throw new InvalidOperationException("No source material identifiers: " + modelPath);
            return result;
        }

        private static Material CreateOrUpdateMaterial(ManifestAssetSpec asset, ManifestMaterial spec, Shader lit)
        {
            string path = MaterialPath(asset, spec);
            string owner = MaterialOwner(asset, spec);
            AssertOwnedOrAbsent(path, owner, typeof(Material));
            Material material = AssetDatabase.LoadAssetAtPath<Material>(path);
            var authored = new Material(lit) { name = Path.GetFileNameWithoutExtension(path) };
            try
            {
                // Blender node values are LINEAR. Ordinary shader Color properties
                // serialize sRGB, whereas URP's HDR emission stores linear radiance.
                Color baseLinear = new Color(spec.r, spec.g, spec.b, 1f);
                authored.SetColor("_BaseColor", baseLinear.gamma);
                authored.SetColor("_Color", baseLinear.gamma); // URP's legacy/meta alias
                string lower = spec.name.ToLowerInvariant();
                authored.SetFloat("_Smoothness",
                    lower.Contains("gold") || lower.Contains("brass") || lower.Contains("metal") ? 0.45f : 0.15f);
                authored.SetFloat("_Metallic", 0f);
                Color emission = new Color(spec.er * spec.es, spec.eg * spec.es, spec.eb * spec.es, 1f);
                authored.SetColor("_EmissionColor", emission);
                bool emissive = spec.es > 0f && emission.maxColorComponent > 0f;
                if (emissive) authored.EnableKeyword("_EMISSION");
                else authored.DisableKeyword("_EMISSION");
                authored.globalIlluminationFlags = emissive
                    ? MaterialGlobalIlluminationFlags.BakedEmissive
                    : MaterialGlobalIlluminationFlags.EmissiveIsBlack;
                if (material == null)
                {
                    material = authored;
                    AssetDatabase.CreateAsset(material, path);
                    authored = null; // AssetDatabase now owns this object.
                }
                else
                {
                    material.shader = lit;
                    material.CopyPropertiesFromMaterial(authored);
                    material.name = authored.name;
                    EditorUtility.SetDirty(material);
                    AssetDatabase.SaveAssetIfDirty(material);
                }
                MarkOwned(path, owner);
                return material;
            }
            finally
            {
                if (authored != null) Object.DestroyImmediate(authored);
            }
        }

        private static void ValidateMaterials(GameObject model, Dictionary<string, Material> materials)
        {
            var expected = new HashSet<Material>(materials.Values);
            foreach (Renderer renderer in model.GetComponentsInChildren<Renderer>(true))
                foreach (Material material in renderer.sharedMaterials)
                    if (material == null || !expected.Contains(material))
                        throw new InvalidOperationException($"{model.name}/{renderer.name}: unresolved material remap.");
        }

        private static void BuildPrefab(ManifestAssetSpec spec, GameObject model)
        {
            Scene preview = EditorSceneManager.NewPreviewScene();
            try
            {
                // A fresh identity wrapper keeps FBX axis/unit transforms on Visual
                // while giving the prefab metre-sized, upright collision proxies.
                var root = new GameObject(spec.name);
                SceneManager.MoveGameObjectToScene(root, preview);
                var visual = (GameObject)PrefabUtility.InstantiatePrefab(model, preview);
                PrefabUtility.UnpackPrefabInstance(visual, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
                visual.name = "Visual";
                visual.transform.SetParent(root.transform, false);

                Bounds bounds = RenderedBounds(root);
                Vector3 expected = new Vector3(spec.size[0], spec.size[2], spec.size[1]);
                for (int axis = 0; axis < 3; axis++)
                    if (Mathf.Abs(bounds.size[axis] - expected[axis]) > Mathf.Max(0.02f, expected[axis] * 0.02f))
                        throw new InvalidOperationException($"{spec.name}: size {bounds.size:F3} != expected {expected:F3}.");
                if (root.GetComponentsInChildren<Collider>(true).Length != 0 ||
                    root.GetComponentsInChildren<Rigidbody>(true).Length != 0)
                    throw new InvalidOperationException(spec.name + ": source model unexpectedly contains physics components.");
                foreach (MeshFilter filter in root.GetComponentsInChildren<MeshFilter>(true))
                    if (filter.sharedMesh == null || !filter.sharedMesh.HasVertexAttribute(VertexAttribute.Normal))
                        throw new InvalidOperationException(spec.name + ": missing mesh or imported normals.");

                AddColliders(root, spec, bounds);
                foreach (Transform transform in root.GetComponentsInChildren<Transform>(true))
                {
                    transform.gameObject.hideFlags = HideFlags.None;
                    GameObjectUtility.SetStaticEditorFlags(transform.gameObject, EnvironmentStatic);
                    foreach (Component component in transform.GetComponents<Component>())
                        if (component != null) component.hideFlags = HideFlags.None;
                }

                string path = PrefabPath(spec);
                string owner = Owner + "prefab:" + spec.name;
                AssertOwnedOrAbsent(path, owner, typeof(GameObject));
                GameObject saved = PrefabUtility.SaveAsPrefabAsset(root, path, out bool success);
                if (!success || saved == null) throw new InvalidOperationException("Prefab save failed: " + path);
                MarkOwned(path, owner);
                foreach (Transform transform in saved.GetComponentsInChildren<Transform>(true))
                {
                    if ((transform.gameObject.hideFlags & HideFlags.HideAndDontSave) != 0)
                        throw new InvalidOperationException(path + ": serialized hidden/unsaved object.");
                    foreach (Component component in transform.GetComponents<Component>())
                        if (component != null && (component.hideFlags & HideFlags.HideAndDontSave) != 0)
                            throw new InvalidOperationException(path + ": serialized hidden/unsaved component.");
                }
                Debug.Log($"M02 prefab OK: {spec.name} kind={spec.kind} tris={spec.tris} size={bounds.size:F3}");
            }
            finally
            {
                EditorSceneManager.ClosePreviewScene(preview);
            }
        }

        private static Bounds RenderedBounds(GameObject root)
        {
            Renderer[] renderers = root.GetComponentsInChildren<Renderer>(true);
            if (renderers.Length == 0) throw new InvalidOperationException(root.name + ": no renderers.");
            Bounds bounds = renderers[0].bounds;
            for (int i = 1; i < renderers.Length; i++) bounds.Encapsulate(renderers[i].bounds);
            for (int axis = 0; axis < 3; axis++)
                if (!Positive(bounds.size[axis])) throw new InvalidOperationException(root.name + ": invalid rendered bounds.");
            return bounds;
        }

        private static void AddColliders(GameObject root, ManifestAssetSpec spec, Bounds bounds)
        {
            if (spec.kind == "decor") return; // Foliage/path dressing/vistas stay walk-through.
            if (spec.kind == "tree")
            {
                // Export trunkRadius raycasts used world (0,0), not each tree's
                // centre. Do not trust those values or use the canopy as a blocker.
                float radius, height;
                switch (spec.name)
                {
                    case "AE_FOR_Pine_A_Tall": radius = 0.30f; height = 4.8f; break;
                    case "AE_FOR_Pine_B_Wide": radius = 0.26f; height = 3.9f; break;
                    case "AE_FOR_Pine_C_Young": radius = 0.18f; height = 2.7f; break;
                    case "AE_FOR_Sapling": radius = 0.12f; height = 1.2f; break;
                    case "AE_FOR_AncientTwistedTree": radius = 0.55f; height = 3.4f; break;
                    default: throw new InvalidOperationException("Missing tree proxy recipe: " + spec.name);
                }
                var capsule = root.AddComponent<CapsuleCollider>();
                capsule.direction = 1;
                capsule.radius = radius;
                capsule.height = height;
                capsule.center = new Vector3(bounds.center.x, bounds.min.y + height * 0.5f, bounds.center.z);
                return;
            }

            bool detailed = spec.kind == "terrain" || spec.name.StartsWith("AE_TRN_", StringComparison.Ordinal) ||
                spec.name.Contains("Bridge") || spec.name.Contains("RockLedge") || spec.name.Contains("StoneSteps") ||
                spec.name.Contains("Lookout") || spec.name.Contains("StoneArch");
            if (detailed)
            {
                // Non-convex STATIC meshes preserve the arch doorway, hollow
                // lookout, bridge deck/rails, steps and irregular ground surfaces.
                int count = 0;
                foreach (MeshFilter filter in root.GetComponentsInChildren<MeshFilter>(true))
                {
                    var collider = filter.gameObject.AddComponent<MeshCollider>();
                    collider.convex = false;
                    collider.sharedMesh = filter.sharedMesh;
                    count++;
                }
                if (count == 0) throw new InvalidOperationException(spec.name + ": no collision meshes.");
                return;
            }

            if (spec.name.Contains("FallenLog") || spec.name.Contains("FallenMossyLog"))
            {
                var capsule = root.AddComponent<CapsuleCollider>();
                capsule.direction = 0; // Exported logs lie along X.
                capsule.center = bounds.center;
                capsule.radius = Mathf.Min(bounds.size.y, bounds.size.z) * 0.45f;
                capsule.height = bounds.size.x;
            }
            else
            {
                // Ordinary static props use a cheap, bounds-fitted proxy.
                var box = root.AddComponent<BoxCollider>();
                box.center = bounds.center;
                box.size = bounds.size;
            }
        }

        private static void AssertOwnedOrAbsent(string path, string owner, Type type)
        {
            Object existing = AssetDatabase.LoadMainAssetAtPath(path);
            if (existing == null && !File.Exists(FullPath(path)) && !File.Exists(FullPath(path) + ".meta") &&
                !Directory.Exists(FullPath(path))) return;
            var importer = AssetImporter.GetAtPath(path);
            if (existing == null || !type.IsInstanceOfType(existing) || importer == null || importer.userData != owner)
                throw new InvalidOperationException("Refusing to overwrite unowned output: " + path);
        }

        private static void MarkOwned(string path, string owner)
        {
            AssetImporter importer = AssetImporter.GetAtPath(path);
            if (importer == null) throw new InvalidOperationException("Cannot mark generated asset: " + path);
            importer.userData = owner;
            AssetDatabase.WriteImportSettingsIfDirty(path);
        }

        private static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            string parent = Path.GetDirectoryName(path).Replace('\\', '/');
            EnsureFolder(parent);
            if (Directory.Exists(FullPath(path)))
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            else if (string.IsNullOrEmpty(AssetDatabase.CreateFolder(parent, Path.GetFileName(path))))
                throw new InvalidOperationException("Cannot create output folder: " + path);
            if (!AssetDatabase.IsValidFolder(path)) throw new InvalidOperationException("Invalid output folder: " + path);
        }

        private static string Sanitize(string name)
        {
            var chars = name.ToCharArray();
            for (int i = 0; i < chars.Length; i++)
                if (!char.IsLetterOrDigit(chars[i]) && chars[i] != ' ' && chars[i] != '-' && chars[i] != '_')
                    chars[i] = '_';
            return new string(chars);
        }

        private static bool Positive(float value) => value > 0f && !float.IsInfinity(value);
        private static string ModelPath(ManifestAssetSpec spec) => ModelsRoot + "/" + spec.name + ".fbx";
        private static string PrefabPath(ManifestAssetSpec spec) => PrefabsRoot + "/" + spec.name + ".prefab";
        private static string MaterialPath(ManifestAssetSpec asset, ManifestMaterial material) =>
            MaterialsRoot + "/" + Sanitize(asset.name + " - " + material.name) + ".mat";
        private static string MaterialOwner(ManifestAssetSpec asset, ManifestMaterial material) =>
            Owner + "material:" + asset.name + ":" + material.name;
        private static string FullPath(string assetRelative) =>
            Path.GetFullPath(Path.Combine(Application.dataPath, "..", assetRelative));
    }
}
