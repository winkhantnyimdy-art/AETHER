using System;
using System.Collections.Generic;
using System.IO;
using Aether.M01;
using Aether.M02;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Aether.M03.Editor
{
    /// <summary>
    /// CP08 scene builder: title overlay, pause menu and shrine completion card on one UGUI
    /// canvas (sortingOrder 50, 1920x1080 reference), wired to the CP05–CP07 runtime.
    /// Idempotent: re-running destroys and rebuilds the "Game Flow" hierarchy and rewrites
    /// the build scene list. The pre-CP08 scene is copied to M025.preCP08.unity only once.
    /// Batch entry: <c>-executeMethod Aether.M03.Editor.M03GameFlowBuilder.BuildCP08</c>.
    /// </summary>
    public static class M03GameFlowBuilder
    {
        private const string ScenePath = "Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";
        private const string BackupPath = "Assets/AETHER/M02/Scenes/M025.preCP08.unity";
        private const string M01ScenePath = "Assets/AETHER/M01/Scenes/M01_PlayableIsland.unity";
        private const string FlowRootName = "Game Flow";
        private const string EventSystemName = "Game Flow Event System";
        private const string HudRootName = "Exploration HUD";

        private static readonly Color Gold = new Color(0.949f, 0.839f, 0.620f, 1f);       // #F2D69E
        private static readonly Color Teal = new Color(0.294f, 0.537f, 0.522f, 1f);        // #4B8985
        private static readonly Color Ivory = new Color(0.969f, 0.914f, 0.769f, 1f);       // #F7E9C4
        private static readonly Color Slate = new Color(0.086f, 0.078f, 0.067f, 1f);       // dark warm slate
        private static readonly Color CardBacking = new Color(0.075f, 0.067f, 0.058f, 0.96f);
        private static readonly Color Dim = new Color(0.024f, 0.021f, 0.017f, 0.72f);
        private static readonly Color TitleDim = new Color(0.024f, 0.021f, 0.017f, 0.58f);
        private static readonly Color TrackBacking = new Color(0f, 0f, 0f, 0.55f);
        private static readonly Color MutedText = new Color(0.960f, 0.930f, 0.860f, 0.72f);

        private static readonly Vector2 Center = new Vector2(0.5f, 0.5f);

        private static Font cachedFont;

        [MenuItem("AETHER/M03/Build CP08 Title / Pause / Completion Flow")]
        public static void BuildMenu()
        {
            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                return;
            Build();
        }

        /// <summary>Batch-mode entry: <c>-executeMethod Aether.M03.Editor.M03GameFlowBuilder.BuildCP08</c>.</summary>
        public static void BuildCP08() => Build();

        private static void Build()
        {
            BackupScene();

            Scene scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            if (!scene.IsValid()) throw new InvalidOperationException("Could not open " + ScenePath);

            M02Route route = UnityEngine.Object.FindFirstObjectByType<M02Route>();
            M01Input input = UnityEngine.Object.FindFirstObjectByType<M01Input>();
            M01OrbitCamera orbit = UnityEngine.Object.FindFirstObjectByType<M01OrbitCamera>();
            M03AudioManager audio = UnityEngine.Object.FindFirstObjectByType<M03AudioManager>();
            if (route == null) throw new InvalidOperationException("M02Route not found in M025.");
            if (input == null) throw new InvalidOperationException("M01Input not found in M025.");
            if (orbit == null) throw new InvalidOperationException("M01OrbitCamera not found in M025.");
            if (audio == null) throw new InvalidOperationException("M03AudioManager not found; run the CP07 builder first.");

            GameObject hud = GameObject.Find(HudRootName);
            if (hud == null) throw new InvalidOperationException(HudRootName + " not found in M025.");
            CanvasGroup hudGroup = hud.GetComponent<CanvasGroup>();
            if (hudGroup == null) hudGroup = hud.AddComponent<CanvasGroup>();
            hudGroup.alpha = 1f;
            hudGroup.interactable = false;
            hudGroup.blocksRaycasts = false;

            EnsureEventSystem();

            M03GameFlowUI flow = BuildFlow(route, input, orbit, audio, hudGroup);
            WireBuildSettings();

            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene, ScenePath))
                throw new InvalidOperationException("Saving " + ScenePath + " failed.");
            AssetDatabase.SaveAssets();

            Debug.Log("CP08 BUILD OK scene=" + ScenePath +
                      " flow=" + FlowRootName +
                      " wiring=" + flow.HasCompleteWiring +
                      " buildIndex0=" + EditorBuildSettings.scenes[0].path);
        }

        // ------------------------------------------------------------------ scene / build setup

        private static void BackupScene()
        {
            if (File.Exists(BackupPath)) return;
            File.Copy(ScenePath, BackupPath);
            Debug.Log("CP08 backup written: " + BackupPath);
        }

        private static void WireBuildSettings()
        {
            var scenes = new List<EditorBuildSettingsScene>
            {
                new EditorBuildSettingsScene(ScenePath, true),
                new EditorBuildSettingsScene(M01ScenePath, true),
            };
            EditorBuildSettings.scenes = scenes.ToArray();
            if (EditorBuildSettings.scenes.Length == 0 || EditorBuildSettings.scenes[0].path != ScenePath)
                throw new InvalidOperationException("Build index 0 is not " + ScenePath);
            Debug.Log("CP08 build scenes: " + string.Join(", ",
                Array.ConvertAll(EditorBuildSettings.scenes, s => (s.enabled ? "+" : "-") + s.path)));
        }

        private static void EnsureEventSystem()
        {
            GameObject existing = GameObject.Find(EventSystemName);
            if (existing != null) UnityEngine.Object.DestroyImmediate(existing);
            if (UnityEngine.Object.FindFirstObjectByType<EventSystem>() != null) return;

            var go = new GameObject(EventSystemName, typeof(EventSystem), typeof(StandaloneInputModule));
            var events = go.GetComponent<EventSystem>();
            // Selection is driven by M03GameFlowUI's own polling so keyboard, gamepad and the
            // play driver all behave identically; the module only handles pointer raycasts.
            events.sendNavigationEvents = false;
        }

        // ------------------------------------------------------------------ hierarchy

        private static M03GameFlowUI BuildFlow(M02Route route, M01Input input, M01OrbitCamera orbit,
            M03AudioManager audio, CanvasGroup hudGroup)
        {
            GameObject existing = GameObject.Find(FlowRootName);
            if (existing != null) UnityEngine.Object.DestroyImmediate(existing);

            var root = new GameObject(FlowRootName,
                typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            var canvas = root.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 50;
            var scaler = root.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;

            Transform canvasTransform = root.transform;

            CanvasGroup titleGroup, pauseGroup, completionGroup;
            Button beginButton, newJourneyButton;
            Button resumeButton, resetProgressButton, restartButton, quitButton;
            Slider volumeSlider, sensitivitySlider;
            Text volumeValue, sensitivityValue;
            Text completionDiscoveries, completionShards, completionLore, completionRank;
            Text pauseSummary;
            Button continueButton, completionRestartButton;

            BuildTitle(canvasTransform, out titleGroup, out beginButton, out newJourneyButton);
            BuildPause(canvasTransform, out pauseGroup, out resumeButton,
                out volumeSlider, out volumeValue, out sensitivitySlider, out sensitivityValue,
                out resetProgressButton, out restartButton, out quitButton, out pauseSummary);
            BuildCompletion(canvasTransform, out completionGroup, out completionDiscoveries,
                out completionShards, out completionLore, out completionRank,
                out continueButton, out completionRestartButton);

            var flow = root.AddComponent<M03GameFlowUI>();
            var so = new SerializedObject(flow);
            Assign(so, "route", route);
            Assign(so, "input", input);
            Assign(so, "orbitCamera", orbit);
            Assign(so, "audioManager", audio);
            Assign(so, "hudGroup", hudGroup);
            Assign(so, "titleGroup", titleGroup);
            Assign(so, "pauseGroup", pauseGroup);
            Assign(so, "completionGroup", completionGroup);
            Assign(so, "beginButton", beginButton);
            Assign(so, "newJourneyButton", newJourneyButton);
            Assign(so, "resumeButton", resumeButton);
            Assign(so, "resetProgressButton", resetProgressButton);
            Assign(so, "restartButton", restartButton);
            Assign(so, "quitButton", quitButton);
            Assign(so, "volumeSlider", volumeSlider);
            Assign(so, "sensitivitySlider", sensitivitySlider);
            Assign(so, "volumeValueText", volumeValue);
            Assign(so, "sensitivityValueText", sensitivityValue);
            Assign(so, "pauseSummary", pauseSummary);
            Assign(so, "completionDiscoveries", completionDiscoveries);
            Assign(so, "completionShards", completionShards);
            Assign(so, "completionLore", completionLore);
            Assign(so, "completionRank", completionRank);
            Assign(so, "continueButton", continueButton);
            Assign(so, "completionRestartButton", completionRestartButton);
            SetBool(so, "skipTitleOnStart", false);
            so.ApplyModifiedPropertiesWithoutUndo();

            if (!flow.HasCompleteWiring)
                throw new InvalidOperationException("CP08 game-flow wiring incomplete.");

            return flow;
        }

        private static void BuildTitle(Transform parent, out CanvasGroup group, out Button beginButton,
            out Button newJourneyButton)
        {
            RectTransform title = FullScreen("Title Overlay", parent);
            Image dim = title.gameObject.AddComponent<Image>();
            dim.color = TitleDim;
            dim.raycastTarget = true;
            group = AddGroup(title, 0f);

            Text wordmark = NewText("Wordmark", title, "AETHER", 104, Gold, TextAnchor.MiddleCenter);
            wordmark.fontStyle = FontStyle.Bold;
            Anchor((RectTransform)wordmark.transform, Center, Center, new Vector2(0f, 150f), new Vector2(1200f, 150f));

            RectTransform rule = NewRect("Rule", title);
            Anchor(rule, Center, Center, new Vector2(0f, 52f), new Vector2(260f, 3f));
            var ruleImage = rule.gameObject.AddComponent<Image>();
            ruleImage.color = new Color(Gold.r, Gold.g, Gold.b, 0.92f);
            ruleImage.raycastTarget = false;

            Text subtitle = NewText("Subtitle", title, "Sunset Sanctuary", 34, Ivory, TextAnchor.MiddleCenter);
            Anchor((RectTransform)subtitle.transform, Center, Center, new Vector2(0f, 8f), new Vector2(1000f, 52f));

            Text tagline = NewText("Tagline", title,
                "A quiet walk beyond the isle, where the old shrine still remembers.",
                19, MutedText, TextAnchor.MiddleCenter);
            Anchor((RectTransform)tagline.transform, Center, Center, new Vector2(0f, -44f), new Vector2(1000f, 40f));

            beginButton = NewButton("Begin Exploration", title, "Begin Journey",
                new Vector2(0f, -190f), new Vector2(408f, 84f), Teal, Ivory, 28);
            NewButtonAccent(beginButton, Gold);

            // CP13: the reset entry. Primary "Continue"/"Begin Journey" never destroys a save;
            // starting over is always an explicit second action.
            newJourneyButton = NewButton("New Journey", title, "New Journey",
                new Vector2(0f, -278f), new Vector2(340f, 54f),
                new Color(0.13f, 0.12f, 0.105f, 0.95f), MutedText, 22);

            Text hint = NewText("Begin Hint", title, "Enter  ·  Space  ·  Click to begin   ·   New Journey clears all progress",
                16, MutedText, TextAnchor.MiddleCenter);
            Anchor((RectTransform)hint.transform, Center, Center, new Vector2(0f, -344f), new Vector2(900f, 30f));
        }

        private static void BuildPause(Transform parent, out CanvasGroup group,
            out Button resumeButton, out Slider volumeSlider, out Text volumeValue,
            out Slider sensitivitySlider, out Text sensitivityValue,
            out Button resetProgressButton, out Button restartButton, out Button quitButton,
            out Text pauseSummary)
        {
            RectTransform pause = FullScreen("Pause Overlay", parent);
            Image dim = pause.gameObject.AddComponent<Image>();
            dim.color = Dim;
            dim.raycastTarget = true;
            group = AddGroup(pause, 0f);

            RectTransform card = NewRect("Pause Card", pause);
            Anchor(card, Center, Center, Vector2.zero, new Vector2(780f, 680f));
            var cardImage = card.gameObject.AddComponent<Image>();
            cardImage.color = CardBacking;
            cardImage.raycastTarget = true;

            RectTransform topRule = NewRect("Accent Rule", card);
            Anchor(topRule, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -28f), new Vector2(260f, 3f));
            var topRuleImage = topRule.gameObject.AddComponent<Image>();
            topRuleImage.color = Gold;
            topRuleImage.raycastTarget = false;

            Text header = NewText("Header", card, "PAUSED", 58, Gold, TextAnchor.MiddleCenter);
            header.fontStyle = FontStyle.Bold;
            Anchor((RectTransform)header.transform, Center, Center, new Vector2(0f, 248f), new Vector2(620f, 84f));

            Text subtitle = NewText("Subtitle", card, "AETHER  /  Sunset Sanctuary", 20, MutedText, TextAnchor.MiddleCenter);
            Anchor((RectTransform)subtitle.transform, Center, Center, new Vector2(0f, 188f), new Vector2(700f, 34f));

            // CP14: live progression summary (discoveries · shards · lore · rank).
            pauseSummary = NewText("Progress Summary", card,
                "Discoveries  0 / 3   ·   Shards  0 / 7   ·   Lore  0 / 3",
                15, MutedText, TextAnchor.MiddleCenter);
            Anchor((RectTransform)pauseSummary.transform, Center, Center, new Vector2(0f, 152f), new Vector2(700f, 24f));

            resumeButton = NewButton("Resume", card, "Resume",
                new Vector2(0f, 92f), new Vector2(420f, 62f), Teal, Ivory, 26);

            volumeSlider = NewSliderRow(card, "Master Volume", "Master Volume", "100%", 26f,
                out volumeValue);
            sensitivitySlider = NewSliderRow(card, "Camera Sensitivity", "Camera Sensitivity", "100%", -34f,
                out sensitivityValue);

            resetProgressButton = NewButton("Reset Progress", card, "Reset Progress",
                new Vector2(0f, -118f), new Vector2(420f, 58f),
                new Color(0.16f, 0.115f, 0.095f, 0.95f), new Color(0.95f, 0.76f, 0.60f, 1f), 22);
            restartButton = NewButton("Restart Journey", card, "Restart Journey",
                new Vector2(0f, -182f), new Vector2(420f, 58f), new Color(0.13f, 0.12f, 0.105f, 0.95f), Gold, 23);
            quitButton = NewButton("Quit", card, "Quit to Desktop",
                new Vector2(0f, -252f), new Vector2(420f, 58f), new Color(0.13f, 0.12f, 0.105f, 0.95f), MutedText, 23);

            Text hint = NewText("Pause Hint", card, "Esc  Resume   ·   P  Pause   ·   Up / Down  Select",
                15, MutedText, TextAnchor.MiddleCenter);
            Anchor((RectTransform)hint.transform, Center, Center, new Vector2(0f, -312f), new Vector2(640f, 26f));
        }

        private static void BuildCompletion(Transform parent, out CanvasGroup group,
            out Text discoveries, out Text shards, out Text lore, out Text rank,
            out Button continueButton, out Button restartButton)
        {
            RectTransform completion = FullScreen("Completion Overlay", parent);
            Image dim = completion.gameObject.AddComponent<Image>();
            dim.color = new Color(0.024f, 0.021f, 0.017f, 0.55f);
            dim.raycastTarget = true;
            group = AddGroup(completion, 0f);

            RectTransform card = NewRect("Completion Card", completion);
            Anchor(card, Center, Center, Vector2.zero, new Vector2(860f, 700f));
            var cardImage = card.gameObject.AddComponent<Image>();
            cardImage.color = CardBacking;
            cardImage.raycastTarget = true;

            Text header = NewText("Header", card, "SANCTUARY AWAKENED", 40, Gold, TextAnchor.MiddleCenter);
            header.fontStyle = FontStyle.Bold;
            Anchor((RectTransform)header.transform, Center, Center, new Vector2(0f, 300f), new Vector2(800f, 64f));

            RectTransform rule = NewRect("Accent Rule", card);
            Anchor(rule, Center, Center, new Vector2(0f, 258f), new Vector2(220f, 3f));
            var ruleImage = rule.gameObject.AddComponent<Image>();
            ruleImage.color = Gold;
            ruleImage.raycastTarget = false;

            Text subtitle = NewText("Subtitle", card, "The ancient shrine answers your journey.",
                22, Ivory, TextAnchor.MiddleCenter);
            Anchor((RectTransform)subtitle.transform, Center, Center, new Vector2(0f, 216f), new Vector2(780f, 40f));

            discoveries = NewText("Discoveries", card, "Discoveries  0 / 3", 30, Gold, TextAnchor.MiddleCenter);
            Anchor((RectTransform)discoveries.transform, Center, Center, new Vector2(0f, 160f), new Vector2(780f, 48f));

            shards = NewText("Shards", card, "Light Shards  0 / 7", 26, Ivory, TextAnchor.MiddleCenter);
            Anchor((RectTransform)shards.transform, Center, Center, new Vector2(0f, 112f), new Vector2(780f, 42f));

            lore = NewText("Lore", card, "Lore Stones  0 / 3", 26, Ivory, TextAnchor.MiddleCenter);
            Anchor((RectTransform)lore.transform, Center, Center, new Vector2(0f, 64f), new Vector2(780f, 42f));

            rank = NewText("Rank", card, "Sanctuary Awakener", 26, MutedText, TextAnchor.MiddleCenter);
            rank.fontStyle = FontStyle.Bold;
            Anchor((RectTransform)rank.transform, Center, Center, new Vector2(0f, 6f), new Vector2(780f, 42f));

            continueButton = NewButton("Continue Exploring", card, "Continue Exploring",
                new Vector2(0f, -70f), new Vector2(420f, 64f), Teal, Ivory, 26);

            restartButton = NewButton("Restart Journey", card, "Restart Journey",
                new Vector2(0f, -148f), new Vector2(420f, 56f), new Color(0.13f, 0.12f, 0.105f, 0.95f), Gold, 22);

            Text hint = NewText("Completion Hint", card, "Esc  Continue exploring",
                15, MutedText, TextAnchor.MiddleCenter);
            Anchor((RectTransform)hint.transform, Center, Center, new Vector2(0f, -222f), new Vector2(600f, 24f));
        }

        // ------------------------------------------------------------------ widget helpers

        private static Slider NewSliderRow(Transform card, string name, string labelText, string valueText,
            float y, out Text valueLabel)
        {
            Text label = NewText(name + " Label", card, labelText, 22, Ivory, TextAnchor.MiddleLeft);
            Anchor((RectTransform)label.transform, Center, Center, new Vector2(-118f, y), new Vector2(270f, 40f));

            Slider slider = NewSlider(name + " Slider", card, new Vector2(128f, y), new Vector2(150f, 20f));

            valueLabel = NewText(name + " Value", card, valueText, 20, Gold, TextAnchor.MiddleRight);
            Anchor((RectTransform)valueLabel.transform, Center, Center, new Vector2(233f, y), new Vector2(70f, 40f));
            return slider;
        }

        private static Slider NewSlider(string name, Transform parent, Vector2 position, Vector2 size)
        {
            RectTransform rt = NewRect(name, parent);
            Anchor(rt, Center, Center, position, size);

            var slider = rt.gameObject.AddComponent<Slider>();
            slider.direction = Slider.Direction.LeftToRight;
            slider.minValue = 0f;
            slider.maxValue = 1f;
            slider.value = 1f;
            slider.navigation = new Navigation { mode = Navigation.Mode.None };

            RectTransform track = NewRect("Track", rt);
            Stretch(track, 0f, 0f, 6f, 6f);
            var trackImage = track.gameObject.AddComponent<Image>();
            trackImage.color = TrackBacking;
            trackImage.raycastTarget = true;

            RectTransform fillArea = NewRect("Fill Area", rt);
            Stretch(fillArea, 2f, 2f, 8f, 8f);
            RectTransform fill = NewRect("Fill", fillArea);
            fill.anchorMin = Vector2.zero;
            fill.anchorMax = Vector2.one;
            fill.offsetMin = Vector2.zero;
            fill.offsetMax = Vector2.zero;
            var fillImage = fill.gameObject.AddComponent<Image>();
            fillImage.color = Gold;
            fillImage.raycastTarget = false;

            RectTransform handleArea = NewRect("Handle Slide Area", rt);
            Stretch(handleArea, 9f, 9f, 0f, 0f);
            RectTransform handle = NewRect("Handle", handleArea);
            handle.anchorMin = new Vector2(0f, 0.5f);
            handle.anchorMax = new Vector2(0f, 0.5f);
            handle.pivot = new Vector2(0.5f, 0.5f);
            handle.sizeDelta = new Vector2(15f, 15f);
            handle.anchoredPosition = Vector2.zero;
            handle.localEulerAngles = new Vector3(0f, 0f, 45f);
            var handleImage = handle.gameObject.AddComponent<Image>();
            handleImage.color = Ivory;

            slider.fillRect = fill;
            slider.handleRect = handle;
            slider.targetGraphic = handleImage;
            return slider;
        }

        private static Button NewButton(string name, Transform parent, string label, Vector2 position,
            Vector2 size, Color backing, Color textColor, int fontSize)
        {
            RectTransform rt = NewRect(name, parent);
            Anchor(rt, Center, Center, position, size);

            var image = rt.gameObject.AddComponent<Image>();
            image.color = Color.white; // the ColorBlock below supplies the visible colour

            var button = rt.gameObject.AddComponent<Button>();
            button.targetGraphic = image;
            button.navigation = new Navigation { mode = Navigation.Mode.None };

            ColorBlock colors = button.colors;
            colors.normalColor = backing;
            colors.highlightedColor = Color.Lerp(backing, Color.white, 0.20f);
            colors.pressedColor = Color.Lerp(backing, Color.black, 0.22f);
            colors.selectedColor = Color.Lerp(backing, Gold, 0.30f);
            colors.disabledColor = new Color(0.3f, 0.28f, 0.25f, 0.5f);
            colors.colorMultiplier = 1f;
            colors.fadeDuration = 0.12f;
            button.colors = colors;

            Text text = NewText("Label", rt, label, fontSize, textColor, TextAnchor.MiddleCenter);
            Stretch((RectTransform)text.transform, 12f, 12f, 0f, 0f);
            return button;
        }

        /// <summary>A thin gold left accent on the primary action, echoing the HUD badge.</summary>
        private static void NewButtonAccent(Button button, Color color)
        {
            RectTransform accent = NewRect("Accent", button.transform);
            Anchor(accent, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(12f, 0f), new Vector2(4f, 40f));
            var image = accent.gameObject.AddComponent<Image>();
            image.color = color;
            image.raycastTarget = false;
        }

        private static RectTransform FullScreen(string name, Transform parent)
        {
            RectTransform rt = NewRect(name, parent);
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.pivot = Center;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
            return rt;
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
            rt.pivot = Center;
            rt.offsetMin = new Vector2(left, bottom);
            rt.offsetMax = new Vector2(-right, -top);
        }

        private static Text NewText(string name, Transform parent, string content, int size,
            Color color, TextAnchor alignment)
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
            shadow.effectColor = new Color(0f, 0f, 0f, 0.60f);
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

        private static void Assign(SerializedObject so, string propertyName, UnityEngine.Object value)
        {
            SerializedProperty property = so.FindProperty(propertyName);
            if (property == null) throw new InvalidOperationException("Missing serialized field: " + propertyName);
            property.objectReferenceValue = value;
        }

        private static void SetBool(SerializedObject so, string propertyName, bool value)
        {
            SerializedProperty property = so.FindProperty(propertyName);
            if (property == null) throw new InvalidOperationException("Missing serialized field: " + propertyName);
            property.boolValue = value;
        }
    }
}
