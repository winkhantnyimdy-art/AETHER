using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Aether.M03;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Aether.M03.Editor
{
    /// <summary>
    /// CP09/CP10: import the six CP04 wildlife FBXs (SkyJelly, MoonMoth, EmberFox, MossDeer,
    /// Puffling, MossbackTurtle), extract their shared URP Lit palette materials, build
    /// procedurally-rigged prefabs, and place a curated group under "14 - Sanctuary wildlife"
    /// in M02_ForestSanctuary_M025.unity.
    /// Idempotent; safe to re-run. SourceArt and the original .blend files are never modified.
    /// Batch entries: <c>-executeMethod Aether.M03.Editor.M03CreatureBuilder.BuildCP09</c> /
    /// <c>.BuildCP10</c>
    /// </summary>
    public static class M03CreatureBuilder
    {
        private const string M025Scene = "Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";
        private const string BackupScenePath = "Assets/AETHER/M02/Scenes/M025.preCP09.unity";
        private const string BackupScenePathCP10 = "Assets/AETHER/M02/Scenes/M025.preCP10.unity";
        private const string ModelsDir = "Assets/AETHER/M03/Creatures/Models";
        private const string MaterialsDir = "Assets/AETHER/M03/Creatures/Materials";
        private const string PrefabsDir = "Assets/AETHER/M03/Creatures/Prefabs";
        private const string WildlifeRoot = "14 - Sanctuary wildlife";

        private sealed class MatSpec
        {
            public string Name;
            public string Hex;
            public float Rough;
            public float Metallic;
            public string EmitHex;
            public float Emit;

            public MatSpec(string name, string hex, float rough, float metallic = 0f,
                string emitHex = null, float emit = 0f)
            {
                Name = name; Hex = hex; Rough = rough; Metallic = metallic;
                EmitHex = emitHex; Emit = emit;
            }
        }

        private sealed class CreatureSpec
        {
            public string Key;          // AE_CRE_SkyJelly
            public string FbxPath;      // Assets/.../Models/AE_CRE_SkyJelly.fbx
            public string PrefabPath;   // Assets/.../Prefabs/PF_CRE_SkyJelly.prefab
            public M03CreatureMode Mode;
            public MatSpec[] Palette;
        }

        // CP04 palette source of record: SourceArt/CP04_Creatures/Scripts/cp04_0X_build_*.py
        // (hex is the authored sRGB swatch; roughness/metallic/emission match the mat() calls).
        private static readonly MatSpec[] EmberFoxPalette =
        {
            new MatSpec("AE_EF_Fur_BurntOrange", "#DC6934", .80f),
            new MatSpec("AE_EF_Fur_Cream", "#F6DFC4", .84f),
            new MatSpec("AE_EF_Fur_AmberSpot", "#FAD4A6", .82f),
            new MatSpec("AE_EF_Fur_DarkTip", "#38231E", .78f),
            new MatSpec("AE_EF_Ear_InnerCream", "#F5D8B8", .84f),
            new MatSpec("AE_EF_Nose_Charcoal", "#221512", .42f),
            new MatSpec("AE_EF_Eye_Lash", "#1C100D", .45f),
            new MatSpec("AE_EF_Eye_Sclera", "#F5E6D2", .35f),
            new MatSpec("AE_EF_Eye_Amber", "#BA6820", .28f),
            new MatSpec("AE_EF_Eye_Pupil", "#100907", .15f),
            new MatSpec("AE_EF_Eye_Glint", "#FFFFFF", .10f, emitHex: "#FFFFFF", emit: 2.5f),
            new MatSpec("AE_EF_Scarf_Plum", "#583E66", .86f),
            new MatSpec("AE_EF_Scarf_LavenderFold", "#725282", .86f),
            new MatSpec("AE_EF_Medallion_Gold", "#EBA640", .36f, .45f, "#FFAC38", .35f),
            new MatSpec("AE_EF_Medallion_Ruby", "#E3524A", .30f, emitHex: "#FF6255", emit: 1.10f),
            new MatSpec("AE_EF_Tail_WarmOrange", "#DF622C", .68f, emitHex: "#FF6E24", emit: .42f),
            new MatSpec("AE_EF_Tail_FlameGold", "#FFA834", .52f, emitHex: "#FF9E2C", emit: .72f),
            new MatSpec("AE_EF_Tail_SwirlBright", "#FFF09E", .38f, emitHex: "#FFE270", emit: 1.55f),
        };

        private static readonly MatSpec[] MoonMothPalette =
        {
            new MatSpec("AE_MM_Fur_Cream", "#F5E4CC", .85f),
            new MatSpec("AE_MM_Thorax_WarmTan", "#B48E74", .84f),
            new MatSpec("AE_MM_Abdomen_Lavender", "#8672A2", .82f),
            new MatSpec("AE_MM_Eye_DarkTeal", "#112028", .20f),
            new MatSpec("AE_MM_Eye_TealGlow", "#388892", .26f, emitHex: "#42AAB6", emit: .80f),
            new MatSpec("AE_MM_Eye_Glint", "#FFFFFF", .10f, emitHex: "#FFFFFF", emit: 2.5f),
            new MatSpec("AE_MM_Antenna_GoldGlow", "#FFD86B", .38f, emitHex: "#FFC444", emit: 1.25f),
            new MatSpec("AE_MM_Wing_DuskBlue", "#5578B4", .65f, emitHex: "#42609E", emit: .22f),
            new MatSpec("AE_MM_Wing_Periwinkle", "#7464AA", .66f, emitHex: "#625098", emit: .22f),
            new MatSpec("AE_MM_Wing_RimPeachGold", "#F5AD6E", .48f, emitHex: "#FF9E58", emit: .85f),
            new MatSpec("AE_MM_Wing_VeinLight", "#92BCE6", .55f, emitHex: "#82B2E8", emit: .55f),
            new MatSpec("AE_MM_Moon_PatternGold", "#FFE478", .35f, emitHex: "#FFD44C", emit: 1.55f),
        };

        private static readonly MatSpec[] SkyJellyPalette =
        {
            new MatSpec("AE_SJ_Bell_AzureViolet", "#4C8CE0", .28f, emitHex: "#3D78CC", emit: .32f),
            new MatSpec("AE_SJ_Bell_RimCyanGlow", "#CCF8FF", .25f, emitHex: "#7AE6FF", emit: .95f),
            new MatSpec("AE_SJ_Inner_SpiritCore", "#4674B8", .42f, emitHex: "#3A64AC", emit: .32f),
            new MatSpec("AE_SJ_SpiritEye_Gold", "#FFE45C", .16f, emitHex: "#FFC82E", emit: 1.85f),
            new MatSpec("AE_SJ_Biolum_Spot", "#E4FCFF", .18f, emitHex: "#9CF2FF", emit: 1.65f),
            new MatSpec("AE_SJ_Sigil_OrangeGold", "#F69638", .28f, emitHex: "#FF8C24", emit: 1.15f),
            new MatSpec("AE_SJ_Sigil_VioletGem", "#7C68D8", .28f, emitHex: "#6A54CC", emit: .55f),
            new MatSpec("AE_SJ_Tentacle_Lavender", "#8E62DC", .38f, emitHex: "#7A4EC8", emit: .38f),
            new MatSpec("AE_SJ_Tentacle_CyanTip", "#78DEFF", .32f, emitHex: "#5CD4FF", emit: .82f),
        };

        // CP10 second wave — palettes from cp04_01_build_moss_deer.py / cp04_02_build_puffling.py /
        // cp04_04_build_mossback_turtle.py (material names as authored in the .blend files).
        private static readonly MatSpec[] MossDeerPalette =
        {
            new MatSpec("AE_MD_Coat_WarmBrown", "#A67046", .82f),
            new MatSpec("AE_MD_Coat_DarkBlaze", "#724528", .84f),
            new MatSpec("AE_MD_Coat_LowerLeg", "#BA885E", .84f),
            new MatSpec("AE_MD_Fur_Cream", "#F1DCC0", .85f),
            new MatSpec("AE_MD_Ear_InnerPeach", "#EBCAB2", .84f),
            new MatSpec("AE_MD_Nose_Dark", "#2B1912", .45f),
            new MatSpec("AE_MD_Eye_Lash", "#1E110B", .45f),
            new MatSpec("AE_MD_Eye_Sclera", "#F3E5D0", .35f),
            new MatSpec("AE_MD_Eye_Iris", "#5C4538", .28f),
            new MatSpec("AE_MD_Eye_Pupil", "#0E0806", .15f),
            new MatSpec("AE_MD_Eye_Glint", "#FFFFFF", .10f, emitHex: "#FFFFFF", emit: 2.5f),
            new MatSpec("AE_MD_Antler_Glow", "#FFE6A3", .38f, emitHex: "#FFC857", emit: 1.25f),
            new MatSpec("AE_MD_Moss_Green", "#5B7D3B", .88f),
            new MatSpec("AE_MD_Moss_LightGreen", "#759B4C", .86f),
            new MatSpec("AE_MD_Flower_Pink", "#F4C4D4", .72f),
            new MatSpec("AE_MD_Flower_CenterGold", "#F7CA56", .55f, emitHex: "#FFD873", emit: .8f),
            new MatSpec("AE_MD_Hoof_Dark", "#382A22", .62f),
        };

        private static readonly MatSpec[] PufflingPalette =
        {
            new MatSpec("AE_PF_Fur_CreamLight", "#F6E5D0", .88f),
            new MatSpec("AE_PF_Fur_WarmBeige", "#ECD5BA", .88f),
            new MatSpec("AE_PF_Fur_LowerShade", "#DFC2A4", .90f),
            new MatSpec("AE_PF_Cheek_Blush", "#E8A092", .86f),
            new MatSpec("AE_PF_Eye_Rim", "#24150E", .45f),
            new MatSpec("AE_PF_Eye_Chestnut", "#5E3922", .30f),
            new MatSpec("AE_PF_Eye_Pupil", "#110A07", .15f),
            new MatSpec("AE_PF_Eye_Glint", "#FFFFFF", .10f, emitHex: "#FFFFFF", emit: 2.2f),
            new MatSpec("AE_PF_Nose_Brown", "#583624", .65f),
            new MatSpec("AE_PF_Leaf_BrightGreen", "#A2C258", .76f),
            new MatSpec("AE_PF_Leaf_OliveGreen", "#70903C", .82f),
            new MatSpec("AE_PF_Leaf_VeinLight", "#BBD86E", .72f),
            new MatSpec("AE_PF_Foot_OrangeTan", "#DA8649", .78f),
        };

        private static readonly MatSpec[] MossbackTurtlePalette =
        {
            new MatSpec("AE_MT_Skin_SandBeige", "#D4B68E", .84f),
            new MatSpec("AE_MT_Skin_WarmTan", "#BD9E76", .86f),
            new MatSpec("AE_MT_Skin_ScaleSpot", "#E8D2B2", .80f),
            new MatSpec("AE_MT_Toe_ClawTan", "#947654", .72f),
            new MatSpec("AE_MT_Eye_Rim", "#221510", .45f),
            new MatSpec("AE_MT_Eye_IrisBrown", "#5A3D2B", .28f),
            new MatSpec("AE_MT_Eye_Pupil", "#0F0907", .15f),
            new MatSpec("AE_MT_Eye_Glint", "#FFFFFF", .10f, emitHex: "#FFFFFF", emit: 2.5f),
            new MatSpec("AE_MT_Shell_Brown", "#764D32", .82f),
            new MatSpec("AE_MT_Shell_GrooveDark", "#4E311E", .86f),
            new MatSpec("AE_MT_Shell_PlastronTan", "#C29664", .84f),
            new MatSpec("AE_MT_Moss_Green", "#628434", .88f),
            new MatSpec("AE_MT_Moss_YellowGreen", "#7A9E44", .86f),
            new MatSpec("AE_MT_Mush_CoralRed", "#CC4434", .65f),
            new MatSpec("AE_MT_Mush_CreamSpot", "#FCF2DF", .68f, emitHex: "#FFF6E5", emit: .25f),
            new MatSpec("AE_MT_Mush_StalkCream", "#EFE0C8", .84f),
            new MatSpec("AE_MT_Mush_GillTan", "#CEB292", .88f),
            new MatSpec("AE_MT_Flower_Pink", "#F4C2D2", .70f),
            new MatSpec("AE_MT_Sprout_GlowGold", "#FFD866", .42f, emitHex: "#FFCC4D", emit: 1.6f),
        };

        private static readonly CreatureSpec[] Creatures =
        {
            new CreatureSpec
            {
                Key = "AE_CRE_SkyJelly",
                FbxPath = ModelsDir + "/AE_CRE_SkyJelly.fbx",
                PrefabPath = PrefabsDir + "/PF_CRE_SkyJelly.prefab",
                Mode = M03CreatureMode.EtherFloat,
                Palette = SkyJellyPalette,
            },
            new CreatureSpec
            {
                Key = "AE_CRE_MoonMoth",
                FbxPath = ModelsDir + "/AE_CRE_MoonMoth.fbx",
                PrefabPath = PrefabsDir + "/PF_CRE_MoonMoth.prefab",
                Mode = M03CreatureMode.FlutterOrbit,
                Palette = MoonMothPalette,
            },
            new CreatureSpec
            {
                Key = "AE_CRE_EmberFox",
                FbxPath = ModelsDir + "/AE_CRE_EmberFox.fbx",
                PrefabPath = PrefabsDir + "/PF_CRE_EmberFox.prefab",
                Mode = M03CreatureMode.MeadowPatrol,
                Palette = EmberFoxPalette,
            },
            new CreatureSpec
            {
                Key = "AE_CRE_MossDeer",
                FbxPath = ModelsDir + "/AE_CRE_MossDeer.fbx",
                PrefabPath = PrefabsDir + "/PF_CRE_MossDeer.prefab",
                Mode = M03CreatureMode.HerdGraze,
                Palette = MossDeerPalette,
            },
            new CreatureSpec
            {
                Key = "AE_CRE_Puffling",
                FbxPath = ModelsDir + "/AE_CRE_Puffling.fbx",
                PrefabPath = PrefabsDir + "/PF_CRE_Puffling.prefab",
                Mode = M03CreatureMode.HopNest,
                Palette = PufflingPalette,
            },
            new CreatureSpec
            {
                Key = "AE_CRE_MossbackTurtle",
                FbxPath = ModelsDir + "/AE_CRE_MossbackTurtle.fbx",
                PrefabPath = PrefabsDir + "/PF_CRE_MossbackTurtle.prefab",
                Mode = M03CreatureMode.SlowCrawl,
                Palette = MossbackTurtlePalette,
            },
        };

        private const float EmissionScale = 0.55f;

        // Active log routing; set by RunPipeline so each checkpoint keeps its own log/report.
        private static string LogTag = "CP09";
        private static string LogDir = "Logs/CP09";

        [MenuItem("AETHER/M03/Build CP09 Wildlife")]
        public static void BuildFromMenu() => BuildCP09();

        [MenuItem("AETHER/M03/Build CP10 Wildlife")]
        public static void BuildFromMenuCP10() => BuildCP10();

        /// <summary>Batch-mode entry point for the CP09 checkpoint.</summary>
        public static void BuildCP09() =>
            RunPipeline("CP09", BackupScenePath, "=== CP09 wildlife build done OK ===");

        /// <summary>Batch-mode entry point for the CP10 checkpoint (second wildlife wave).</summary>
        public static void BuildCP10() =>
            RunPipeline("CP10", BackupScenePathCP10, "=== CP10 wildlife build done OK ===");

        private static void RunPipeline(string tag, string backupPath, string doneMarker)
        {
            LogTag = tag;
            LogDir = "Logs/" + tag;
            try
            {
                Directory.CreateDirectory(LogDir);
                Log("=== " + tag + " wildlife build start ===");
                Directory.CreateDirectory(ModelsDir);
                Directory.CreateDirectory(MaterialsDir);
                Directory.CreateDirectory(PrefabsDir);

                BackupScene(backupPath);
                EditorSceneManager.OpenScene(M025Scene, OpenSceneMode.Single);
                AssetDatabase.Refresh();

                foreach (CreatureSpec spec in Creatures)
                {
                    if (!File.Exists(spec.FbxPath))
                        throw new FileNotFoundException("Export FBX first: " + spec.FbxPath);
                    ConfigureImporter(spec.FbxPath);
                    AssetDatabase.ImportAsset(spec.FbxPath, ImportAssetOptions.ForceUpdate);
                    ExtractMaterials(spec);
                }

                AssetDatabase.SaveAssets();
                AssetDatabase.Refresh();

                foreach (CreatureSpec spec in Creatures)
                    BuildPrefab(spec);

                PlaceWildlife();
                EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene());
                AssetDatabase.SaveAssets();
                Log(doneMarker);
                FlushReport();
                if (Application.isBatchMode) EditorApplication.Exit(0);
            }
            catch (Exception ex)
            {
                Log("FAILED: " + ex);
                FlushReport();
                if (Application.isBatchMode) EditorApplication.Exit(2);
                else throw;
            }
        }

        private static void BackupScene(string backupPath)
        {
            if (File.Exists(backupPath))
            {
                Log("Backup already exists (kept): " + backupPath);
                return;
            }
            File.Copy(M025Scene, backupPath);
            if (File.Exists(M025Scene + ".meta"))
                File.Copy(M025Scene + ".meta", backupPath + ".meta", true);
            Log("Backup written: " + backupPath + " (" + new FileInfo(backupPath).Length + " bytes)");
        }

        // ------------------------------------------------------------------ import

        private static void ConfigureImporter(string fbxPath)
        {
            var importer = AssetImporter.GetAtPath(fbxPath) as ModelImporter;
            if (importer == null) throw new InvalidOperationException("No ModelImporter for " + fbxPath);
            importer.globalScale = 1f;                  // Scale Factor 1
            importer.useFileUnits = true;               // Convert Units
            importer.bakeAxisConversion = true;
            importer.preserveHierarchy = true;
            importer.addCollider = false;               // Generate Colliders off
            importer.isReadable = false;                // Read/Write off
            importer.meshCompression = ModelImporterMeshCompression.Off;
            importer.importBlendShapes = false;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importAnimation = false;
            importer.animationType = ModelImporterAnimationType.None;
            importer.importNormals = ModelImporterNormals.Import;
            importer.importTangents = ModelImporterTangents.CalculateMikk;
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            importer.SaveAndReimport();
            Log("IMPORT settings applied: " + fbxPath);
        }

        private static void ExtractMaterials(CreatureSpec spec)
        {
            var importer = AssetImporter.GetAtPath(spec.FbxPath) as ModelImporter;
            Shader urp = Shader.Find("Universal Render Pipeline/Lit");
            if (urp == null) throw new InvalidOperationException("URP Lit shader not found");

            int created = 0;
            foreach (MatSpec entry in spec.Palette)
            {
                string path = MaterialsDir + "/" + entry.Name + ".mat";
                Material mat = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (mat == null)
                {
                    mat = new Material(urp) { name = entry.Name };
                    AssetDatabase.CreateAsset(mat, path);
                    created++;
                }

                if (!ColorUtility.TryParseHtmlString(entry.Hex, out Color baseColor))
                    throw new InvalidOperationException("Bad palette hex: " + entry.Name + " " + entry.Hex);
                if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", baseColor);
                if (mat.HasProperty("_Color")) mat.SetColor("_Color", baseColor);
                if (mat.HasProperty("_Smoothness")) mat.SetFloat("_Smoothness", 1f - entry.Rough);
                if (mat.HasProperty("_Metallic")) mat.SetFloat("_Metallic", entry.Metallic);
                if (mat.HasProperty("_Glossiness")) mat.SetFloat("_Glossiness", 1f - entry.Rough);

                if (!string.IsNullOrEmpty(entry.EmitHex) && entry.Emit > 0f)
                {
                    if (!ColorUtility.TryParseHtmlString(entry.EmitHex, out Color emitColor))
                        throw new InvalidOperationException("Bad emit hex: " + entry.Name);
                    float strength = Mathf.Clamp(entry.Emit * EmissionScale, 0.1f, 1.4f);
                    Color hdr = emitColor * strength;
                    hdr.a = 1f;
                    mat.SetColor("_EmissionColor", hdr);
                    mat.EnableKeyword("_EMISSION");
                    mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
                }
                else
                {
                    mat.SetColor("_EmissionColor", Color.black);
                    mat.DisableKeyword("_EMISSION");
                    mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
                }
                EditorUtility.SetDirty(mat);
            }

            // Remap any embedded FBX material to the external URP Lit asset of the same name.
            var embedded = AssetDatabase.LoadAllAssetsAtPath(spec.FbxPath).OfType<Material>().ToArray();
            int remapped = 0;
            foreach (Material src in embedded)
            {
                Material dst = AssetDatabase.LoadAssetAtPath<Material>(MaterialsDir + "/" + src.name + ".mat");
                if (dst == null)
                {
                    Log("WARN embedded material has no palette entry: " + spec.Key + " " + src.name);
                    continue;
                }
                importer.AddRemap(new AssetImporter.SourceAssetIdentifier(src), dst);
                remapped++;
            }
            if (remapped > 0)
            {
                importer.SaveAndReimport();
                Log($"MATERIALS {spec.Key}: created {created}, remapped {remapped}, palette {spec.Palette.Length}");
            }
            else
            {
                Log($"MATERIALS {spec.Key}: created {created}, embedded already remapped, palette {spec.Palette.Length}");
            }

            int external = AssetDatabase.FindAssets("t:Material", new[] { MaterialsDir }).Length;
            Log($"MATERIALS total external assets in {MaterialsDir}: {external}");
        }

        // ------------------------------------------------------------------ prefab

        private static void BuildPrefab(CreatureSpec spec)
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(spec.FbxPath);
            if (model == null) throw new InvalidOperationException("Model asset missing: " + spec.FbxPath);

            var temp = new GameObject("PF_CRE_" + ShortName(spec.Key));
            var instance = (GameObject)PrefabUtility.InstantiatePrefab(model);
            instance.transform.SetParent(temp.transform, false);
            PrefabUtility.UnpackPrefabInstance(instance, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);

            Transform modelRoot = FindDeep(instance.transform, spec.Key + "_ROOT") ?? instance.transform;
            Log($"PREFAB {spec.Key}: modelRoot='{modelRoot.name}' localRot={modelRoot.localRotation.eulerAngles} " +
                $"localScale={modelRoot.localScale}");

            var sway = new List<M03CreatureAmbient.SwayPart>();
            Transform body = null;
            Transform neckPivot = null;

            switch (spec.Mode)
            {
                case M03CreatureMode.EtherFloat:
                {
                    Transform tentacleL = FindPart(instance.transform, spec.Key + "_Tentacles_Main_Ribbon_L");
                    Transform tentacleR = FindPart(instance.transform, spec.Key + "_Tentacles_Main_Ribbon_R");
                    Transform tentacleOuter = FindPart(instance.transform, spec.Key + "_Tentacles_Outer_Cyan");
                    sway.Add(MakeSway(modelRoot, "TentaclePivot_L", new[] { tentacleL },
                        PivotTopCenter(modelRoot, tentacleL), Vector3.forward, 7f, .33f, 0f, spec.Key));
                    sway.Add(MakeSway(modelRoot, "TentaclePivot_R", new[] { tentacleR },
                        PivotTopCenter(modelRoot, tentacleR), Vector3.back, 7f, .33f, .9f, spec.Key));
                    sway.Add(MakeSway(modelRoot, "TentaclePivot_Outer", new[] { tentacleOuter },
                        PivotTopCenter(modelRoot, tentacleOuter), Vector3.right, 5f, .27f, 1.8f, spec.Key));
                    break;
                }
                case M03CreatureMode.FlutterOrbit:
                {
                    Transform foreL = FindPart(instance.transform, spec.Key + "_Forewing_L");
                    Transform foreLPatterns = FindPart(instance.transform, spec.Key + "_Forewing_Patterns_L");
                    Transform hindL = FindPart(instance.transform, spec.Key + "_Hindwing_L");
                    Transform hindLPatterns = FindPart(instance.transform, spec.Key + "_Hindwing_Patterns_L");
                    Transform foreR = FindPart(instance.transform, spec.Key + "_Forewing_R");
                    Transform foreRPatterns = FindPart(instance.transform, spec.Key + "_Forewing_Patterns_R");
                    Transform hindR = FindPart(instance.transform, spec.Key + "_Hindwing_R");
                    Transform hindRPatterns = FindPart(instance.transform, spec.Key + "_Hindwing_Patterns_R");
                    Transform[] leftWing = { foreL, foreLPatterns, hindL, hindLPatterns };
                    Transform[] rightWing = { foreR, foreRPatterns, hindR, hindRPatterns };
                    sway.Add(MakeSway(modelRoot, "WingPivot_L", leftWing,
                        PivotInnerX(modelRoot, leftWing, true), Vector3.forward, 30f, 3.0f, 0f, spec.Key));
                    sway.Add(MakeSway(modelRoot, "WingPivot_R", rightWing,
                        PivotInnerX(modelRoot, rightWing, false), Vector3.back, 30f, 3.0f, 0f, spec.Key));
                    break;
                }
                case M03CreatureMode.MeadowPatrol:
                {
                    body = FindPart(instance.transform, spec.Key + "_Body_Torso");
                    Transform tailBase = FindPart(instance.transform, spec.Key + "_Tail_Flame_Base");
                    Transform tailCore = FindPart(instance.transform, spec.Key + "_Tail_Flame_Core");
                    Transform tailSwirls = FindPart(instance.transform, spec.Key + "_Tail_Flame_Swirls");
                    Transform earL = FindPart(instance.transform, spec.Key + "_Ear_L");
                    Transform earR = FindPart(instance.transform, spec.Key + "_Ear_R");
                    Transform[] tail = { tailBase, tailCore, tailSwirls };
                    sway.Add(MakeSway(modelRoot, "TailPivot", tail,
                        PivotTailBase(modelRoot, tail), Vector3.up, 6f, .55f, 0f, spec.Key));
                    sway.Add(MakeSway(modelRoot, "EarPivot_L", new[] { earL },
                        PivotBaseCenter(modelRoot, earL), Vector3.forward, 4f, .40f, 0f, spec.Key));
                    sway.Add(MakeSway(modelRoot, "EarPivot_R", new[] { earR },
                        PivotBaseCenter(modelRoot, earR), Vector3.back, 4f, .40f, 1.4f, spec.Key));
                    break;
                }
                case M03CreatureMode.HerdGraze:
                {
                    body = FindPart(instance.transform, spec.Key + "_Body_Torso");
                    Transform neck = FindPart(instance.transform, spec.Key + "_Neck");
                    Transform head = FindPart(instance.transform, spec.Key + "_Head_Skull_Muzzle");
                    Transform antlerL = FindPart(instance.transform, spec.Key + "_Antler_L");
                    Transform antlerR = FindPart(instance.transform, spec.Key + "_Antler_R");
                    Transform eyeL = FindPart(instance.transform, spec.Key + "_Eye_L");
                    Transform eyeR = FindPart(instance.transform, spec.Key + "_Eye_R");
                    Transform earL = FindPart(instance.transform, spec.Key + "_Ear_L");
                    Transform earR = FindPart(instance.transform, spec.Key + "_Ear_R");
                    Transform tail = FindPart(instance.transform, spec.Key + "_Tail");

                    // Neck pivot is runtime-driven (graze dip / alert raise); the head,
                    // antlers and eyes ride it. Not a sway part — no procedural oscillation.
                    Vector3 neckHinge = PivotNeckBase(modelRoot, new[] { neck, head });
                    neckPivot = MakeHinge(modelRoot, "NeckPivot", neckHinge,
                        new[] { neck, head, antlerL, antlerR, eyeL, eyeR });

                    // Ears hinge off the neck pivot so they follow the head dip.
                    sway.Add(MakeSwayUnder(modelRoot, neckPivot, "EarPivot_L", new[] { earL },
                        PivotBaseCenter(modelRoot, earL), Vector3.forward, 5f, .5f, 0f, spec.Key));
                    sway.Add(MakeSwayUnder(modelRoot, neckPivot, "EarPivot_R", new[] { earR },
                        PivotBaseCenter(modelRoot, earR), Vector3.back, 5f, .5f, 1.1f, spec.Key));
                    sway.Add(MakeSway(modelRoot, "TailPivot", new[] { tail },
                        PivotTailBase(modelRoot, new[] { tail }), Vector3.up, 7f, .5f, 0f, spec.Key));
                    break;
                }
                case M03CreatureMode.HopNest:
                {
                    body = FindPart(instance.transform, spec.Key + "_Body_Core");
                    Transform leafMainL = FindPart(instance.transform, spec.Key + "_Ear_Leaf_Main_L");
                    Transform leafSubL = FindPart(instance.transform, spec.Key + "_Ear_Leaf_Sub_L");
                    Transform leafMainR = FindPart(instance.transform, spec.Key + "_Ear_Leaf_Main_R");
                    Transform leafSubR = FindPart(instance.transform, spec.Key + "_Ear_Leaf_Sub_R");
                    Transform topknot = FindPart(instance.transform, spec.Key + "_Topknot_Tuft");
                    Transform tailPuff = FindPart(instance.transform, spec.Key + "_Tail_Puff");
                    Transform[] leafL = { leafMainL, leafSubL };
                    Transform[] leafR = { leafMainR, leafSubR };
                    sway.Add(MakeSway(modelRoot, "LeafPivot_L", leafL,
                        PivotBaseCenter(modelRoot, leafL), Vector3.forward, 9f, .85f, 0f, spec.Key));
                    sway.Add(MakeSway(modelRoot, "LeafPivot_R", leafR,
                        PivotBaseCenter(modelRoot, leafR), Vector3.back, 9f, .85f, 1.3f, spec.Key));
                    sway.Add(MakeSway(modelRoot, "TopknotPivot", new[] { topknot },
                        PivotBaseCenter(modelRoot, topknot), Vector3.right, 7f, .7f, 0f, spec.Key));
                    sway.Add(MakeSway(modelRoot, "TailPivot", new[] { tailPuff },
                        PivotTailBase(modelRoot, new[] { tailPuff }), Vector3.up, 6f, .55f, 0f, spec.Key));
                    break;
                }
                case M03CreatureMode.SlowCrawl:
                {
                    body = FindPart(instance.transform, spec.Key + "_Shell_Carapace");
                    Transform headNeck = FindPart(instance.transform, spec.Key + "_Head_Neck");
                    Transform eyeL = FindPart(instance.transform, spec.Key + "_Eye_L");
                    Transform eyeR = FindPart(instance.transform, spec.Key + "_Eye_R");
                    Transform legFL = FindPart(instance.transform, spec.Key + "_Leg_Front_L");
                    Transform legFR = FindPart(instance.transform, spec.Key + "_Leg_Front_R");
                    Transform legBL = FindPart(instance.transform, spec.Key + "_Leg_Back_L");
                    Transform legBR = FindPart(instance.transform, spec.Key + "_Leg_Back_R");
                    Transform tail = FindPart(instance.transform, spec.Key + "_Tail");

                    sway.Add(MakeSway(modelRoot, "HeadPivot", new[] { headNeck, eyeL, eyeR },
                        PivotNeckBase(modelRoot, new[] { headNeck }), Vector3.up, 2.5f, .22f, 0f, spec.Key));
                    // Diagonal-gait leg rock: FL/BR in phase, FR/BL opposed.
                    sway.Add(MakeSway(modelRoot, "LegPivot_FL", new[] { legFL },
                        PivotTopCenter(modelRoot, legFL), Vector3.right, 3.5f, .38f, 0f, spec.Key));
                    sway.Add(MakeSway(modelRoot, "LegPivot_FR", new[] { legFR },
                        PivotTopCenter(modelRoot, legFR), Vector3.right, 3.5f, .38f, 3.1416f, spec.Key));
                    sway.Add(MakeSway(modelRoot, "LegPivot_BL", new[] { legBL },
                        PivotTopCenter(modelRoot, legBL), Vector3.right, 3.5f, .38f, 3.1416f, spec.Key));
                    sway.Add(MakeSway(modelRoot, "LegPivot_BR", new[] { legBR },
                        PivotTopCenter(modelRoot, legBR), Vector3.right, 3.5f, .38f, 0f, spec.Key));
                    sway.Add(MakeSway(modelRoot, "TailPivot", new[] { tail },
                        PivotTailBase(modelRoot, new[] { tail }), Vector3.up, 5f, .4f, 0f, spec.Key));
                    break;
                }
            }

            // Anchor is a prefab-internal child at the spawn position.
            var anchor = new GameObject("Anchor");
            anchor.transform.SetParent(temp.transform, false);

            var ambient = temp.AddComponent<M03CreatureAmbient>();
            var so = new SerializedObject(ambient);
            so.FindProperty("mode").enumValueIndex = (int)spec.Mode;
            so.FindProperty("anchor").objectReferenceValue = anchor.transform;
            so.FindProperty("body").objectReferenceValue = body;
            if (neckPivot != null)
                so.FindProperty("neckPivot").objectReferenceValue = neckPivot;
            SerializedProperty parts = so.FindProperty("swayParts");
            parts.arraySize = sway.Count;
            for (int i = 0; i < sway.Count; i++)
            {
                SerializedProperty item = parts.GetArrayElementAtIndex(i);
                item.FindPropertyRelative("pivot").objectReferenceValue = sway[i].pivot;
                item.FindPropertyRelative("axis").vector3Value = sway[i].axis;
                item.FindPropertyRelative("amplitudeDegrees").floatValue = sway[i].amplitudeDegrees;
                item.FindPropertyRelative("frequency").floatValue = sway[i].frequency;
                item.FindPropertyRelative("phase").floatValue = sway[i].phase;
            }
            so.ApplyModifiedPropertiesWithoutUndo();

            // Replace any leftover embedded material references with the external palette assets.
            foreach (Renderer renderer in temp.GetComponentsInChildren<Renderer>(true))
            {
                Material[] materials = renderer.sharedMaterials;
                for (int i = 0; i < materials.Length; i++)
                {
                    Material mat = materials[i];
                    if (mat == null) continue;
                    if (AssetDatabase.GetAssetPath(mat) != spec.FbxPath) continue;
                    Material external = AssetDatabase.LoadAssetAtPath<Material>(MaterialsDir + "/" + mat.name + ".mat");
                    if (external != null) materials[i] = external;
                }
                renderer.sharedMaterials = materials;
            }

            // Remove staging cameras/lights that the FBX export might have carried (defensive).
            foreach (Transform child in instance.GetComponentsInChildren<Transform>(true).ToArray())
            {
                if (child.name.StartsWith("PREVIEW_", StringComparison.Ordinal) ||
                    child.name.StartsWith("CAM_", StringComparison.Ordinal))
                    UnityEngine.Object.DestroyImmediate(child.gameObject);
            }

            Bounds bounds = RendererBounds(temp);
            Directory.CreateDirectory(PrefabsDir);
            PrefabUtility.SaveAsPrefabAsset(temp, spec.PrefabPath, out bool success);
            if (!success) throw new InvalidOperationException("Prefab save failed: " + spec.PrefabPath);
            UnityEngine.Object.DestroyImmediate(temp);

            Log($"PREFAB {spec.Key}: saved {spec.PrefabPath} sway={sway.Count} bounds min={bounds.min:F3} max={bounds.max:F3} size={bounds.size:F3}");
        }

        /// <summary>Creates a pivot at the supplied hinge point (modelRoot local space) and
        /// reparents the parts under it without changing their world transform.</summary>
        private static M03CreatureAmbient.SwayPart MakeSway(Transform modelRoot, string pivotName,
            Transform[] parts, Vector3 pivotLocal, Vector3 axis, float amplitude, float frequency,
            float phase, string creatureKey)
        {
            return MakeSwayUnder(modelRoot, modelRoot, pivotName, parts, pivotLocal, axis,
                amplitude, frequency, phase, creatureKey);
        }

        /// <summary>Variant of <see cref="MakeSway"/> that parents the sway pivot under another
        /// hinge (e.g. ears under the deer's neck pivot). The hinge point is still expressed in
        /// modelRoot local space; with the identity rotation/scale chain the parent-local
        /// position is the model-space point minus the parent's local position.</summary>
        private static M03CreatureAmbient.SwayPart MakeSwayUnder(Transform modelRoot, Transform parent,
            string pivotName, Transform[] parts, Vector3 pivotLocalModelSpace, Vector3 axis,
            float amplitude, float frequency, float phase, string creatureKey)
        {
            foreach (Transform part in parts)
                if (part == null) throw new InvalidOperationException("Missing part for " + pivotName + " in " + creatureKey);

            var pivot = new GameObject(pivotName).transform;
            pivot.SetParent(parent, false);
            pivot.localPosition = parent == modelRoot
                ? pivotLocalModelSpace
                : pivotLocalModelSpace - parent.localPosition;
            pivot.localRotation = Quaternion.identity;
            pivot.localScale = Vector3.one;

            foreach (Transform part in parts)
                part.SetParent(pivot, true); // preserve world transform

            return new M03CreatureAmbient.SwayPart
            {
                pivot = pivot,
                axis = axis,
                amplitudeDegrees = amplitude,
                frequency = frequency,
                phase = phase,
            };
        }

        /// <summary>Creates a plain (non-sway) hinge pivot in modelRoot local space and reparents
        /// the parts under it world-preserving. Used for runtime-driven pivots (deer neck).</summary>
        private static Transform MakeHinge(Transform modelRoot, string pivotName, Vector3 pivotLocal,
            Transform[] parts)
        {
            var pivot = new GameObject(pivotName).transform;
            pivot.SetParent(modelRoot, false);
            pivot.localPosition = pivotLocal;
            pivot.localRotation = Quaternion.identity;
            pivot.localScale = Vector3.one;
            foreach (Transform part in parts)
            {
                if (part == null) throw new InvalidOperationException("Missing part for " + pivotName);
                part.SetParent(pivot, true);
            }
            return pivot;
        }

        /// <summary>Hinge at the top-centre of the part (hanging tentacles).</summary>
        private static Vector3 PivotTopCenter(Transform modelRoot, Transform part)
        {
            Bounds b = LocalBounds(modelRoot, part);
            return new Vector3(b.center.x, b.max.y, b.center.z);
        }

        /// <summary>Hinge at the inner (body-side) edge of a wing.</summary>
        private static Vector3 PivotInnerX(Transform modelRoot, Transform[] parts, bool leftSide)
        {
            Bounds b = LocalBounds(modelRoot, parts);
            return new Vector3(leftSide ? b.min.x : b.max.x, b.center.y, b.center.z);
        }

        /// <summary>Hinge at the base-centre of the part (ears, leaf tufts).</summary>
        private static Vector3 PivotBaseCenter(Transform modelRoot, params Transform[] parts)
        {
            Bounds b = LocalBounds(modelRoot, parts);
            return new Vector3(b.center.x, b.min.y, b.center.z);
        }

        /// <summary>Hinge where a neck/head meets the body (the head extends toward +Z, so the
        /// joint sits at the part group's minimum Z).</summary>
        private static Vector3 PivotNeckBase(Transform modelRoot, Transform[] parts)
        {
            Bounds b = LocalBounds(modelRoot, parts);
            return new Vector3(b.center.x, b.center.y, b.min.z);
        }

        /// <summary>Hinge where the tail meets the body (tail extends toward -Z).</summary>
        private static Vector3 PivotTailBase(Transform modelRoot, Transform[] parts)
        {
            Bounds b = LocalBounds(modelRoot, parts);
            return new Vector3(b.center.x, b.center.y, b.max.z);
        }

        private static Transform FindPart(Transform root, string name)
        {
            Transform found = FindDeep(root, name);
            if (found == null) Log("WARN part not found: " + name);
            return found;
        }

        private static Transform FindDeep(Transform root, string name)
        {
            if (root.name == name) return root;
            for (int i = 0; i < root.childCount; i++)
            {
                Transform result = FindDeep(root.GetChild(i), name);
                if (result != null) return result;
            }
            return null;
        }

        private static Bounds LocalBounds(Transform relativeTo, params Transform[] roots)
        {
            bool has = false;
            Bounds total = default;
            foreach (Transform root in roots)
            {
                if (root == null) continue;
                foreach (MeshFilter filter in root.GetComponentsInChildren<MeshFilter>(true))
                {
                    if (filter.sharedMesh == null) continue;
                    Matrix4x4 matrix = relativeTo.worldToLocalMatrix * filter.transform.localToWorldMatrix;
                    Bounds bounds = TransformBounds(filter.sharedMesh.bounds, matrix);
                    if (!has) { total = bounds; has = true; }
                    else total.Encapsulate(bounds);
                }
            }
            if (!has) throw new InvalidOperationException("No mesh found for bounds under " + relativeTo.name);
            return total;
        }

        private static Bounds TransformBounds(Bounds bounds, Matrix4x4 matrix)
        {
            Vector3 center = matrix.MultiplyPoint3x4(bounds.center);
            Vector3 extents = bounds.extents;
            Vector3 axisX = matrix.MultiplyVector(new Vector3(extents.x, 0f, 0f));
            Vector3 axisY = matrix.MultiplyVector(new Vector3(0f, extents.y, 0f));
            Vector3 axisZ = matrix.MultiplyVector(new Vector3(0f, 0f, extents.z));
            Vector3 worldExtents = new Vector3(
                Mathf.Abs(axisX.x) + Mathf.Abs(axisY.x) + Mathf.Abs(axisZ.x),
                Mathf.Abs(axisX.y) + Mathf.Abs(axisY.y) + Mathf.Abs(axisZ.y),
                Mathf.Abs(axisX.z) + Mathf.Abs(axisY.z) + Mathf.Abs(axisZ.z));
            return new Bounds(center, worldExtents * 2f);
        }

        private static Bounds RendererBounds(GameObject root)
        {
            Renderer[] renderers = root.GetComponentsInChildren<Renderer>(true);
            if (renderers.Length == 0) throw new InvalidOperationException("Prefab has no renderers: " + root.name);
            Bounds bounds = renderers[0].bounds;
            for (int i = 1; i < renderers.Length; i++) bounds.Encapsulate(renderers[i].bounds);
            return bounds;
        }

        // ------------------------------------------------------------------ scene

        private static void PlaceWildlife()
        {
            Scene scene = EditorSceneManager.GetActiveScene();
            GameObject existing = GameObject.Find(WildlifeRoot);
            if (existing != null) UnityEngine.Object.DestroyImmediate(existing);
            var root = new GameObject(WildlifeRoot).transform;

            GameObject jelly = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabsDir + "/PF_CRE_SkyJelly.prefab");
            GameObject moth = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabsDir + "/PF_CRE_MoonMoth.prefab");
            GameObject fox = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabsDir + "/PF_CRE_EmberFox.prefab");
            GameObject deer = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabsDir + "/PF_CRE_MossDeer.prefab");
            GameObject puffling = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabsDir + "/PF_CRE_Puffling.prefab");
            GameObject turtle = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabsDir + "/PF_CRE_MossbackTurtle.prefab");
            if (jelly == null || moth == null || fox == null || deer == null || puffling == null || turtle == null)
                throw new InvalidOperationException("Prefabs missing before placement");

            // Shrine courtyard (2 SkyJellies floating among the ruins).
            Place(jelly, "SkyJelly - Shrine East", -6.6f, -11.2f, 1.30f, 35f, root);
            Place(jelly, "SkyJelly - Shrine West", -2.9f, -13.8f, 1.55f, 155f, root);

            // Explorer camp + lookout (3 MoonMoths around lanterns and flora).
            Place(moth, "MoonMoth - Camp Lantern", -6.1f, -0.3f, 1.55f, 20f, root);
            Place(moth, "MoonMoth - Camp Clearing", -9.2f, 2.0f, 1.75f, 120f, root);
            Place(moth, "MoonMoth - Lookout Rail", 10.9f, -4.8f, 1.85f, 260f, root);

            // Meadow clearing near camp (1 EmberFox).
            Place(fox, "EmberFox - Meadow", -14.5f, -3.0f, 0.02f, 62f, root);

            // Meadow edge on the Woodland Lookout approach (1 MossDeer).
            Place(deer, "MossDeer - Meadow Edge", -12.6f, -6.8f, 0.02f, 200f, root);

            // Gorge passage rocks (2 Pufflings).
            Place(puffling, "Puffling - Gorge Rock East", -12.4f, -10.9f, 0.02f, 90f, root);
            Place(puffling, "Puffling - Gorge Rock West", -14.6f, -10.4f, 0.02f, 250f, root);

            // Ancient Shrine stone path (1 MossbackTurtle).
            Place(turtle, "MossbackTurtle - Shrine Path", 0.9f, -10.4f, 0.02f, 350f, root);

            EditorSceneManager.MarkSceneDirty(scene);
            Log($"PLACE wildlife root '{WildlifeRoot}' children={root.childCount}");
        }

        private static GameObject Place(GameObject prefab, string name, float x, float z, float height,
            float yaw, Transform parent)
        {
            float ground = GroundHeight(x, z);
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.SetPositionAndRotation(new Vector3(x, ground + height, z), Quaternion.Euler(0f, yaw, 0f));
            Log($"PLACE {name} at ({x:F2},{ground + height:F2},{z:F2}) ground={ground:F2}");
            return go;
        }

        /// <summary>Highest solid surface under (x,z); ignores triggers and the Ignore Raycast layer.</summary>
        private static float GroundHeight(float x, float z)
        {
            Physics.SyncTransforms();
            RaycastHit[] hits = Physics.RaycastAll(new Ray(new Vector3(x, 30f, z), Vector3.down), 80f,
                Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
            if (hits.Length == 0) throw new InvalidOperationException($"Placement over void at x={x}, z={z}");
            float best = float.NegativeInfinity;
            foreach (RaycastHit hit in hits) best = Mathf.Max(best, hit.point.y);
            return best;
        }

        private static string ShortName(string key) => key.Replace("AE_CRE_", string.Empty);

        // ------------------------------------------------------------------ reporting

        private static void Log(string text)
        {
            Debug.Log("[" + LogTag + "] " + text);
            Report.AppendLine(DateTime.UtcNow.ToString("O") + " " + text);
        }

        private static void FlushReport()
        {
            Directory.CreateDirectory(LogDir);
            File.AppendAllText(LogDir + "/build.log", Report.ToString());
            Report.Clear();
        }

        private static readonly System.Text.StringBuilder Report = new System.Text.StringBuilder();
    }
}
