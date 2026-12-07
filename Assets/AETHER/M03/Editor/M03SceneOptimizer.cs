using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace Aether.M03.Editor
{
    /// <summary>
    /// CP12 scene optimization gate for M025. Audit first (writes Logs/CP12/scene-audit.txt),
    /// then an idempotent optimization pass: prune small-clutter shadow casters, add distance
    /// cull LODGroups + a per-camera layer cull distance for small clutter, static-batch stable
    /// architecture, and clamp the camera far plane. Re-running converges (no duplicate work).
    /// Batch entries:
    ///   -executeMethod Aether.M03.Editor.M03SceneOptimizer.AuditCP12
    ///   -executeMethod Aether.M03.Editor.M03SceneOptimizer.OptimizeCP12
    /// </summary>
    public static class M03SceneOptimizer
    {
        private const string ScenePath = "Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";
        private const string BackupPath = "Assets/AETHER/M02/Scenes/M025.preCP12.unity";
        private const string LogDir = "Logs/CP12";

        // Small decorative clutter: bounds diagonal below this is a grass tuft / fern / pebble /
        // flower / leaf card, not a hero tree, rock, ruin, shrine or creature.
        private const float SmallClutterDiagonal = 1.4f;
        // CP12 broadened pass: every decorative meadow/forest prop up to this size stops casting
        // real-time shadows. Hero trees, rocks, ruins, shrine architecture, player and creatures
        // keep their shadows.
        private const float DecorativeShadowDiagonal = 4.0f;
        // Per-camera cull distance for the small-clutter layer (layer index is fixed by the
        // project's TagManager; 6 and 7 are unused there).
        private const int SmallClutterLayer = 6;
        private const float SmallClutterCullDistance = 48f;
        private const float CameraFarClip = 220f;

        private static readonly string[] SmallClutterTokens =
        {
            "grass", "fern", "bush", "shrub", "leaf", "leaves", "flower", "wildflower",
            "pebble", "mushroom", "clover", "weed", "plant", "ivy", "vine", "sapling",
        };

        [MenuItem("AETHER/M03/Audit CP12 Scene Optimization")]
        public static void AuditCP12Menu() => AuditCP12();

        [MenuItem("AETHER/M03/Optimize CP12 Scene")]
        public static void OptimizeCP12Menu() => OptimizeCP12();

        // ---- Audit ---------------------------------------------------------------------

        public static void AuditCP12()
        {
            Scene scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            Renderer[] renderers = UnityEngine.Object.FindObjectsByType<Renderer>(
                FindObjectsInactive.Include, FindObjectsSortMode.None);

            var rows = new List<Row>(renderers.Length);
            var byPrefix = new Dictionary<string, Agg>(StringComparer.Ordinal);
            var layers = new Dictionary<int, int>();
            int smallClutter = 0, smallShadow = 0, lodGroups = 0, staticFlags = 0;
            foreach (Renderer r in renderers)
            {
                if (r == null) continue;
                Mesh mesh = null;
                if (r is SkinnedMeshRenderer smr) mesh = smr.sharedMesh;
                else
                {
                    var mf = r.GetComponent<MeshFilter>();
                    if (mf != null) mesh = mf.sharedMesh;
                }
                long tris = 0;
                if (mesh != null)
                    for (int i = 0; i < mesh.subMeshCount; i++) tris += (long)mesh.GetIndexCount(i) / 3;
                Bounds b = r.bounds;
                float diag = b.size.magnitude;
                string path = PathOf(r.transform);
                string prefix = PrefixOf(r.transform);
                rows.Add(new Row { path = path, prefix = prefix, tris = tris, diag = diag,
                    shadow = r.shadowCastingMode, layer = r.gameObject.layer,
                    enabled = r.enabled });
                if (!byPrefix.TryGetValue(prefix, out Agg agg)) { agg = new Agg(); byPrefix[prefix] = agg; }
                agg.count++; agg.tris += tris;
                if ((r.shadowCastingMode == ShadowCastingMode.On ||
                     r.shadowCastingMode == ShadowCastingMode.TwoSided) && r.enabled)
                { agg.shadowTris += tris; }
                layers.TryGetValue(r.gameObject.layer, out int ln); layers[r.gameObject.layer] = ln + 1;
                if (r.GetComponent<LODGroup>() != null) lodGroups++;
                if ((GameObjectUtility.GetStaticEditorFlags(r.gameObject) & StaticEditorFlags.BatchingStatic) != 0) staticFlags++;
                if (IsSmallClutter(r, diag))
                {
                    smallClutter++;
                    if (r.shadowCastingMode != ShadowCastingMode.Off) smallShadow++;
                }
            }

            var sb = new StringBuilder();
            sb.AppendLine("CP12 AUDIT " + DateTime.UtcNow.ToString("O"));
            sb.AppendLine("scene=" + scene.path + " renderers=" + renderers.Length);
            long terrainTris = 0;
            Terrain[] terrains = UnityEngine.Object.FindObjectsByType<Terrain>(
                FindObjectsInactive.Include, FindObjectsSortMode.None);
            foreach (Terrain terrain in terrains)
            {
                if (terrain == null || terrain.terrainData == null) continue;
                int res = terrain.terrainData.heightmapResolution;
                terrainTris += (long)(res - 1) * (res - 1) * 2;
            }
            sb.AppendLine("terrains=" + terrains.Length + " estimatedTerrainTris=" + terrainTris);
            sb.AppendLine("smallClutter(diag<" + SmallClutterDiagonal + "m and foliage/pebble tokens)=" + smallClutter
                          + " shadowCasting=" + smallShadow);
            sb.AppendLine("LODGroups=" + lodGroups + " renderersWithBatchingStatic=" + staticFlags);
            sb.AppendLine("layers=" + string.Join(", ", layers.OrderBy(k => k.Key).Select(k => k.Key + ":" + k.Value)));
            sb.AppendLine();
            sb.AppendLine("== TOP 30 RENDERERS BY TRIANGLES ==");
            foreach (Row row in rows.OrderByDescending(x => x.tris).Take(30))
                sb.AppendLine($"{row.tris,8} tris  diag={row.diag:F2}  shadow={row.shadow}  layer={row.layer}  {row.path}");
            sb.AppendLine();
            sb.AppendLine("== AGGREGATE BY NAME PREFIX ==");
            foreach (var kv in byPrefix.OrderByDescending(k => k.Value.tris))
                sb.AppendLine($"{kv.Value.tris,10} tris ({kv.Value.shadowTris,10} shadow)  x{kv.Value.count,-4}  {kv.Key}");
            sb.AppendLine();
            sb.AppendLine("== RENDERERS WITH BOUNDS DIAGONAL < 2.0 m ==");
            foreach (Row row in rows.Where(x => x.diag < 2.0f).OrderBy(x => x.diag))
                sb.AppendLine($"{row.tris,7} tris  diag={row.diag:F2}  shadow={row.shadow}  layer={row.layer}  {row.path}");
            sb.AppendLine();
            sb.AppendLine("== MEADOW / TRAILS / FOREST DETAIL ==");
            foreach (Row row in rows.Where(x =>
                         x.path.Contains("08 - Meadow") || x.path.Contains("10 - Trails") ||
                         x.path.Contains("13 - Sanctuary")).OrderBy(x => x.diag))
                sb.AppendLine($"{row.tris,7} tris  diag={row.diag:F2}  shadow={row.shadow}  {row.path}");
            sb.AppendLine();
            sb.AppendLine("== CAMERAS ==");
            foreach (Camera cam in Camera.allCameras)
            {
                sb.AppendLine($"camera={cam.name} tag={cam.tag} farClip={cam.farClipPlane} nearClip={cam.nearClipPlane} "
                              + $"mask=0x{cam.cullingMask:X8} layerCull={DescribeLayerCull(cam.layerCullDistances)}");
            }

            Directory.CreateDirectory(LogDir);
            string outPath = Path.Combine(LogDir, "scene-audit.txt");
            File.WriteAllText(outPath, sb.ToString());
            Debug.Log("CP12 AUDIT " + outPath + "\n" + sb);
        }

        // ---- Verification --------------------------------------------------------------

        [MenuItem("AETHER/M03/Verify CP12 Scene Optimization")]
        public static void VerifyCP12Menu() => VerifyCP12();

        public static void VerifyCP12()
        {
            Scene scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            Renderer[] renderers = UnityEngine.Object.FindObjectsByType<Renderer>(
                FindObjectsInactive.Include, FindObjectsSortMode.None);
            int decorative = 0, decorativeCasting = 0, decorativeLod = 0, decorativeLayer = 0;
            int creatureParts = 0, creatureCasting = 0, creaturePartsLod = 0, creaturePartsLayer6 = 0;
            long decorativeTris = 0, decorativeShadowTris = 0;
            var offenders = new List<string>(4);
            foreach (Renderer r in renderers)
            {
                if (r == null) continue;
                long tris = 0;
                Mesh mesh = r is SkinnedMeshRenderer smr ? smr.sharedMesh
                    : (r.GetComponent<MeshFilter>() != null ? r.GetComponent<MeshFilter>().sharedMesh : null);
                if (mesh != null)
                    for (int i = 0; i < mesh.subMeshCount; i++) tris += (long)mesh.GetIndexCount(i) / 3;

                if (IsDecorativeVegetation(r) && !IsExcludedFromOptimization(r))
                {
                    decorative++;
                    decorativeTris += tris;
                    bool casting = r.shadowCastingMode != ShadowCastingMode.Off;
                    if (casting)
                    {
                        decorativeCasting++;
                        decorativeShadowTris += tris;
                        offenders.Add($"  still casting: diag={r.bounds.size.magnitude:F2} {PathOf(r.transform)}");
                    }
                    if (r.GetComponent<LODGroup>() != null) decorativeLod++;
                    if (r.gameObject.layer == SmallClutterLayer) decorativeLayer++;
                }
                else if (r is SkinnedMeshRenderer && IsExcludedFromOptimization(r))
                {
                    creatureParts++;
                    if (r.shadowCastingMode != ShadowCastingMode.Off) creatureCasting++;
                    if (r.GetComponent<LODGroup>() != null) creaturePartsLod++;
                    if (r.gameObject.layer == SmallClutterLayer) creaturePartsLayer6++;
                }
            }

            var sb = new StringBuilder();
            sb.AppendLine("CP12 VERIFY " + DateTime.UtcNow.ToString("O"));
            foreach (string offender in offenders) sb.AppendLine(offender);
            sb.AppendLine($"decorativeRenderers={decorative} stillShadowCasting={decorativeCasting} "
                          + $"withLODGroup={decorativeLod} onLayer{SmallClutterLayer}={decorativeLayer}");
            sb.AppendLine($"decorativeTris={decorativeTris} decorativeShadowTris={decorativeShadowTris}");
            sb.AppendLine($"creatureSkinnedParts={creatureParts} shadowCasting={creatureCasting} "
                          + $"accidentalLOD={creaturePartsLod} accidentalLayer{SmallClutterLayer}={creaturePartsLayer6}");
            sb.AppendLine("staticBatched=" + renderers.Count(r => r != null &&
                (GameObjectUtility.GetStaticEditorFlags(r.gameObject) & StaticEditorFlags.BatchingStatic) != 0));
            foreach (Camera cam in Camera.allCameras)
                if (cam.tag == "MainCamera" || cam.name.Contains("Main Camera", StringComparison.OrdinalIgnoreCase))
                    sb.AppendLine($"camera {cam.name} farClip={cam.farClipPlane} "
                                  + $"layerCull={DescribeLayerCull(cam.layerCullDistances)}");
            Directory.CreateDirectory(LogDir);
            File.WriteAllText(Path.Combine(LogDir, "verify.txt"), sb.ToString());
            Debug.Log("CP12 VERIFY\n" + sb);
        }

        // ---- Optimization --------------------------------------------------------------

        public static void OptimizeCP12()
        {
            // Rollback snapshot is taken before the scene is opened for editing.
            if (!File.Exists(BackupPath))
            {
                File.Copy(ScenePath, BackupPath);
                AssetDatabase.ImportAsset(BackupPath);
                Debug.Log("CP12 backup created " + BackupPath);
            }

            Scene scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            int shadowsOff = 0, lodAdded = 0, layersAssigned = 0, staticAdded = 0, farClamped = 0;

            Renderer[] renderers = UnityEngine.Object.FindObjectsByType<Renderer>(
                FindObjectsInactive.Include, FindObjectsSortMode.None);
            int enabledCount = 0, decorativeCandidates = 0;
            foreach (Renderer r in renderers)
            {
                if (r == null || !r.enabled) continue;
                enabledCount++;
                if (IsExcludedFromOptimization(r)) continue;
                if (!IsDecorativeVegetation(r)) continue;
                if (r.bounds.size.magnitude < DecorativeShadowDiagonal) decorativeCandidates++;
            }
            Debug.Log($"CP12 pass counts renderers={renderers.Length} enabled={enabledCount} "
                      + $"decorativeCandidates={decorativeCandidates}");
            foreach (Renderer r in renderers)
            {
                if (r == null || !r.enabled) continue;
                if (IsExcludedFromOptimization(r)) continue;
                Bounds b = r.bounds;
                float diag = b.size.magnitude;
                if (diag >= DecorativeShadowDiagonal) continue;
                if (!IsDecorativeVegetation(r)) continue;

                if (r.shadowCastingMode != ShadowCastingMode.Off)
                {
                    r.shadowCastingMode = ShadowCastingMode.Off;
                    shadowsOff++;
                    EditorUtility.SetDirty(r);
                }

                if (r.gameObject.layer != SmallClutterLayer)
                {
                    r.gameObject.layer = SmallClutterLayer;
                    layersAssigned++;
                    EditorUtility.SetDirty(r.gameObject);
                }

                // One-renderer LOD that keeps full detail until the object falls below 1% of
                // screen height (about 43 m for a 0.5 m tuft at 1080p / 60° FOV).
                if (r.GetComponent<LODGroup>() == null)
                {
                    var lod = r.gameObject.AddComponent<LODGroup>();
                    float size = Mathf.Max(0.05f, Mathf.Max(b.size.x, b.size.y, b.size.z));
                    lod.size = size;
                    lod.localReferencePoint = r.transform.InverseTransformPoint(b.center);
                    lod.SetLODs(new[] { new LOD(0.01f, new[] { r }) });
                    lod.RecalculateBounds();
                    EditorUtility.SetDirty(lod);
                    lodAdded++;
                }
            }

            // Static batching on stable large architecture. Creatures, the floating beacon,
            // the player, anything with a Rigidbody/Cloth and LOD clutter stay dynamic.
            foreach (Renderer r in renderers)
            {
                if (r == null || !r.enabled) continue;
                if (r.GetComponent<LODGroup>() != null) continue;
                if (IsExcludedFromOptimization(r)) continue;
                if (!IsStableArchitecture(r)) continue;
                var flags = GameObjectUtility.GetStaticEditorFlags(r.gameObject);
                if ((flags & StaticEditorFlags.BatchingStatic) != 0) continue;
                GameObjectUtility.SetStaticEditorFlags(r.gameObject,
                    flags | StaticEditorFlags.BatchingStatic);
                EditorUtility.SetDirty(r.gameObject);
                staticAdded++;
            }

            foreach (Camera cam in Camera.allCameras)
            {
                if (cam.tag == "MainCamera" || cam.name.Contains("Main Camera", StringComparison.OrdinalIgnoreCase))
                {
                    if (!Mathf.Approximately(cam.farClipPlane, CameraFarClip))
                    {
                        cam.farClipPlane = CameraFarClip;
                        EditorUtility.SetDirty(cam);
                        farClamped++;
                    }
                    float[] distances = cam.layerCullDistances;
                    if (distances == null || distances.Length < 32) distances = new float[32];
                    if (!Mathf.Approximately(distances[SmallClutterLayer], SmallClutterCullDistance))
                    {
                        distances[SmallClutterLayer] = SmallClutterCullDistance;
                        cam.layerCullDistances = distances;
                        EditorUtility.SetDirty(cam);
                    }
                }
            }

            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene, ScenePath);
            AssetDatabase.SaveAssets();
            Debug.Log($"CP12 OPTIMIZE done scene={ScenePath} shadowsOff={shadowsOff} "
                      + $"lodAdded={lodAdded} layersAssigned={layersAssigned} staticAdded={staticAdded} "
                      + $"farClamped={farClamped}");
        }

        // ---- Classification ------------------------------------------------------------

        /// <summary>Decorative meadow/forest prop (grass, fern, bush, wildflower, mushroom, leaf
        /// card). Hero trees, perimeter trees, shrine/ruin architecture, rocks and every creature
        /// are excluded so real-time shadows stay on the landmarks that carry the scene.</summary>
        private static bool IsDecorativeVegetation(Renderer r)
        {
            if (r is SkinnedMeshRenderer) return false;
            if (HasToken(PrefixOf(r.transform), "creature")) return false;
            for (Transform t = r.transform; t != null; t = t.parent)
            {
                string n = t.name;
                if (n.IndexOf("wildlife", StringComparison.OrdinalIgnoreCase) >= 0) return false;
                if (n.IndexOf("AncientTwistedTree", StringComparison.OrdinalIgnoreCase) >= 0) return false;
                if (n.IndexOf("Perimeter", StringComparison.OrdinalIgnoreCase) >= 0) return false;
                if (ContainsToken(n, SmallClutterTokens)) return true;
            }
            return false;
        }

        private static bool IsSmallClutter(Renderer r, float diagonal)
        {
            if (diagonal >= SmallClutterDiagonal) return false;
            if (r is SkinnedMeshRenderer) return false;
            if (HasToken(PrefixOf(r.transform), "creature")) return false;
            for (Transform t = r.transform; t != null; t = t.parent)
            {
                if (t.name.IndexOf("wildlife", StringComparison.OrdinalIgnoreCase) >= 0) return false;
                if (ContainsToken(t.name, SmallClutterTokens)) return true;
            }
            return false;
        }

        private static bool IsExcludedFromOptimization(Renderer r)
        {
            if (r.GetComponentInParent<Aether.M03.M03CreatureAmbient>() != null) return true;
            if (r.GetComponentInParent<Aether.M01.M01PlayerController>() != null) return true;
            if (r.GetComponentInParent<Camera>() != null) return true;
            if (r.GetComponentInParent<Terrain>() != null) return true;
            if (r.GetComponentInParent<Rigidbody>() != null) return true;
            if (r.GetComponentInParent<Cloth>() != null) return true;
            for (Transform t = r.transform; t != null; t = t.parent)
            {
                string n = t.name;
                if (n.IndexOf("wildlife", StringComparison.OrdinalIgnoreCase) >= 0) return true;
                if (n.IndexOf("player", StringComparison.OrdinalIgnoreCase) >= 0) return true;
                if (n.IndexOf("camera", StringComparison.OrdinalIgnoreCase) >= 0) return true;
                if (n.IndexOf("beacon", StringComparison.OrdinalIgnoreCase) >= 0) return true;
                if (n.IndexOf("creature", StringComparison.OrdinalIgnoreCase) >= 0) return true;
            }
            return false;
        }

        private static bool IsStableArchitecture(Renderer r)
        {
            if (r is SkinnedMeshRenderer) return false;
            string prefix = PrefixOf(r.transform);
            // Hero rocks / cliffs, shrine + ruin architecture, bridge timber.
            if (prefix.StartsWith("AE_NAT", StringComparison.OrdinalIgnoreCase)) return true;
            if (prefix.StartsWith("AE_ARC", StringComparison.OrdinalIgnoreCase)) return true;
            for (Transform t = r.transform; t != null; t = t.parent)
            {
                string n = t.name;
                if (n.IndexOf("bridge", StringComparison.OrdinalIgnoreCase) >= 0) return true;
                if (n.IndexOf("timber", StringComparison.OrdinalIgnoreCase) >= 0) return true;
                if (n.IndexOf("ruin", StringComparison.OrdinalIgnoreCase) >= 0) return true;
                if (n.IndexOf("shrine", StringComparison.OrdinalIgnoreCase) >= 0) return true;
                if (n.IndexOf("cliff", StringComparison.OrdinalIgnoreCase) >= 0) return true;
                if (n.IndexOf("boulder", StringComparison.OrdinalIgnoreCase) >= 0) return true;
            }
            return false;
        }

        private static bool ContainsToken(string name, string[] tokens)
        {
            for (int i = 0; i < tokens.Length; i++)
                if (name.IndexOf(tokens[i], StringComparison.OrdinalIgnoreCase) >= 0) return true;
            return false;
        }

        private static bool HasToken(string name, string token) =>
            name.IndexOf(token, StringComparison.OrdinalIgnoreCase) >= 0;

        private static string PrefixOf(Transform t)
        {
            Transform root = t;
            while (root.parent != null) root = root.parent;
            return root.name;
        }

        private static string PathOf(Transform t)
        {
            var parts = new List<string>(8);
            for (Transform cur = t; cur != null; cur = cur.parent) parts.Add(cur.name);
            parts.Reverse();
            return string.Join("/", parts);
        }

        private static string DescribeLayerCull(float[] distances)
        {
            if (distances == null) return "null";
            var set = new List<string>();
            for (int i = 0; i < distances.Length; i++)
                if (distances[i] > 0f) set.Add(i + ":" + distances[i].ToString("F0"));
            return set.Count == 0 ? "none" : string.Join("|", set);
        }

        private struct Row
        {
            public string path, prefix;
            public long tris;
            public float diag;
            public ShadowCastingMode shadow;
            public int layer;
            public bool enabled;
        }

        private sealed class Agg
        {
            public int count;
            public long tris;
            public long shadowTris;
        }
    }
}
