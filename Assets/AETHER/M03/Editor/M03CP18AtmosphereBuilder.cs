using System;
using System.IO;
using Aether.M01;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Aether.M03.Editor
{
    /// <summary>
    /// Checkpoint 18 scene wiring. Creates the M025.preCP18 rollback backup before any edit, then
    /// idempotently wires the three polish features into M02_ForestSanctuary_M025:
    /// an M03ShardAtmosphere root driven by the golden-hour sun, one pre-configured world-space
    /// dust system on the explorer, and M03PhotoMode on the main camera. Running it twice leaves
    /// the scene unchanged; it refuses to save unless every component reports complete wiring.
    /// </summary>
    public static class M03CP18AtmosphereBuilder
    {
        private const string ScenePath = "Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";
        private const string BackupPath = "Assets/AETHER/M02/Scenes/M025.preCP18.unity";
        private const string LogPath = "Logs/CP18/builder.log";

        private const string PlayerName = "Explorer - M02 placeholder";
        private const string CameraName = "Main Camera";
        private const string SunName = "Sun - golden hour";
        private const string IslandName = "01 - Floating island";
        private const string AtmosphereName = "CP18 Atmosphere";
        private const string DustName = "Footstep Dust";

        [MenuItem("AETHER/M03/CP18 Atmosphere, Dust & Photo Mode")]
        public static void Run()
        {
            Directory.CreateDirectory("Logs/CP18");
            Log("=== CP18 builder start ===");
            try
            {
                EnsureBackup();
                BuildScene();
                Log("=== CP18 builder done OK ===");
            }
            catch (Exception ex)
            {
                Log("FAILED: " + ex);
                throw;
            }
        }

        /// <summary>Batchmode entry point: Unity.exe -executeMethod ...M03CP18AtmosphereBuilder.BuildCP18</summary>
        public static void BuildCP18()
        {
            Run();
        }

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
            Log("BACKUP created: " + BackupPath);
        }

        private static void BuildScene()
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.path != ScenePath) throw new InvalidOperationException("Wrong scene open: " + scene.path);

            GameObject player = ResolvePlayer();
            Camera mainCamera = ResolveMainCamera();
            M01OrbitCamera orbit = mainCamera.GetComponent<M01OrbitCamera>();
            if (orbit == null) orbit = UnityEngine.Object.FindFirstObjectByType<M01OrbitCamera>();
            M01Input input = player.GetComponent<M01Input>();
            M01PlayerController controller = player.GetComponent<M01PlayerController>();
            M03GameFlowUI flow = UnityEngine.Object.FindFirstObjectByType<M03GameFlowUI>(FindObjectsInactive.Include);
            M03ExplorationHUD hud = UnityEngine.Object.FindFirstObjectByType<M03ExplorationHUD>(FindObjectsInactive.Include);
            M03AudioManager audioManager = UnityEngine.Object.FindFirstObjectByType<M03AudioManager>(FindObjectsInactive.Include);

            Bounds island = ResolveIslandBounds();
            Vector3 islandCenter = island.center;
            Vector3 fireflyCenter = new Vector3(island.center.x, island.max.y - 2f, island.center.z);
            Log($"ISLAND center={islandCenter:F2} size={island.size:F2} fireflyCenter={fireflyCenter:F2}");

            var atmosphere = WireAtmosphere(islandCenter, fireflyCenter);
            var dust = WireDust(player, audioManager);
            var photo = WirePhotoMode(mainCamera, orbit, input, controller, flow, hud, islandCenter);

            // Report and verify every component before touching the disk.
            bool atmosphereOk = atmosphere.HasCompleteWiring;
            bool dustOk = dust.HasCompleteWiring;
            bool photoOk = photo.HasCompleteWiring;
            Log($"ATMOSPHERE wiring={atmosphereOk}");
            Log($"DUST wiring={dustOk} child={DustName}");
            Log($"PHOTO wiring={photoOk} camera={mainCamera.name} islandRadius=45.0");
            if (!atmosphereOk || !dustOk || !photoOk)
                throw new InvalidOperationException(
                    $"Incomplete CP18 wiring (atmosphere={atmosphereOk}, dust={dustOk}, photo={photoOk})");

            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene)) throw new IOException("Scene save failed: " + ScenePath);
            AssetDatabase.SaveAssets();
            Log("SCENE saved: " + ScenePath);
        }

        private static M03ShardAtmosphere WireAtmosphere(Vector3 islandCenter, Vector3 fireflyCenter)
        {
            GameObject root = GameObject.Find(AtmosphereName);
            if (root == null)
            {
                root = new GameObject(AtmosphereName);
                root.transform.position = islandCenter;
            }
            var atmosphere = root.GetComponent<M03ShardAtmosphere>();
            if (atmosphere == null) atmosphere = root.AddComponent<M03ShardAtmosphere>();

            Light sun = ResolveSun();
            var so = new SerializedObject(atmosphere);
            SetObject(so, "sun", sun);
            SetVector(so, "fireflyCenter", fireflyCenter);
            SetFloat(so, "fireflyRadius", 12f);
            so.ApplyModifiedPropertiesWithoutUndo();
            Log("ATMOSPHERE sun=" + (sun != null ? sun.name : "missing") + " root=" + root.name);
            return atmosphere;
        }

        private static M03FootstepDust WireDust(GameObject player, M03AudioManager audioManager)
        {
            M03FootstepDust dust = player.GetComponentInChildren<M03FootstepDust>(true);
            GameObject dustRoot;
            if (dust == null)
            {
                dustRoot = new GameObject(DustName);
                dustRoot.transform.SetParent(player.transform, false);
                dustRoot.transform.localPosition = Vector3.zero;
                ParticleSystem system = dustRoot.AddComponent<ParticleSystem>();
                ConfigureDustSystem(system);
                dust = dustRoot.AddComponent<M03FootstepDust>();
            }
            else
            {
                dustRoot = dust.gameObject;
                ParticleSystem system = dust.GetComponent<ParticleSystem>();
                if (system == null) system = dustRoot.AddComponent<ParticleSystem>();
                ConfigureDustSystem(system);
            }

            var so = new SerializedObject(dust);
            SetObject(so, "player", player.GetComponent<M01PlayerController>());
            SetObject(so, "audioManager", audioManager);
            SetObject(so, "dust", dust.GetComponent<ParticleSystem>());
            so.ApplyModifiedPropertiesWithoutUndo();
            Log("DUST component on '" + dustRoot.name + "' parent=" + dustRoot.transform.parent.name
                + " audio=" + (audioManager != null ? audioManager.name : "missing"));
            return dust;
        }

        private static void ConfigureDustSystem(ParticleSystem system)
        {
            ParticleSystem.MainModule main = system.main;
            main.loop = true;
            main.playOnAwake = true;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.45f, 0.85f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(0.05f, 0.20f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.10f, 0.22f);
            main.startColor = new Color(0.78f, 0.72f, 0.60f, 0.55f);
            main.maxParticles = 32;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.gravityModifier = 0f;
            main.prewarm = false;

            ParticleSystem.EmissionModule emission = system.emission;
            emission.rateOverTime = 0f;

            ParticleSystem.ShapeModule shape = system.shape;
            shape.enabled = false;
        }

        private static M03PhotoMode WirePhotoMode(Camera mainCamera, M01OrbitCamera orbit, M01Input input,
            M01PlayerController controller, M03GameFlowUI flow, M03ExplorationHUD hud, Vector3 islandCenter)
        {
            var photo = mainCamera.GetComponent<M03PhotoMode>();
            if (photo == null) photo = mainCamera.gameObject.AddComponent<M03PhotoMode>();

            var so = new SerializedObject(photo);
            SetObject(so, "orbitCamera", orbit);
            SetObject(so, "input", input);
            SetObject(so, "player", controller);
            SetObject(so, "flow", flow);
            SetObject(so, "hud", hud);
            SetVector(so, "islandCenter", islandCenter);
            SetFloat(so, "islandRadius", 45f);
            so.ApplyModifiedPropertiesWithoutUndo();
            Log("PHOTO component on '" + mainCamera.name + "' orbit=" + (orbit != null)
                + " flow=" + (flow != null) + " hud=" + (hud != null) + " input=" + (input != null));
            return photo;
        }

        private static GameObject ResolvePlayer()
        {
            GameObject player = GameObject.Find(PlayerName);
            if (player == null)
            {
                var controller = UnityEngine.Object.FindFirstObjectByType<M01PlayerController>(FindObjectsInactive.Include);
                if (controller != null) player = controller.gameObject;
            }
            if (player == null) throw new InvalidOperationException("Player '" + PlayerName + "' not found.");
            if (player.GetComponent<M01PlayerController>() == null || player.GetComponent<M01Input>() == null)
                throw new InvalidOperationException("Player is missing M01PlayerController/M01Input.");
            return player;
        }

        private static Camera ResolveMainCamera()
        {
            Camera camera = Camera.main;
            if (camera == null)
            {
                GameObject found = GameObject.Find(CameraName);
                if (found != null) camera = found.GetComponent<Camera>();
            }
            if (camera == null) throw new InvalidOperationException("Main camera not found.");
            return camera;
        }

        private static Light ResolveSun()
        {
            GameObject found = GameObject.Find(SunName);
            if (found != null)
            {
                Light light = found.GetComponent<Light>();
                if (light != null) return light;
            }
            foreach (Light light in UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None))
                if (light.type == LightType.Directional) return light;
            foreach (Light light in UnityEngine.Object.FindObjectsByType<Light>(FindObjectsSortMode.None))
                if (light != null) return light;
            return null;
        }

        /// <summary>World-space bounds of the floating island, gathered from its own renderers so
        /// the firefly cloud sits over the playable top rather than the mesh pivot.</summary>
        private static Bounds ResolveIslandBounds()
        {
            GameObject island = GameObject.Find(IslandName);
            if (island == null) return new Bounds(new Vector3(0f, -4f, 0.5f), new Vector3(90f, 20f, 90f));

            bool any = false;
            Bounds bounds = new Bounds(island.transform.position, Vector3.zero);
            foreach (Renderer renderer in island.GetComponentsInChildren<Renderer>(true))
            {
                if (renderer == null) continue;
                if (!any) { bounds = renderer.bounds; any = true; }
                else bounds.Encapsulate(renderer.bounds);
            }
            if (!any) return new Bounds(island.transform.position, new Vector3(90f, 20f, 90f));
            return bounds;
        }

        private static void SetObject(SerializedObject so, string name, UnityEngine.Object value)
        {
            SerializedProperty property = Find(so, name);
            if (property != null) property.objectReferenceValue = value;
        }

        private static void SetVector(SerializedObject so, string name, Vector3 value)
        {
            SerializedProperty property = Find(so, name);
            if (property != null) property.vector3Value = value;
        }

        private static void SetFloat(SerializedObject so, string name, float value)
        {
            SerializedProperty property = Find(so, name);
            if (property != null) property.floatValue = value;
        }

        private static SerializedProperty Find(SerializedObject so, string name)
        {
            SerializedProperty property = so.FindProperty(name);
            if (property == null)
                throw new InvalidOperationException("Property '" + name + "' missing on " + so.targetObject.GetType().Name);
            return property;
        }

        private static void Log(string text)
        {
            Debug.Log("[CP18] " + text);
            Directory.CreateDirectory("Logs/CP18");
            File.AppendAllText(LogPath, DateTime.UtcNow.ToString("O") + " " + text + Environment.NewLine);
        }
    }
}
