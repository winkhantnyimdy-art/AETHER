using System;
using System.IO;
using Aether.M01;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Aether.M03.Editor
{
    /// <summary>Checkpoint 15 (final polish, cleanup &amp; release build).
    /// Creates the M025.preCP15 rollback backup BEFORE any scene edit, removes the legacy M01
    /// stand-in primitives from the playable player, saves the scene, and prunes the stale
    /// CP06-CP14 rollback backups together with their .meta files. Idempotent.</summary>
    public static class M03CP15Finalizer
    {
        private const string ScenePath = "Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";
        private const string BackupPath = "Assets/AETHER/M02/Scenes/M025.preCP15.unity";
        private const string PlayerName = "Explorer - M02 placeholder";
        private const string VisualName = "YoungExplorer";
        private const string LogPath = "Logs/CP15/finalize.log";

        private static readonly string[] StaleBackups =
        {
            "M025.preCP06.unity", "M025.preCP07.unity", "M025.preCP08.unity", "M025.preCP09.unity",
            "M025.preCP10.unity", "M025.preCP11.unity", "M025.preCP12.unity", "M025.preCP13.unity",
            "M025.preCP14.unity",
        };

        [MenuItem("AETHER/M03/CP15 Final Polish & Cleanup")]
        public static void Run()
        {
            Directory.CreateDirectory("Logs/CP15");
            Log("=== CP15 final polish start ===");
            try
            {
                EnsureBackup();
                StripAndSave();
                PruneStaleBackups();
                Log("=== CP15 final polish done OK ===");
            }
            catch (Exception ex)
            {
                Log("FAILED: " + ex);
                throw;
            }
        }

        /// <summary>Copies the scene to M025.preCP15.unity (AssetDatabase creates the .meta)
        /// before the scene is opened or modified.</summary>
        private static void EnsureBackup()
        {
            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(BackupPath) != null)
            {
                Log("BACKUP already present: " + BackupPath);
                return;
            }
            if (!AssetDatabase.CopyAsset(ScenePath, BackupPath))
                throw new InvalidOperationException("Failed to copy rollback backup " + ScenePath + " -> " + BackupPath);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Log("BACKUP created: " + BackupPath + " (meta=" + (File.Exists(BackupPath + ".meta") ? "yes" : "pending") + ")");
        }

        private static void StripAndSave()
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.path != ScenePath) throw new InvalidOperationException("Wrong scene open: " + scene.path);

            GameObject player = GameObject.Find(PlayerName);
            if (player == null) throw new InvalidOperationException("Player '" + PlayerName + "' not found");

            int removed = M03CharacterImporter.StripPlaceholderVisuals(player);

            Transform visual = player.transform.Find(VisualName);
            if (visual == null)
                throw new InvalidOperationException("Young Explorer visual '" + VisualName + "' missing; refusing to ship an invisible player");
            int skinned = visual.GetComponentsInChildren<SkinnedMeshRenderer>(true).Length;
            int skinnedTriangles = 0;
            foreach (SkinnedMeshRenderer renderer in visual.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                if (renderer.sharedMesh != null)
                    for (int i = 0; i < renderer.sharedMesh.subMeshCount; i++)
                        skinnedTriangles += (int)renderer.sharedMesh.GetIndexCount(i) / 3;

            int meshFiltersOutsideRig = 0;
            foreach (MeshFilter filter in player.GetComponentsInChildren<MeshFilter>(true))
                if (!filter.transform.IsChildOf(visual)) meshFiltersOutsideRig++;
            int renderersOutsideRig = 0;
            foreach (Renderer renderer in player.GetComponentsInChildren<Renderer>(true))
                if (!renderer.transform.IsChildOf(visual)) renderersOutsideRig++;

            Log($"PLAYER children={player.transform.childCount} placeholdersRemoved={removed}"
                + $" visual={visual.name} skinnedRenderers={skinned} skinnedTriangles={skinnedTriangles}"
                + $" meshFiltersOutsideRig={meshFiltersOutsideRig} renderersOutsideRig={renderersOutsideRig}"
                + $" controller={player.GetComponent<CharacterController>() != null}"
                + $" input={player.GetComponent<M01Input>() != null}"
                + $" motor={player.GetComponent<M01PlayerController>() != null}");
            foreach (Transform child in player.transform) Log("PLAYER child: " + child.name);

            if (meshFiltersOutsideRig != 0 || renderersOutsideRig != 0)
                throw new InvalidOperationException(
                    $"Placeholder geometry still present (meshFiltersOutsideRig={meshFiltersOutsideRig}, renderersOutsideRig={renderersOutsideRig})");

            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene)) throw new IOException("Scene save failed: " + ScenePath);
            AssetDatabase.SaveAssets();
            Log("SCENE saved: " + ScenePath);
        }

        /// <summary>Deletes CP06-CP14 rollback scenes. AssetDatabase.DeleteAsset removes the
        /// matching .meta; any orphan meta left by an older manual delete is removed too.</summary>
        private static void PruneStaleBackups()
        {
            string dir = Path.GetDirectoryName(ScenePath)?.Replace('\\', '/') ?? "Assets/AETHER/M02/Scenes";
            foreach (string name in StaleBackups)
            {
                string path = dir + "/" + name;
                string meta = path + ".meta";
                bool existed = File.Exists(path) || File.Exists(meta);
                if (!existed) { Log("PRUNE already absent: " + path); continue; }
                if (!AssetDatabase.DeleteAsset(path))
                {
                    if (File.Exists(path)) File.Delete(path);
                    if (File.Exists(meta)) File.Delete(meta);
                }
                Log("PRUNE deleted: " + path + " remaining=" + (File.Exists(path) ? "yes" : "no")
                    + " orphanMeta=" + (File.Exists(meta) ? "yes" : "no"));
            }
            AssetDatabase.Refresh();
            bool backupPresent = File.Exists(BackupPath);
            bool backupMeta = File.Exists(BackupPath + ".meta");
            Log("PRUNE kept: " + BackupPath + " scene=" + (backupPresent ? "yes" : "no")
                + " meta=" + (backupMeta ? "yes" : "no"));
            if (!backupPresent) throw new InvalidOperationException("CP15 rollback backup missing after prune");
        }

        private static void Log(string text)
        {
            Debug.Log("[CP15] " + text);
            Directory.CreateDirectory("Logs/CP15");
            File.AppendAllText(LogPath, DateTime.UtcNow.ToString("O") + " " + text + Environment.NewLine);
        }
    }
}
