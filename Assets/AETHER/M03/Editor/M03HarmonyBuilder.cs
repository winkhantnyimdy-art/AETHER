using System;
using System.IO;
using Aether.M03;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Aether.M03.Editor
{
    /// <summary>
    /// CP14 scene builder: refreshes the procedural harmony chord, HUD badge, flow cards and
    /// progression root, then installs the <see cref="M03SanctuaryHarmony"/> finale component
    /// under the sanctuary progression root and wires its scene references.
    /// Idempotent: re-running reuses the existing "Sanctuary harmony" child.
    /// Batch entry: <c>-executeMethod Aether.M03.Editor.M03HarmonyBuilder.BuildCP14</c>.
    /// </summary>
    public static class M03HarmonyBuilder
    {
        private const string ScenePath = "Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";
        private const string BackupPath = "Assets/AETHER/M02/Scenes/M025.preCP14.unity";
        private const string RootName = "15 - Sanctuary progression";
        private const string HarmonyName = "Sanctuary harmony";
        private const string BeaconName = "Shrine beacon";

        [MenuItem("AETHER/M03/Build CP14 Sanctuary Harmony Finale")]
        public static void BuildMenu()
        {
            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                return;
            Build();
        }

        /// <summary>Batch-mode entry: <c>-executeMethod Aether.M03.Editor.M03HarmonyBuilder.BuildCP14</c>.</summary>
        public static void BuildCP14() => Build();

        private static void Build()
        {
            EnsureBackup();

            // Sub-builders are idempotent and each opens/saves the scene itself. Order matters:
            // the progression builder recreates the root that later hosts the harmony component.
            M03AudioBuilder.BuildCP07();
            M03HUDBuilder.BuildCP06();
            M03GameFlowBuilder.BuildCP08();
            M03ProgressionBuilder.BuildCP13();

            Scene scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            if (!scene.IsValid()) throw new InvalidOperationException("Could not open " + ScenePath);

            GameObject root = GameObject.Find(RootName);
            if (root == null) throw new InvalidOperationException(RootName + " not found in M025.");

            GameObject beacon = GameObject.Find(BeaconName);
            if (beacon == null) throw new InvalidOperationException(BeaconName + " not found in M025.");

            var audio = UnityEngine.Object.FindFirstObjectByType<M03AudioManager>();
            var hud = UnityEngine.Object.FindFirstObjectByType<M03ExplorationHUD>();
            var flow = UnityEngine.Object.FindFirstObjectByType<M03GameFlowUI>();
            if (audio == null) throw new InvalidOperationException("M03AudioManager not found in M025.");
            if (hud == null) throw new InvalidOperationException("M03ExplorationHUD not found in M025.");
            if (flow == null) throw new InvalidOperationException("M03GameFlowUI not found in M025.");

            Transform existing = root.transform.Find(HarmonyName);
            GameObject host = existing != null ? existing.gameObject : new GameObject(HarmonyName);
            host.transform.SetParent(root.transform, false);
            host.transform.localPosition = Vector3.zero;

            M03SanctuaryHarmony harmony = host.GetComponent<M03SanctuaryHarmony>();
            if (harmony == null) harmony = host.AddComponent<M03SanctuaryHarmony>();

            var so = new SerializedObject(harmony);
            Assign(so, "beacon", beacon.transform);
            Assign(so, "audioManager", audio);
            Assign(so, "hud", hud);
            Assign(so, "flow", flow);
            so.ApplyModifiedPropertiesWithoutUndo();

            if (!harmony.HasCompleteWiring)
                throw new InvalidOperationException("CP14 harmony wiring incomplete.");

            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene, ScenePath))
                throw new InvalidOperationException("Saving " + ScenePath + " failed.");
            AssetDatabase.SaveAssets();

            Debug.Log("CP14 BUILD OK scene=" + ScenePath +
                      " root=" + RootName + "/" + HarmonyName +
                      " wiring=" + harmony.HasCompleteWiring);
        }

        // ------------------------------------------------------------------ helpers

        private static void EnsureBackup()
        {
            if (File.Exists(BackupPath)) return;
            File.Copy(ScenePath, BackupPath);
            Debug.Log("CP14 backup written: " + BackupPath);
        }

        private static void Assign(SerializedObject so, string propertyName, UnityEngine.Object value)
        {
            SerializedProperty property = so.FindProperty(propertyName);
            if (property == null) throw new InvalidOperationException("Missing serialized field: " + propertyName);
            property.objectReferenceValue = value;
        }
    }
}
