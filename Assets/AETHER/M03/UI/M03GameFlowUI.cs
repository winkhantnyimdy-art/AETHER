using Aether.M01;
using Aether.M02;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

namespace Aether.M03
{
    /// <summary>
    /// CP08 lifecycle shell: atmospheric title, pause menu (Esc / P) and shrine completion card.
    /// Screens are an explicit state, not boolean flags. Every overlay owns the pointer while it
    /// is visible (cursor unlocked, gameplay input suppressed) and Time.timeScale is restored on
    /// every exit path: resume, restart, completion and OnDisable.
    /// </summary>
    public sealed class M03GameFlowUI : MonoBehaviour
    {
        private enum FlowScreen { Title, Playing, Paused, Complete }

        private enum FlowKey { Escape, P, Enter, Space, Up, Down, Left, Right }

        [Header("Scene references")]
        [SerializeField] private M02Route route;
        [SerializeField] private M01Input input;
        [SerializeField] private M01OrbitCamera orbitCamera;
        [SerializeField] private M03AudioManager audioManager;

        [Header("Layers")]
        [SerializeField] private CanvasGroup hudGroup;
        [SerializeField] private CanvasGroup titleGroup;
        [SerializeField] private CanvasGroup pauseGroup;
        [SerializeField] private CanvasGroup completionGroup;

        [Header("Title")]
        [SerializeField] private Button beginButton;
        [SerializeField] private Button newJourneyButton;

        [Header("Pause")]
        [SerializeField] private Button resumeButton;
        [SerializeField] private Button resetProgressButton;
        [SerializeField] private Button restartButton;
        [SerializeField] private Button quitButton;
        [SerializeField] private Slider volumeSlider;
        [SerializeField] private Slider sensitivitySlider;
        [SerializeField] private Text volumeValueText;
        [SerializeField] private Text sensitivityValueText;
        [SerializeField] private Text pauseSummary;

        [Header("Completion")]
        [SerializeField] private Text completionDiscoveries;
        [SerializeField] private Text completionShards;
        [SerializeField] private Text completionLore;
        [SerializeField] private Text completionRank;
        [SerializeField] private Button continueButton;
        [SerializeField] private Button completionRestartButton;

        [Header("Behaviour")]
        [Tooltip("Automation bypass: skip the title card and start exploring immediately.")]
        [SerializeField] private bool skipTitleOnStart;
        [SerializeField] private Vector2 sensitivityRange = new Vector2(0.05f, 0.26f);
        [SerializeField, Min(0f)] private float completionDelay = 0.9f;

        private const float FadePerSecond = 4.5f;
        private const float SliderStep = 0.05f;

        private static readonly Color GoldColor = new Color(0.949f, 0.839f, 0.620f, 1f);
        private static readonly Color MutedTextColor = new Color(0.960f, 0.930f, 0.860f, 0.72f);

        private FlowScreen screen = FlowScreen.Playing;
        private Selectable[] titleRows = new Selectable[0];
        private Selectable[] pauseRows = new Selectable[0];
        private Selectable[] completeRows = new Selectable[0];
        private int titleIndex, pauseIndex, completeIndex;
        private bool escHeld, pHeld, enterHeld, spaceHeld, upHeld, downHeld, leftHeld, rightHeld;
        private bool completionShown, completionPending;
        private float completionAt;
        private int found, total;

        /// <summary>
        /// CP13: New Journey / Reset Progress clears the save and reloads into gameplay instead
        /// of dropping the player back on the title card. Static because the reload replaces
        /// every scene component; it is consumed (and reset) by the next Start.
        /// </summary>
        public static bool SkipTitleOnce { get; set; }

        /// <summary>The title card is on screen (pointer and time are free).</summary>
        public bool TitleVisible => screen == FlowScreen.Title;
        public bool PlayingVisible => screen == FlowScreen.Playing;
        public bool PausedVisible => screen == FlowScreen.Paused;
        public bool CompletionVisible => screen == FlowScreen.Complete;
        public float Volume01 => volumeSlider != null ? volumeSlider.value : -1f;
        public float Sensitivity01 => sensitivitySlider != null ? sensitivitySlider.value : -1f;
        public int DiscoveriesFound => found;
        public int DiscoveriesTotal => total;
        /// <summary>CP14: the completion card's rank line ("Sanctuary Keeper (100%)" at harmony).</summary>
        public string RankText => completionRank != null ? completionRank.text : string.Empty;

        private void Awake()
        {
            // A reload from a paused scene must never inherit a frozen clock.
            Time.timeScale = 1f;

            if (route == null) route = FindFirstObjectByType<M02Route>();
            if (input == null) input = FindFirstObjectByType<M01Input>();
            if (orbitCamera == null) orbitCamera = FindFirstObjectByType<M01OrbitCamera>();
            if (audioManager == null) audioManager = FindFirstObjectByType<M03AudioManager>();

            titleRows = Rows(beginButton, newJourneyButton);
            pauseRows = Rows(resumeButton, volumeSlider, sensitivitySlider, resetProgressButton, restartButton, quitButton);
            completeRows = Rows(continueButton, completionRestartButton);

            if (beginButton != null) beginButton.onClick.AddListener(BeginExploration);
            if (newJourneyButton != null) newJourneyButton.onClick.AddListener(NewJourney);
            if (resumeButton != null) resumeButton.onClick.AddListener(ResumeGame);
            if (resetProgressButton != null) resetProgressButton.onClick.AddListener(ResetProgressAndReload);
            if (restartButton != null) restartButton.onClick.AddListener(RestartJourney);
            if (quitButton != null) quitButton.onClick.AddListener(QuitGame);
            if (continueButton != null) continueButton.onClick.AddListener(ContinueExploring);
            if (completionRestartButton != null) completionRestartButton.onClick.AddListener(RestartJourney);
            if (volumeSlider != null) volumeSlider.onValueChanged.AddListener(ApplyVolume);
            if (sensitivitySlider != null) sensitivitySlider.onValueChanged.AddListener(ApplySensitivity);

            if (route != null)
            {
                found = route.DiscoveredCount;
                total = route.TotalDiscoveries;
            }

            HideImmediate(titleGroup);
            HideImmediate(pauseGroup);
            HideImmediate(completionGroup);
            RefreshCompletionText();

            // M01Input locks the cursor in its own OnEnable; the title owns it from the first frame.
            if (input != null) input.AllowAutoCapture = false;
        }

        private void OnEnable()
        {
            if (route != null)
            {
                route.OnDestinationReached += HandleDestinationReached;
                route.OnProgressChanged += HandleProgressChanged;
            }
            M03SanctuarySave.ShardCollected += HandleProgressionChanged;
            M03SanctuarySave.LoreRead += HandleProgressionChanged;
            M03SanctuarySave.HarmonyRestored += HandleHarmonyRestored;
        }

        private void Start()
        {
            // CP13: a save that already awakened the shrine must not pop the completion card
            // again on load.
            completionShown = M03SanctuarySave.ShrineAwakened;
            RefreshTitleLabels();

            bool skipTitle = skipTitleOnStart || SkipTitleOnce;
            SkipTitleOnce = false;
            SetScreen(skipTitle ? FlowScreen.Playing : FlowScreen.Title);
        }

        private void OnDisable()
        {
            if (route != null)
            {
                route.OnDestinationReached -= HandleDestinationReached;
                route.OnProgressChanged -= HandleProgressChanged;
            }
            M03SanctuarySave.ShardCollected -= HandleProgressionChanged;
            M03SanctuarySave.LoreRead -= HandleProgressionChanged;
            M03SanctuarySave.HarmonyRestored -= HandleHarmonyRestored;

            // Leaving play mode (or disabling the shell) must not strand a frozen clock or a
            // suppressed cursor: both are global state that outlives the component.
            Time.timeScale = 1f;
            if (input != null) input.AllowAutoCapture = true;
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;
        }

        private void Update()
        {
            float dt = Time.unscaledDeltaTime;
            HandleKeys();
            Animate(dt);

            if (completionPending && screen == FlowScreen.Playing && Time.unscaledTime >= completionAt)
            {
                completionPending = false;
                SetScreen(FlowScreen.Complete);
            }
        }

        // ---------------------------------------------------------------- input

        private void HandleKeys()
        {
            // Read every key every frame so no edge state goes stale while another screen is active.
            bool pausePressed = PressedOnce(FlowKey.Escape, ref escHeld)
                                | PressedOnce(FlowKey.P, ref pHeld);
            bool activate = PressedOnce(FlowKey.Enter, ref enterHeld)
                            | PressedOnce(FlowKey.Space, ref spaceHeld);
            bool up = PressedOnce(FlowKey.Up, ref upHeld);
            bool down = PressedOnce(FlowKey.Down, ref downHeld);
            bool left = PressedOnce(FlowKey.Left, ref leftHeld);
            bool right = PressedOnce(FlowKey.Right, ref rightHeld);

            switch (screen)
            {
                case FlowScreen.Title:
                    if (activate) BeginExploration();
                    break;
                case FlowScreen.Playing:
                    // CP13: while an inscription card is up, Escape belongs to the card. The
                    // closed-frame check covers the frame where the card closed before this ran.
                    // CP18: P toggles Photo Mode, and the press that enters or exits it belongs to
                    // the photo camera, never to this menu.
                    if (pausePressed && M03PhotoMode.InputConsumedThisFrame != Time.frameCount
                        && !M03ExplorationHUD.AnyLoreOpen
                        && M03ExplorationHUD.LoreClosedFrame != Time.frameCount) PauseGame();
                    break;
                case FlowScreen.Paused:
                    if (pausePressed) ResumeGame();
                    else Navigate(pauseRows, ref pauseIndex, up, down, left, right, activate);
                    break;
                case FlowScreen.Complete:
                    if (pausePressed) ContinueExploring();
                    else Navigate(completeRows, ref completeIndex, up, down, left, right, activate);
                    break;
            }
        }

        /// <summary>
        /// Keyboard navigation owns selection because the EventSystem's legacy navigation is
        /// disabled; this keeps menus usable without a mouse and testable from synthetic devices.
        /// </summary>
        private void Navigate(Selectable[] rows, ref int index, bool up, bool down,
            bool left, bool right, bool activate)
        {
            if (rows.Length == 0) return;
            index = Mathf.Clamp(index, 0, rows.Length - 1);

            if (down)
            {
                index = (index + 1) % rows.Length;
                SetSelected(rows[index]);
            }
            if (up)
            {
                index = (index + rows.Length - 1) % rows.Length;
                SetSelected(rows[index]);
            }

            Selectable current = rows[index];
            if (current is Slider slider)
            {
                if (left) slider.value = Mathf.Clamp01(slider.value - SliderStep);
                if (right) slider.value = Mathf.Clamp01(slider.value + SliderStep);
            }
            else if (activate && current is Button button && button.interactable)
            {
                button.onClick.Invoke();
            }
        }

        private static void SetSelected(Selectable selectable)
        {
            if (selectable != null && EventSystem.current != null)
                EventSystem.current.SetSelectedGameObject(selectable.gameObject);
        }

        private static bool KeyHeld(FlowKey key)
        {
#if ENABLE_INPUT_SYSTEM
            Keyboard keyboard = Keyboard.current;
            if (keyboard == null) return false;
            switch (key)
            {
                case FlowKey.Escape: return keyboard.escapeKey.isPressed;
                case FlowKey.P: return keyboard.pKey.isPressed;
                case FlowKey.Enter: return keyboard.enterKey.isPressed;
                case FlowKey.Space: return keyboard.spaceKey.isPressed;
                case FlowKey.Up: return keyboard.upArrowKey.isPressed;
                case FlowKey.Down: return keyboard.downArrowKey.isPressed;
                case FlowKey.Left: return keyboard.leftArrowKey.isPressed;
                case FlowKey.Right: return keyboard.rightArrowKey.isPressed;
                default: return false;
            }
#elif ENABLE_LEGACY_INPUT_MANAGER
            switch (key)
            {
                case FlowKey.Escape: return Input.GetKey(KeyCode.Escape);
                case FlowKey.P: return Input.GetKey(KeyCode.P);
                case FlowKey.Enter: return Input.GetKey(KeyCode.Return);
                case FlowKey.Space: return Input.GetKey(KeyCode.Space);
                case FlowKey.Up: return Input.GetKey(KeyCode.UpArrow);
                case FlowKey.Down: return Input.GetKey(KeyCode.DownArrow);
                case FlowKey.Left: return Input.GetKey(KeyCode.LeftArrow);
                case FlowKey.Right: return Input.GetKey(KeyCode.RightArrow);
                default: return false;
            }
#else
            return false;
#endif
        }

        private bool PressedOnce(FlowKey key, ref bool held)
        {
            bool now = KeyHeld(key);
            bool pressed = now && !held;
            held = now;
            return pressed;
        }

        // ---------------------------------------------------------------- screens

        private void SetScreen(FlowScreen next)
        {
            screen = next;
            switch (next)
            {
                case FlowScreen.Title:
                    Time.timeScale = 1f;
                    SetCursorLocked(false);
                    break;
                case FlowScreen.Playing:
                    Time.timeScale = 1f;
                    SetCursorLocked(true);
                    break;
                case FlowScreen.Paused:
                    Time.timeScale = 0f;
                    SetCursorLocked(false);
                    SyncControls();
                    break;
                case FlowScreen.Complete:
                    Time.timeScale = 1f;
                    SetCursorLocked(false);
                    RefreshCompletionText();
                    break;
            }

            switch (next)
            {
                case FlowScreen.Title:
                    titleIndex = 0;
                    SetSelected(Row(titleRows, 0));
                    break;
                case FlowScreen.Paused:
                    pauseIndex = 0;
                    SetSelected(Row(pauseRows, 0));
                    break;
                case FlowScreen.Complete:
                    completeIndex = 0;
                    SetSelected(Row(completeRows, 0));
                    break;
                default:
                    if (EventSystem.current != null) EventSystem.current.SetSelectedGameObject(null);
                    break;
            }
        }

        private void Animate(float dt)
        {
            Fade(titleGroup, screen == FlowScreen.Title, dt);
            Fade(pauseGroup, screen == FlowScreen.Paused, dt);
            Fade(completionGroup, screen == FlowScreen.Complete, dt);
            if (hudGroup != null)
                hudGroup.alpha = Mathf.MoveTowards(hudGroup.alpha,
                    screen == FlowScreen.Title ? 0f : 1f, dt * FadePerSecond);
        }

        private static void Fade(CanvasGroup group, bool visible, float dt)
        {
            if (group == null) return;
            group.alpha = Mathf.MoveTowards(group.alpha, visible ? 1f : 0f, dt * FadePerSecond);
            group.interactable = visible;
            group.blocksRaycasts = visible;
        }

        private void HideImmediate(CanvasGroup group)
        {
            if (group == null) return;
            group.alpha = 0f;
            group.interactable = false;
            group.blocksRaycasts = false;
        }

        private void SetCursorLocked(bool locked)
        {
            if (input != null) input.AllowAutoCapture = locked;
            Cursor.lockState = locked ? CursorLockMode.Locked : CursorLockMode.None;
            Cursor.visible = !locked;
        }

        // ---------------------------------------------------------------- buttons

        public void BeginExploration()
        {
            if (screen != FlowScreen.Title) return;
            SetScreen(FlowScreen.Playing);
        }

        public void PauseGame()
        {
            if (screen != FlowScreen.Playing) return;
            SetScreen(FlowScreen.Paused);
        }

        public void ResumeGame()
        {
            if (screen != FlowScreen.Paused) return;
            SetScreen(FlowScreen.Playing);
        }

        public void ContinueExploring()
        {
            if (screen != FlowScreen.Complete) return;
            SetScreen(FlowScreen.Playing);
        }

        /// <summary>
        /// CP13: erase all saved progress (shards, inscriptions, landmarks, shrine) and reload
        /// straight into a fresh run. Wired to the Title's "New Journey" and Pause's
        /// "Reset Progress" buttons; the probe calls it directly too.
        /// </summary>
        public void ResetProgressAndReload()
        {
            M03SanctuarySave.ResetProgress();
            Debug.Log("M03 progress reset; reloading a fresh journey.", this);
            NewJourney();
        }

        public void NewJourney()
        {
            SkipTitleOnce = true;
            RestartJourney();
        }

        public void RestartJourney()
        {
            Time.timeScale = 1f;
            SetCursorLocked(false);
            if (input != null) input.AllowAutoCapture = true;

            Scene scene = SceneManager.GetActiveScene();
            if (scene.buildIndex >= 0)
            {
                SceneManager.LoadScene(scene.buildIndex);
                return;
            }

#if UNITY_EDITOR
            UnityEditor.SceneManagement.EditorSceneManager.LoadSceneInPlayMode(scene.path,
                new LoadSceneParameters(LoadSceneMode.Single));
#else
            SceneManager.LoadScene(scene.name);
#endif
        }

        public void QuitGame()
        {
            Time.timeScale = 1f;
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }

        // ---------------------------------------------------------------- volume / camera

        private void SyncControls()
        {
            float volume = audioManager != null ? audioManager.MasterVolume : AudioListener.volume;
            if (volumeSlider != null) volumeSlider.SetValueWithoutNotify(Mathf.Clamp01(volume));
            UpdateVolumeLabel(volume);

            float sensitivity = orbitCamera != null ? orbitCamera.MouseSensitivity : 0.12f;
            float normalized = Mathf.InverseLerp(sensitivityRange.x, sensitivityRange.y, sensitivity);
            if (sensitivitySlider != null) sensitivitySlider.SetValueWithoutNotify(normalized);
            UpdateSensitivityLabel(normalized);
            RefreshStatsText();
        }

        private void ApplyVolume(float value)
        {
            float clamped = Mathf.Clamp01(value);
            if (audioManager != null) audioManager.MasterVolume = clamped;
            else AudioListener.volume = clamped;
            UpdateVolumeLabel(clamped);
        }

        private void ApplySensitivity(float value)
        {
            float normalized = Mathf.Clamp01(value);
            if (orbitCamera != null)
                orbitCamera.MouseSensitivity = Mathf.Lerp(sensitivityRange.x, sensitivityRange.y, normalized);
            UpdateSensitivityLabel(normalized);
        }

        private void UpdateVolumeLabel(float value)
        {
            if (volumeValueText != null)
                volumeValueText.text = Mathf.RoundToInt(Mathf.Clamp01(value) * 100f) + "%";
        }

        private void UpdateSensitivityLabel(float normalized)
        {
            if (sensitivityValueText != null)
                sensitivityValueText.text = Mathf.RoundToInt(Mathf.Clamp01(normalized) * 100f) + "%";
        }

        // ---------------------------------------------------------------- route events

        private void HandleDestinationReached()
        {
            if (completionShown) return;
            completionShown = true;
            completionPending = true;
            completionAt = Time.unscaledTime + Mathf.Max(0.1f, completionDelay);
            if (route != null)
            {
                found = route.DiscoveredCount;
                total = route.TotalDiscoveries;
            }
            RefreshCompletionText();
        }

        private void HandleProgressChanged(int discoveries, int totalDiscoveries)
        {
            found = discoveries;
            total = totalDiscoveries;
            RefreshCompletionText();
        }

        private void HandleProgressionChanged(int unused) => RefreshStatsText();

        private void HandleHarmonyRestored() => RefreshStatsText();

        private void RefreshCompletionText()
        {
            RefreshStatsText();
            if (completionDiscoveries != null)
                completionDiscoveries.text = $"Discoveries  {found} / {Mathf.Max(0, total)}";
        }

        /// <summary>CP14: refresh every completion-card stat plus the pause summary line.</summary>
        private void RefreshStatsText()
        {
            int shards = M03SanctuarySave.CollectedShardCount;
            int lore = M03SanctuarySave.ReadLoreCount;
            bool harmony = M03SanctuarySave.HarmonyAchieved;

            if (completionShards != null)
                completionShards.text = $"Light Shards  {shards} / {M03SanctuarySave.ShardCount}";
            if (completionLore != null)
                completionLore.text = $"Lore Stones  {lore} / {M03SanctuarySave.LoreCount}";
            if (completionRank != null)
            {
                completionRank.text = harmony ? "Sanctuary Keeper (100%)" : "Sanctuary Awakener";
                completionRank.color = harmony ? GoldColor : MutedTextColor;
            }
            if (pauseSummary != null)
            {
                pauseSummary.text = $"Discoveries  {found} / {Mathf.Max(0, total)}   ·   "
                                    + $"Shards  {shards} / {M03SanctuarySave.ShardCount}   ·   "
                                    + $"Lore  {lore} / {M03SanctuarySave.LoreCount}"
                                    + (harmony ? "   ·   Sanctuary Keeper" : string.Empty);
            }
        }

        /// <summary>CP14: called by the harmony finale so an open completion card matches the world.</summary>
        public void RefreshCompletionStats() => RefreshStatsText();

        /// <summary>CP13: "Continue" reads as a resume when a save exists; otherwise "Begin Journey".</summary>
        private void RefreshTitleLabels()
        {
            if (beginButton == null) return;
            Text label = beginButton.GetComponentInChildren<Text>(true);
            if (label != null)
                label.text = M03SanctuarySave.HasAnyProgress ? "Continue" : "Begin Journey";
        }

        // ---------------------------------------------------------------- helpers

        private static Selectable[] Rows(params Selectable[] rows)
        {
            int count = 0;
            for (int i = 0; i < rows.Length; i++)
                if (rows[i] != null) count++;

            var result = new Selectable[count];
            int index = 0;
            for (int i = 0; i < rows.Length; i++)
                if (rows[i] != null) result[index++] = rows[i];
            return result;
        }

        private static Selectable Row(Selectable[] rows, int index)
        {
            return rows.Length == 0 ? null : rows[Mathf.Clamp(index, 0, rows.Length - 1)];
        }

#if UNITY_EDITOR
        /// <summary>Batch-mode smoke check used by the editor builder before it saves the scene.</summary>
        public bool HasCompleteWiring =>
            route != null && input != null && orbitCamera != null && audioManager != null &&
            hudGroup != null && titleGroup != null && pauseGroup != null && completionGroup != null &&
            beginButton != null && newJourneyButton != null &&
            resumeButton != null && resetProgressButton != null &&
            restartButton != null && quitButton != null &&
            volumeSlider != null && sensitivitySlider != null &&
            volumeValueText != null && sensitivityValueText != null &&
            completionDiscoveries != null &&
            completionShards != null && completionLore != null && completionRank != null &&
            pauseSummary != null &&
            continueButton != null && completionRestartButton != null;
#endif
    }
}
