using System;
using System.Collections.Generic;
using System.IO;
using Aether.M01;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

namespace Aether.M02.Editor
{
    /// <summary>
    /// Builds M02_Reborn.unity from scratch — a fresh floating-island composition in a
    /// cozy-fantasy art direction (warm golden-hour sunset, peach/amber/muted lavender,
    /// no grey sky, no giant trees blocking spawn, no cluttered obstacle maze).
    ///
    /// Never modifies source art, M01, build settings, or the old M02 scenes.
    /// Refuses to overwrite an existing scene.
    /// </summary>
    public static class M02RebornBuilder
    {
        public const string ScenePath = "Assets/AETHER/M02/Scenes/M02_Reborn.unity";
        private const string Root = "Assets/AETHER/M02";
        private static readonly Dictionary<string, GameObject> Prefabs = new Dictionary<string, GameObject>(StringComparer.Ordinal);
        private static MeshCollider islandCollider;
        private static int placements;

        [MenuItem("AETHER/M02/Create M02_Reborn (new only)")]
        public static void CreateSceneForBatch()
        {
            if (File.Exists(ScenePath)) throw new IOException("M02_Reborn scene already exists; refusing to overwrite it.");
            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            Directory.CreateDirectory(Root + "/Scenes");
            Directory.CreateDirectory(Root + "/Materials/Scene");
            Directory.CreateDirectory(Root + "/Settings");
            AssetDatabase.Refresh();

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Prefabs.Clear(); placements = 0;

            // =====================================================================
            // Base floating island — raycast placement against this collider only.
            // =====================================================================
            var terrain = Group("01 - Floating island");
            var island = Absolute("AE_TRN_Island_Main_45m", new Vector3(0, -20.607f, .588f), 0, 1, terrain);
            islandCollider = island.GetComponentInChildren<MeshCollider>();
            if (islandCollider == null) throw new InvalidOperationException("Island prefab has no mesh collider.");
            Physics.SyncTransforms();

            float spawnGround = Ground(2, 12);
            if (Mathf.Abs(spawnGround - (-4.355f)) > .2f)
                throw new InvalidOperationException("Blender/Unity axis mapping mismatch at spawn: " + spawnGround);
            Debug.Log("M02_Reborn terrain mapping: spawn y=" + spawnGround
                + "; crest (-12,-8)=" + Ground(-12,-8)
                + "; opposite (12,-8)=" + Ground(12,-8)
                + "; west meadow=" + Ground(-16,-5));
            if (Mathf.Abs(Ground(-12,-8) - (-4.355f)) > .2f)
                throw new InvalidOperationException("Island crest orientation differs from Blender heightmap; inspect FBX axes before authoring.");

            // =====================================================================
            // Scene materials (warm golden-hour palette).
            // =====================================================================
            Material gold = Mat("Trail gold", new Color(1f, .66f, .2f), .6f);
            Material teal = Mat("Explorer teal", new Color(.08f, .52f, .57f));
            Material trailAmber = Mat("Amber side trail", new Color(1f, .75f, .35f), .35f);
            Material dark = Mat("Explorer pack", new Color(.13f, .2f, .23f));
            Material crystal = Mat("Beacon crystal", new Color(1f, .82f, .4f), 2.3f);
            Material lavender = Mat("Muted lavender", new Color(.6f, .55f, .75f), 0f);

            // =====================================================================
            // Landmarks.
            // =====================================================================

            // --- Spawn clearing: broad grassy opening, forward view toward bridge & shrine beacon ---
            var markers = Group("11 - Start and objective volumes");
            Transform spawn = new GameObject("START - respawn point").transform;
            spawn.SetParent(markers); spawn.position = new Vector3(2, spawnGround + .12f, 12);
            spawn.rotation = Quaternion.Euler(0, 180, 0);
            Shape("Start medallion", PrimitiveType.Cylinder, new Vector3(2, spawnGround + .035f, 12), new Vector3(2, .02f, 2), teal, markers);
            Place("AE_EXP_Lantern", 3.3f, 11.6f, 0, 0, 1, markers);

            // --- Rope bridge crossing: distinct destination with safe approach ---
            var crossing = Group("02 - Rope bridge crossing");
            Place("AE_TRN_RockLedge_A", .5f, -1.5f, 90, -.35f, 1, crossing);
            Place("AE_TRN_RockLedge_B", .5f, -11.6f, 90, -.25f, 1, crossing);
            Place("AE_EXP_RopeBridgeVariant", .5f, 6.5f, 90, .48f, 1, crossing);
            Place("AE_TRN_Cliff_Buttress_B", -3.6f, 6.4f, 10, -1.7f, .65f, crossing);
            Place("AE_TRN_Cliff_Buttress_B", 4.5f, 7.4f, -20, -1.7f, .65f, crossing);
            Place("AE_NAT_Boulder_A", .6f, 5.2f, 25, -.45f, .35f, crossing);
            Place("AE_NAT_MossyRock", -.2f, 7.7f, 70, -.3f, .5f, crossing);
            Place("AE_FOR_FallenMossyLog", .6f, 8.4f, 25, -.4f, .55f, crossing);
            Place("AE_FOR_FernBushCluster", -1.6f, 5.5f, 35, -.05f, .65f, crossing);

            // --- Ancient shrine with glowing crystal beacon: clear visual hierarchy ---
            var shrine = Group("03 - Ancient shrine courtyard");
            Place("AE_RUIN_AncientShrine", -4.6f, -12.7f, 180, -.12f, .85f, shrine);
            Place("AE_RUIN_BrokenStoneArch", -1.8f, -12.3f, 90, -.1f, .85f, shrine);
            Place("AE_RUIN_MossyPillars", -5.9f, -13.1f, 30, -.2f, .65f, shrine);
            Place("AE_RUIN_RuinedWallSections", -4.3f, -14f, 0, -.1f, .65f, shrine);
            Place("AE_RUIN_CarvedStoneMarkers", -3.9f, -10.6f, 25, -.03f, .6f, shrine);
            Place("AE_RUIN_StoneLanterns", -3.9f, -13.7f, 15, -.05f, .65f, shrine);
            Place("AE_FOR_MushroomCluster", -6.5f, -13f, 15, 0, .65f, shrine);
            Place("AE_FOR_WildflowerPatch", -2.7f, -13.5f, 30, -.03f, .8f, shrine);
            var beacon = Shape("Shrine beacon", PrimitiveType.Cube,
                new Vector3(-4.6f, Ground(-4.6f, -12.7f) + 3.8f, -12.7f),
                new Vector3(.5f, 1.1f, .5f), crystal, shrine);
            beacon.transform.rotation = Quaternion.Euler(0, 45, 30);
            Shape("Beacon glow ring", PrimitiveType.Cylinder,
                new Vector3(-4.6f, Ground(-4.6f, -12.7f) + 4.9f, -12.7f),
                new Vector3(1.2f, .06f, 1.2f), lavender, shrine);

            // --- Explorer campsite: cozy and recognizable ---
            var camp = Group("04 - Explorer camp");
            Place("AE_EXP_ExplorerCampsite", -8, .5f, 200, -.05f, 1, camp);
            Place("AE_EXP_Bench", -9.5f, -2, 115, 0, 1, camp);
            Place("AE_EXP_SupplyCrates", -6.5f, 2.1f, 15, 0, .85f, camp);
            Place("AE_EXP_Lantern", -7, -1.8f, 0, 0, 1, camp);
            Place("AE_EXP_Fence_3m", -10.5f, 4.5f, 30, -.05f, 1, camp);
            Place("AE_FOR_WildflowerPatch", -10, 2.8f, 20, 0, 1, camp);
            Place("AE_FOR_MushroomCluster", -6.5f, -.6f, 10, 0, .7f, camp);
            Place("AE_FOR_FernBushCluster", -11.5f, 1.5f, 60, 0, .8f, camp);

            // --- Woodland lookout: elevated, wide scenic reveal, no blocking tree ---
            var lookout = Group("05 - Woodland lookout");
            Place("AE_EXP_WoodenLookoutPlatform", 12f, -4f, 0, -.05f, 1, lookout);
            Place("AE_TRN_RockLedge_B", 10f, -4f, 0, -.25f, 1, lookout);
            Place("AE_EXP_StoneSteps", 11f, .1f, 0, -.2f, 1, lookout);
            Place("AE_EXP_WoodenSignpost", 5.7f, 1, -30, 0, .8f, lookout);
            Place("AE_NAT_Boulder_A", 13f, -3f, 45, -.3f, .8f, lookout);

            // --- Gorge / cliff passage: narrow, atmospheric transition ---
            var gorge = Group("06 - Gorge passage");
            Place("AE_TRN_StoneSpire_A", -17f, -8.5f, 30, -.5f, .8f, gorge);
            Place("AE_TRN_Cliff_Ridge_C", -13f, -9f, 10, -.3f, .8f, gorge);
            Place("AE_NAT_Boulder_B", -12, -11, 25, -.3f, .65f, gorge);
            Place("AE_NAT_MossyRock", -10.5f, -13, 0, -.15f, .6f, gorge);
            Place("AE_FOR_FernBushCluster", -13, -11.2f, 15, 0, .7f, gorge);
            Place("AE_FOR_MushroomCluster", -14, -12.6f, 80, 0, .65f, gorge);
            Place("AE_FOR_FallenMossyLog", -16, -10.5f, 0, -.1f, .65f, gorge);
            Place("AE_RUIN_StoneLanterns", -15.5f, -11.8f, 0, -.03f, .6f, gorge);

            // --- Perimeter trees: frame edges, never block spawn camera or walking routes ---
            var perimeter = Group("07 - Perimeter trees");
            Scatter("AE_FOR_Pine_A_Tall", new float[] {-19,11, 19,11, -19,-11, 19,-11}, perimeter, .9f);
            Scatter("AE_FOR_Pine_B_Wide", new float[] {-16,5, 16,5, -16,-5, 16,-5}, perimeter, .9f);
            Scatter("AE_FOR_Pine_C_Young", new float[] {-14,2, 14,2, -14,-2, 14,-2, -20,-1, 20,-1}, perimeter, .9f);
            Scatter("AE_FOR_Sapling", new float[] {-18,7, 18,7, -18,-7, 18,-7}, perimeter);

            // --- Meadow detail: soft grass, wildflowers, natural rocks ---
            var dressing = Group("08 - Meadow detail");
            Scatter("AE_FOR_GrassClump", new float[] {3,10.5f, .2f,8.8f, 2.8f,6.5f, -.8f,4.2f, 1.8f,1.5f, -2,-2.2f, 2.5f,-4.8f, -1.4f,-7.2f, 2.4f,-10.8f, -3.2f,1.2f, -6.8f,3, 5.2f,.4f, -10.8f,-.8f, 9.8f,-4.2f}, dressing, 1.4f);
            Scatter("AE_FOR_Wildflower", new float[] {3,11.5f, -6.2f,3.2f, 2.2f,-12.8f, -4.8f,-9.2f}, dressing);
            Scatter("AE_FOR_Bush", new float[] {-2,9, 2.5f,4, -3.5f,-2, 2.4f,-8, 6,-12}, dressing, .8f);
            Scatter("AE_NAT_Boulder_A", new float[] {-9,6, 5,-8.5f}, dressing, .85f);
            Scatter("AE_NAT_Boulder_B", new float[] {-7.5f,-4, 9,4}, dressing);
            Scatter("AE_NAT_MossyRock", new float[] {-15,-5.5f, -1,6, 10.5f,-5.5f}, dressing, .8f);
            Scatter("AE_NAT_Stones_Cluster", new float[] {3,4, -1.5f,0, 6,-10.5f}, dressing);
            Scatter("AE_NAT_RootFormation", new float[] {-11,-4.5f, 3,-11}, dressing, .8f);

            // --- Distant atmospheric scenery (non-solid floating islands, clouds) ---
            var vista = Group("09 - Floating vista (non-solid)");
            Absolute("AE_ATM_DistantIsland", new Vector3(-38,-6,-14), 20, 1.1f, vista);
            Absolute("AE_ATM_DistantIsland", new Vector3(30,-3,8), -30, .85f, vista);
            Absolute("AE_ATM_Cloud_A", new Vector3(-26,7,-20), 15, 1.4f, vista);
            Absolute("AE_ATM_Cloud_B", new Vector3(21,9,-12), -20, 1.2f, vista);
            Absolute("AE_ATM_SuspendedRockFormation", new Vector3(-24,-11,2), 40, 1, vista);
            Absolute("AE_TRN_FloatingRock_Small", new Vector3(19,-12,-17), 25, .6f, vista);
            Absolute("AE_TRN_FloatingRock_Small", new Vector3(-24,-11,10), 80, .55f, vista);

            // --- Trails and wayfinding: gold path spawn → bridge → shrine ---
            var trail = Group("10 - Trails and wayfinding");
            Trail(new[] { new Vector2(2,12), new Vector2(2,7), new Vector2(1,4) }, gold, trail, true);
            Trail(new[] { new Vector2(1,4), new Vector2(0,6), new Vector2(-1,8), new Vector2(-3,10), new Vector2(-4.6f,-12.7f) }, gold, trail, true);
            Trail(new[] { new Vector2(1,4), new Vector2(3.5f,2), new Vector2(5.4f,.6f) }, trailAmber, trail, true);
            Trail(new[] { new Vector2(-8,.5f), new Vector2(-12,.5f), new Vector2(-14,-10), new Vector2(-17,-8.5f) }, trailAmber, trail, false);

            // --- Objective volumes ---
            Transform discoveries = Group("Discoveries"); discoveries.SetParent(markers);
            Box("DISCOVERY::Explorer camp", new Vector3(-8,Ground(-8,.5f)+1.5f,.5f), new Vector3(7,4,7), discoveries);
            Box("DISCOVERY::Woodland lookout", new Vector3(12f,Ground(12,-4)+2,-4), new Vector3(6,5,6), discoveries);
            Box("DISCOVERY::Gorge passage", new Vector3(-13.5f,Ground(-13.5f,-12)+1.5f,-12), new Vector3(7,4,3), discoveries);

            // Shrine destination trigger (defined before route uses it).
            var goal = Box("Shrine destination", new Vector3(-3.7f,Ground(-3.7f,-12.2f)+1.4f,-12.2f), new Vector3(2.3f,3,2.1f), markers);

            // =====================================================================
            // Player (teal placeholder, M01 gameplay preserved).
            // =====================================================================
            var hero = new GameObject("Explorer - M02 placeholder"); hero.layer = 2;
            hero.transform.position = spawn.position;
            var cc = hero.AddComponent<CharacterController>();
            cc.height = 1.8f; cc.radius = .35f; cc.center = new Vector3(0,.9f,0);
            cc.skinWidth = .035f; cc.minMoveDistance = 0; cc.stepOffset = .3f; cc.slopeLimit = 50;
            var input = hero.AddComponent<M01Input>();
            var motor = hero.AddComponent<M01PlayerController>();
            SetReference(input,"sourceActions", AssetDatabase.LoadAssetAtPath<InputActionAsset>("Assets/InputSystem_Actions.inputactions"));
            SetReference(motor,"spawnPoint",spawn);
            Shape("Body",PrimitiveType.Capsule,spawn.position+new Vector3(0,.92f,0),new Vector3(.62f,.66f,.62f),teal,hero.transform);
            Shape("Head",PrimitiveType.Sphere,spawn.position+new Vector3(0,1.62f,0),Vector3.one*.43f,gold,hero.transform);
            Shape("Forward indicator",PrimitiveType.Cube,spawn.position+new Vector3(0,1.05f,.33f),new Vector3(.24f,.22f,.15f),gold,hero.transform);
            Shape("Backpack",PrimitiveType.Cube,spawn.position+new Vector3(0,1.05f,-.32f),new Vector3(.43f,.52f,.24f),dark,hero.transform);
            hero.transform.rotation = spawn.rotation;

            // =====================================================================
            // Camera (M01 orbit camera, preserved).
            // =====================================================================
            var camObject = new GameObject("Main Camera"); camObject.tag = "MainCamera";
            var camera = camObject.AddComponent<Camera>(); camera.nearClipPlane=.1f; camera.farClipPlane=300; camera.fieldOfView=60;
            camera.backgroundColor = new Color(.85f,.65f,.5f);
            camObject.AddComponent<AudioListener>();
            camera.GetUniversalAdditionalCameraData().renderPostProcessing = true;
            var orbit = camObject.AddComponent<M01OrbitCamera>();
            SetReference(orbit,"player",motor); SetReference(orbit,"input",input); SetReference(motor,"movementCamera",camera.transform);
            camera.transform.rotation=Quaternion.Euler(22,180,0);
            camera.transform.position=spawn.position+Vector3.up*1.4f+camera.transform.rotation*Vector3.back*6;

            // =====================================================================
            // Route / controls (M02Route, preserved).
            // =====================================================================
            var route = new GameObject("M02 - Route and controls").AddComponent<M02Route>();
            SetReference(route,"player",motor); SetReference(route,"input",input); SetReference(route,"orbitCamera",orbit);
            SetReference(route,"destination",goal); SetReference(route,"discoveryRoot",discoveries);

            // =====================================================================
            // Atmosphere: warm golden-hour (peach/amber/muted lavender, no grey sky).
            // =====================================================================
            Atmosphere(camera,beacon.transform.position);

            if (!EditorSceneManager.SaveScene(scene,ScenePath)) throw new IOException("M02_Reborn scene save failed.");
            AssetDatabase.SaveAssets();
            Debug.Log($"M02_Reborn scene saved: {ScenePath}; {placements} source-asset instances. M01, build settings and source art untouched.");
        }

        // =====================================================================
        // Helper methods (same patterns as M02SceneBuilder).
        // =====================================================================

        private static Transform Group(string name) => new GameObject(name).transform;

        /// <summary>Raycast ONLY the base island. No late-placed tree/roof can corrupt ground placement.</summary>
        private static float Ground(float x, float z)
        {
            Physics.SyncTransforms();
            if (islandCollider.Raycast(new Ray(new Vector3(x,30,z),Vector3.down),out var hit,80)) return hit.point.y;
            throw new InvalidOperationException($"Placement over void at x={x}, z={z}.");
        }

        private static GameObject Absolute(string asset, Vector3 position, float yaw, float scale, Transform parent)
        {
            if (!Prefabs.TryGetValue(asset,out var prefab))
            {
                prefab=AssetDatabase.LoadAssetAtPath<GameObject>(Root+"/Prefabs/"+asset+".prefab");
                if (prefab==null) throw new FileNotFoundException("Build M02 prefabs first: "+asset);
                Prefabs.Add(asset,prefab);
            }
            var go=(GameObject)PrefabUtility.InstantiatePrefab(prefab);
            go.transform.SetParent(parent); go.transform.SetPositionAndRotation(position,Quaternion.Euler(0,yaw,0));
            go.transform.localScale=Vector3.one*scale; placements++; return go;
        }

        private static GameObject Place(string asset,float x,float z,float yaw,float sink,float scale,Transform parent) =>
            Absolute(asset,new Vector3(x,Ground(x,z)+sink,z),yaw,scale,parent);

        private static void Scatter(string asset,float[] points,Transform parent,float scale=1)
        {
            for(int i=0;i<points.Length;i+=2)
            {
                try { Place(asset,points[i],points[i+1],(i*47)%360,-.03f,scale,parent); }
                catch { /* skip points over void — scatter is decorative detail */ }
            }
        }

        private static void Trail(Vector2[] points,Material material,Transform parent,bool tiles)
        {
            float remaining=1f;
            for(int i=0;i<points.Length-1;i++)
            {
                Vector2 delta=points[i+1]-points[i]; float length=delta.magnitude;
                for(;remaining<length;remaining+=2.3f)
                {
                    var p=points[i]+delta.normalized*remaining;
                    float y=Ground(p.x,p.y);
                    if(tiles)
                    {
                        var tile=Place("AE_EXP_Path_Straight",p.x,p.y,Mathf.Atan2(delta.x,delta.y)*Mathf.Rad2Deg,-.055f,1,parent);
                        tile.transform.localScale=new Vector3(1.1f,1, .8f);
                    }
                    Shape("Trail glint",PrimitiveType.Cylinder,new Vector3(p.x+.55f,y+.045f,p.y),new Vector3(.2f,.012f,.2f),material,parent);
                }
                remaining-=length;
            }
        }

        private static BoxCollider Box(string name,Vector3 position,Vector3 size,Transform parent)
        {
            var go=new GameObject(name); go.transform.SetParent(parent); go.transform.position=position;
            var box=go.AddComponent<BoxCollider>(); box.isTrigger=true; box.size=size; return box;
        }

        private static GameObject Shape(string name,PrimitiveType type,Vector3 position,Vector3 scale,Material material,Transform parent)
        {
            var go=GameObject.CreatePrimitive(type); go.name=name; go.transform.SetParent(parent);
            go.transform.position=position; go.transform.localScale=scale;
            UnityEngine.Object.DestroyImmediate(go.GetComponent<Collider>()); go.layer=2;
            go.GetComponent<Renderer>().sharedMaterial=material; return go;
        }

        private static Material Mat(string name,Color color,float emission=0)
        {
            string path=Root+"/Materials/Scene/"+name+".mat";
            var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(mat!=null) return mat;
            mat=new Material(Shader.Find("Universal Render Pipeline/Lit")){name=name};
            mat.SetColor("_BaseColor",color); mat.SetFloat("_Smoothness",.18f);
            if(emission>0){mat.EnableKeyword("_EMISSION");mat.SetColor("_EmissionColor",color*emission);}
            AssetDatabase.CreateAsset(mat,path);return mat;
        }

        private static void Atmosphere(Camera camera,Vector3 beacon)
        {
            var parent=Group("12 - Golden hour atmosphere");
            var sun=new GameObject("Sun - golden hour").AddComponent<Light>(); sun.transform.SetParent(parent);
            sun.type=LightType.Directional;sun.color=new Color(1,.8f,.55f);sun.intensity=1.7f;
            sun.shadows=LightShadows.Soft;sun.transform.rotation=Quaternion.Euler(22,65,0);RenderSettings.sun=sun;
            RenderSettings.ambientMode=AmbientMode.Trilight;
            RenderSettings.ambientSkyColor=new Color(.8f,.65f,.55f);
            RenderSettings.ambientEquatorColor=new Color(.7f,.55f,.45f);
            RenderSettings.ambientGroundColor=new Color(.4f,.3f,.35f);
            RenderSettings.fog=true;RenderSettings.fogMode=FogMode.Linear;
            RenderSettings.fogStartDistance=45;RenderSettings.fogEndDistance=165;
            RenderSettings.fogColor=new Color(.9f,.7f,.5f);
            var shader=Shader.Find("Skybox/Procedural");
            if(shader!=null)
            {
                string path=Root+"/Materials/Scene/M02_Reborn sky.mat";
                var sky=AssetDatabase.LoadAssetAtPath<Material>(path);
                if(sky==null)
                {
                    sky=new Material(shader){name="M02_Reborn sky"};
                    sky.SetFloat("_SunSize",.065f);sky.SetFloat("_AtmosphereThickness",1.2f);sky.SetFloat("_Exposure",1.1f);
                    sky.SetColor("_SkyTint",new Color(.9f,.7f,.5f));
                    AssetDatabase.CreateAsset(sky,path);
                }
                RenderSettings.skybox=sky;camera.clearFlags=CameraClearFlags.Skybox;
            }
            else {RenderSettings.skybox=null;camera.clearFlags=CameraClearFlags.SolidColor;}
            Point("Beacon glow",beacon,new Color(1,.75f,.35f),8,1.5f,parent);
            Point("Camp lantern",new Vector3(-7,Ground(-7,-1.8f)+1.3f,-1.8f),new Color(1,.6f,.25f),5,1.1f,parent);
            Point("Start lantern",new Vector3(3.3f,Ground(3.3f,11.6f)+1.3f,11.6f),new Color(1,.6f,.25f),4,.8f,parent);
            string volumePath=Root+"/Settings/M02_Reborn Atmosphere.asset";
            var profile=AssetDatabase.LoadAssetAtPath<VolumeProfile>(volumePath);
            if(profile==null)
            {
                profile=ScriptableObject.CreateInstance<VolumeProfile>();
                var bloom=profile.Add<Bloom>(true);bloom.threshold.value=1;bloom.intensity.value=.4f;bloom.scatter.value=.6f;
                profile.Add<Tonemapping>(true).mode.value=TonemappingMode.ACES;
                profile.Add<ColorAdjustments>(true).postExposure.value=.25f;
                profile.Add<Vignette>(true).intensity.value=.12f;
                AssetDatabase.CreateAsset(profile,volumePath);
                foreach(var component in profile.components) AssetDatabase.AddObjectToAsset(component,profile);
            }
            var volume=new GameObject("Global Volume").AddComponent<Volume>();volume.transform.SetParent(parent);
            volume.isGlobal=true;volume.sharedProfile=profile;
        }

        private static void Point(string name,Vector3 position,Color color,float range,float intensity,Transform parent)
        {
            var light=new GameObject(name).AddComponent<Light>();light.transform.SetParent(parent);light.transform.position=position;
            light.type=LightType.Point;light.color=color;light.range=range;light.intensity=intensity;light.shadows=LightShadows.None;
        }

        public static void SetReference(UnityEngine.Object target,string field,UnityEngine.Object value)
        {
            var serialized=new SerializedObject(target);var property=serialized.FindProperty(field);
            if(property==null||value==null) throw new InvalidOperationException("Missing reference: "+field);
            property.objectReferenceValue=value;serialized.ApplyModifiedPropertiesWithoutUndo();
        }

        [MenuItem("AETHER/M02/Open M02_Reborn")]
        public static void OpenScene()
        {
            if(EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) EditorSceneManager.OpenScene(ScenePath);
        }
    }
}
