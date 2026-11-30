using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

namespace Aether.M02.Editor
{
    /// <summary>
    /// M02.2 Forest Composition & Atmospheric Polish: incremental polish of the M02
    /// Sunset Isle scene. Creates a new scene M02_2_ForestPolish.unity from
    /// M02_SunsetIsle.unity, applies scoped forest/sky/landmark improvements, and saves.
    ///
    /// Scope (M02.2, incremental — NOT a rebuild):
    ///   Forest composition: reduce oversized trees near key views, create clearings
    ///   and view corridors, keep natural density away from primary routes.
    ///   Sky & atmosphere: warm peach/orange/muted lavender gradient, preserve the
    ///   approved golden-hour sun direction (SSW ~200° azimuth, 9° elevation).
    ///   Landmark polish: frame shrine, bridge, camp, lookout, and gorge for
    ///   stronger visual identity.
    ///
    /// Preserves: M01 camera/controller/player, all colliders/triggers/routes,
    /// the approved golden-hour lighting, source art, and the original M02 scene.
    ///
    /// Run via: AETHER/M02.2/Apply Forest Polish (Editor menu).
    /// </summary>
    public static class M02ForestPolish
    {
        public const string SourceScenePath = "Assets/AETHER/M02/Scenes/M02_SunsetIsle.unity";
        public const string OutputScenePath = "Assets/AETHER/M02/Scenes/M02_2_ForestPolish.unity";
        private const string Root = "Assets/AETHER/M02";

        // --- Approved golden-hour lighting (preserved from M02.1 design intent) ---
        private const float SunElevation = 9f;
        private const float SunAzimuth = 200f;   // SSW, inside the spawn vista
        private static readonly Color SunColor = new Color(1f, 0.86f, 0.62f);
        private const float SunIntensity = 1.5f;

        // --- Warm sky gradient: peach → orange → muted lavender ---
        private static readonly Color SkyTint = new Color(1.0f, 0.72f, 0.52f);   // warm peach
        private static readonly Color FogColor = new Color(0.95f, 0.82f, 0.70f);  // soft sand
        private const float FogStart = 60f;
        private const float FogEnd = 150f;

        private static readonly Color AmbientSky = new Color(1.0f, 0.78f, 0.62f);
        private static readonly Color AmbientEquator = new Color(0.75f, 0.55f, 0.42f);
        private static readonly Color AmbientGround = new Color(0.35f, 0.26f, 0.20f);

        [MenuItem("AETHER/M02.2/Apply Forest Polish")]
        public static void ApplyForestPolish()
        {
            if (!File.Exists(SourceScenePath))
                throw new FileNotFoundException("Source M02 scene not found: " + SourceScenePath);

            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                return;

            // Open the source scene.
            var scene = EditorSceneManager.OpenScene(SourceScenePath, OpenSceneMode.Single);
            Debug.Log("[M02.2] Opened source scene: " + SourceScenePath);

            // Save as the M02.2 scene (never overwrites the source).
            Directory.CreateDirectory(Path.GetDirectoryName(OutputScenePath));
            if (!EditorSceneManager.SaveScene(scene, OutputScenePath))
                throw new IOException("M02.2 scene save failed: " + OutputScenePath);
            Debug.Log("[M02.2] Created scene copy: " + OutputScenePath);

            // Apply polish passes.
            AdjustGoldenHourLighting();
            PolishForestComposition();
            ImproveSkyAndAtmosphere();
            PolishLandmarkFraming();

            if (!EditorSceneManager.SaveScene(scene, OutputScenePath))
                throw new IOException("M02.2 scene save failed: " + OutputScenePath);
            AssetDatabase.SaveAssets();
            Debug.Log("[M02.2] Forest polish complete. Scene saved: " + OutputScenePath);
        }

        #region Lighting (preserve approved golden-hour)

        private static void AdjustGoldenHourLighting()
        {
            // Preserve the approved golden-hour sun: SSW azimuth ~200°, low elevation 9°,
            // warm golden color. The whole critical path is walked into the light.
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
                var atm = GameObject.Find("12 - Sunset atmosphere");
                if (atm != null) sunGo.transform.SetParent(atm.transform);
                Debug.Log("[M02.2] Created sun light.");
            }

            sun.type = LightType.Directional;
            sun.color = SunColor;
            sun.intensity = SunIntensity;
            sun.shadows = LightShadows.Soft;
            sunGo.transform.rotation = Quaternion.Euler(SunElevation, SunAzimuth, 0f);
            RenderSettings.sun = sun;
        }

        #endregion

        #region Forest composition

        private static void PolishForestComposition()
        {
            // Reduce oversized trees near key viewpoints and routes, creating
            // open clearings and deliberate view corridors. Keep natural density
            // in forest areas away from primary routes. Never blindly delete.

            int scaled = 0;
            int repositioned = 0;

            foreach (var go in GameObject.FindObjectsByType<Transform>(FindObjectsSortMode.None))
            {
                string name = go.name;
                bool isTree = name.StartsWith("AE_FOR_Pine_") || name.StartsWith("AE_FOR_Sapling")
                    || name.StartsWith("AE_FOR_AncientTwistedTree");
                if (!isTree) continue;

                Vector3 p = go.position;

                // --- Spawn area (2, 12): open the arrival view ---
                if (IsNear(p, 2f, 12f, 7f))
                {
                    go.localScale = ScaleToward(go.localScale, 0.8f);
                    scaled++;
                }

                // --- Bridge approach: clear the path to the rope bridge ---
                else if (IsNear(p, 4f, -5f, 6f))
                {
                    go.localScale = ScaleToward(go.localScale, 0.75f);
                    scaled++;
                }

                // --- Shrine approach (-4.6, -12.7): clear the view to the dome ---
                else if (IsNear(p, -4f, 10f, 5f))
                {
                    go.localScale = ScaleToward(go.localScale, 0.8f);
                    scaled++;
                }

                // --- Lookout (8.5, -2): clear the SE vista cone ---
                else if (IsNear(p, 9f, 0f, 7f))
                {
                    go.localScale = ScaleToward(go.localScale, 0.8f);
                    scaled++;
                }

                // --- Camp (-8, 0.5): keep the Ancient Twisted Tree iconic, reduce neighbors ---
                else if (IsNear(p, -8f, 0f, 6f) && !name.StartsWith("AE_FOR_AncientTwistedTree"))
                {
                    go.localScale = ScaleToward(go.localScale, 0.85f);
                    scaled++;
                }
            }

            // Reposition a small number of trees that directly block key view cones.
            // Identified by approximate position from the baseline census.
            var reposition = new (float x, float z, string reason)[]
            {
                (4f, -5f, "pine directly on bridge approach centerline"),
                (-4f, 10f, "pine crowding shrine dome view"),
                (-7f, 8f, "pine walling lookout SE vista"),
                (11f, 1f, "pine walling lookout SE vista"),
            };

            foreach (var (x, z, reason) in reposition)
            {
                var target = FindTreeNear(x, z, 2f);
                if (target != null)
                {
                    // Move the tree 6m laterally to open the view, raycasting to the ground.
                    float groundY = GroundAt(x + 6f, z);
                    if (!float.IsNaN(groundY))
                    {
                        target.transform.position = new Vector3(x + 6f, groundY - 0.3f, z);
                        Debug.Log($"[M02.2] Repositioned tree near ({x},{z}) — {reason}.");
                        repositioned++;
                    }
                }
            }

            Debug.Log($"[M02.2] Forest composition: scaled {scaled} trees, repositioned {repositioned} blocking trees.");
        }

        private static Vector3 ScaleToward(Vector3 current, float target)
        {
            float t = Mathf.Clamp01((current.x - target) / 0.5f);
            float s = Mathf.Lerp(current.x, target, t);
            return new Vector3(s, s, s);
        }

        private static bool IsNear(Vector3 p, float cx, float cz, float radius)
        {
            return Mathf.Abs(p.x - cx) < radius && Mathf.Abs(p.z - cz) < radius;
        }

        private static GameObject FindTreeNear(float x, float z, float radius)
        {
            foreach (var go in GameObject.FindObjectsByType<Transform>(FindObjectsSortMode.None))
            {
                string name = go.name;
                if (!name.StartsWith("AE_FOR_Pine_") && !name.StartsWith("AE_FOR_Sapling")
                    && !name.StartsWith("AE_FOR_AncientTwistedTree"))
                    continue;
                Vector3 p = go.position;
                if (Mathf.Abs(p.x - x) < radius && Mathf.Abs(p.z - z) < radius)
                    return go.gameObject;
            }
            return null;
        }

        #endregion

        #region Sky and atmosphere

        private static void ImproveSkyAndAtmosphere()
        {
            // Warm peach/orange sky gradient with muted lavender tones away from the sun.
            // Preserves the golden-hour sun direction and warmth from M02.1.
            var shader = Shader.Find("Skybox/Procedural");
            if (shader != null)
            {
                var sky = new Material(shader) { name = "M02.2 Sunset sky" };
                sky.SetFloat("_SunSize", 0.065f);
                sky.SetFloat("_AtmosphereThickness", 1.05f);
                sky.SetFloat("_Exposure", 1.15f);
                sky.SetColor("_SkyTint", SkyTint);
                string skyPath = Root + "/Materials/Scene/M02.2 Sunset sky.mat";
                if (!File.Exists(skyPath))
                {
                    Directory.CreateDirectory(Path.GetDirectoryName(skyPath));
                    AssetDatabase.CreateAsset(sky, skyPath);
                }
                RenderSettings.skybox = sky;
            }

            // Warm fog for atmospheric depth — linear, modest range to keep routes readable.
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogStartDistance = FogStart;
            RenderSettings.fogEndDistance = FogEnd;
            RenderSettings.fogColor = FogColor;

            // Trilight ambient: warm peach sky, muted equator, deep ground for lavender depth.
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = AmbientSky;
            RenderSettings.ambientEquatorColor = AmbientEquator;
            RenderSettings.ambientGroundColor = AmbientGround;
        }

        #endregion

        #region Landmark framing

        private static void PolishLandmarkFraming()
        {
            // Frame key landmarks with vegetation and dressing so each reads as a
            // distinct destination. Preserves gameplay routes, triggers, and colliders.

            // --- Shrine (-4.6, -12.7): frame the courtyard approach ---
            var shrineRoot = FindGroup("03 - Reclaimed shrine courtyard");
            if (shrineRoot != null)
            {
                // Add a pair of young pines flanking the shrine approach for visual framing.
                PlaceFlank("AE_FOR_Pine_C_Young", -7f, -11f, 15f, 0.8f, shrineRoot);
                PlaceFlank("AE_FOR_Pine_C_Young", -2f, -11f, -15f, 0.8f, shrineRoot);
            }

            // --- Bridge approach: ensure the rope bridge reads as the hero landmark ---
            // (boulder already addressed by scale reduction in PolishForestComposition)

            // --- Lookout (8.5, -2): SE vista already cleared by tree scaling ---
            var lookoutRoot = FindGroup("05 - Woodland lookout");
            if (lookoutRoot != null)
            {
                // Add a small framing bush at the lookout edge to draw the eye outward.
                PlaceFlank("AE_FOR_Bush", 10f, -4f, 0f, 0.7f, lookoutRoot);
            }

            // --- Gorge (-17, -10): rim identity with backdrop spire ---
            var gorgeRoot = FindGroup("06 - Gorge passage");
            if (gorgeRoot != null)
            {
                PlaceFlank("AE_TRN_StoneSpire_A", -18.5f, -7f, 0f, 0.85f, gorgeRoot);
                PlaceFlank("AE_NAT_Boulder_C", -16.5f, -9.5f, 15f, 0.75f, gorgeRoot);
            }

            Debug.Log("[M02.2] Landmark framing applied to shrine, lookout, and gorge.");
        }

        private static void PlaceFlank(string asset, float x, float z, float yaw, float scale, Transform parent)
        {
            float groundY = GroundAt(x, z);
            if (float.IsNaN(groundY)) return;
            string prefabPath = Root + "/Prefabs/" + asset + ".prefab";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            if (prefab == null)
            {
                Debug.LogWarning("[M02.2] Prefab missing: " + prefabPath);
                return;
            }
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            go.transform.SetParent(parent);
            go.transform.SetPositionAndRotation(new Vector3(x, groundY - 0.1f, z), Quaternion.Euler(0f, yaw, 0f));
            go.transform.localScale = new Vector3(scale, scale, scale);
        }

        #endregion

        #region Helpers

        private static Transform FindGroup(string name)
        {
            var go = GameObject.Find(name);
            return go != null ? go.transform : null;
        }

        // Raycasts onto the base island collider only — avoids placing on roofs, branches, or props.
        private static float GroundAt(float x, float z)
        {
            var colliders = GameObject.FindObjectsByType<MeshCollider>(FindObjectsSortMode.None);
            foreach (var col in colliders)
            {
                if (col.transform.root.name == "01 - Organic island" || col.transform.root.name.StartsWith("AE_TRN_Island"))
                {
                    if (col.Raycast(new Ray(new Vector3(x, 40f, z), Vector3.down), out var hit, 120f))
                        return hit.point.y;
                }
            }
            return float.NaN;
        }

        #endregion
    }
}
