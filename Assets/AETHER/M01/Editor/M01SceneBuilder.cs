using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace Aether.M01.Editor
{
    /// <summary>One-time scene authoring, not a runtime generator. Never replaces an existing scene.</summary>
    public static class M01SceneBuilder
    {
        public const string ScenePath = "Assets/AETHER/M01/Scenes/M01_PlayableIsland.unity";
        private const string MaterialsPath = "Assets/AETHER/M01/Materials";

        [MenuItem("AETHER/M01/Create playable island (new only)")]
        public static void CreateScene()
        {
            if (File.Exists(ScenePath))
                throw new InvalidOperationException("M01 already exists. Open it instead; scene overwrites are forbidden.");
            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            var actions = AssetDatabase.LoadAssetAtPath<InputActionAsset>("Assets/InputSystem_Actions.inputactions");
            if (actions == null) throw new InvalidOperationException("Existing input asset not found.");
            Shader lit = Shader.Find("Universal Render Pipeline/Lit");
            if (lit == null) throw new InvalidOperationException("The installed URP Lit shader is unavailable.");

            Directory.CreateDirectory(Path.GetDirectoryName(ScenePath));
            Directory.CreateDirectory(MaterialsPath);
            AssetDatabase.Refresh();
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var grass = Material("Meadow", new Color(0.23f, 0.43f, 0.34f), lit);
            var rock = Material("Island stone", new Color(0.24f, 0.32f, 0.37f), lit);
            var platform = Material("Route platforms", new Color(0.47f, 0.59f, 0.58f), lit);
            var gold = Material("Trail gold", new Color(1f, 0.69f, 0.23f), lit);
            var teal = Material("Explorer teal", new Color(0.1f, 0.65f, 0.72f), lit);
            var dark = Material("Explorer boots", new Color(0.12f, 0.2f, 0.26f), lit);
            var beacon = Material("Beacon", new Color(0.42f, 0.94f, 0.91f), lit, true);

            Transform terrain = new GameObject("01 - Test island (solid colliders)").transform;
            Shape("Island rock", PrimitiveType.Cube, new Vector3(0, -1.5f, 8),
                new Vector3(24, 2.6f, 38), rock, terrain);
            Shape("Meadow surface", PrimitiveType.Cube, new Vector3(0, -0.12f, 8),
                new Vector3(24.2f, 0.24f, 38.2f), grass, terrain);
            for (int i = 0; i < 7; i++)
            {
                float z = -8 + i * 5.5f;
                Shape("West rim stone " + i, PrimitiveType.Cube, new Vector3(-11.5f, -0.5f, z),
                    new Vector3(2.1f, 2.3f, 3.7f), rock, terrain).transform.rotation = Quaternion.Euler(0, 15 + i * 9, 8);
                Shape("East rim stone " + i, PrimitiveType.Cube, new Vector3(11.5f, -0.5f, z + 1),
                    new Vector3(2.1f, 2.2f, 3.4f), rock, terrain).transform.rotation = Quaternion.Euler(0, -12 - i * 11, -8);
            }

            Transform route = new GameObject("02 - Golden route (0.7m rises, 1m gaps)").transform;
            Platform("01 - First jump", 2, 0.7f, platform, gold, route);
            Platform("02 - Second jump", 6, 1.4f, platform, gold, route);
            Platform("03 - Third jump", 10, 2.1f, platform, gold, route);
            Shape("Destination terrace", PrimitiveType.Cube, new Vector3(0, 1.4f, 16),
                new Vector3(10, 2.8f, 7), platform, route);
            for (int i = 0; i < 4; i++)
                Shape("Approach trail " + i, PrimitiveType.Cube, new Vector3(0, 0.025f, -5.5f + i * 1.6f),
                    new Vector3(0.7f, 0.05f, 0.45f), gold, route, false);
            Shape("Terrace trail", PrimitiveType.Cube, new Vector3(0, 2.825f, 14.5f),
                new Vector3(0.7f, 0.05f, 1.2f), gold, route, false);

            Transform obstacles = new GameObject("03 - Collision practice").transform;
            Shape("Low jump block", PrimitiveType.Cube, new Vector3(-5, 0.45f, -1), new Vector3(3, 0.9f, 2), rock, obstacles);
            Shape("Tall solid obstacle", PrimitiveType.Cube, new Vector3(-6, 1.5f, 6), new Vector3(3, 3, 3), rock, obstacles);
            Shape("Camera lane inner wall", PrimitiveType.Cube, new Vector3(5.5f, 1.8f, 1), new Vector3(0.6f, 3.6f, 10), rock, obstacles);
            Shape("Camera lane outer wall", PrimitiveType.Cube, new Vector3(10, 1.8f, 1), new Vector3(0.6f, 3.6f, 10), rock, obstacles);
            Shape("Low ceiling - head collision", PrimitiveType.Cube, new Vector3(7.75f, 2.8f, 5), new Vector3(5.1f, 0.5f, 2), platform, obstacles);

            Transform markers = new GameObject("04 - Start and destination").transform;
            Transform spawn = new GameObject("START - respawn point").transform;
            spawn.SetParent(markers);
            spawn.position = new Vector3(0, 0.08f, -7);
            Shape("Start pad", PrimitiveType.Cylinder, new Vector3(0, 0.02f, -7),
                new Vector3(2, 0.02f, 2), teal, markers, false);
            for (int side = -1; side <= 1; side += 2)
            {
                Shape("Start post", PrimitiveType.Cube, new Vector3(side * 1.7f, 0.65f, -7),
                    new Vector3(0.18f, 1.3f, 0.18f), gold, markers);
                Shape("Destination pillar", PrimitiveType.Cube, new Vector3(side * 2.5f, 4.3f, 17.5f),
                    new Vector3(0.65f, 3, 0.65f), rock, markers);
                Shape("Destination light", PrimitiveType.Sphere, new Vector3(side * 2.5f, 5.9f, 17.5f),
                    Vector3.one * 0.65f, beacon, markers, false);
            }
            Shape("Beacon plinth", PrimitiveType.Cylinder, new Vector3(0, 2.85f, 17),
                new Vector3(2.6f, 0.05f, 2.6f), gold, markers, false);
            var crystal = Shape("DESTINATION - beacon", PrimitiveType.Cube, new Vector3(0, 4.2f, 17),
                new Vector3(0.7f, 1.4f, 0.7f), beacon, markers, false);
            crystal.transform.rotation = Quaternion.Euler(0, 45, 35);
            var goal = new GameObject("Destination volume (explicit bounds check)");
            goal.transform.SetParent(markers);
            goal.transform.position = new Vector3(0, 3.8f, 17);
            BoxCollider destination = goal.AddComponent<BoxCollider>();
            destination.isTrigger = true;
            destination.size = new Vector3(4, 2, 3);

            var hero = new GameObject("Explorer - M01 placeholder");
            hero.layer = 2; // Built-in Ignore Raycast. No TagManager/physics-setting edits.
            hero.transform.position = spawn.position;
            CharacterController controller = hero.AddComponent<CharacterController>();
            controller.height = 1.8f;
            controller.radius = 0.35f;
            controller.center = new Vector3(0, 0.9f, 0);
            controller.skinWidth = 0.035f;
            controller.minMoveDistance = 0f;
            controller.stepOffset = 0.3f;
            controller.slopeLimit = 50f;
            M01Input input = hero.AddComponent<M01Input>();
            M01PlayerController motor = hero.AddComponent<M01PlayerController>();
            SetReference(input, "sourceActions", actions);
            SetReference(motor, "spawnPoint", spawn);
            Shape("Body", PrimitiveType.Capsule, spawn.position + new Vector3(0, 0.92f, 0),
                new Vector3(0.62f, 0.66f, 0.62f), teal, hero.transform, false);
            Shape("Head", PrimitiveType.Sphere, spawn.position + new Vector3(0, 1.62f, 0),
                Vector3.one * 0.43f, gold, hero.transform, false);
            Shape("Forward indicator", PrimitiveType.Cube, spawn.position + new Vector3(0, 1.05f, 0.33f),
                new Vector3(0.24f, 0.22f, 0.15f), gold, hero.transform, false);
            Shape("Backpack", PrimitiveType.Cube, spawn.position + new Vector3(0, 1.05f, -0.32f),
                new Vector3(0.43f, 0.52f, 0.24f), dark, hero.transform, false);

            var cameraObject = new GameObject("Main Camera");
            cameraObject.tag = "MainCamera";
            Camera camera = cameraObject.AddComponent<Camera>();
            camera.nearClipPlane = 0.1f;
            camera.farClipPlane = 250;
            camera.fieldOfView = 60;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(0.45f, 0.64f, 0.7f);
            cameraObject.AddComponent<AudioListener>();
            M01OrbitCamera orbit = cameraObject.AddComponent<M01OrbitCamera>();
            SetReference(orbit, "player", motor);
            SetReference(orbit, "input", input);
            SetReference(motor, "movementCamera", camera.transform);
            camera.transform.rotation = Quaternion.Euler(22, 0, 0);
            camera.transform.position = spawn.position + Vector3.up * 1.4f + camera.transform.rotation * Vector3.back * 6;

            M01Route objective = new GameObject("M01 - Route and controls").AddComponent<M01Route>();
            SetReference(objective, "player", motor);
            SetReference(objective, "input", input);
            SetReference(objective, "orbitCamera", orbit);
            SetReference(objective, "destination", destination);

            var sun = new GameObject("Sun - warm directional").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.color = new Color(1f, 0.88f, 0.69f);
            sun.intensity = 1.7f;
            sun.shadows = LightShadows.Soft;
            sun.transform.rotation = Quaternion.Euler(46, -32, 0);
            RenderSettings.sun = sun;
            RenderSettings.skybox = null;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(0.58f, 0.68f, 0.76f);
            RenderSettings.ambientEquatorColor = new Color(0.43f, 0.5f, 0.5f);
            RenderSettings.ambientGroundColor = new Color(0.22f, 0.27f, 0.3f);
            RenderSettings.fog = true;
            RenderSettings.fogColor = camera.backgroundColor;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogStartDistance = 45;
            RenderSettings.fogEndDistance = 140;

            if (!EditorSceneManager.SaveScene(scene, ScenePath)) throw new IOException("Could not save M01 scene.");
            AssetDatabase.SaveAssets();
            Debug.Log("M01 scene created and saved: " + ScenePath + ". Existing scenes and build settings were not changed.");
        }

        [MenuItem("AETHER/M01/Open playable island")]
        public static void OpenScene()
        {
            if (!File.Exists(ScenePath)) throw new FileNotFoundException("Create the M01 scene first.", ScenePath);
            if (Application.isBatchMode || EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
        }

        // Optional command-line entry point for a real interactive editor session, not a test runner.
        public static void OpenAndPlay()
        {
            if (!File.Exists(ScenePath)) throw new FileNotFoundException("Create the M01 scene first.", ScenePath);
            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            EditorApplication.delayCall += () =>
            {
                if (SceneManager.GetActiveScene().path != ScenePath) return;
                EditorApplication.ExecuteMenuItem("Window/General/Game");
                EditorApplication.EnterPlaymode();
            };
        }

        private static void Platform(string name, float z, float top, Material stone, Material gold, Transform parent)
        {
            Shape(name, PrimitiveType.Cube, new Vector3(0, top * 0.5f, z), new Vector3(4, top, 3), stone, parent);
            Shape(name + " - gold landing marker", PrimitiveType.Cube, new Vector3(0, top + 0.025f, z),
                new Vector3(0.7f, 0.05f, 0.7f), gold, parent, false);
        }

        private static Material Material(string name, Color color, Shader shader, bool emissive = false)
        {
            string path = MaterialsPath + "/" + name + ".mat";
            if (File.Exists(path)) throw new IOException("Refusing to overwrite material: " + path);
            var material = new Material(shader) { name = name };
            material.SetColor("_BaseColor", color);
            material.SetFloat("_Smoothness", 0.18f);
            if (emissive)
            {
                material.EnableKeyword("_EMISSION");
                material.SetColor("_EmissionColor", color * 1.2f);
            }
            AssetDatabase.CreateAsset(material, path);
            return material;
        }

        private static GameObject Shape(string name, PrimitiveType type, Vector3 position, Vector3 scale,
            Material material, Transform parent, bool solid = true)
        {
            GameObject obj = GameObject.CreatePrimitive(type);
            obj.name = name;
            obj.transform.SetParent(parent);
            obj.transform.position = position;
            obj.transform.localScale = scale;
            obj.GetComponent<Renderer>().sharedMaterial = material;
            if (!solid)
            {
                UnityEngine.Object.DestroyImmediate(obj.GetComponent<Collider>());
                obj.layer = 2;
            }
            return obj;
        }

        private static void SetReference(UnityEngine.Object target, string field, UnityEngine.Object value)
        {
            var serialized = new SerializedObject(target);
            serialized.FindProperty(field).objectReferenceValue = value;
            serialized.ApplyModifiedPropertiesWithoutUndo();
        }
    }
}
