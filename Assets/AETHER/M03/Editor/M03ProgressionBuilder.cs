using System;
using System.IO;
using Aether.M02;
using Aether.M03;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Aether.M03.Editor
{
    /// <summary>
    /// CP13 scene builder: seven collectible Light Shards and three Ancient Lore Stones under
    /// one dedicated scene root, plus the load-time restore component. Placement anchors are
    /// hand-picked against the exploration loop (start → bridge → camp → lookout → gorge →
    /// meadow → shrine → alcove) and then settled onto the terrain with a downward raycast.
    /// Idempotent: re-running destroys and rebuilds the progression root.
    /// Batch entry: <c>-executeMethod Aether.M03.Editor.M03ProgressionBuilder.BuildCP13</c>.
    /// </summary>
    public static class M03ProgressionBuilder
    {
        private const string ScenePath = "Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";
        private const string BackupPath = "Assets/AETHER/M02/Scenes/M025.preCP13.unity";
        private const string RootName = "15 - Sanctuary progression";
        private const string MaterialFolder = "Assets/AETHER/M03/Art/Materials";

        private static readonly Color Gold = new Color(1f, 0.72f, 0.34f, 1f);
        private static readonly Color Teal = new Color(0.42f, 0.78f, 0.72f, 1f);
        private static readonly Color StoneBase = new Color(0.36f, 0.35f, 0.31f, 1f);

        private struct ShardAnchor
        {
            public string label;
            public Vector3 anchor;
            public float fallbackGroundY;
        }

        private struct LoreAnchor
        {
            public int id;
            public string title;
            public string body;
            public Vector3 anchor;
            public float fallbackGroundY;
            public float yaw;
        }

        private static readonly ShardAnchor[] Shards =
        {
            new ShardAnchor { label = "Camp trail",        anchor = new Vector3(-8.6f, -3.2f, 1.8f),   fallbackGroundY = -3.5f },
            new ShardAnchor { label = "Bridge approach",   anchor = new Vector3(2.2f, -4.2f, 21.2f),   fallbackGroundY = -4.5f },
            new ShardAnchor { label = "Woodland lookout",  anchor = new Vector3(11.2f, -1.6f, -3.4f),  fallbackGroundY = -1.8f },
            new ShardAnchor { label = "Gorge rocks",       anchor = new Vector3(-12.8f, -3.9f, -11.4f), fallbackGroundY = -4.1f },
            new ShardAnchor { label = "Meadow overlook",   anchor = new Vector3(-2.0f, -4.0f, 7.5f),   fallbackGroundY = -4.3f },
            new ShardAnchor { label = "Shrine steps",      anchor = new Vector3(-3.0f, -1.8f, -9.6f),  fallbackGroundY = -2.0f },
            new ShardAnchor { label = "Hidden alcove",     anchor = new Vector3(-11.4f, -3.1f, -2.6f), fallbackGroundY = -3.4f },
        };

        private static readonly LoreAnchor[] Lore =
        {
            new LoreAnchor
            {
                id = 0, title = "The Floating Roots",
                body = "Stone remembers what the sky forgets.\n\n" +
                       "This isle was not raised by hands, but by roots that learned to let go " +
                       "of the earth and hold only one another.\n\n" +
                       "Walk softly. The roots are still listening.",
                anchor = new Vector3(-9.4f, -3.2f, 2.4f), fallbackGroundY = -3.5f, yaw = 24f,
            },
            new LoreAnchor
            {
                id = 1, title = "Keepers of the Canopy",
                body = "Before the bridge, there were only branches.\n\n" +
                       "We taught them to meet halfway, and they have carried travellers ever since.\n\n" +
                       "Every crossing is a promise kept.",
                anchor = new Vector3(9.0f, -1.7f, -4.6f), fallbackGroundY = -1.9f, yaw = -38f,
            },
            new LoreAnchor
            {
                id = 2, title = "The Sunlit Spire",
                body = "When the last light leaves the water, the shrine gathers it.\n\n" +
                       "Seven shards, seven small dawns — bring them home and the spire " +
                       "will remember how to shine.\n\n" +
                       "Rest here. You are almost there.",
                anchor = new Vector3(-6.6f, -2.2f, -10.2f), fallbackGroundY = -2.4f, yaw = 12f,
            },
        };

        [MenuItem("AETHER/M03/Build CP13 Light Shards / Lore Stones / Save")]
        public static void BuildMenu()
        {
            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                return;
            Build();
        }

        /// <summary>Batch-mode entry: <c>-executeMethod Aether.M03.Editor.M03ProgressionBuilder.BuildCP13</c>.</summary>
        public static void BuildCP13() => Build();

        private static void Build()
        {
            EnsureBackup();
            EnsureFolder(MaterialFolder);

            Scene scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            if (!scene.IsValid()) throw new InvalidOperationException("Could not open " + ScenePath);
            if (UnityEngine.Object.FindFirstObjectByType<M02Route>() == null)
                throw new InvalidOperationException("M02Route not found in M025.");

            Material crystal = EnsureMaterial("M03_ShardCrystal", new Color(1f, 0.82f, 0.48f, 1f), Gold * 2.1f);
            Material stone = EnsureMaterial("M03_LoreStone", StoneBase, Color.black);
            Material rune = EnsureMaterial("M03_LoreRune", new Color(0.55f, 0.86f, 0.80f, 1f), Teal * 1.6f);

            GameObject existing = GameObject.Find(RootName);
            if (existing != null) UnityEngine.Object.DestroyImmediate(existing);

            var root = new GameObject(RootName);
            root.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);

            for (int i = 0; i < Shards.Length; i++) BuildShard(root.transform, i, Shards[i], crystal);
            for (int i = 0; i < Lore.Length; i++) BuildLoreStone(root.transform, Lore[i], stone, rune);

            root.AddComponent<M03ProgressionRestore>();

            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene, ScenePath))
                throw new InvalidOperationException("Saving " + ScenePath + " failed.");
            AssetDatabase.SaveAssets();

            Debug.Log("CP13 BUILD OK scene=" + ScenePath +
                      " root=" + RootName +
                      " shards=" + Shards.Length +
                      " lore=" + Lore.Length +
                      " restore=" + (root.GetComponent<M03ProgressionRestore>() != null));
        }

        // ------------------------------------------------------------------ objects

        private static void BuildShard(Transform parent, int index, ShardAnchor spec, Material crystal)
        {
            Vector3 ground = Settle(spec.anchor, spec.fallbackGroundY);
            var shardGo = new GameObject("Light Shard " + (index + 1) + " — " + spec.label);
            shardGo.transform.SetParent(parent, false);
            shardGo.transform.position = ground + Vector3.up * 0.95f;

            var visual = GameObject.CreatePrimitive(PrimitiveType.Cube);
            visual.name = "Crystal";
            UnityEngine.Object.DestroyImmediate(visual.GetComponent<Collider>());
            visual.transform.SetParent(shardGo.transform, false);
            visual.transform.localPosition = Vector3.zero;
            visual.transform.localRotation = Quaternion.Euler(0f, 0f, 45f);
            visual.transform.localScale = new Vector3(0.17f, 0.32f, 0.17f);
            var renderer = visual.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = crystal;
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            renderer.receiveShadows = false;

            var glowGo = new GameObject("Shard glow");
            glowGo.transform.SetParent(shardGo.transform, false);
            glowGo.transform.localPosition = new Vector3(0f, 0.02f, 0f);
            var glow = glowGo.AddComponent<Light>();
            glow.type = LightType.Point;
            glow.color = new Color(1f, 0.78f, 0.46f, 1f);
            glow.intensity = 1.4f;
            glow.range = 3.2f;
            glow.shadows = LightShadows.None;
            glow.renderMode = LightRenderMode.Auto;
            glow.lightmapBakeType = LightmapBakeType.Realtime;

            var shard = shardGo.AddComponent<M03LightShard>();
            var so = new SerializedObject(shard);
            SetInt(so, "shardId", index);
            SetObject(so, "visual", visual.transform);
            SetObject(so, "glow", glow);
            SetFloat(so, "pickupRadius", 1.6f);
            so.ApplyModifiedPropertiesWithoutUndo();

            if (shard.ShardId != index)
                throw new InvalidOperationException("Shard " + index + " wiring failed.");
        }

        private static void BuildLoreStone(Transform parent, LoreAnchor spec, Material stone, Material rune)
        {
            Vector3 ground = Settle(spec.anchor, spec.fallbackGroundY);

            var root = new GameObject("Ancient Lore Stone " + (spec.id + 1) + " — " + spec.title);
            root.transform.SetParent(parent, false);
            root.transform.position = ground;
            root.transform.rotation = Quaternion.Euler(0f, spec.yaw, 0f);

            var baseStone = GameObject.CreatePrimitive(PrimitiveType.Cube);
            baseStone.name = "Weathered stone";
            baseStone.transform.SetParent(root.transform, false);
            baseStone.transform.localPosition = new Vector3(0f, 0.65f, 0f);
            baseStone.transform.localScale = new Vector3(0.9f, 1.3f, 0.55f);
            baseStone.GetComponent<MeshRenderer>().sharedMaterial = stone;

            var runePlate = GameObject.CreatePrimitive(PrimitiveType.Cube);
            runePlate.name = "Glowing runes";
            UnityEngine.Object.DestroyImmediate(runePlate.GetComponent<Collider>());
            runePlate.transform.SetParent(root.transform, false);
            runePlate.transform.localPosition = new Vector3(0f, 0.78f, 0.283f);
            runePlate.transform.localScale = new Vector3(0.52f, 0.82f, 0.02f);
            var runeRenderer = runePlate.GetComponent<MeshRenderer>();
            runeRenderer.sharedMaterial = rune;
            runeRenderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;

            var stoneScript = root.AddComponent<M03LoreStone>();
            var so = new SerializedObject(stoneScript);
            SetInt(so, "loreId", spec.id);
            SetString(so, "inscriptionTitle", spec.title);
            SetString(so, "inscriptionBody", spec.body);
            SetFloat(so, "interactionRadius", 2.4f);
            so.ApplyModifiedPropertiesWithoutUndo();

            if (stoneScript.LoreId != spec.id || stoneScript.InscriptionTitle != spec.title)
                throw new InvalidOperationException("Lore stone " + spec.id + " wiring failed.");
        }

        // ------------------------------------------------------------------ placement

        private static Vector3 Settle(Vector3 anchor, float fallbackGroundY)
        {
            Vector3 origin = new Vector3(anchor.x, anchor.y + 2f, anchor.z);
            if (Physics.Raycast(origin, Vector3.down, out RaycastHit hit, 60f, ~0, QueryTriggerInteraction.Ignore))
                return new Vector3(anchor.x, hit.point.y, anchor.z);
            return new Vector3(anchor.x, fallbackGroundY, anchor.z);
        }

        // ------------------------------------------------------------------ assets

        private static void EnsureBackup()
        {
            if (File.Exists(BackupPath)) return;
            File.Copy(ScenePath, BackupPath);
            Debug.Log("CP13 backup written: " + BackupPath);
        }

        private static Material EnsureMaterial(string name, Color baseColor, Color emission)
        {
            string path = MaterialFolder + "/" + name + ".mat";
            Material material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                Shader shader = Shader.Find("Universal Render Pipeline/Lit");
                if (shader == null) shader = Shader.Find("Standard");
                if (shader == null) throw new InvalidOperationException("No lit shader available.");
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }

            if (material.HasProperty("_BaseColor")) material.SetColor("_BaseColor", baseColor);
            if (material.HasProperty("_Color")) material.SetColor("_Color", baseColor);
            if (material.HasProperty("_Smoothness")) material.SetFloat("_Smoothness", 0.78f);
            if (material.HasProperty("_Metallic")) material.SetFloat("_Metallic", 0.05f);
            if (material.HasProperty("_EmissionColor"))
            {
                material.EnableKeyword("_EMISSION");
                material.SetColor("_EmissionColor", emission);
                material.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            }
            EditorUtility.SetDirty(material);
            return material;
        }

        private static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            string parent = Path.GetDirectoryName(path)?.Replace('\\', '/');
            if (!string.IsNullOrEmpty(parent)) EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, Path.GetFileName(path));
        }

        // ------------------------------------------------------------------ serialization

        private static void SetInt(SerializedObject so, string name, int value)
        {
            SerializedProperty property = Require(so, name);
            property.intValue = value;
        }

        private static void SetFloat(SerializedObject so, string name, float value)
        {
            SerializedProperty property = Require(so, name);
            property.floatValue = value;
        }

        private static void SetString(SerializedObject so, string name, string value)
        {
            SerializedProperty property = Require(so, name);
            property.stringValue = value;
        }

        private static void SetObject(SerializedObject so, string name, UnityEngine.Object value)
        {
            SerializedProperty property = Require(so, name);
            property.objectReferenceValue = value;
        }

        private static SerializedProperty Require(SerializedObject so, string name)
        {
            SerializedProperty property = so.FindProperty(name);
            if (property == null) throw new InvalidOperationException("Missing serialized field: " + name);
            return property;
        }
    }
}
