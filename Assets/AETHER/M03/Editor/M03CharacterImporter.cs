using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Aether.M01;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Aether.M03.Editor
{
    /// <summary>Checkpoint 05: CP05 Young Explorer import + M025 wiring.
    /// The AssetPostprocessor applies every setting from CP05-08_Unity_Import_Handoff.md
    /// (Model/Rig tabs); extraction of the 26 AE_CH_* palette materials as external URP
    /// Lit assets happens post-import (ExtractMaterials — 6000.4 dropped OnAssignMaterialModel
    /// under ImportViaMaterialDescription). ImportAndWire (menu or -executeMethod) then
    /// renames/loops the 7 clips, builds
    /// AETHER_YoungExplorer.controller, wires the visual rig under the M025 player with
    /// feet on the CharacterController capsule bottom, retunes the orbit-camera focus
    /// offset for the 1.30 m character, and saves the scene.
    /// SourceArt is never modified. Source of record for palette colors is the FBX
    /// itself (Blender Principled base color -> FBX diffuse); every value is logged.</summary>
    public sealed class M03CharacterImporter : AssetPostprocessor
    {
        private const string FbxName = "AETHER_CP05_YoungExplorer.fbx";
        private const string FbxPath = "Assets/AETHER/M03/Character/Models/" + FbxName;
        private const string SourceFbx = "SourceArt/CP05_CharacterAnimation/YoungExplorer/Export/" + FbxName;
        private const string MaterialsDir = "Assets/AETHER/M03/Character/Materials";
        private const string ControllerPath = "Assets/AETHER/M03/Character/Animations/AETHER_YoungExplorer.controller";
        private const string M025Scene = "Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";
        private const string PlayerName = "Explorer - M02 placeholder";
        private const string VisualName = "YoungExplorer";

        // CP15: the M01 stand-in visuals built by M02SceneBuilder (teal capsule torso, gold
        // sphere head, gold "forward indicator" visor and dark box backpack). They are removed
        // so that only the imported Young Explorer rig renders on the player.
        private static readonly string[] PlaceholderVisualNames =
        {
            "Body", "Head", "Forward indicator", "Backpack", "Visor",
        };

        // (clip name, first frame, last frame, loop) — CP05-08 §4 clip table @24 FPS.
        private static readonly (string Base, float First, float Last, bool Loop)[] ClipTable =
        {
            ("YE_Idle", 1f, 48f, true),
            ("YE_Walk", 1f, 24f, true),
            ("YE_Run", 1f, 16f, true),
            ("YE_Jump_Start", 1f, 10f, false),
            ("YE_Jump_Airborne", 1f, 16f, true),
            ("YE_Fall_Loop", 1f, 20f, true),
            ("YE_Jump_Land", 1f, 12f, false),
        };

        // CP03 authored palette (SourceArt/CP03_Opus_Expansion/Scripts/cp03_01_build_character.py).
        // The Blender FBX exporter dropped Base Color for 20/26 materials (default 0.8 gray in
        // the FBX — verified with a binary read of the file), so the palette of record is this
        // table; hex is sRGB and ColorUtility converts it to Unity's linear space. Smoothness
        // still comes from the FBX (Shininess/10 = 1 − CP03 roughness, verified per material).
        private static readonly (string Name, string Hex)[] Palette =
        {
            ("AE_CH_Accent_Teal", "#4B8985"),
            ("AE_CH_Boot_Brown", "#8E6343"),
            ("AE_CH_Boot_Sole", "#5A402E"),
            ("AE_CH_Charm_Red", "#C43540"),
            ("AE_CH_Eye_Glint", "#FFFFFF"),
            ("AE_CH_Eye_Pupil", "#110C0A"),
            ("AE_CH_Eye_Rim", "#231814"),
            ("AE_CH_Eye_Ring", "#E8D6B9"),
            ("AE_CH_Face_Pale", "#DFC39D"),
            ("AE_CH_Glove_Cream", "#EAD6B7"),
            ("AE_CH_Hood_Inner_Shadow", "#5E4735"),
            ("AE_CH_Hood_Ivory", "#ECD6B6"),
            ("AE_CH_Inner_BlueGray", "#9EB1B6"),
            ("AE_CH_Leather_Brown", "#6E4636"),
            ("AE_CH_Leather_WarmTan", "#9A7250"),
            ("AE_CH_Marking_RosePink", "#DC5E6A"),
            ("AE_CH_Metal_WarmGray", "#B5A896"),
            ("AE_CH_Panel_Tan", "#CAA279"),
            ("AE_CH_Pouch_Leather", "#7D544B"),
            ("AE_CH_Pouch_WeatheredPatch", "#9BA9A8"),
            ("AE_CH_Ring_PaleGreen", "#BFD9B6"),
            ("AE_CH_Scarf_Fold_Shade", "#B9946E"),
            ("AE_CH_Scarf_SandBeige", "#DEC09C"),
            ("AE_CH_Seam_Line", "#5A4131"),
            ("AE_CH_Trousers_DeepPlum", "#513B58"),
            ("AE_CH_Tunic_Cream", "#EAD0AC"),
        };

        private static readonly StringBuilder Report = new StringBuilder();

        // ------------------------------------------------------------------ import hooks

        private void OnPreprocessModel()
        {
            if (!assetPath.EndsWith(FbxName, StringComparison.OrdinalIgnoreCase)) return;
            var i = (ModelImporter)assetImporter;
            // Model tab (CP05-08 §2)
            i.useFileUnits = true;              // Convert Units
            i.globalScale = 1f;                 // Scale Factor 1
            i.bakeAxisConversion = true;
            i.importBlendShapes = false;
            i.importCameras = false;
            i.importLights = false;
            i.preserveHierarchy = true;
            i.meshCompression = ModelImporterMeshCompression.Off;
            i.isReadable = false;               // Read/Write off
            i.addCollider = false;              // Generate Colliders off
            i.importNormals = ModelImporterNormals.Import;
            i.importTangents = ModelImporterTangents.CalculateMikk;
            i.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            // Rig tab (CP05-08 §3): Generic, Avatar from this model, Skin Weights Standard (4)
            i.animationType = ModelImporterAnimationType.Generic;
            i.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel; // enum renamed from AvatarSetupMode in 6000.4
            i.skinWeights = ModelImporterSkinWeights.Standard;
            Log("IMPORT settings applied to " + assetPath);
        }

        // ------------------------------------------------------------------ entry points

        [MenuItem("AETHER/M03/Import & Wire Young Explorer")]
        public static void ImportAndWireFromMenu() => ImportAndWire();

        /// <summary>Full CP05 integration: import FBX, configure clips, build controller,
        /// wire M025 and save. Idempotent; safe to re-run.</summary>
        public static void ImportAndWire()
        {
            try
            {
                Directory.CreateDirectory("Logs/CP05");
                Log("=== M03 CP05 import start ===");
                EnsureFbx();
                AssetDatabase.ImportAsset(FbxPath, ImportAssetOptions.ForceUpdate);
                ConfigureMotionNode();
                ConfigureClips();
                ExtractMaterials();
                BuildController();
                WireScene();
                AssetDatabase.SaveAssets();
                Log("=== M03 CP05 import done OK ===");
                FlushReport();
            }
            catch (Exception ex)
            {
                Log("FAILED: " + ex);
                FlushReport();
                EditorApplication.Exit(2);
            }
        }

        private static void EnsureFbx()
        {
            if (File.Exists(FbxPath))
            {
                Log("FBX already present at " + FbxPath);
                return;
            }
            Directory.CreateDirectory("Assets/AETHER/M03/Character/Models");
            File.Copy(SourceFbx, FbxPath);
            Log("FBX copied from SourceArt (SourceArt untouched)");
        }

        /// <summary>Sets the Generic "Root node" (motion node) to the Root bone's transform
        /// path. Cosmetic for this project (in-place clips, applyRootMotion off) but kept
        /// faithful to the handoff. avatarSetup is already set in OnPreprocessModel.</summary>
        private static void ConfigureMotionNode()
        {
            var importer = (ModelImporter)AssetImporter.GetAtPath(FbxPath);
            var root = AssetDatabase.LoadAssetAtPath<GameObject>(FbxPath);
            if (importer == null || root == null) throw new InvalidOperationException("FBX import failed: " + FbxPath);
            Transform rootBone = root.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Root");
            if (rootBone == null) { Log("WARN no 'Root' transform for motion node; leaving default"); return; }
            string path = AnimationUtility.CalculateTransformPath(rootBone, root.transform);
            importer.motionNodeName = path; // public settable in 6000.4
            Log("MOTION NODE (Generic root) set to path '" + path + "'");
        }

        /// <summary>Renames the auto-imported takes to the handoff clip names and applies
        /// frame ranges, loop flags and Bake-Into-Pose(Original) root settings.</summary>
        private static void ConfigureClips()
        {
            var importer = (ModelImporter)AssetImporter.GetAtPath(FbxPath);
            // clipAnimations is the user-override list and is EMPTY until first assignment;
            // the auto-generated takes live in defaultClipAnimations (6000.4 behaviour).
            ModelImporterClipAnimation[] clips = importer.defaultClipAnimations;
            if (clips == null || clips.Length == 0)
                throw new InvalidOperationException(
                    "No animation takes found (defaultClipAnimations empty; importAnimation=" + importer.importAnimation + ")");
            var configured = new List<ModelImporterClipAnimation>();
            foreach (var spec in ClipTable)
            {
                ModelImporterClipAnimation src = clips.FirstOrDefault(c => c.name.EndsWith(spec.Base, StringComparison.Ordinal));
                if (src == null)
                    throw new InvalidOperationException("Take for " + spec.Base + " not found. Takes: " + string.Join(", ", clips.Select(c => c.name)));
                src.name = spec.Base;
                src.firstFrame = spec.First;
                src.lastFrame = spec.Last;
                src.loopTime = spec.Loop;
                src.loopPose = spec.Loop;
                src.keepOriginalOrientation = true; // Root Transform Rotation: Bake Into Pose (Original)
                src.keepOriginalPositionY = true;   // Root Transform Position (Y):  Bake Into Pose (Original)
                src.keepOriginalPositionXZ = true;  // Root Transform Position (XZ): Bake Into Pose (Original)
                src.heightFromFeet = false;
                configured.Add(src);
                Log($"CLIP {spec.Base} take='{src.takeName}' frames {spec.First}-{spec.Last} loop={spec.Loop}");
            }
            importer.clipAnimations = configured.ToArray();
            importer.SaveAndReimport();
            Log("Clips configured and reimported");
        }

        /// <summary>Unity 6000.4 no longer routes FBX materials through OnAssignMaterialModel
        /// under ImportViaMaterialDescription, so extraction runs post-import: copy each
        /// embedded AE_CH_* material into a URP Lit asset under MaterialsDir and remap the
        /// importer to it. The palette source of record is the FBX itself (Blender Principled
        /// base color → FBX diffuse); every value is logged.</summary>
        private static void ExtractMaterials()
        {
            var importer = (ModelImporter)AssetImporter.GetAtPath(FbxPath);
            Shader urp = Shader.Find("Universal Render Pipeline/Lit");
            if (urp == null) throw new InvalidOperationException("URP Lit shader not found");
            Directory.CreateDirectory(MaterialsDir);
            Material[] embedded = AssetDatabase.LoadAllAssetsAtPath(FbxPath).OfType<Material>().ToArray();
            int created = 0;
            // Pass 1 — any embedded AE_CH_* material still inside the FBX (present on a fresh
            // import; Unity deletes them as sub-assets once remapped) gets an external copy
            // seeded with its FBX values and a remap. After a remap, the embedded list is
            // empty, so this pass is a no-op on later runs.
            foreach (Material src in embedded)
            {
                if (!src.name.StartsWith("AE_CH_", StringComparison.Ordinal)) continue;
                string path = MaterialsDir + "/" + src.name + ".mat";
                if (AssetDatabase.LoadAssetAtPath<Material>(path) != null) continue;
                Color baseColor = src.HasProperty("_BaseColor") ? src.GetColor("_BaseColor")
                    : src.HasProperty("_Color") ? src.GetColor("_Color") : Color.white;
                float smoothness = src.HasProperty("_Smoothness") ? src.GetFloat("_Smoothness")
                    : src.HasProperty("_Glossiness") ? src.GetFloat("_Glossiness") : 0.5f;
                var m = new Material(urp) { name = src.name };
                if (m.HasProperty("_BaseColor")) m.SetColor("_BaseColor", baseColor);
                if (m.HasProperty("_Smoothness")) m.SetFloat("_Smoothness", smoothness);
                Texture tex = src.HasProperty("_BaseMap") ? src.GetTexture("_BaseMap")
                    : src.HasProperty("_MainTex") ? src.GetTexture("_MainTex") : null;
                if (tex != null && m.HasProperty("_BaseMap")) m.SetTexture("_BaseMap", tex);
                AssetDatabase.CreateAsset(m, path);
                importer.AddRemap(new AssetImporter.SourceAssetIdentifier(src), m);
                created++;
            }
            // Pass 2 — the CP03 palette always wins (the FBX carries Blender's export default
            // gray for 20/26 materials). Applied to the external asset on every run so the
            // .mat files self-heal; hex floats are stored raw, matching Unity's own FBX
            // import convention (see Charm_Red: raw 0.7686/0.2078/0.2510 = #C43540).
            foreach (var (name, hex) in Palette)
            {
                string path = MaterialsDir + "/" + name + ".mat";
                Material m = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (m == null)
                {
                    m = new Material(urp) { name = name };
                    if (m.HasProperty("_Smoothness")) m.SetFloat("_Smoothness", 0.18f);
                    AssetDatabase.CreateAsset(m, path);
                    Material src = embedded.FirstOrDefault(e => e.name == name);
                    if (src != null) importer.AddRemap(new AssetImporter.SourceAssetIdentifier(src), m);
                    created++;
                    Log($"MAT {name} created without FBX seed (default smoothness)");
                }
                if (!ColorUtility.TryParseHtmlString(hex, out Color c))
                    throw new InvalidOperationException("Palette hex unparseable: " + name + " " + hex);
                if (m.HasProperty("_BaseColor")) m.SetColor("_BaseColor", c);
                if (m.HasProperty("_Color")) m.SetColor("_Color", c);
                EditorUtility.SetDirty(m);
                Log($"MAT {name} baseColor=#{ColorUtility.ToHtmlStringRGBA(m.GetColor("_BaseColor"))} smoothness={(m.HasProperty("_Smoothness") ? m.GetFloat("_Smoothness") : -1f):F3} palette={hex}");
            }
            if (created > 0)
            {
                importer.SaveAndReimport(); // applies the remaps to the rig's renderers
                Log($"MATERIALS created {created} and remapped");
            }
            int external = AssetDatabase.FindAssets("t:Material", new[] { MaterialsDir }).Length;
            if (external < 26)
                Log($"WARN only {external} materials in {MaterialsDir} (expected 26); embedded seen={embedded.Length}");
        }

        private static void BuildController()
        {
            if (AssetDatabase.LoadAssetAtPath<AnimatorController>(ControllerPath) != null) AssetDatabase.DeleteAsset(ControllerPath);
            Directory.CreateDirectory("Assets/AETHER/M03/Character/Animations");
            var controller = AnimatorController.CreateAnimatorControllerAtPath(ControllerPath);
            controller.AddParameter("Speed", AnimatorControllerParameterType.Float);
            controller.AddParameter("VerticalSpeed", AnimatorControllerParameterType.Float);
            controller.AddParameter("IsGrounded", AnimatorControllerParameterType.Bool);
            controller.AddParameter("Jump", AnimatorControllerParameterType.Trigger);
            controller.AddParameter("Respawn", AnimatorControllerParameterType.Trigger);

            Dictionary<string, Motion> clips = AssetDatabase.LoadAllAssetsAtPath(FbxPath)
                .OfType<AnimationClip>()
                .Where(c => !c.name.StartsWith("__preview", StringComparison.Ordinal))
                .GroupBy(c => c.name).Select(g => g.First())
                .ToDictionary(c => c.name, c => (Motion)c);
            foreach (var spec in ClipTable)
                if (!clips.ContainsKey(spec.Base)) throw new InvalidOperationException("Clip asset " + spec.Base + " missing after reimport");

            var sm = controller.layers[0].stateMachine;

            var blend = new BlendTree
            {
                name = "LocomotionBlend",
                blendType = BlendTreeType.Simple1D,
                blendParameter = "Speed",
                useAutomaticThresholds = false,
            };
            blend.AddChild(clips["YE_Idle"], 0f);   // standstill
            blend.AddChild(clips["YE_Walk"], 4.2f); // walk speed
            blend.AddChild(clips["YE_Run"], 7f);    // run speed
            AssetDatabase.AddObjectToAsset(blend, controller);
            // 6000.4 removed the AddState(name, motion) overload: create then assign motion.
            var locomotion = sm.AddState("Locomotion");
            locomotion.motion = blend;
            sm.defaultState = locomotion;

            var jumpStart = sm.AddState("YE_Jump_Start");
            jumpStart.motion = clips["YE_Jump_Start"];
            var airborne = sm.AddState("YE_Jump_Airborne");
            airborne.motion = clips["YE_Jump_Airborne"];
            var fall = sm.AddState("YE_Fall_Loop");
            fall.motion = clips["YE_Fall_Loop"];
            var land = sm.AddState("YE_Jump_Land");
            land.motion = clips["YE_Jump_Land"];

            // AnyState --Jump--> Jump_Start
            var toJump = sm.AddAnyStateTransition(jumpStart);
            toJump.hasExitTime = false;
            toJump.duration = 0.06f;
            toJump.canTransitionToSelf = false;
            toJump.AddCondition(AnimatorConditionMode.If, 0f, "Jump");
            // AnyState --Respawn--> Locomotion (reset to locomotion on respawn)
            var toLoco = sm.AddAnyStateTransition(locomotion);
            toLoco.hasExitTime = false;
            toLoco.duration = 0.05f;
            toLoco.canTransitionToSelf = false;
            toLoco.AddCondition(AnimatorConditionMode.If, 0f, "Respawn");
            // Locomotion --!IsGrounded && VerticalSpeed<-1.5--> Fall_Loop
            var toFall = locomotion.AddTransition(fall);
            toFall.hasExitTime = false;
            toFall.duration = 0.12f;
            toFall.AddCondition(AnimatorConditionMode.IfNot, 0f, "IsGrounded");
            toFall.AddCondition(AnimatorConditionMode.Less, -1.5f, "VerticalSpeed");
            // Jump_Start --exit 0.95--> Jump_Airborne
            var toAir = jumpStart.AddTransition(airborne);
            toAir.hasExitTime = true;
            toAir.exitTime = 0.95f;
            toAir.duration = 0.05f;
            // Airborne --IsGrounded--> Jump_Land
            var toLand1 = airborne.AddTransition(land);
            toLand1.hasExitTime = false;
            toLand1.duration = 0.05f;
            toLand1.AddCondition(AnimatorConditionMode.If, 0f, "IsGrounded");
            // Fall_Loop --IsGrounded--> Jump_Land
            var toLand2 = fall.AddTransition(land);
            toLand2.hasExitTime = false;
            toLand2.duration = 0.05f;
            toLand2.AddCondition(AnimatorConditionMode.If, 0f, "IsGrounded");
            // Jump_Land --Speed>0.1--> Locomotion (early interrupt)
            var fromLandFast = land.AddTransition(locomotion);
            fromLandFast.hasExitTime = false;
            fromLandFast.duration = 0.10f;
            fromLandFast.AddCondition(AnimatorConditionMode.Greater, 0.1f, "Speed");
            // Jump_Land --exit 0.85--> Locomotion
            var fromLand = land.AddTransition(locomotion);
            fromLand.hasExitTime = true;
            fromLand.exitTime = 0.85f;
            fromLand.duration = 0.10f;

            AssetDatabase.SaveAssets();
            Log("CONTROLLER built: params Speed/VerticalSpeed/IsGrounded/Jump/Respawn; states Locomotion(1D blend 0/4.2/7.0), Jump_Start->Airborne, Fall_Loop, Jump_Land->Locomotion");
        }

        private static void WireScene()
        {
            EditorSceneManager.OpenScene(M025Scene, OpenSceneMode.Single);
            var scene = EditorSceneManager.GetActiveScene();

            var controller = AssetDatabase.LoadAssetAtPath<RuntimeAnimatorController>(ControllerPath);
            var avatar = AssetDatabase.LoadAssetAtPath<Avatar>(FbxPath);
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(FbxPath);
            if (controller == null || avatar == null || model == null)
                throw new InvalidOperationException("Controller/avatar/model assets missing before scene wiring");

            GameObject player = GameObject.Find(PlayerName);
            if (player == null) throw new InvalidOperationException("Player object '" + PlayerName + "' not found in " + M025Scene);
            var cc = player.GetComponent<CharacterController>();
            var controllerScript = player.GetComponent<M01PlayerController>();
            var cam = UnityEngine.Object.FindFirstObjectByType<M01OrbitCamera>();
            if (cc == null || controllerScript == null || cam == null)
                throw new InvalidOperationException("Player is missing CharacterController/M01PlayerController or the scene has no M01OrbitCamera");

            // CP15: strip the M01 placeholder primitives so a re-run never resurrects them.
            int stripped = StripPlaceholderVisuals(player);

            // Idempotent: rebuild the visual child if a previous run wired one.
            Transform old = player.transform.Find(VisualName);
            if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);

            var visual = (GameObject)PrefabUtility.InstantiatePrefab(model, scene);
            visual.name = VisualName;
            visual.transform.SetParent(player.transform, false);
            float feetY = cc.center.y - cc.height * 0.5f; // capsule bottom = ground contact plane
            visual.transform.localPosition = new Vector3(0f, feetY, 0f);
            // CP16: the FBX rig is authored facing -Z while M01PlayerController points the player
            // root along the movement vector (+Z). Correct the visual child, never the root, so
            // the animation and the controller keep their own conventions.
            visual.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);

            Animator animator = visual.GetComponent<Animator>();
            if (animator == null) animator = visual.AddComponent<Animator>(); // Unity null check, not ??
            animator.avatar = avatar;
            animator.runtimeAnimatorController = controller;
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.CullUpdateTransforms;
            animator.updateMode = AnimatorUpdateMode.Normal;

            M03ExplorerAnimator bridge = visual.GetComponent<M03ExplorerAnimator>();
            if (bridge == null) bridge = visual.AddComponent<M03ExplorerAnimator>();
            var bridgeSo = new SerializedObject(bridge);
            bridgeSo.FindProperty("player").objectReferenceValue = controllerScript;
            bridgeSo.ApplyModifiedPropertiesWithoutUndo();

            // Retune the camera focus from the 1.4 m capsule assumption to the visual head
            // height, using the rendered bounds of the imported rig (no physics touched).
            float minY = float.PositiveInfinity, maxY = float.NegativeInfinity;
            foreach (Renderer r in visual.GetComponentsInChildren<Renderer>())
            {
                Bounds b = r.bounds;
                minY = Mathf.Min(minY, b.min.y);
                maxY = Mathf.Max(maxY, b.max.y);
            }
            if (minY > maxY) throw new InvalidOperationException("Visual rig has no renderers; import failed");
            float heightWorld = maxY - minY;
            float playerBaseY = player.transform.position.y;
            float headLocal = maxY - playerBaseY;
            var so = new SerializedObject(cam);
            var offsetProp = so.FindProperty("focusOffset");
            Vector3 oldOffset = offsetProp.vector3Value;
            Vector3 newOffset = new Vector3(0f, headLocal - 0.05f, 0f); // neck-height focus
            offsetProp.vector3Value = newOffset;
            so.ApplyModifiedPropertiesWithoutUndo();

            if (Mathf.Abs(heightWorld - 1.30f) > 0.05f)
                Log($"WARN visual height {heightWorld:F3} m differs from the 1.30 m handoff figure — check import scale");
            if (Mathf.Abs((minY - playerBaseY) - feetY) > 0.05f)
                Log($"WARN visual feet at local y {(minY - playerBaseY):F3} do not match capsule bottom {feetY:F3} — check pivot alignment");

            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Log($"WIRE OK scene saved. placeholdersRemoved={stripped} cc(center={cc.center} height={cc.height} radius={cc.radius}) feetY={feetY:F3} visualHeight={heightWorld:F3} headLocal={headLocal:F3} focusOffset {oldOffset}->{newOffset} bridge.player='{controllerScript.name}' layer={visual.layer}");
        }

        // ------------------------------------------------------------------ CP15 cleanup

        /// <summary>CP15: removes the legacy M01 stand-in primitives (teal capsule torso,
        /// sphere head, visor cube and box backpack) from the player root and its placeholder
        /// child group. The CharacterController, M01Input, M01PlayerController and the
        /// imported Young Explorer prefab instance are never touched. Idempotent; callable
        /// from the finalizer as well as from a full import re-run.</summary>
        public static int StripPlaceholderVisuals(GameObject player)
        {
            if (player == null) throw new ArgumentNullException(nameof(player));
            int removed = 0;

            // A primitive MeshFilter/MeshRenderer added directly to the player root.
            foreach (MeshFilter filter in player.GetComponents<MeshFilter>())
            {
                Log("STRIP removing root MeshFilter '" + (filter.sharedMesh != null ? filter.sharedMesh.name : "null") + "'");
                UnityEngine.Object.DestroyImmediate(filter);
                removed++;
            }
            foreach (MeshRenderer renderer in player.GetComponents<MeshRenderer>())
            {
                Log("STRIP removing root MeshRenderer '" + renderer.name + "'");
                UnityEngine.Object.DestroyImmediate(renderer);
                removed++;
            }

            // The placeholder child group. Skip the imported rig and any other prefab instance.
            for (int i = player.transform.childCount - 1; i >= 0; i--)
            {
                Transform child = player.transform.GetChild(i);
                if (child.name == VisualName) continue;
                if (PrefabUtility.IsPartOfPrefabInstance(child.gameObject)) continue;
                bool named = Array.IndexOf(PlaceholderVisualNames, child.name) >= 0;
                bool primitive = child.GetComponentInChildren<MeshFilter>(true) != null;
                if (!named && !primitive) continue;
                Log("STRIP removing placeholder visual '" + child.name + "'");
                UnityEngine.Object.DestroyImmediate(child.gameObject);
                removed++;
            }

            Log("STRIP placeholder visuals removed=" + removed);
            return removed;
        }

        // ------------------------------------------------------------------ reporting

        private static void Log(string text)
        {
            Debug.Log("[M03] " + text);
            Report.AppendLine(DateTime.UtcNow.ToString("O") + " " + text);
        }

        private static void FlushReport()
        {
            Directory.CreateDirectory("Logs/CP05");
            File.AppendAllText("Logs/CP05/import-wiring.log", Report.ToString());
            Report.Clear();
        }
    }
}
