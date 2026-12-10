using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace Aether.M03.Editor
{
    /// <summary>
    /// CP19 leg measurer. Reflects the runner's waypoint arrays, chains them through the real
    /// A* walkability grid, and prints each leg's solved length so the capture budgets can be
    /// derived from measured distance instead of guessed timestamps. Batch entry:
    ///   -executeMethod Aether.M03.Editor.M03CP19LegMeasure.Run
    /// </summary>
    public static class M03CP19LegMeasure
    {
        private const string ScenePath = "Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";
        private const string OutPath = "Logs/CP19/legs.txt";

        // Leg order exactly as the timeline walks them.
        private static readonly string[] Legs =
        {
            "ToTrailHead", "ToMiddleShard", "ToCamp", "ToLookoutBase", "NorthLoop",
            "ToShrineFinale",
        };

        private static readonly StringBuilder Sb = new StringBuilder();

        public static void Run()
        {
            UnityEditor.SceneManagement.EditorSceneManager.OpenScene(ScenePath,
                UnityEditor.SceneManagement.OpenSceneMode.Single);

            var shards = new List<(int Id, Vector3 Pos, string Name)>();
            foreach (M03LightShard shard in UnityEngine.Object.FindObjectsByType<M03LightShard>(
                         FindObjectsSortMode.None))
                shards.Add((shard.ShardId, shard.WorldPosition, shard.name));

            var grid = new M03ShowcasePath();
            grid.Build(new[]
            {
                new Vector3(-22f, 0f, -16f), new Vector3(20f, 0f, 32f),
            }, 0f);
            L($"GRID cells={grid.CellCount} open={grid.OpenCount}");

            float total = 0f;
            Vector3 at = new Vector3(0.5f, -4.2f, 27f);
            bool first = true;

            foreach (string name in Legs)
            {
                FieldInfo field = typeof(M03ShowcaseRunner).GetField(name,
                    BindingFlags.NonPublic | BindingFlags.Static);
                if (field == null || !(field.GetValue(null) is Vector3[] points))
                {
                    L($"LEG {name} MISSING");
                    continue;
                }

                Vector3 start = first ? at : at;
                float legLength = 0f;
                int fails = 0;
                var nearest = new Dictionary<int, float>();
                foreach (var s in shards) nearest[s.Id] = float.MaxValue;

                // Solve the leg as chained real A* queries between its own waypoints. Points the
                // grid cannot reach are reported, so a hand edit can never silently strand the
                // tour the way an eyeballed waypoint does.
                Vector3 from = start;
                var full = new List<Vector3>();
                for (int i = 0; i < points.Length; i++)
                {
                    Vector3 to = points[i];
                    var path = new List<Vector3>();
                    if (!grid.TryFindPath(from, to, path) || path.Count == 0)
                    {
                        L($"  LEG {name} FAIL at wp{i} {to:F2} note={grid.LastNote}");
                        fails++;
                        break;
                    }
                    legLength += grid.LastLength;
                    full.AddRange(path);
                    from = to;
                }

                foreach (Vector3 p in full)
                {
                    foreach (var s in shards)
                    {
                        float d = Vector3.Distance(new Vector3(p.x, p.y + 0.6f, p.z), s.Pos);
                        if (d < nearest[s.Id]) nearest[s.Id] = d;
                    }
                }

                at = points[points.Length - 1];
                total += legLength;
                L($"LEG {name,-16} len={legLength,6:F1} m  pts={full.Count} fails={fails} " +
                  $"budget={legLength / 4.2f * 1.45f + 1.0f:F1}s end={at:F2}");
                foreach (var s in shards)
                {
                    if (nearest[s.Id] > 2.4f) continue;
                    L($"   SHARD{s.Id} '{s.Name}' nearest={nearest[s.Id]:F2} " +
                      $"{(nearest[s.Id] <= 1.7f ? "COLLECT" : "safe")}");
                }
                first = false;
            }

            L($"TOTAL {total:F1} m  walk={total / 4.2f:F1}s");

            Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(OutPath)));
            File.WriteAllText(Path.GetFullPath(OutPath), Sb.ToString());
            Debug.Log("CP19 legs written to " + OutPath);
        }

        private static void L(string text)
        {
            Sb.AppendLine(text);
            Debug.Log("[CP19LEG] " + text);
        }

        /// <summary>
        /// Capsule-overlap map of a rectangle at the real collider ground, so a stall point can
        /// be resolved from data instead of another 90 s capture. Batch entry:
        ///   -executeMethod Aether.M03.Editor.M03CP19LegMeasure.ProbeChoke
        /// </summary>
        public static void ProbeChoke()
        {
            UnityEditor.SceneManagement.EditorSceneManager.OpenScene(ScenePath,
                UnityEditor.SceneManagement.OpenSceneMode.Single);
            Sb.Clear();
            MapRect("east choke", -1.0f, 5.0f, 0f, 10f, 0.25f);
            MapRect("south approach", -6f, 4f, -12f, 0f, 0.5f);
            Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(OutPath)));
            File.WriteAllText(Path.GetFullPath(OutPath), Sb.ToString());
            Debug.Log("CP19 choke map written to " + OutPath);
        }

        private static void MapRect(string label, float x0, float x1, float z0, float z1, float step)
        {
            const float radius = 0.35f;
            L($"-- {label}  x {x0}..{x1}  z {z1}..{z0} (north up) --");
            for (float z = z1; z >= z0 - 0.001f; z -= step)
            {
                var row = new StringBuilder($"z={z,6:F2} ");
                for (float x = x0; x <= x1 + 0.001f; x += step)
                {
                    if (!Physics.Raycast(new Vector3(x, 4f, z), Vector3.down, out RaycastHit hit,
                            20f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
                    {
                        row.Append(' ');
                        continue;
                    }
                    float y = hit.point.y;
                    Vector3 bottom = new Vector3(x, y + radius + 0.05f, z);
                    Vector3 top = new Vector3(x, y + 1.7f, z);
                    bool blocked = Physics.CheckCapsule(bottom, top, radius,
                        Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
                    char c = blocked ? '#' : (y < -4.6f ? 'v' : (y > -2.0f ? '^' : '.'));
                    row.Append(c);
                }
                L(row.ToString());
            }
        }
    }
}
