using System;
using Aether.M01;
using Aether.M02;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Aether.M03.Editor
{
    /// <summary>
    /// CP06 scene builder: UGUI exploration HUD (counter, discovery banner, controls hint)
    /// plus the shrine beacon float component and a subtle warm point light.
    /// Idempotent; safe to re-run. Batch entry point: <see cref="BuildCP06"/>.
    /// </summary>
    public static class M03HUDBuilder
    {
        private const string ScenePath = "Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";
        private const string HudRootName = "Exploration HUD";
        private const string BeaconName = "Shrine beacon";
        private const string BeaconLightName = "Beacon warm light";

        private static readonly Color Gold = new Color(0.949f, 0.839f, 0.620f, 1f);      // #F2D69E
        private static readonly Color Teal = new Color(0.294f, 0.537f, 0.522f, 1f);        // #4B8985
        private static readonly Color Ivory = new Color(0.969f, 0.914f, 0.769f, 1f);       // #F7E9C4
        private static readonly Color BadgeBacking = new Color(0.031f, 0.075f, 0.080f, 0.58f);
        private static readonly Color BannerBacking = new Color(0.031f, 0.065f, 0.070f, 0.32f);
        private static readonly Color HintColor = new Color(0.960f, 0.930f, 0.860f, 0.860f);

        private static Font cachedFont;

        [MenuItem("AETHER/M03/Build CP06 Exploration HUD + Shrine Beacon")]
        public static void BuildMenu()
        {
            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                return;
            Build();
        }

        /// <summary>Batch-mode entry: <c>-executeMethod Aether.M03.Editor.M03HUDBuilder.BuildCP06</c>.</summary>
        public static void BuildCP06() => Build();

        private static void Build()
        {
            Scene scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            if (!scene.IsValid()) throw new InvalidOperationException("Could not open " + ScenePath);

            M02Route route = UnityEngine.Object.FindFirstObjectByType<M02Route>();
            M01PlayerController player = UnityEngine.Object.FindFirstObjectByType<M01PlayerController>();
            if (route == null) throw new InvalidOperationException("M02Route not found in M025.");
            if (player == null) throw new InvalidOperationException("M01PlayerController not found in M025.");

            // The stylized HUD replaces the legacy OnGUI overlay.
            SetSerializedBool(route, "legacyDebugOverlay", false);

            BuildHud(route, player);
            BuildShrineBeacon();

            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene, ScenePath))
                throw new InvalidOperationException("Saving " + ScenePath + " failed.");
            AssetDatabase.SaveAssets();
            Debug.Log("CP06 BUILD OK scene=" + ScenePath +
                      " hud=" + HudRootName + " beacon=" + BeaconName + "/" + BeaconLightName);
        }

        private static void BuildHud(M02Route route, M01PlayerController player)
        {
            GameObject existing = GameObject.Find(HudRootName);
            if (existing != null) UnityEngine.Object.DestroyImmediate(existing);

            var root = new GameObject(HudRootName, typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler));
            var canvas = root.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 30;
            var scaler = root.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;
            Transform canvasTransform = root.transform;

            // --- Top-left counter -------------------------------------------------
            RectTransform counter = NewRect("Counter", canvasTransform);
            Anchor(counter, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(40f, -34f), new Vector2(312f, 54f));
            Image counterBacking = counter.gameObject.AddComponent<Image>();
            counterBacking.color = BadgeBacking;
            counterBacking.raycastTarget = false;
            CanvasGroup counterGroup = AddGroup(counter, 0f);

            RectTransform diamond = NewRect("Accent", counter);
            Anchor(diamond, new Vector2(0f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(24f, 0f), new Vector2(11f, 11f));
            Image diamondImage = diamond.gameObject.AddComponent<Image>();
            diamondImage.color = Gold;
            diamondImage.raycastTarget = false;
            diamond.localEulerAngles = new Vector3(0f, 0f, 45f);

            Text counterLabel = NewText("Label", counter, "Discoveries  0 / 0", 22, Gold, TextAnchor.MiddleLeft);
            Stretch((RectTransform)counterLabel.transform, 46f, 14f, 0f, 0f);

            // --- Top-left shard counter (CP13) ------------------------------------
            RectTransform shard = NewRect("Shard Counter", canvasTransform);
            Anchor(shard, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(40f, -96f), new Vector2(312f, 50f));
            Image shardBacking = shard.gameObject.AddComponent<Image>();
            shardBacking.color = BadgeBacking;
            shardBacking.raycastTarget = false;
            CanvasGroup shardGroup = AddGroup(shard, 0f);

            RectTransform shardDiamond = NewRect("Accent", shard);
            Anchor(shardDiamond, new Vector2(0f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(24f, 0f), new Vector2(10f, 10f));
            Image shardDiamondImage = shardDiamond.gameObject.AddComponent<Image>();
            shardDiamondImage.color = Teal;
            shardDiamondImage.raycastTarget = false;
            shardDiamond.localEulerAngles = new Vector3(0f, 0f, 45f);

            Text shardLabel = NewText("Label", shard, "Shards  0 / 7", 21, Ivory, TextAnchor.MiddleLeft);
            Stretch((RectTransform)shardLabel.transform, 46f, 14f, 0f, 0f);

            // --- Top-left harmony badge (CP14) ------------------------------------
            RectTransform harmony = NewRect("Harmony Badge", canvasTransform);
            Anchor(harmony, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(40f, -154f), new Vector2(312f, 48f));
            Image harmonyBacking = harmony.gameObject.AddComponent<Image>();
            harmonyBacking.color = new Color(0.40f, 0.30f, 0.11f, 0.58f);
            harmonyBacking.raycastTarget = false;
            CanvasGroup harmonyGroup = AddGroup(harmony, 0f);

            RectTransform harmonyDiamond = NewRect("Accent", harmony);
            Anchor(harmonyDiamond, new Vector2(0f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(24f, 0f), new Vector2(10f, 10f));
            Image harmonyDiamondImage = harmonyDiamond.gameObject.AddComponent<Image>();
            harmonyDiamondImage.color = Gold;
            harmonyDiamondImage.raycastTarget = false;
            harmonyDiamond.localEulerAngles = new Vector3(0f, 0f, 45f);

            Text harmonyLabel = NewText("Label", harmony, "SANCTUARY HARMONY  ·  100%", 19, Gold, TextAnchor.MiddleLeft);
            harmonyLabel.fontStyle = FontStyle.Bold;
            Stretch((RectTransform)harmonyLabel.transform, 46f, 10f, 0f, 0f);

            // --- Center-top discovery banner --------------------------------------
            RectTransform banner = NewRect("Banner", canvasTransform);
            Anchor(banner, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -44f), new Vector2(780f, 132f));
            Image bannerBacking = banner.gameObject.AddComponent<Image>();
            bannerBacking.color = BannerBacking;
            bannerBacking.raycastTarget = false;
            CanvasGroup bannerGroup = AddGroup(banner, 0f);

            RectTransform rule = NewRect("Accent Rule", banner);
            Anchor(rule, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -20f), new Vector2(150f, 2f));
            Image ruleImage = rule.gameObject.AddComponent<Image>();
            ruleImage.color = new Color(Gold.r, Gold.g, Gold.b, 0.95f);
            ruleImage.raycastTarget = false;

            Text bannerTitle = NewText("Title", banner, "Discovery", 40, Ivory, TextAnchor.MiddleCenter);
            Stretch((RectTransform)bannerTitle.transform, 24f, 24f, 30f, 16f);
            bannerTitle.fontStyle = FontStyle.Bold;

            // --- Bottom controls hint ---------------------------------------------
            RectTransform controls = NewRect("Controls Hint", canvasTransform);
            Anchor(controls, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 30f), new Vector2(1200f, 28f));
            CanvasGroup controlsGroup = AddGroup(controls, 0f);

            Text controlsLabel = NewText("Label", controls,
                "WASD  Move   ·   Shift  Run   ·   Space  Jump   ·   Mouse  Look   ·   Tab  Discoveries   ·   E  Read",
                18, HintColor, TextAnchor.MiddleCenter);
            Stretch((RectTransform)controlsLabel.transform, 0f, 0f, 0f, 0f);

            // --- Lore prompt (CP13) -----------------------------------------------
            RectTransform prompt = NewRect("Lore Prompt", canvasTransform);
            Anchor(prompt, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 82f), new Vector2(620f, 46f));
            Image promptBacking = prompt.gameObject.AddComponent<Image>();
            promptBacking.color = BadgeBacking;
            promptBacking.raycastTarget = false;
            CanvasGroup promptGroup = AddGroup(prompt, 0f);

            Text promptLabel = NewText("Label", prompt, "[E] Read Inscription", 23, Gold, TextAnchor.MiddleCenter);
            Stretch((RectTransform)promptLabel.transform, 16f, 16f, 0f, 0f);

            // --- Inscription card (CP13) ------------------------------------------
            RectTransform lore = NewRect("Lore Card", canvasTransform);
            Anchor(lore, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(880f, 500f));
            Image loreBacking = lore.gameObject.AddComponent<Image>();
            loreBacking.color = new Color(0.031f, 0.060f, 0.062f, 0.94f);
            loreBacking.raycastTarget = false;
            CanvasGroup loreGroup = AddGroup(lore, 0f);

            RectTransform loreRule = NewRect("Accent Rule", lore);
            Anchor(loreRule, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -26f), new Vector2(220f, 3f));
            Image loreRuleImage = loreRule.gameObject.AddComponent<Image>();
            loreRuleImage.color = Gold;
            loreRuleImage.raycastTarget = false;

            Text loreTitleLabel = NewText("Title", lore, "Inscription", 40, Gold, TextAnchor.MiddleCenter);
            loreTitleLabel.fontStyle = FontStyle.Bold;
            Anchor((RectTransform)loreTitleLabel.transform, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                new Vector2(0f, -92f), new Vector2(800f, 64f));

            Text loreBodyLabel = NewText("Body", lore, string.Empty, 23, Ivory, TextAnchor.UpperLeft);
            loreBodyLabel.lineSpacing = 1.16f;
            Anchor((RectTransform)loreBodyLabel.transform, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                new Vector2(0f, -166f), new Vector2(740f, 260f));
            loreBodyLabel.horizontalOverflow = HorizontalWrapMode.Wrap;
            loreBodyLabel.verticalOverflow = VerticalWrapMode.Overflow;

            Text loreHint = NewText("Close Hint", lore, "E  /  Esc   Close", 16, HintColor, TextAnchor.MiddleCenter);
            Anchor((RectTransform)loreHint.transform, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f),
                new Vector2(0f, 28f), new Vector2(400f, 26f));

            // --- Wire the runtime component ---------------------------------------
            var hud = root.AddComponent<M03ExplorationHUD>();
            var so = new SerializedObject(hud);
            Assign(so, "route", route);
            Assign(so, "player", player);
            Assign(so, "counterGroup", counterGroup);
            Assign(so, "counterRect", counter);
            Assign(so, "counterText", counterLabel);
            Assign(so, "shardGroup", shardGroup);
            Assign(so, "shardRect", shard);
            Assign(so, "shardText", shardLabel);
            Assign(so, "harmonyGroup", harmonyGroup);
            Assign(so, "harmonyRect", harmony);
            Assign(so, "harmonyText", harmonyLabel);
            Assign(so, "promptGroup", promptGroup);
            Assign(so, "promptText", promptLabel);
            Assign(so, "loreGroup", loreGroup);
            Assign(so, "loreTitle", loreTitleLabel);
            Assign(so, "loreBody", loreBodyLabel);
            Assign(so, "bannerGroup", bannerGroup);
            Assign(so, "bannerRect", banner);
            Assign(so, "bannerTitle", bannerTitle);
            Assign(so, "controlsGroup", controlsGroup);
            Assign(so, "controlsText", controlsLabel);
            so.ApplyModifiedPropertiesWithoutUndo();

            if (!hud.HasCompleteWiring)
                throw new InvalidOperationException("CP06 HUD wiring incomplete.");
        }

        private static void BuildShrineBeacon()
        {
            GameObject crystal = null;
            foreach (Transform candidate in UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsSortMode.None))
            {
                if (candidate.name != BeaconName || !candidate.gameObject.scene.IsValid()) continue;
                crystal = candidate.gameObject;
                break;
            }
            if (crystal == null) throw new InvalidOperationException(BeaconName + " not found in M025.");

            if (crystal.GetComponent<M02BeaconFloat>() == null) crystal.AddComponent<M02BeaconFloat>();

            Transform existingLight = crystal.transform.Find(BeaconLightName);
            GameObject lightGo = existingLight != null ? existingLight.gameObject : new GameObject(BeaconLightName);
            if (existingLight == null)
            {
                lightGo.transform.SetParent(crystal.transform, false);
                lightGo.transform.localPosition = new Vector3(0f, 0.62f, 0f);
            }

            Light light = lightGo.GetComponent<Light>();
            if (light == null) light = lightGo.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = new Color(1f, 0.78f, 0.47f, 1f);
            light.intensity = 2.1f;
            light.range = 6.5f;
            light.shadows = LightShadows.None;
            light.renderMode = LightRenderMode.Auto;
            light.lightmapBakeType = LightmapBakeType.Realtime;
            Debug.Log("CP06 shrine beacon ready: crystal=" + crystal.name +
                      " float=" + (crystal.GetComponent<M02BeaconFloat>() != null) +
                      " light=" + lightGo.name + " color=" + light.color + " range=" + light.range);
        }

        // ---------------------------------------------------------------- helpers

        private static Font Font
        {
            get
            {
                if (cachedFont != null) return cachedFont;
                cachedFont = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf")
                             ?? Resources.GetBuiltinResource<Font>("Arial.ttf");
                if (cachedFont == null) throw new InvalidOperationException("No built-in UI font available.");
                return cachedFont;
            }
        }

        private static RectTransform NewRect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return (RectTransform)go.transform;
        }

        private static void Anchor(RectTransform rt, Vector2 anchor, Vector2 pivot, Vector2 position, Vector2 size)
        {
            rt.anchorMin = anchor;
            rt.anchorMax = anchor;
            rt.pivot = pivot;
            rt.anchoredPosition = position;
            rt.sizeDelta = size;
        }

        private static void Stretch(RectTransform rt, float left, float right, float top, float bottom)
        {
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.offsetMin = new Vector2(left, bottom);
            rt.offsetMax = new Vector2(-right, -top);
        }

        private static Text NewText(string name, Transform parent, string content, int size, Color color, TextAnchor alignment)
        {
            RectTransform rt = NewRect(name, parent);
            var text = rt.gameObject.AddComponent<Text>();
            text.font = Font;
            text.fontSize = size;
            text.color = color;
            text.alignment = alignment;
            text.text = content;
            text.raycastTarget = false;
            text.horizontalOverflow = HorizontalWrapMode.Overflow;
            text.verticalOverflow = VerticalWrapMode.Overflow;
            var shadow = rt.gameObject.AddComponent<Shadow>();
            shadow.effectColor = new Color(0f, 0f, 0f, 0.55f);
            shadow.effectDistance = new Vector2(1f, -1f);
            return text;
        }

        private static CanvasGroup AddGroup(RectTransform rt, float alpha)
        {
            var group = rt.gameObject.AddComponent<CanvasGroup>();
            group.alpha = alpha;
            group.interactable = false;
            group.blocksRaycasts = false;
            return group;
        }

        private static void Assign(SerializedObject so, string propertyName, UnityEngine.Object value)
        {
            SerializedProperty property = so.FindProperty(propertyName);
            if (property == null) throw new InvalidOperationException("Missing serialized field: " + propertyName);
            property.objectReferenceValue = value;
        }

        private static void SetSerializedBool(UnityEngine.Object target, string propertyName, bool value)
        {
            var so = new SerializedObject(target);
            SerializedProperty property = so.FindProperty(propertyName);
            if (property == null) return;
            property.boolValue = value;
            so.ApplyModifiedPropertiesWithoutUndo();
        }
    }
}
