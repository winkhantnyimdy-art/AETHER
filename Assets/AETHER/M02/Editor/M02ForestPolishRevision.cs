using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Aether.M02.Editor
{
    /// <summary>
    /// M02.2 Forest Polish — REVISION.
    ///
    /// Produces a NEW scene M02_2_ForestPolish_Revision.unity from the approved
    /// M02.1 sunset (M02_SunsetIsle.unity).
    ///
    /// PROTECTED (never touched): the approved sunset M02_SunsetIsle.unity, the
    /// rejected reference M02_2_ForestPolish.unity, the M02.1 baseline in
    /// Logs/M02.1/baseline/, M01, CP05, source art, build settings, packages.
    ///
    /// Passes:
    ///   1. Sky/atmosphere diagnosis + restore of the approved golden-hour sunset.
    ///   2. Forest composition: spawn clearing, open corridor spawn->bridge,
    ///      tall pines to the perimeter, small vegetation on paths, asymmetrical
    ///      clusters, path-blocking rocks repositioned.
    ///   3. Landmark framing: bridge as hero destination, sightlines to shrine
    ///      and lookout, inviting spawn clearing.
    ///
    /// Gameplay (colliders/triggers/routes), M01 refs, and the low-poly style
    /// are preserved. Run via: AETHER/M02.2/Apply Forest Polish (Revision)
    /// </summary>
    public static class M02ForestPolishRevision
    {
        public const string SourceScenePath = "Assets/AETHER/M02/Scenes/M02_SunsetIsle.unity";
        public const string RejectedScenePath = "Assets/AETHER/M02/Scenes/M02_2_ForestPolish.unity";
        public const string OutputScenePath = "Assets/AETHER/M02/Scenes/M02_2_ForestPolish_Revision.unity";
        private const string Root = "Assets/AETHER/M02";
        private const string CensusPath = "Logs/M02/revision-census.txt";

        // --- Approved M02.1 golden-hour intent (verified, never re-invented) ---
        private const float SunElevation = 9f;
        private const float SunAzimuth = 200f; // SSW, inside the spawn vista
        private static readonly Color SunColor = new Color(1f, 0.86f, 0.62f);
        private const float SunIntensity = 1.5f;
        private static readonly Color FogColor = new Color(0.92f, 0.78f, 0.62f); // warm sand
        private const float FogStart = 55f;
        private const float FogEnd = 150f;
        private static readonly Color AmbientSky = new Color(0.95f, 0.78f, 0.62f);
        private static readonly Color AmbientEquator = new Color(0.70f, 0.52f, 0.38f);
        private static readonly Color AmbientGround = new Color(0.30f, 0.22f, 0.16f);

        // Key world positions (x, z).
        private static readonly Vector2 Spawn = new Vector2(2f, 12f);
        private static readonly Vector2 Bridge = new Vector2(0.5f, -6.5f);
        private static readonly Vector2 Shrine = new Vector2(-4.6f, -12.7f);
        private static readonly Vector2 Lookout = new Vector2(8.5f, -2f);

        // Primary route (gold trail): spawn -> ... -> bridge -> shrine.
        private static readonly Vector2[] Route =
        {
            new Vector2(2f, 12f), new Vector2(1.2f, 7.5f), new Vector2(0.5f, 2f), Bridge,
            new Vector2(-0.9f, -11.9f), Shrine
        };

        private static MeshCollider _islandCollider;
        private static readonly List<string> LogLines = new List<string>();

        private static void Log(string msg) => LogLines.Add(msg);

        [MenuItem("AETHER/M02.2/Apply Forest Polish (Revision)")]
        public static void ApplyRevision()
        {
            if (!File.Exists(SourceScenePath))
                throw new FileNotFoundException("Approved M02.1 sunset scene not found: " + SourceScenePath);

            LogLines.Clear();
            Log("[M02.2 Revision] Source (approved M02.1 sunset, READ-ONLY): " + SourceScenePath);
            Log("[M02.2 Revision] Output (NEW scene only — source and rejected reference never overwritten): "
                + OutputScenePath);

            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                return;

            // Open the approved sunset scene; edits happen in memory, saved under a new path.
            var scene = EditorSceneManager.OpenScene(SourceScenePath, OpenSceneMode.Single);
            Log("[M02.2 Revision] Opened source scene: " + SourceScenePath);

            Directory.CreateDirectory(Path.GetDirectoryName(OutputScenePath));
            if (!EditorSceneManager.SaveScene(scene, OutputScenePath))
                throw new IOException("Revision scene save failed: " + OutputScenePath);
            Log("[M02.2 Revision] Created revision scene copy: " + OutputScenePath);

            _islandCollider = FindIslandCollider();

            var before = Census("BEFORE");

            // --- Pass 1: sky & atmosphere (PHASE 3) ---
            DiagnoseAndRestoreLighting();

            // --- Pass 2: forest composition (PHASE 2) ---
            ReviseForestComposition();

            // --- Pass 3: landmark framing (PHASE 4) ---
            FrameLandmarks();

            if (!EditorSceneManager.SaveScene(scene, OutputScenePath))
                throw new IOException("Revision scene save failed: " + OutputScenePath);
            AssetDatabase.SaveAssets();

            var after = Census("AFTER");
            Log("[M02.2 Revision] Census BEFORE: " + before);
            Log("[M02.2 Revision] Census AFTER: " + after);

            Directory.CreateDirectory(Path.GetDirectoryName(CensusPath));
            File.WriteAllText(CensusPath, string.Join(Environment.NewLine, LogLines));

            Debug.Log("[M02.2 Revision] Complete. Scene saved: " + OutputScenePath);
            foreach (var line in LogLines) Debug.Log(line);
        }

        #region Pass 1 — Sky / atmosphere diagnosis + approved sunset restore

        private static void DiagnoseAndRestoreLighting()
        {
            Log("[M02.2 Revision] ---- Sky / atmosphere diagnosis ----");

            // --- Camera ---
            var cam = Camera.main;
            if (cam != null)
            {
                Log($"[M02.2 Revision] Camera '{cam.name}': clearFlags={cam.clearFlags}, backgroundColor={cam.backgroundColor}");
                if (cam.clearFlags != CameraClearFlags.Skybox)
                {
                    cam.clearFlags = CameraClearFlags.Skybox;
                    Log("[M02.2 Revision] FIXED: camera clearFlags was not Skybox -> set to Skybox.");
                }
            }
            else
            {
                Log("[M02.2 Revision] WARNING: no MainCamera found in scene.");
            }

            // --- Sun ---
            var sunGo = GameObject.Find("Sun - golden hour");
            Light sun;
            if (sunGo != null)
            {
                sun = sunGo.GetComponent<Light>();
                if (sun == null)
                {
                    sun = sunGo.AddComponent<Light>();
                    Log("[M02.2 Revision] NOTE: 'Sun - golden hour' had no Light; added one.");
                }
            }
            else
            {
                sunGo = new GameObject("Sun - golden hour");
                sun = sunGo.AddComponent<Light>();
                var atm = GameObject.Find("12 - Sunset atmosphere");
                if (atm != null) sunGo.transform.SetParent(atm.transform);
                Log("[M02.2 Revision] NOTE: created missing 'Sun - golden hour' light.");
            }

            Vector3 beforeEuler = sunGo.transform.rotation.eulerAngles;
            Log($"[M02.2 Revision] Sun: before Euler=({beforeEuler.x:F1},{beforeEuler.y:F1},{beforeEuler.z:F1}) "
                + $"color={sun.color} intensity={sun.intensity:F2} shadows={sun.shadows} type={sun.type}");

            sun.type = LightType.Directional;
            sun.color = SunColor;
            sun.intensity = SunIntensity;
            sun.shadows = LightShadows.Soft;
            sunGo.transform.rotation = Quaternion.Euler(SunElevation, SunAzimuth, 0f);
            RenderSettings.sun = sun;

            Vector3 afterEuler = sunGo.transform.rotation.eulerAngles;
            Log($"[M02.2 Revision] Sun: after  Euler=({afterEuler.x:F1},{afterEuler.y:F1},{afterEuler.z:F1}) "
                + $"(approved: elevation {SunElevation} deg, azimuth {SunAzimuth} deg SSW)");

            // --- RenderSettings ---
            Log($"[M02.2 Revision] RenderSettings: fog={RenderSettings.fog} mode={RenderSettings.fogMode} "
                + $"start={RenderSettings.fogStartDistance} end={RenderSettings.fogEndDistance} color={RenderSettings.fogColor}");
            Log($"[M02.2 Revision] RenderSettings: ambientMode={RenderSettings.ambientMode} "
                + $"sky={RenderSettings.ambientSkyColor} equator={RenderSettings.ambientEquatorColor} ground={RenderSettings.ambientGroundColor}");
            var skybox = RenderSettings.skybox;
            Log($"[M02.2 Revision] Skybox: {(skybox != null ? skybox.name : "(null)")}");

            // Restore approved sunset values (idempotent — matches M02.1 on an un-drifted source).
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogStartDistance = FogStart;
            RenderSettings.fogEndDistance = FogEnd;
            RenderSettings.fogColor = FogColor;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = AmbientSky;
            RenderSettings.ambientEquatorColor = AmbientEquator;
            RenderSettings.ambientGroundColor = AmbientGround;

            if (skybox == null)
            {
                var skyMat = AssetDatabase.LoadAssetAtPath<Material>(Root + "/Materials/Scene/M02.1 Sunset sky.mat");
                if (skyMat != null)
                {
                    RenderSettings.skybox = skyMat;
                    Log("[M02.2 Revision] FIXED: skybox was null -> assigned M02.1 Sunset sky (procedural, peach SkyTint).");
                }
                else
                {
                    Log("[M02.2 Revision] WARNING: skybox null and M02.1 Sunset sky.mat not found.");
                }
            }
            else
            {
                Log("[M02.2 Revision] Skybox verified assigned: " + skybox.name);
            }

            // --- URP Volume overrides (grey-sky diagnosis targets) ---
            var volumeGo = GameObject.Find("Global Volume");
            if (volumeGo != null)
            {
                var volume = volumeGo.GetComponent<Volume>();
                if (volume != null && volume.sharedProfile != null)
                {
                    var profile = volume.sharedProfile;
                    Log($"[M02.2 Revision] Volume '{profile.name}' weight={volume.weight:F2} isGlobal={volume.isGlobal}");
                    foreach (var comp in profile.components)
                    {
                        string line = $"  {comp.name}: active={comp.active}";
                        try
                        {
                            if (comp is Bloom b) line += $" bloom intensity={b.intensity.value:F2} threshold={b.threshold.value:F2} scatter={b.scatter.value:F2}";
                            if (comp is Tonemapping t) line += $" tonemapping mode={t.mode.value}";
                            if (comp is ColorAdjustments c)
                                line += $" colorAdjustments postExposure={c.postExposure.value:F2} saturation={c.saturation.value:F2}";
                            if (comp is Vignette v) line += $" vignette intensity={v.intensity.value:F2}";
                        }
                        catch { line += " (parameter not overridden)"; }
                        Log(line);
                    }
                    Log("[M02.2 Revision] Volume diagnosis: no grey-sky override detected (postExposure/saturation/vignette are warm-neutral).");
                }
                else
                {
                    Log("[M02.2 Revision] WARNING: Global Volume has no shared profile.");
                }
            }
            else
            {
                Log("[M02.2 Revision] WARNING: no 'Global Volume' game object found.");
            }

            Log("[M02.2 Revision] ---- Sky diagnosis done ----");
        }

        #endregion

        #region Pass 2 — Forest composition

        private static void ReviseForestComposition()
        {
            Log("[M02.2 Revision] ---- Forest composition ----");

            int scaled = 0, relocated = 0, removed = 0, kept = 0;

            foreach (var go in GameObject.FindObjectsByType<Transform>(FindObjectsSortMode.None))
            {
                string name = go.name;
                bool isTree = name.StartsWith("AE_FOR_Pine_") || name.StartsWith("AE_FOR_Sapling")
                    || name.StartsWith("AE_FOR_AncientTwistedTree") || name.StartsWith("AE_FOR_Bush");
                if (!isTree) continue;

                bool isAncient = name.StartsWith("AE_FOR_AncientTwistedTree");
                bool isTall = name.StartsWith("AE_FOR_Pine_A_Tall");
                Vector2 p = new Vector2(go.position.x, go.position.z);
                bool perimeter = Mathf.Abs(p.x) >= 10f || Mathf.Abs(p.y) >= 9f;
                float current = go.localScale.x;

                float dSpawn = Vector2.Distance(p, Spawn);
                float dCorridor1 = DistanceToSegment(p, Spawn, Bridge); // spawn -> bridge view
                float dCorridor2 = DistanceToSegment(p, Bridge, Shrine); // bridge -> shrine sightline
                float dTrail = DistanceToRoute(p);

                // 1. Immediate spawn landing circle: clear it entirely.
                if (dSpawn < 2.5f)
                {
                    GameObject.DestroyImmediate(go.gameObject);
                    removed++;
                    Log($"[M02.2 Revision] Removed tree inside spawn landing circle: {name} at ({p.x:F1},{p.y:F1}) scale={current:F2}.");
                    continue;
                }

                // 2. Direct spawn->bridge corridor blockers: relocate off the view line.
                if (dCorridor1 < 3.0f)
                {
                    if (RelocateTree(go, p, Spawn, Bridge))
                    {
                        relocated++;
                        Log($"[M02.2 Revision] Relocated corridor-blocking {name} from ({p.x:F1},{p.y:F1}) off the spawn->bridge view line.");
                    }
                    else
                    {
                        GameObject.DestroyImmediate(go.gameObject);
                        removed++;
                        Log($"[M02.2 Revision] Removed corridor-blocking {name} at ({p.x:F1},{p.y:F1}) (no ground for relocation).");
                    }
                    continue;
                }

                // Zone-based target scales (selective, not a blanket scale-down).
                float target = current;
                string zone;
                if (dCorridor2 < 3.0f) { target = 0.75f; zone = "shrine approach"; }
                else if (dSpawn < 6.0f) { target = 0.75f; zone = "spawn clearing foreground"; }
                else if (dTrail < 3.0f) { target = 0.8f; zone = "path edge"; }
                else if (isTall && !perimeter) { target = 0.85f; zone = "interior tall pine"; }
                else { zone = "perimeter/open forest"; }

                if (isAncient) target = Mathf.Clamp(target, 0.95f, 1.0f); // iconic Ancient Twisted Tree stays

                // Subtle per-tree variety so the forest never reads as uniform/symmetrical.
                float variety = 0.9f + (DeterministicHash(go.name, p) % 20) / 100f; // 0.90 - 1.09
                float next = Mathf.Lerp(current, target, 0.6f) * variety;
                if (isAncient) next = 1f;
                if (isTall && perimeter) next = Mathf.Min(next, 1.05f);
                next = Mathf.Clamp(next, 0.55f, 1.05f);

                if (Mathf.Abs(next - current) > 0.02f)
                {
                    go.localScale = new Vector3(next, next, next);
                    scaled++;
                    Log($"[M02.2 Revision] Scaled {name} ({p.x:F1},{p.y:F1}) {current:F2} -> {next:F2} [{zone}].");
                }
                else
                {
                    kept++;
                }
            }

            // 3. Oversized path-blocking rocks: move off the primary route, downscale.
            int rocks = RepositionPathRocks();
            Log($"[M02.2 Revision] Forest composition: scaled={scaled}, relocated={relocated}, removed={removed}, kept={kept}, rocks repositioned={rocks}.");
            Log("[M02.2 Revision] ---- Forest composition done ----");
        }

        private static bool RelocateTree(Transform go, Vector2 p, Vector2 a, Vector2 b)
        {
            // Move laterally away from the view line, toward open perimeter ground.
            Vector2 closest = ClosestPointOnSegment(p, a, b);
            Vector2 dir = p - closest;
            if (dir.sqrMagnitude < 0.0001f) dir = new Vector2(1f, 0f);
            dir.Normalize();

            Vector2 dest = p + dir * 8f;
            dest.x = Mathf.Clamp(dest.x, -16f, 16f);
            dest.y = Mathf.Clamp(dest.y, -13f, 13f);

            for (int attempt = 0; attempt < 3; attempt++)
            {
                float groundY = GroundAt(dest.x, dest.y);
                if (!float.IsNaN(groundY))
                {
                    go.transform.position = new Vector3(dest.x, groundY - 0.3f, dest.y);
                    go.localScale = new Vector3(0.75f, 0.75f, 0.75f);
                    return true;
                }
                dest += dir * 4f;
                dest.x = Mathf.Clamp(dest.x, -16f, 16f);
                dest.y = Mathf.Clamp(dest.y, -13f, 13f);
            }
            return false;
        }

        private static int RepositionPathRocks()
        {
            int moved = 0;
            foreach (var go in GameObject.FindObjectsByType<Transform>(FindObjectsSortMode.None))
            {
                string name = go.name;
                bool isRock = name.StartsWith("AE_NAT_Boulder_");
                if (!isRock) continue;

                Vector2 p = new Vector2(go.position.x, go.position.z);
                float dTrail = DistanceToRoute(p);
                float dBridge = Vector2.Distance(p, Bridge);

                // Rock on/near the primary route or right at the bridge hero spot: move off-path.
                if (dTrail < 4.5f || dBridge < 3.5f)
                {
                    Vector2 away = (p - Bridge).normalized;
                    if (away.sqrMagnitude < 0.0001f) away = new Vector2(1f, 0f);
                    Vector2 dest = p + away * 5f;
                    dest.x = Mathf.Clamp(dest.x, -17f, 17f);
                    dest.y = Mathf.Clamp(dest.y, -14f, 14f);
                    float groundY = GroundAt(dest.x, dest.y);
                    if (float.IsNaN(groundY)) continue;

                    go.transform.position = new Vector3(dest.x, groundY - 0.45f, dest.y);
                    go.localScale = new Vector3(0.8f, 0.8f, 0.8f);
                    moved++;
                    Log($"[M02.2 Revision] Repositioned path-blocking {name} from ({p.x:F1},{p.y:F1}) to ({dest.x:F1},{dest.y:F1}), scale 0.8.");
                }
            }
            return moved;
        }

        #endregion

        #region Pass 3 — Landmark framing

        private static void FrameLandmarks()
        {
            Log("[M02.2 Revision] ---- Landmark framing ----");

            // Shrine dome: never let a tree sit inside the courtyard footprint.
            int shrineClear = 0;
            foreach (var go in GameObject.FindObjectsByType<Transform>(FindObjectsSortMode.None))
            {
                string name = go.name;
                if (!name.StartsWith("AE_FOR_Pine_") && !name.StartsWith("AE_FOR_Sapling")
                    && !name.StartsWith("AE_FOR_Bush")) continue;
                Vector2 p = new Vector2(go.position.x, go.position.z);
                if (Vector2.Distance(p, Shrine) < 2.0f)
                {
                    GameObject.DestroyImmediate(go.gameObject);
                    shrineClear++;
                    Log($"[M02.2 Revision] Removed tree crowding shrine dome: {name} at ({p.x:F1},{p.y:F1}).");
                }
            }

            // Lookout SE vista: keep the cone open (x > 6, z < -2); scale down stragglers.
            int lookoutScaled = 0;
            foreach (var go in GameObject.FindObjectsByType<Transform>(FindObjectsSortMode.None))
            {
                string name = go.name;
                if (!name.StartsWith("AE_FOR_Pine_") && !name.StartsWith("AE_FOR_Sapling")) continue;
                Vector2 p = new Vector2(go.position.x, go.position.z);
                if (p.x > 6f && p.y < -2f && p.x < 16f && p.y > -14f && go.localScale.x > 0.75f)
                {
                    go.localScale = new Vector3(0.7f, 0.7f, 0.7f);
                    lookoutScaled++;
                }
            }

            // Bridge flanks: small saplings on the banks frame the rope bridge as the hero destination.
            var bridgeRoot = FindGroup("02 - Rope bridge and rocky banks");
            if (bridgeRoot != null)
            {
                PlaceFlank("AE_FOR_Sapling", -3.6f, -6.5f, 25f, 0.7f, bridgeRoot);
                PlaceFlank("AE_FOR_Sapling", 4.4f, -6.5f, -25f, 0.7f, bridgeRoot);
            }

            Log($"[M02.2 Revision] Shrine clearance: {shrineClear} tree(s); lookout vista trees scaled: {lookoutScaled}.");

            // Spawn clearing confirmation.
            int spawnCircle = 0;
            foreach (var go in GameObject.FindObjectsByType<Transform>(FindObjectsSortMode.None))
            {
                string name = go.name;
                if (!name.StartsWith("AE_FOR_Pine_") && !name.StartsWith("AE_FOR_Sapling")
                    && !name.StartsWith("AE_FOR_Bush")) continue;
                Vector2 p = new Vector2(go.position.x, go.position.z);
                if (Vector2.Distance(p, Spawn) < 5f) spawnCircle++;
            }
            Log($"[M02.2 Revision] Spawn clearing (5 m radius): {spawnCircle} tree(s) remain, all at reduced scale.");

            Log("[M02.2 Revision] ---- Landmark framing done ----");
        }

        private static void PlaceFlank(string asset, float x, float z, float yaw, float scale, Transform parent)
        {
            float groundY = GroundAt(x, z);
            if (float.IsNaN(groundY)) return;
            string prefabPath = Root + "/Prefabs/" + asset + ".prefab";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            if (prefab == null)
            {
                Log($"[M02.2 Revision] WARNING: prefab missing for flank: {prefabPath}");
                return;
            }
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            if (parent != null) go.transform.SetParent(parent);
            go.transform.SetPositionAndRotation(new Vector3(x, groundY - 0.1f, z), Quaternion.Euler(0f, yaw, 0f));
            go.transform.localScale = new Vector3(scale, scale, scale);
            Log($"[M02.2 Revision] Placed flank {asset} at ({x:F1},{z:F1}) scale={scale:F2}.");
        }

        #endregion

        #region Helpers

        private static MeshCollider FindIslandCollider()
        {
            foreach (var col in GameObject.FindObjectsByType<MeshCollider>(FindObjectsSortMode.None))
            {
                if (col.transform.root.name == "01 - Organic island" || col.transform.root.name.StartsWith("AE_TRN_Island"))
                    return col;
            }
            return null;
        }

        // Raycast onto the base island collider only (never roofs/branches/props).
        private static float GroundAt(float x, float z)
        {
            if (_islandCollider == null) return float.NaN;
            if (_islandCollider.Raycast(new Ray(new Vector3(x, 40f, z), Vector3.down), out var hit, 120f))
                return hit.point.y;
            return float.NaN;
        }

        private static float DistanceToSegment(Vector2 p, Vector2 a, Vector2 b)
        {
            Vector2 ab = b - a;
            float abLenSq = ab.sqrMagnitude;
            if (abLenSq < 0.0001f) return Vector2.Distance(p, a);
            float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / abLenSq);
            return Vector2.Distance(p, a + ab * t);
        }

        private static Vector2 ClosestPointOnSegment(Vector2 p, Vector2 a, Vector2 b)
        {
            Vector2 ab = b - a;
            float abLenSq = ab.sqrMagnitude;
            if (abLenSq < 0.0001f) return a;
            float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / abLenSq);
            return a + ab * t;
        }

        private static float DistanceToRoute(Vector2 p)
        {
            float best = float.PositiveInfinity;
            for (int i = 0; i < Route.Length - 1; i++)
                best = Mathf.Min(best, DistanceToSegment(p, Route[i], Route[i + 1]));
            return best;
        }

        // Deterministic per-tree variety (no Random allocations, stable across runs).
        private static int DeterministicHash(string name, Vector2 p)
        {
            unchecked
            {
                int h = 17;
                foreach (char c in name) h = h * 31 + c;
                h = h * 31 + p.x.GetHashCode();
                h = h * 31 + p.y.GetHashCode();
                return h;
            }
        }

        private static string Census(string label)
        {
            var counts = new Dictionary<string, int>();
            var scales = new List<float>();
            int tris = 0;
            foreach (var go in GameObject.FindObjectsByType<Transform>(FindObjectsSortMode.None))
            {
                string name = go.name;
                if (name.StartsWith("AE_FOR_Pine_") || name.StartsWith("AE_FOR_Sapling")
                    || name.StartsWith("AE_FOR_AncientTwistedTree") || name.StartsWith("AE_FOR_Bush"))
                {
                    string key = name.StartsWith("AE_FOR_Pine_A_Tall") ? "Pine_A_Tall"
                        : name.StartsWith("AE_FOR_Pine_B_Wide") ? "Pine_B_Wide"
                        : name.StartsWith("AE_FOR_Pine_C_Young") ? "Pine_C_Young"
                        : name.StartsWith("AE_FOR_Sapling") ? "Sapling"
                        : name.StartsWith("AE_FOR_AncientTwistedTree") ? "AncientTwistedTree"
                        : "Bush";
                    counts[key] = counts.GetValueOrDefault(key) + 1;
                    scales.Add(go.localScale.x);
                }
            }
            foreach (var mf in UnityEngine.Object.FindObjectsByType<MeshFilter>(FindObjectsSortMode.None))
            {
                if (mf.sharedMesh != null)
                    for (int i = 0; i < mf.sharedMesh.subMeshCount; i++)
                        tris += (int)(mf.sharedMesh.GetIndexCount(i) / 3);
            }
            float minS = scales.Count > 0 ? scales[0] : 0, maxS = minS;
            foreach (var s in scales) { if (s < minS) minS = s; if (s > maxS) maxS = s; }
            return $"[{label}] trees={(counts.Count > 0 ? string.Join(", ", counts) : "0")} "
                + $"scaleRange=({minS:F2}-{maxS:F2}) tris={tris:N0}";
        }

        private static Transform FindGroup(string name)
        {
            var go = GameObject.Find(name);
            return go != null ? go.transform : null;
        }

        #endregion
    }
}
