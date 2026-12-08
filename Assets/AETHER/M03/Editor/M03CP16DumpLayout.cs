using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Aether.M01;
using Aether.M02;
using Aether.M03;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Aether.M03.Editor
{
    /// <summary>CP16 helper: dumps the M025 world layout (spawn, shards, lore stones,
    /// discovery triggers, shrine, wildlife) so the 90-second showcase timeline can be
    /// choreographed against real coordinates instead of guessed ones. Read-only: the
    /// scene is opened, inspected and never saved.</summary>
    public static class M03CP16DumpLayout
    {
        private const string M025Scene = "Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";
        private const string OutPath = "Logs/CP16/layout.txt";

        [MenuItem("AETHER/M03/CP16 Dump M025 Layout")]
        public static void Dump()
        {
            var sb = new StringBuilder();
            EditorSceneManager.OpenScene(M025Scene, OpenSceneMode.Single);
            var scene = EditorSceneManager.GetActiveScene();

            void Line(string text) { Debug.Log("[CP16DUMP] " + text); sb.AppendLine(text); }

            Line("SCENE " + scene.path + " name=" + scene.name);

            var player = UnityEngine.Object.FindFirstObjectByType<M01PlayerController>();
            var cc = player != null ? player.GetComponent<CharacterController>() : null;
            Line($"PLAYER pos={player.transform.position:F3} rot={player.transform.eulerAngles:F2} " +
                 $"ccCenter={(cc != null ? cc.center.ToString("F3") : "n/a")} ccHeight={(cc != null ? cc.height : 0f):F2} " +
                 $"ccRadius={(cc != null ? cc.radius : 0f):F2} ccStepOffset={(cc != null ? cc.stepOffset : 0f):F2}");
            foreach (Transform child in player.transform)
                Line($"PLAYER CHILD '{child.name}' localPos={child.localPosition:F3} localRot={child.localEulerAngles:F2} " +
                     $"worldRot={child.eulerAngles:F2} renderers={child.GetComponentsInChildren<Renderer>(true).Length}");

            foreach (var shard in UnityEngine.Object.FindObjectsByType<M03LightShard>(FindObjectsSortMode.None)
                         .OrderBy(s => s.ShardId))
                Line($"SHARD id={shard.ShardId} pos={shard.WorldPosition:F2} collected={shard.Collected}");

            foreach (var stone in UnityEngine.Object.FindObjectsByType<M03LoreStone>(FindObjectsSortMode.None)
                         .OrderBy(s => s.LoreId))
                Line($"LORE id={stone.LoreId} pos={stone.WorldPosition:F2} title='{stone.InscriptionTitle}'");

            var route = UnityEngine.Object.FindFirstObjectByType<M02Route>();
            if (route != null)
            {
                Line($"ROUTE total={route.TotalDiscoveries} destination={route.DestinationBounds}");
                if (route.DiscoveryRoot != null)
                    foreach (Transform child in route.DiscoveryRoot)
                    {
                        var box = child.GetComponent<BoxCollider>();
                        Line($"DISCOVERY '{child.name}' bounds={(box != null ? box.bounds.ToString() : "no box")}");
                    }
            }

            foreach (var creature in UnityEngine.Object.FindObjectsByType<M03CreatureAmbient>(FindObjectsSortMode.None))
                Line($"CREATURE mode={creature.Mode} pos={creature.transform.position:F2} name='{creature.name}'");

            var harmony = UnityEngine.Object.FindFirstObjectByType<M03SanctuaryHarmony>();
            Line("HARMONY present=" + (harmony != null));

            string dir = Path.GetDirectoryName(OutPath);
            if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
            File.AppendAllText(OutPath, sb.ToString());
            File.AppendAllText(OutPath, "-----" + Environment.NewLine);
            Debug.Log("[CP16DUMP] written " + Path.GetFullPath(OutPath));
        }
    }
}
