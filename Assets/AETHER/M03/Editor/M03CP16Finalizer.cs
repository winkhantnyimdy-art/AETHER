using System;
using System.IO;
using Aether.M01;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Aether.M03.Editor
{
    /// <summary>Checkpoint 16 (forward-walk hotfix). Writes the M025.preCP16 rollback backup
    /// BEFORE any scene edit, then applies the +180° Y correction to the imported Young
    /// Explorer visual so the rig faces the movement vector (+Z of the player root) instead of
    /// walking backwards. The player ROOT keeps the controller's yaw convention
    /// (M01PlayerController.LateUpdate-free Update writes transform.rotation from
    /// atan2(dir.x, dir.z)); only the visual child is corrected, so no runtime code overwrites
    /// it. Idempotent: re-running converges on the same local rotation.</summary>
    public static class M03CP16Finalizer
    {
        private const string ScenePath = "Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";
        private const string BackupPath = "Assets/AETHER/M02/Scenes/M025.preCP16.unity";
        private const string PlayerName = "Explorer - M02 placeholder";
        private const string VisualName = "YoungExplorer";
        private const string LogPath = "Logs/CP16/finalize.log";

        /// <summary>Y rotation applied to the visual child. The FBX rig is authored facing -Z,
        /// while the controller points the player root along the movement vector (+Z).</summary>
        private const float ForwardYaw = 180f;

        [MenuItem("AETHER/M03/CP16 Forward-Facing Hotfix")]
        public static void Run()
        {
            Directory.CreateDirectory("Logs/CP16");
            Log("=== CP16 forward-facing hotfix start ===");
            try
            {
                EnsureBackup();
                ApplyOrientation();
                Log("=== CP16 forward-facing hotfix done OK ===");
            }
            catch (Exception ex)
            {
                Log("FAILED: " + ex);
                throw;
            }
        }

        /// <summary>Copies the scene to M025.preCP16.unity (AssetDatabase creates the .meta)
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

        private static void ApplyOrientation()
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.path != ScenePath) throw new InvalidOperationException("Wrong scene open: " + scene.path);

            GameObject player = GameObject.Find(PlayerName);
            if (player == null) throw new InvalidOperationException("Player '" + PlayerName + "' not found");
            Transform visual = player.transform.Find(VisualName);
            if (visual == null)
                throw new InvalidOperationException("Young Explorer visual '" + VisualName + "' missing");

            Quaternion before = visual.localRotation;
            Quaternion target = Quaternion.Euler(0f, ForwardYaw, 0f);
            visual.localRotation = target;

            // The player root must keep the controller convention: it carries the movement yaw.
            float rootYaw = player.transform.eulerAngles.y;
            Log($"ORIENT before={before.eulerAngles} after={visual.localRotation.eulerAngles} " +
                $"rootYaw={rootYaw:F1} localPos={visual.localPosition:F3}");

            if (!Mathf.Approximately(Quaternion.Angle(visual.localRotation, target), 0f))
                throw new InvalidOperationException("Visual rotation did not apply: " + visual.localRotation.eulerAngles);

            // The corrected child must still sit at the capsule bottom, under the root.
            var cc = player.GetComponent<CharacterController>();
            float feetY = cc != null ? cc.center.y - cc.height * 0.5f : 0f;
            if (cc == null) throw new InvalidOperationException("CharacterController missing on player");
            if (Mathf.Abs(visual.localPosition.y - feetY) > 0.01f)
                throw new InvalidOperationException(
                    $"Visual feet local y {visual.localPosition.y:F3} != capsule bottom {feetY:F3}");

            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene)) throw new IOException("Scene save failed: " + ScenePath);
            AssetDatabase.SaveAssets();
            Log("SCENE saved: " + ScenePath);
        }

        private static void Log(string text)
        {
            Debug.Log("[CP16] " + text);
            Directory.CreateDirectory("Logs/CP16");
            File.AppendAllText(LogPath, DateTime.UtcNow.ToString("O") + " " + text + Environment.NewLine);
        }
    }
}
