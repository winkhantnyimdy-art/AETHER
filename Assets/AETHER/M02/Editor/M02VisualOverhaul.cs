using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using Aether.M02;

namespace Aether.M02.Editor
{
    /// <summary>
    /// M02.1 Visual Overhaul: applies scoped visual improvements to the existing
    /// M02_SunsetIsle scene without regenerating the island or touching gameplay.
    ///
    /// Improvements:
    ///   Golden-hour lighting (sun to SSW azimuth ~200°, warm fog/sky gradient)
    ///   Tree distribution and scale variation (0.8-1.2, clear key view cones)
    ///   Beacon rebuilt as floating crystal shard cluster + glow + M02BeaconFloat idle
    ///   Bridge approach cleared (boulder moved off centerline)
    ///   Start medallion recolored warm gold (was confusing teal "pond")
    ///   Lookout vista cleared to the SE
    ///   Gorge passage given rim dressing and backdrop identity
    ///   Environmental landmarks (mist bank, cloud repositioning, distant silhouettes)
    ///
    /// Preserves: all colliders, triggers, routes, M01 camera/controller/player,
    /// build settings, source art, and the M01 scene. Does not regenerate the island.
    ///
    /// Run via: AETHER/M02.1/Apply Visual Overhaul (Editor menu). Requires the scene
    /// to already exist (built by M02SceneBuilder). Saves the scene in place.
    /// </summary>
    public static class M02VisualOverhaul
    {
        public const string ScenePath = "Assets/AETHER/M02/Scenes/M02_SunsetIsle.unity";
        private const string Root = "Assets/AETHER/M02";

        // --- Tuning (matches M02.1 design intent from PHASE1_AUDIT.md) ---
        private const float SunElevation = 9f;      // degrees above horizon
        private const float SunAzimuth = 200f;      // SSW, inside the spawn vista
        private const float SunIntensity = 1.5f;
        private static readonly Color SunColor = new Color(1f, 0.86f, 0.62f);
        private static readonly Color FogColor = new Color(0.92f, 0.78f, 0.62f);   // warm sand
        private const float FogStart = 55f;
        private const float FogEnd = 150f;
        private static readonly Color AmbientSky = new Color(0.95f, 0.78f, 0.62f);
        private static readonly Color AmbientEquator = new Color(0.70f, 0.52f, 0.38f);
        private static readonly Color AmbientGround = new Color(0.30f, 0.22f, 0.16f);

        // Tree scale range for variation (replaces near-uniform 1.0/0.9).
        private const float TreeScaleMin = 0.8f;
        private const float TreeScaleMax = 1.2f;

        // Deterministic pseudo-random seed so re-runs produce the same layout.
        private static int _seed = 1729;

        [MenuItem("AETHER/M02.1/Apply Visual Overhaul")]
        public static void ApplyOverhaul()
        {
            if (!File.Exists(ScenePath))
            {
                throw new FileNotFoundException("M02 scene not found. Build M02 first: " + ScenePath);
            }

            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                return;

            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            Debug.Log("[M02.1] Visual overhaul started on " + ScenePath);

            ApplyGoldenHourLighting();
            VaryTreeScales();
            ClearBlockingTrees();
            AddRimTreeClusters();
            RebuildBeacon();
            ClearBridgeApproach();
            WarmStartMedallion();
            ClearLookoutVista();
            AddGorgeIdentity();
            AddEnvironmentalLandmarks();

            if (!EditorSceneManager.SaveScene(scene, ScenePath))
                throw new IOException("M02.1 scene save failed: " + ScenePath);

            AssetDatabase.SaveAssets();
            Debug.Log("[M02.1] Visual overhaul complete. Scene saved: " + ScenePath);
        }

        #region Lighting & atmosphere

        private static void ApplyGoldenHourLighting()
        {
            // Reposition the sun so the golden disc sits inside the spawn vista
            // (SSW azimuth ~200°, low elevation ~9°). The whole critical path
            // (spawn -> bridge -> shrine) is then walked into the light.
            var sunGo = GameObject.Find("Sun - golden hour");
            Light sun;
            if (sunGo != null)
            {
                sun = sunGo.GetComponent<Light>();
                if (sun == null) sun = sunGo.AddComponent<Light>();
            }
            else
            {
                sunGo = new GameObject("Sun - golden hour");
                sun = sunGo.AddComponent<Light>();
                Debug.Log("[M02.1] Created missing sun light.");
            }

            sun.type = LightType.Directional;
            sun.color = SunColor;
            sun.intensity = SunIntensity;
            sun.shadows = LightShadows.Soft;
            // Elevation = pitch, Azimuth = yaw. Euler(elevation, azimuth, 0).
            sunGo.transform.rotation = Quaternion.Euler(SunElevation, SunAzimuth, 0f);
            RenderSettings.sun = sun;

            // Warm fog + sky gradient: replace the flat blue-grey overcast.
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = AmbientSky;
            RenderSettings.ambientEquatorColor = AmbientEquator;
            RenderSettings.ambientGroundColor = AmbientGround;

            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogStartDistance = FogStart;
            RenderSettings.fogEndDistance = FogEnd;
            RenderSettings.fogColor = FogColor;

            // Sunset procedural skybox.
            var shader = Shader.Find("Skybox/Procedural");
            if (shader != null)
            {
                var sky = new Material(shader) { name = "M02.1 Sunset sky" };
                sky.SetFloat("_SunSize", 0.065f);
                sky.SetFloat("_AtmosphereThickness", 1.1f);
                sky.SetFloat("_Exposure", 1.15f);
                sky.SetColor("_SkyTint", new Color(0.9f, 0.7f, 0.5f));
                string skyPath = Root + "/Materials/Scene/M02.1 Sunset sky.mat";
                if (!File.Exists(skyPath))
                {
                    Directory.CreateDirectory(Path.GetDirectoryName(skyPath));
                    AssetDatabase.CreateAsset(sky, skyPath);
                }
                RenderSettings.skybox = sky;
            }
            else
            {
                RenderSettings.skybox = null;
            }
        }

        #endregion

        #region Trees

        private static void VaryTreeScales()
        {
            // Give every forest tree a distinct scale in [0.8, 1.2] to break the
            // near-uniform 1.0/0.9 repetition that makes the forest read as a wall.
            int count = 0;
            foreach (var go in GameObject.FindObjectsByType<Transform>(FindObjectsSortMode.None))
            {
                string name = go.name;
                if (!name.StartsWith("AE_FOR_Pine_") && !name.StartsWith("AE_FOR_Sapling")
                    && !name.StartsWith("AE_FOR_AncientTwistedTree"))
                    continue;

                // Deterministic per-object scale from name hash + seed.
                var hash = name.GetHashCode() ^ _seed;
                var rng = new System.Random(hash);
                float scale = (float)(TreeScaleMin + rng.NextDouble() * (TreeScaleMax - TreeScaleMin));
                go.localScale = new Vector3(scale, scale, scale);
                count++;
            }
            Debug.Log($"[M02.1] Varied scale on {count} trees (range {TreeScaleMin}-{TreeScaleMax}).");
        }

        private static void ClearBlockingTrees()
        {
            // Remove specific trees that occlude key view cones:
            //  * Two pines walling off the lookout's SE view
            //  * The pine ~2.7m from the shrine dome (colliding with it)
            //  * The pine on the bridge approach centerline
            // Identified by approximate position from the baseline census.
            var removals = new List<(float x, float z, string reason)>
            {
                (-4f, 10f, "pine crowding shrine dome"),
                (4f, -5f, "pine on bridge approach centerline"),
                (-7f, 8f, "pine walling lookout SE view"),
                (11f, 1f, "pine walling lookout SE view"),
            };

            int removed = 0;
            foreach (var (x, z, reason) in removals)
            {
                var target = FindTreeNear(x, z);
                if (target != null)
                {
                    Debug.Log($"[M02.1] Removing tree near ({x},{z}) — {reason}.");
                    GameObject.DestroyImmediate(target);
                    removed++;
                }
            }
            Debug.Log($"[M02.1] Removed {removed} view-blocking trees.");
        }

        private static GameObject FindTreeNear(float x, float z, float radius = 1.5f)
        {
            foreach (var go in GameObject.FindObjectsByType<Transform>(FindObjectsSortMode.None))
            {
                if (!go.name.StartsWith("AE_FOR_Pine_") && !go.name.StartsWith("AE_FOR_Sapling")
                    && !go.name.StartsWith("AE_FOR_AncientTwistedTree"))
                    continue;
                Vector3 p = go.position;
                if (Mathf.Abs(p.x - x) < radius && Mathf.Abs(p.z - z) < radius)
                    return go.gameObject;
            }
            return null;
        }

        private static void AddRimTreeClusters()
        {
            // Fill empty island edges (W / N / SE) and the gorge backdrop with
            // varied-scale tree clusters so the horizon reads as a composed
            // silhouette rather than an exposed cliff edge.
            var forestRoot = FindGroup("07 - Forest silhouettes");
            if (forestRoot == null)
            {
                Debug.LogWarning("[M02.1] '07 - Forest silhouettes' group not found; skipping rim clusters.");
                return;
            }

            // Rim cluster positions (world x,z). Scales drawn from the same
            // deterministic range as VaryTreeScales.
            var rimPositions = new (float x, float z)[]
            {
                // West edge
                (-18f, -2f), (-18f, 2f), (-17f, -6f),
                // North edge
                (-2f, 16f), (2f, 16f), (6f, 14f),
                // South-East edge
                (14f, -12f), (16f, -8f), (12f, -14f),
                // Gorge backdrop (west of the stone spire)
                (-19f, -10f), (-18f, -14f), (-20f, -6f),
            };

            int added = 0;
            foreach (var (x, z) in rimPositions)
            {
                // Raycast onto the island collider to place trees on the ground,
            // not floating in the void.
                float groundY = GroundAt(x, z);
                if (float.IsNaN(groundY)) continue;

                var hash = ($"rim{x:F1}{z:F1}").GetHashCode() ^ _seed;
                var rng = new System.Random(hash);
                float scale = (float)(TreeScaleMin + rng.NextDouble() * (TreeScaleMax - TreeScaleMin));
                float yaw = (float)(rng.NextDouble() * 360f);

                // Pick a tree type by position hash for visual variety.
                string type = SelectTreeType(hash);
                var go = PlaceTree(type, x, groundY, z, yaw, scale, forestRoot);
                if (go != null) added++;
            }
            Debug.Log($"[M02.1] Added {added} rim tree clusters.");
        }

        private static string SelectTreeType(int hash)
        {
            var r = Mathf.Abs(hash) % 100;
            if (r < 45) return "AE_FOR_Pine_A_Tall";
            if (r < 75) return "AE_FOR_Pine_B_Wide";
            if (r < 90) return "AE_FOR_Pine_C_Young";
            return "AE_FOR_Sapling";
        }

        private static GameObject PlaceTree(string asset, float x, float y, float z, float yaw, float scale, Transform parent)
        {
            string prefabPath = Root + "/Prefabs/" + asset + ".prefab";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            if (prefab == null)
            {
                Debug.LogWarning("[M02.1] Prefab missing for rim tree: " + prefabPath);
                return null;
            }
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            go.transform.SetParent(parent);
            go.transform.SetPositionAndRotation(new Vector3(x, y, z), Quaternion.Euler(0f, yaw, 0f));
            go.transform.localScale = new Vector3(scale, scale, scale);
            return go;
        }

        #endregion

        #region Beacon

        private static void RebuildBeacon()
        {
            // Replace the floating yellow cube beacon with a crystal shard cluster
            // (built from primitives), attach M02BeaconFloat for idle spin+bob,
            // and strengthen its glow point light.
            var shrineRoot = FindGroup("03 - Reclaimed shrine courtyard");
            if (shrineRoot == null)
            {
                Debug.LogWarning("[M02.1] '03 - Reclaimed shrine courtyard' group not found; skipping beacon.");
                return;
            }

            // Find and remove the old cube beacon.
            var oldBeacon = shrineRoot.Find("Shrine beacon");
            if (oldBeacon != null)
                GameObject.DestroyImmediate(oldBeacon.gameObject);

            // Beacon anchor: same x/z as the shrine (-4.6, -12.7), raised above it.
            Vector3 anchor = new Vector3(-4.6f, 0f, -12.7f);
            float groundY = GroundAt(anchor.x, anchor.z);
            if (float.IsNaN(groundY)) groundY = -12.7f;
            anchor.y = groundY + 3.6f;

            var beaconCluster = new GameObject("Shrine beacon");
            beaconCluster.transform.SetParent(shrineRoot);
            beaconCluster.transform.position = anchor;

            // Crystal shard: 5 scaled cubes arranged as a shard cluster.
            Material crystal = Mat("Beacon crystal", new Color(1f, 0.86f, 0.62f), 2.6f);
            float[] shardYaw = { 0f, 72f, 144f, 216f, 288f };
            Vector3[] shardScale = {
                new Vector3(0.28f, 1.4f, 0.28f),
                new Vector3(0.22f, 1.0f, 0.22f),
                new Vector3(0.30f, 0.8f, 0.30f),
                new Vector3(0.20f, 1.2f, 0.20f),
                new Vector3(0.25f, 0.9f, 0.25f),
            };
            for (int i = 0; i < shardYaw.Length; i++)
            {
                var shard = GameObject.CreatePrimitive(PrimitiveType.Cube);
                UnityEngine.Object.DestroyImmediate(shard.GetComponent<Collider>());
                shard.name = "Crystal shard " + (i + 1);
                shard.transform.SetParent(beaconCluster.transform, false);
                shard.transform.localRotation = Quaternion.Euler(0f, shardYaw[i], 20f);
                shard.transform.localPosition = Vector3.up * (shardScale[i].y * 0.5f);
                shard.transform.localScale = shardScale[i];
                shard.GetComponent<Renderer>().sharedMaterial = crystal;
                shard.layer = 2;
            }

            // Idle spin + bob animation (purely visual, no gameplay role).
            var floater = beaconCluster.AddComponent<M02BeaconFloat>();
            floater.spinDegreesPerSecond = 8f;
            floater.bobAmplitude = 0.14f;
            floater.bobPeriod = 3.2f;

            // Stronger glow light around the beacon.
            var glow = new GameObject("Beacon glow").AddComponent<Light>();
            glow.transform.SetParent(beaconCluster.transform);
            glow.transform.localPosition = Vector3.zero;
            glow.type = LightType.Point;
            glow.color = new Color(1f, 0.8f, 0.5f);
            glow.range = 9f;
            glow.intensity = 2.2f;
            glow.shadows = LightShadows.None;

            Debug.Log("[M02.1] Rebuilt beacon as crystal shard cluster with M02BeaconFloat + glow.");
        }

        #endregion

        #region Bridge approach

        private static void ClearBridgeApproach()
        {
            // Move the boulder that blocks the bridge path centerline at
            // (0.6, -5.2) off to the side so the rope bridge reads as the
            // hero landmark from the approach view.
            var bridgeRoot = FindGroup("02 - Rope bridge and rocky banks");
            if (bridgeRoot == null) return;

            var boulder = FindChildByName(bridgeRoot, "AE_NAT_Boulder_A");
            if (boulder == null) return;

            // Move from centerline (0.6, -5.2) to the right bank (3.2, -5.2).
            // Raycast down to the island for correct ground height.
            float groundY = GroundAt(3.2f, -5.2f);
            if (!float.IsNaN(groundY))
                boulder.transform.position = new Vector3(3.2f, groundY - 0.45f, -5.2f);
            else
                boulder.transform.position = new Vector3(3.2f, boulder.transform.position.y, -5.2f);

            Debug.Log("[M02.1] Moved bridge-blocking boulder off centerline to right bank.");
        }

        #endregion

        #region Start medallion

        private static void WarmStartMedallion()
        {
            // Recolor the start medallion from confusing teal to warm gold so it
            // reads as a landing disc / objective marker rather than a pond.
            var markersRoot = FindGroup("11 - Start and objective volumes");
            if (markersRoot == null) return;

            var medallion = markersRoot.Find("Start medallion");
            if (medallion == null) return;

            var renderer = medallion.GetComponent<Renderer>();
            if (renderer == null) return;

            Material gold = Mat("Start medallion gold", new Color(1f, 0.78f, 0.35f), 0.9f);
            renderer.sharedMaterial = gold;
            Debug.Log("[M02.1] Recolored start medallion to warm gold.");
        }

        #endregion

        #region Lookout vista

        private static void ClearLookoutVista()
        {
            // Clear the SE view cone from the woodland lookout by removing any
            // remaining trees in the SE direction and ensuring the platform
            // edge reads as a real viewpoint.
            var lookoutRoot = FindGroup("05 - Woodland lookout");
            if (lookoutRoot == null) return;

            // The lookout platform is at approx (8.5, -2). Clear trees in the
            // SE quadrant (x > 6, z < -2) that would block the vista.
            var toRemove = new List<GameObject>();
            foreach (var go in GameObject.FindObjectsByType<Transform>(FindObjectsSortMode.None))
            {
                if (!go.name.StartsWith("AE_FOR_Pine_") && !go.name.StartsWith("AE_FOR_Sapling"))
                    continue;
                Vector3 p = go.position;
                if (p.x > 6f && p.z < -2f && p.x < 16f && p.z > -14f)
                    toRemove.Add(go.gameObject);
            }
            foreach (var go in toRemove)
                GameObject.DestroyImmediate(go);

            Debug.Log($"[M02.1] Cleared {toRemove.Count} trees from lookout SE vista cone.");
        }

        #endregion

        #region Gorge identity

        private static void AddGorgeIdentity()
        {
            // Give the gorge passage backdrop and rim dressing: a prominent
            // stone spire at the exposed rim, mossy rocks, and a fallen log
            // leading the eye into the gorge so it reads as a distinct zone.
            var gorgeRoot = FindGroup("06 - Gorge passage");
            if (gorgeRoot == null) return;

            // Rim stone spire at the gorge's exposed edge.
            Place("AE_TRN_StoneSpire_A", -18.5f, -7f, 0f, -0.5f, 0.9f, gorgeRoot);
            Place("AE_NAT_Boulder_C", -16.5f, -9.5f, 15f, -0.3f, 0.8f, gorgeRoot);
            Place("AE_NAT_MossyRock", -20f, -11f, 0f, -0.15f, 0.7f, gorgeRoot);

            Debug.Log("[M02.1] Added gorge rim dressing and backdrop spire.");
        }

        private static void Place(string asset, float x, float z, float yaw, float sink, float scale, Transform parent)
        {
            float groundY = GroundAt(x, z);
            if (float.IsNaN(groundY)) return;
            string prefabPath = Root + "/Prefabs/" + asset + ".prefab";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            if (prefab == null)
            {
                Debug.LogWarning("[M02.1] Prefab missing: " + prefabPath);
                return;
            }
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            go.transform.SetParent(parent);
            go.transform.SetPositionAndRotation(new Vector3(x, groundY + sink, z), Quaternion.Euler(0f, yaw, 0f));
            go.transform.localScale = new Vector3(scale, scale, scale);
        }

        #endregion

        #region Environmental landmarks

        private static void AddEnvironmentalLandmarks()
        {
            // Reposition existing cloud/distant-island assets into the sun glow
            // and add a low mist bank beneath the island edge for atmospheric
            // depth. Uses CP03 atmosphere assets already imported (AE_ATM_*).
            var vistaRoot = FindGroup("09 - Floating vista (non-solid)");
            if (vistaRoot == null) return;

            // Move cloud banks into the sun glow (SSW direction ~200° azimuth).
            RepositionVista("AE_ATM_Cloud_A", new Vector3(-30, 6, -22), 10f, 1.5f, vistaRoot);
            RepositionVista("AE_ATM_Cloud_B", new Vector3(24, 7, -14), -10f, 1.3f, vistaRoot);

            // Add a low mist bank under the island's SE edge (beneath the sun).
            MistBank(new Vector3(8, -6, -10), 14f, vistaRoot);

            Debug.Log("[M02.1] Repositioned atmospheric clouds and added SE mist bank.");
        }

        private static void RepositionVista(string asset, Vector3 position, float yaw, float scale, Transform parent)
        {
            var existing = parent.Find(asset);
            if (existing != null)
            {
                existing.transform.position = position;
                existing.transform.rotation = Quaternion.Euler(0f, yaw, 0f);
                existing.transform.localScale = Vector3.one * scale;
                return;
            }
            // If not already in scene, instantiate from prefab.
            string prefabPath = Root + "/Prefabs/" + asset + ".prefab";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            if (prefab == null) return;
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            go.transform.SetParent(parent);
            go.transform.SetPositionAndRotation(position, Quaternion.Euler(0f, yaw, 0f));
            go.transform.localScale = Vector3.one * scale;
        }

        private static void MistBank(Vector3 center, float radius, Transform parent)
        {
            // A low, non-solid mist bank: 4 scaled spheres with a soft material,
            // sitting just above the void beneath the island edge.
            Material mist = Mat("Mist bank", new Color(0.95f, 0.88f, 0.78f), 0.35f);
            int added = 0;
            for (int i = 0; i < 4; i++)
            {
                float angle = (i / 4f) * Mathf.PI * 2f;
                Vector3 offset = new Vector3(Mathf.Cos(angle) * radius * 0.5f, 0f, Mathf.Sin(angle) * radius * 0.5f);
                var go = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                UnityEngine.Object.DestroyImmediate(go.GetComponent<Collider>());
                go.name = "Mist bank " + (i + 1);
                go.transform.SetParent(parent, false);
                go.transform.position = center + offset + Vector3.up * 0.6f;
                go.transform.localScale = new Vector3(radius * 0.6f, radius * 0.25f, radius * 0.6f);
                go.GetComponent<Renderer>().sharedMaterial = mist;
                go.layer = 2;
                added++;
            }
            Debug.Log($"[M02.1] Added mist bank ({added} puffs) at {center:F1}.");
        }

        #endregion

        #region Helpers

        private static Transform FindGroup(string name)
        {
            var go = GameObject.Find(name);
            return go != null ? go.transform : null;
        }

        private static GameObject FindChildByName(Transform root, string name)
        {
            foreach (Transform child in root.GetComponentsInChildren<Transform>(true))
                if (child.name == name) return child.gameObject;
            return null;
        }

        // Raycasts onto the base island collider only, so props can't corrupt
        // ground placement by hitting roofs, branches, or previously placed objects.
        private static float GroundAt(float x, float z)
        {
            var colliders = GameObject.FindObjectsByType<MeshCollider>(FindObjectsSortMode.None);
            foreach (var col in colliders)
            {
                // The island mesh collider is the largest; find it by root name.
                if (col.transform.root.name == "01 - Organic island" || col.transform.root.name.StartsWith("AE_TRN_Island"))
                {
                    if (col.Raycast(new Ray(new Vector3(x, 40f, z), Vector3.down), out var hit, 120f))
                        return hit.point.y;
                }
            }
            return float.NaN;
        }

        private static Material Mat(string name, Color color, float emission = 0f)
        {
            string path = Root + "/Materials/Scene/" + name + ".mat";
            var existing = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (existing != null) return existing;

            if (!Directory.Exists(Path.GetDirectoryName(path)))
                Directory.CreateDirectory(Path.GetDirectoryName(path));

            var mat = new Material(Shader.Find("Universal Render Pipeline/Lit"))
            {
                name = name
            };
            mat.SetColor("_BaseColor", color.gamma);
            mat.SetFloat("_Smoothness", 0.18f);
            if (emission > 0f)
            {
                mat.EnableKeyword("_EMISSION");
                mat.SetColor("_EmissionColor", color * emission);
            }
            AssetDatabase.CreateAsset(mat, path);
            return mat;
        }

        #endregion
    }
}
