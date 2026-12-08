using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Aether.M03.Editor
{
    /// <summary>CP16 diagnostic: builds the showcase walkability grid on the real M025 terrain
    /// and reports whether every choreography leg is reachable, with its path length. Run this
    /// before a long capture so the timeline can be sized from measured distances.</summary>
    public static class M03CP16PathProbe
    {
        private const string ScenePath = "Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";
        private const string PlayerName = "Explorer - M02 placeholder";
        private const string LogPath = "Logs/CP16/paths.txt";

        private static readonly Vector3[] Shards =
        {
            new Vector3(-8.60f, -1.60f, 1.80f),   // 0 camp ledge
            new Vector3(2.20f, -3.55f, 21.20f),   // 1 trail head
            new Vector3(11.20f, -0.91f, -3.40f),  // 2 lookout
            new Vector3(-12.80f, -2.66f, -11.40f),// 3 gorge
            new Vector3(-2.00f, -3.40f, 7.50f),   // 4 trail middle
            new Vector3(-3.00f, -1.51f, -9.60f),  // 5 shrine approach
            new Vector3(-11.40f, -3.33f, -2.60f), // 6 meadow
        };

        private static readonly Vector3 Lore0 = new Vector3(-9.40f, -2.55f, 2.40f);
        private static readonly Vector3 Lore1 = new Vector3(9.00f, -4.41f, -4.60f);
        private static readonly Vector3 Lore2 = new Vector3(-6.60f, -2.46f, -10.20f);
        private static readonly Vector3 Fox = new Vector3(-14.50f, -4.31f, -3.00f);
        private static readonly Vector3 Deer = new Vector3(-12.60f, -4.27f, -6.80f);
        private static readonly Vector3 Shrine = new Vector3(-3.70f, -1.03f, -12.20f);

        [MenuItem("AETHER/M03/CP16 Path Probe")]
        public static void Run()
        {
            Directory.CreateDirectory("Logs/CP16");
            var log = new StringBuilder();
            void L(string s) { log.AppendLine(s); Debug.Log("[CP16PATH] " + s); }

            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            GameObject player = GameObject.Find(PlayerName);
            var cc = player != null ? player.GetComponent<CharacterController>() : null;
            if (cc != null) cc.enabled = false;
            try
            {
                DumpStructures(L);
                Diagnose(L);
                var points = new List<Vector3>();
                points.AddRange(Shards);
                points.Add(Lore0); points.Add(Lore1); points.Add(Lore2);
                points.Add(Fox); points.Add(Deer); points.Add(Shrine);
                points.Add(new Vector3(0.5f, -4.2f, 27f));
                points.Add(new Vector3(5f, -4f, -1f));
                points.Add(new Vector3(-11.9f, -4f, -3.2f));
                points.Add(new Vector3(-11.3f, -3f, -9.2f));
                points.Add(new Vector3(-4.8f, -3f, -8.4f));

                var path = new M03ShowcasePath();
                path.Build(points, 8f);
                L($"GRID {path.CellSize} size={path.CellCount} open={path.OpenCount}");

                L("-- shard ground clearance --");
                for (int i = 0; i < Shards.Length; i++)
                {
                    float g = path.GroundAt(Shards[i].x, Shards[i].z);
                    L($"SHARD {i} y={Shards[i].y:F2} ground={g:F2} clearance={(Shards[i].y - g):F2}");
                }

                L("-- stair scan (x=12) --");
                for (float sz = 3.0f; sz >= -3.01f; sz -= 0.5f)
                    L($"STAIR z={sz:F1} ground={path.GroundAt(12.0f, sz):F2}");
                L("-- camp pad scan (z=1.8) --");
                for (float cx = -11.0f; cx <= -5.01f; cx += 0.5f)
                    L($"CAMP x={cx:F1} ground={path.GroundAt(cx, 1.8f):F2}");
                L("-- lookout deck scan (z=-3.4) --");
                for (float lx = 9.0f; lx <= 14.01f; lx += 0.5f)
                    L($"DECK x={lx:F1} ground={path.GroundAt(lx, -3.4f):F2}");

                L("-- legs --");
                var legs = new List<(string, Vector3, Vector3)>
                {
                    ("spawn->shard1", new Vector3(0.5f, -4.2f, 27f), Shards[1]),
                    ("shard1->shard4", Shards[1], Shards[4]),
                    ("shard4->shard0", Shards[4], Shards[0]),
                    ("shard0->lore0", Shards[0], Lore0),
                    ("cutlookout->shard2", new Vector3(5f, -4f, -1f), Shards[2]),
                    ("shard2->lore1", Shards[2], Lore1),
                    ("cutmeadow->shard6", new Vector3(-11.9f, -4f, -3.2f), Shards[6]),
                    ("shard6->fox", Shards[6], Fox),
                    ("fox->deer", Fox, Deer),
                    ("cutgorge->shard3", new Vector3(-11.3f, -3f, -9.2f), Shards[3]),
                    ("shard3->lore2", Shards[3], Lore2),
                    ("cutshrine->shard5", new Vector3(-4.8f, -3f, -8.4f), Shards[5]),
                    ("shard5->shrine", Shards[5], Shrine),
                };

                var result = new List<Vector3>();
                float total = 0f;
                foreach (var (name, from, to) in legs)
                {
                    float fy = path.GroundAt(from.x, from.z);
                    if (float.IsNaN(fy)) fy = from.y;
                    bool ok = path.TryFindPath(new Vector3(from.x, fy, from.z), to, result);
                    total += path.LastLength;
                    string pts = result.Count > 0
                        ? string.Join(" ", result.ConvertAll(p => $"({p.x:F1},{p.z:F1})").GetRange(0, Math.Min(6, result.Count)))
                        : "";
                    L($"LEG {name,-22} ok={(ok ? 1 : 0)} len={path.LastLength:F1} cells={path.LastCells} " +
                      $"goalDist={path.LastGoalDistance:F2} fromY={fy:F2} to=({to.x:F1},{to.y:F1},{to.z:F1}) " +
                      $"pts={result.Count} note={path.LastNote} {pts}");
                }
                L($"TOTAL walk length={total:F1} m at runSpeed 7 -> {total / 7f:F1}s");

                L("-- ascii map (1 char = 1.0 m, X right, Z up) --");
                log.AppendLine(Ascii(path, points));
            }
            finally
            {
                if (cc != null) cc.enabled = true;
            }

            File.WriteAllText(LogPath, log.ToString());
            Debug.Log("CP16 path probe written to " + LogPath);
        }

        private static void DumpStructures(Action<string> L)
        {
            L("-- colliders (landscape meshes summarised) --");
            int visualMeshes = 0;
            var list = new List<Collider>(UnityEngine.Object.FindObjectsByType<Collider>(
                FindObjectsInactive.Exclude, FindObjectsSortMode.None));
            list.Sort((a, b) =>
            {
                Bounds ba = a.bounds, bb = b.bounds;
                int c = bb.size.x.CompareTo(ba.size.x);
                return c != 0 ? c : string.CompareOrdinal(a.name, b.name);
            });
            foreach (Collider c in list)
            {
                if (c is MeshCollider m && !m.convex && m.name == "Visual")
                {
                    visualMeshes++;
                    continue;
                }
                Bounds b = c.bounds;
                L($"COL {c.GetType().Name,-14} {c.name,-38} trig={(c.isTrigger ? 1 : 0)} " +
                  $"c=({b.center.x:F1},{b.center.y:F1},{b.center.z:F1}) sz=({b.size.x:F1},{b.size.y:F1},{b.size.z:F1}) " +
                  $"y=[{b.min.y:F1},{b.max.y:F1}]");
            }
            L($"landscape meshes skipped: {visualMeshes}");
        }

        private static void Diagnose(Action<string> L)
        {
            L("-- surface diagnosis --");
            var probes = new List<(string, Vector3)>
            {
                ("stair_z1.0", new Vector3(12f, -4.4f, 1.0f)),
                ("stair_z0.0", new Vector3(12f, -4.4f, 0.0f)),
                ("stair_zm1.0", new Vector3(12f, -4.4f, -1.0f)),
                ("stair_zm2.0", new Vector3(12f, -3f, -2.0f)),
                ("deck_zm3.4", new Vector3(12f, -1f, -3.4f)),
                ("camp_pad", new Vector3(-8f, -2.5f, 1.8f)),
                ("camp_rim", new Vector3(-9.4f, -4.3f, 1.8f)),
                ("gorgecut", new Vector3(-11.3f, -3f, -9.2f)),
                ("shrine_floor", new Vector3(-3.7f, -2.5f, -11.6f)),
            };
            var hits = new RaycastHit[128];
            var overlaps = new Collider[32];
            foreach (var (name, p) in probes)
            {
                float y = p.y;
                int count = Physics.RaycastNonAlloc(new Vector3(p.x, 45f, p.z), Vector3.down, hits, 110f, ~0,
                    QueryTriggerInteraction.Collide);
                L($"PROBE {name} at ({p.x:F1},{p.z:F1}) hits={count}");
                for (int i = 0; i < Math.Min(count, 8); i++)
                {
                    RaycastHit h = hits[i];
                    L($"   hit y={h.point.y:F2} n.y={h.normal.y:F2} layer={LayerMask.LayerToName(h.collider.gameObject.layer)} " +
                      $"trigger={h.collider.isTrigger} col={h.collider.GetType().Name} obj={h.collider.name}");
                }
                // Capsule check at the best ground-like hit.
                float g = float.NaN;
                for (int i = 0; i < count; i++)
                {
                    if (hits[i].normal.y > 0.72f && !hits[i].collider.isTrigger && hits[i].point.y > -40f)
                    {
                        g = hits[i].point.y;
                        break;
                    }
                }
                if (float.IsNaN(g))
                {
                    L("   no ground-like hit");
                    continue;
                }
                int blocked = Physics.OverlapCapsuleNonAlloc(
                    new Vector3(p.x, g + 0.35f, p.z), new Vector3(p.x, g + 1.45f, p.z), 0.34f, overlaps, ~0,
                    QueryTriggerInteraction.Ignore);
                L($"   ground={g:F2} capsuleBlocked={blocked}");
                for (int i = 0; i < Math.Min(blocked, 6); i++)
                    L($"      blocker {overlaps[i].name} layer={LayerMask.LayerToName(overlaps[i].gameObject.layer)} " +
                      $"col={overlaps[i].GetType().Name}");
            }
        }

        private static string Ascii(M03ShowcasePath path, List<Vector3> points)
        {
            float x0 = float.MaxValue, x1 = float.MinValue, z0 = float.MaxValue, z1 = float.MinValue;
            foreach (Vector3 p in points)
            {
                x0 = Mathf.Min(x0, p.x - 6f);
                x1 = Mathf.Max(x1, p.x + 6f);
                z0 = Mathf.Min(z0, p.z - 6f);
                z1 = Mathf.Max(z1, p.z + 6f);
            }
            var sb = new StringBuilder();
            for (float z = z1; z >= z0; z -= 1f)
            {
                for (float x = x0; x <= x1; x += 0.5f)
                {
                    float g = path.GroundAt(x, z);
                    char c = float.IsNaN(g) ? ' ' : (g > -0.5f ? '#' : (g > -3f ? '+' : '.'));
                    foreach (Vector3 p in points)
                        if (Mathf.Abs(p.x - x) < 0.5f && Mathf.Abs(p.z - z) < 0.5f) c = 'o';
                    sb.Append(c);
                }
                sb.AppendLine();
            }
            return sb.ToString();
        }
    }
}
