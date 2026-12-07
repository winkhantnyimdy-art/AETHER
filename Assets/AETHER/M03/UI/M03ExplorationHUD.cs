using System.Collections.Generic;
using Aether.M01;
using Aether.M02;
using UnityEngine;
using UnityEngine.UI;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

namespace Aether.M03
{
    /// <summary>
    /// CP06 stylized exploration HUD (UGUI, zero external dependencies).
    /// All game state is pushed by <see cref="M02Route"/> events; this component never
    /// polls route progress. Animation runs on unscaled time so it survives hit-stop.
    /// </summary>
    public sealed class M03ExplorationHUD : MonoBehaviour
    {
        [Header("Scene references")]
        [SerializeField] private M02Route route;
        [SerializeField] private M01PlayerController player;

        [Header("Top-left discovery counter")]
        [SerializeField] private CanvasGroup counterGroup;
        [SerializeField] private RectTransform counterRect;
        [SerializeField] private Text counterText;

        [Header("Top-left shard counter")]
        [SerializeField] private CanvasGroup shardGroup;
        [SerializeField] private RectTransform shardRect;
        [SerializeField] private Text shardText;

        [Header("Top-left harmony badge")]
        [SerializeField] private CanvasGroup harmonyGroup;
        [SerializeField] private RectTransform harmonyRect;
        [SerializeField] private Text harmonyText;

        [Header("Lore prompt and inscription card")]
        [SerializeField] private CanvasGroup promptGroup;
        [SerializeField] private Text promptText;
        [SerializeField] private CanvasGroup loreGroup;
        [SerializeField] private Text loreTitle;
        [SerializeField] private Text loreBody;

        [Header("Center-top discovery banner")]
        [SerializeField] private CanvasGroup bannerGroup;
        [SerializeField] private RectTransform bannerRect;
        [SerializeField] private Text bannerTitle;

        [Header("Bottom controls hint")]
        [SerializeField] private CanvasGroup controlsGroup;
        [SerializeField] private Text controlsText;

        private const float CounterFadeSeconds = 0.45f;
        private const float BannerInSeconds = 0.38f;
        private const float BannerHoldSeconds = 3.1f;
        private const float BannerOutSeconds = 0.55f;
        private const float BannerSlidePixels = 24f;
        private const float LoreCardFadeSeconds = 0.18f;

        private readonly Queue<string> bannerQueue = new Queue<string>(4);
        private float counterVisibleUntil;
        private float counterPop;
        private float bannerStart = -1f;
        private float bannerBaseY;
        private Vector3 counterBaseScale = Vector3.one;
        private Vector3 shardBaseScale = Vector3.one;
        private Vector3 harmonyBaseScale = Vector3.one;
        private float shardVisibleUntil;
        private float shardPop;
        private float harmonyPop;
        private bool harmonyVisible;
        private bool tabWasHeld;
        private bool controlsDismissed;
        private int discoveredCount;
        private int totalDiscoveries;
        private int shardCount;

        private bool promptVisible;
        private bool loreOpen;
        private bool escHeld;

        /// <summary>CP13: the HUD currently running in the scene, used by flow-state checks.</summary>
        public static M03ExplorationHUD Active { get; private set; }

        /// <summary>CP13: true while any inscription card is up.</summary>
        public static bool AnyLoreOpen => Active != null && Active.loreOpen;

        /// <summary>CP13: frame on which Esc dismissed a card, so pause cannot fire on the same press.</summary>
        public static int LoreClosedFrame { get; private set; } = -1;

        /// <summary>CP13: collected Light Shards from the save.</summary>
        public int ShardCount => M03SanctuarySave.CollectedShardCount;

        /// <summary>CP13: true while the inscription card is displayed.</summary>
        public bool LoreOpen => loreOpen;

        /// <summary>CP14: the permanent gold badge is on screen.</summary>
        public bool HarmonyBadgeVisible => harmonyVisible;

        private void Awake()
        {
            if (route == null) route = FindFirstObjectByType<M02Route>();
            if (player == null) player = FindFirstObjectByType<M01PlayerController>();
            if (bannerRect != null)
            {
                bannerBaseY = bannerRect.anchoredPosition.y;
                bannerRect.anchoredPosition = new Vector2(bannerRect.anchoredPosition.x, bannerBaseY - BannerSlidePixels);
            }
            if (counterRect != null) counterBaseScale = counterRect.localScale;
            if (shardRect != null) shardBaseScale = shardRect.localScale;
            if (harmonyRect != null) harmonyBaseScale = harmonyRect.localScale;
            if (loreBody != null)
            {
                loreBody.horizontalOverflow = HorizontalWrapMode.Wrap;
                loreBody.verticalOverflow = VerticalWrapMode.Overflow;
                loreBody.alignment = TextAnchor.UpperLeft;
            }
            if (loreTitle != null) loreTitle.alignment = TextAnchor.MiddleCenter;
        }

        private void OnEnable()
        {
            Active = this;
            if (route != null)
            {
                route.OnDiscoveryUnlocked += HandleDiscoveryUnlocked;
                route.OnDestinationReached += HandleDestinationReached;
                route.OnProgressChanged += HandleProgressChanged;
            }
            if (player != null) player.Respawned += HandleRespawned;
            M03SanctuarySave.ShardCollected += HandleShardCollected;
            M03SanctuarySave.ProgressReset += HandleProgressReset;
        }

        private void Start()
        {
            discoveredCount = route != null ? route.DiscoveredCount : 0;
            totalDiscoveries = route != null ? route.TotalDiscoveries : 0;
            shardCount = M03SanctuarySave.CollectedShardCount;
            RefreshCounterText();
            RefreshShardText();
            SetAlpha(counterGroup, 0f);
            SetAlpha(shardGroup, 0f);
            // The harmony badge is permanent state, so a 100% save shows it from the first frame.
            harmonyVisible = M03SanctuarySave.HarmonyAchieved;
            SetAlpha(harmonyGroup, harmonyVisible ? 1f : 0f);
            SetAlpha(promptGroup, 0f);
            SetAlpha(loreGroup, 0f);
            SetAlpha(bannerGroup, 0f);
            SetAlpha(controlsGroup, 0f);
            // The reveal timer starts on the first rendered frame, not here: entering play
            // mode can stall for seconds (assembly reload), which would otherwise consume
            // the whole "visible briefly on spawn" window before anything is drawn.
            spawnRevealPending = true;
        }

        private void OnDisable()
        {
            if (Active == this) Active = null;
            if (route != null)
            {
                route.OnDiscoveryUnlocked -= HandleDiscoveryUnlocked;
                route.OnDestinationReached -= HandleDestinationReached;
                route.OnProgressChanged -= HandleProgressChanged;
            }
            if (player != null) player.Respawned -= HandleRespawned;
            M03SanctuarySave.ShardCollected -= HandleShardCollected;
            M03SanctuarySave.ProgressReset -= HandleProgressReset;
            promptVisible = false;
            loreOpen = false;
        }

        private bool spawnRevealPending;

        private void Update()
        {
            if (spawnRevealPending)
            {
                spawnRevealPending = false;
                ShowCounter(3.4f);
                ShowShardCounter(4.2f);
            }
            float now = Time.unscaledTime;
            float dt = Time.unscaledDeltaTime;

            UpdateCounter(now, dt);
            UpdateShardCounter(now, dt);
            UpdateHarmonyBadge(dt);
            UpdateLorePrompt(dt);
            UpdateLoreCard(dt);
            UpdateBanner(now);
            UpdateControls(dt);
        }

        private void UpdateCounter(float now, float dt)
        {
            if (counterGroup == null || counterText == null) return;

            bool tabHeld = TabHeld();
            if (tabHeld) counterVisibleUntil = Mathf.Max(counterVisibleUntil, now + 0.15f);
            else if (tabWasHeld) counterVisibleUntil = Mathf.Max(counterVisibleUntil, now + 2.2f); // tap = brief reveal
            tabWasHeld = tabHeld;

            float target = now < counterVisibleUntil ? 1f : 0f;
            counterGroup.alpha = SmoothAlpha(counterGroup.alpha, target, dt);

            counterPop = Mathf.MoveTowards(counterPop, 0f, dt * 3.2f);
            if (counterRect != null)
                counterRect.localScale = counterBaseScale * (1f + 0.045f * counterPop);
        }

        private void UpdateShardCounter(float now, float dt)
        {
            if (shardGroup == null || shardText == null) return;

            // Keep the shard count visible whenever the discovery counter is revealed,
            // so Tab shows the full progress readout rather than only discoveries.
            if (counterVisibleUntil > now) shardVisibleUntil = Mathf.Max(shardVisibleUntil, now + 0.15f);

            float target = now < shardVisibleUntil ? 1f : 0f;
            shardGroup.alpha = SmoothAlpha(shardGroup.alpha, target, dt);

            shardPop = Mathf.MoveTowards(shardPop, 0f, dt * 3.2f);
            if (shardRect != null)
                shardRect.localScale = shardBaseScale * (1f + 0.06f * shardPop);
        }

        private void UpdateHarmonyBadge(float dt)
        {
            if (harmonyGroup == null || harmonyText == null) return;

            float target = harmonyVisible ? 1f : 0f;
            harmonyGroup.alpha = SmoothAlpha(harmonyGroup.alpha, target, dt);

            harmonyPop = Mathf.MoveTowards(harmonyPop, 0f, dt * 2.6f);
            if (harmonyRect != null)
                harmonyRect.localScale = harmonyBaseScale * (1f + 0.05f * harmonyPop);
        }

        private void UpdateLorePrompt(float dt)
        {
            if (promptGroup == null) return;
            float target = promptVisible && !loreOpen ? 1f : 0f;
            promptGroup.alpha = SmoothAlpha(promptGroup.alpha, target, dt);
        }

        private void UpdateLoreCard(float dt)
        {
            if (loreGroup == null) return;
            if (loreOpen && EscapePressed())
            {
                CloseLore();
                LoreClosedFrame = Time.frameCount;
            }
            float target = loreOpen ? 1f : 0f;
            loreGroup.alpha = Mathf.MoveTowards(loreGroup.alpha, target, dt / Mathf.Max(0.01f, LoreCardFadeSeconds));
        }

        private void UpdateBanner(float now)
        {
            if (bannerGroup == null || bannerRect == null || bannerTitle == null) return;

            if (bannerStart < 0f && bannerQueue.Count > 0)
            {
                bannerTitle.text = bannerQueue.Dequeue();
                bannerStart = now;
            }

            if (bannerStart < 0f)
            {
                bannerGroup.alpha = 0f;
                return;
            }

            float elapsed = now - bannerStart;
            float alpha;
            float slide;
            if (elapsed < BannerInSeconds)
            {
                float k = EaseOutCubic(elapsed / BannerInSeconds);
                alpha = k;
                slide = -BannerSlidePixels * (1f - k);
            }
            else if (elapsed < BannerInSeconds + BannerHoldSeconds)
            {
                alpha = 1f;
                slide = 0f;
            }
            else
            {
                float k = Mathf.Clamp01((elapsed - BannerInSeconds - BannerHoldSeconds) / BannerOutSeconds);
                alpha = 1f - k * k;
                slide = -8f * k;
                if (k >= 1f)
                {
                    bannerStart = -1f;
                    alpha = 0f;
                    slide = -BannerSlidePixels;
                }
            }

            bannerGroup.alpha = alpha;
            bannerRect.anchoredPosition = new Vector2(bannerRect.anchoredPosition.x, bannerBaseY + slide);
        }

        private void UpdateControls(float dt)
        {
            if (controlsGroup == null) return;
            if (!controlsDismissed && player != null && player.HorizontalSpeed > 0.2f)
                controlsDismissed = true;
            float target = controlsDismissed ? 0f : 1f;
            controlsGroup.alpha = SmoothAlpha(controlsGroup.alpha, target, dt);
        }

        private void HandleDiscoveryUnlocked(string label)
        {
            // CP13: landmark discoveries are save state, not just this run's HUD.
            M03SanctuarySave.MarkLandmarkDiscovered(label);
            ShowCounter(3.6f);
            EnqueueBanner(DisplayName(label));
        }

        private void HandleDestinationReached()
        {
            // MarkShrineAwakened raises the event synchronously, so a 100% completion has already
            // been detected (and its finale banner queued) by the time this returns.
            M03SanctuarySave.MarkShrineAwakened();
            ShowCounter(4f);
            if (!M03SanctuarySave.HarmonyAchieved) EnqueueBanner("Ancient Shrine Awakened");
        }

        private void HandleProgressChanged(int found, int total)
        {
            discoveredCount = found;
            totalDiscoveries = total;
            RefreshCounterText();
            ShowCounter(3f);
        }

        private void HandleRespawned()
        {
            controlsDismissed = false;
            ShowCounter(3.4f);
            ShowShardCounter(3.4f);
        }

        private void HandleShardCollected(int shardId)
        {
            shardCount = M03SanctuarySave.CollectedShardCount;
            RefreshShardText();
            ShowShardCounter(4.5f);
            EnqueueBanner($"Light Shard  {shardCount} / {M03SanctuarySave.ShardCount}");
        }

        private void HandleProgressReset()
        {
            shardCount = 0;
            RefreshShardText();
            ShowShardCounter(4f);
        }

        private void ShowCounter(float seconds)
        {
            counterVisibleUntil = Mathf.Max(counterVisibleUntil, Time.unscaledTime + seconds);
            counterPop = 1f;
        }

        private void ShowShardCounter(float seconds)
        {
            shardVisibleUntil = Mathf.Max(shardVisibleUntil, Time.unscaledTime + seconds);
            shardPop = 1f;
        }

        /// <summary>
        /// CP14: reveal the permanent gold Sanctuary Harmony badge. <paramref name="celebrate"/>
        /// also queues the celebratory banner; a restored 100% save only reveals the badge.
        /// </summary>
        public void ShowHarmonyBadge(bool celebrate)
        {
            harmonyVisible = true;
            harmonyPop = 1f;
            if (celebrate) EnqueueBanner("SANCTUARY HARMONY RESTORED — 100%");
        }

        /// <summary>CP13: show or hide the "[E] Read Inscription" prompt near a Lore Stone.</summary>
        public void ShowLorePrompt(bool show, bool read)
        {
            promptVisible = show;
            RefreshLorePrompt(read);
        }

        /// <summary>CP13: switch the prompt between first-read and already-read wording.</summary>
        public void RefreshLorePrompt(bool read)
        {
            if (promptText == null) return;
            promptText.text = read ? "[E] Re-read Inscription" : "[E] Read Inscription";
        }

        /// <summary>CP13: open the translucent inscription card with the stone's text.</summary>
        public void OpenLore(string title, string body)
        {
            if (loreGroup == null) return;
            loreOpen = true;
            if (loreTitle != null) loreTitle.text = string.IsNullOrEmpty(title) ? "Inscription" : title;
            if (loreBody != null) loreBody.text = body ?? string.Empty;
        }

        /// <summary>CP13: dismiss the inscription card.</summary>
        public void CloseLore()
        {
            loreOpen = false;
        }

        private bool EscapePressed()
        {
#if ENABLE_INPUT_SYSTEM
            Keyboard keyboard = Keyboard.current;
            bool now = keyboard != null && keyboard.escapeKey.isPressed;
#elif ENABLE_LEGACY_INPUT_MANAGER
            bool now = Input.GetKey(KeyCode.Escape);
#else
            bool now = false;
#endif
            bool pressed = now && !escHeld;
            escHeld = now;
            return pressed;
        }

        private void EnqueueBanner(string title)
        {
            if (string.IsNullOrEmpty(title) || bannerQueue.Count >= 4) return;
            bannerQueue.Enqueue(title);
        }

        private void RefreshCounterText()
        {
            if (counterText != null)
                counterText.text = $"Discoveries  {discoveredCount} / {totalDiscoveries}";
        }

        private void RefreshShardText()
        {
            if (shardText != null)
                shardText.text = $"Shards  {shardCount} / {M03SanctuarySave.ShardCount}";
        }

        /// <summary>"Explorer camp" → "Explorer's Camp", "Woodland lookout" → "Woodland Lookout".</summary>
        private static string DisplayName(string raw)
        {
            if (string.IsNullOrEmpty(raw)) return string.Empty;
            switch (raw)
            {
                case "Explorer camp": return "Explorer's Camp";
                case "Woodland lookout": return "Woodland Lookout";
                case "Gorge passage": return "Gorge Passage";
            }
            string[] words = raw.Split(' ');
            for (int i = 0; i < words.Length; i++)
                if (words[i].Length > 0)
                    words[i] = char.ToUpperInvariant(words[i][0]) + words[i].Substring(1);
            return string.Join(" ", words);
        }

        private static float SmoothAlpha(float current, float target, float dt)
        {
            float a = Mathf.Lerp(current, target, 1f - Mathf.Exp(-dt * 7f));
            return Mathf.Abs(a - target) < 0.004f ? target : a;
        }

        private static float EaseOutCubic(float t)
        {
            t = 1f - Mathf.Clamp01(t);
            return 1f - t * t * t;
        }

        private static void SetAlpha(CanvasGroup group, float alpha)
        {
            if (group != null) group.alpha = alpha;
        }

        private static bool TabHeld()
        {
#if ENABLE_INPUT_SYSTEM
            var keyboard = Keyboard.current;
            return keyboard != null && keyboard.tabKey.isPressed;
#elif ENABLE_LEGACY_INPUT_MANAGER
            return Input.GetKey(KeyCode.Tab);
#else
            return false;
#endif
        }

#if UNITY_EDITOR
        /// <summary>Batch-mode smoke check used by the editor builder before it saves the scene.</summary>
        public bool HasCompleteWiring =>
            route != null && player != null &&
            counterGroup != null && counterRect != null && counterText != null &&
            shardGroup != null && shardRect != null && shardText != null &&
            harmonyGroup != null && harmonyRect != null && harmonyText != null &&
            promptGroup != null && promptText != null &&
            loreGroup != null && loreTitle != null && loreBody != null &&
            bannerGroup != null && bannerRect != null && bannerTitle != null &&
            controlsGroup != null && controlsText != null;
#endif
    }
}
