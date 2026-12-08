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
    /// CP07 exploration audio: a looping 2D forest breeze, speed-driven footstep foley with
    /// pitch/volume variation, jump takeoff/landing accents, and route event stingers.
    /// Every sound is created in code so the scene carries clips only, no prefabs or mixers.
    /// M mutes the whole listener and shows a short HUD confirmation.
    /// </summary>
    public sealed class M03AudioManager : MonoBehaviour
    {
        [Header("Scene references")]
        [SerializeField] private M02Route route;
        [SerializeField] private M01PlayerController player;

        [Header("Clips")]
        [SerializeField] private AudioClip ambienceClip;
        [SerializeField] private AudioClip[] footstepClips = new AudioClip[2];
        [SerializeField] private AudioClip jumpStartClip;
        [SerializeField] private AudioClip jumpLandClip;
        [SerializeField] private AudioClip discoveryClip;
        [SerializeField] private AudioClip shrineClip;
        [SerializeField] private AudioClip harmonyClip;

        [Header("Mix (linear 0..1)")]
        [SerializeField, Range(0f, 1f)] private float masterVolume = 1f;
        [SerializeField, Range(0f, 1f)] private float ambienceVolume = 0.30f;
        [SerializeField, Range(0f, 1f)] private float footstepVolume = 0.42f;
        [SerializeField, Range(0f, 1f)] private float jumpVolume = 0.50f;
        [SerializeField, Range(0f, 1f)] private float eventVolume = 0.60f;

        [Header("Mute confirmation")]
        [SerializeField] private CanvasGroup muteGroup;
        [SerializeField] private Text muteText;

        private const float StepIntervalWalk = 0.46f;
        private const float StepIntervalRun = 0.30f;
        private const float WalkSpeed = 4.2f;
        private const float RunSpeed = 7.0f;
        private const float ToastSeconds = 1.6f;
        private const int FootstepVoices = 4;

        private AudioSource ambientSource;
        private AudioSource jumpSource;
        private AudioSource eventSource;
        private AudioSource[] footstepSources;

        private bool wasGrounded;
        private float previousVerticalSpeed;
        private float stepTimer;
        private int footstepVoice;
        private int lastFootstepClip = -1;
        private float toastUntil = -1f;
        private bool muteHeld;

        /// <summary>True while the listener is muted by the M key.</summary>
        public bool Muted { get; private set; }
        /// <summary>
        /// Global listener gain (0..1). The pause menu slider writes this; muting is a temporary
        /// override that does not overwrite the player's chosen level.
        /// </summary>
        public float MasterVolume
        {
            get => masterVolume;
            set
            {
                masterVolume = Mathf.Clamp01(value);
                ApplyMasterVolume();
            }
        }
        public bool AmbientPlaying => ambientSource != null && ambientSource.isPlaying;
        public int FootstepCount { get; private set; }
        public int TakeoffCount { get; private set; }
        public int LandingCount { get; private set; }
        public int DiscoveryChimeCount { get; private set; }
        public int ShrineChordCount { get; private set; }
        public int ShardChimeCount { get; private set; }
        public int HarmonyChordCount { get; private set; }

        /// <summary>CP16: every one-shot that reaches an AudioSource is reported here with the
        /// exact volume and pitch it was played at (clip, volume, pitch). The showcase recorder
        /// uses it to rebuild the mix offline, frame-locked to the captured video.</summary>
        public static event System.Action<AudioClip, float, float> SoundPlayed;

        /// <summary>CP16: current ambience gain (Perlin gusts) for the offline mix envelope.</summary>
        public float AmbientVolume => ambientSource != null ? ambientSource.volume : 0f;

        private void Awake()
        {
            if (route == null) route = FindFirstObjectByType<M02Route>();
            if (player == null) player = FindFirstObjectByType<M01PlayerController>();

            ambientSource = CreateSource("Ambient Breeze", true);
            jumpSource = CreateSource("Jump Foley", false);
            eventSource = CreateSource("Event Stingers", false);
            footstepSources = new AudioSource[FootstepVoices];
            for (int i = 0; i < FootstepVoices; i++)
                footstepSources[i] = CreateSource("Footsteps " + (i + 1), false);

            if (ambienceClip != null) ambientSource.clip = ambienceClip;
            wasGrounded = player != null && player.Grounded;
            previousVerticalSpeed = player != null ? player.VerticalSpeed : 0f;
            ApplyMasterVolume();
        }

        private void OnEnable()
        {
            if (route != null)
            {
                route.OnDiscoveryUnlocked += HandleDiscoveryUnlocked;
                route.OnDestinationReached += HandleDestinationReached;
            }
        }

        private void Start()
        {
            if (ambientSource.clip != null)
            {
                ambientSource.volume = ambienceVolume;
                ambientSource.Play();
            }
            else
            {
                Debug.LogWarning("M03AudioManager: ambience clip missing; run M03AudioBuilder.", this);
            }
            SetToastAlpha(0f);
            Debug.Log($"M03 audio ready listener={FindFirstObjectByType<AudioListener>() != null} " +
                      $"ambient={(ambientSource.clip != null ? ambientSource.clip.name : "none")}", this);
        }

        private void OnDisable()
        {
            if (route != null)
            {
                route.OnDiscoveryUnlocked -= HandleDiscoveryUnlocked;
                route.OnDestinationReached -= HandleDestinationReached;
            }
            // AudioListener.volume is global and outlives play mode in the editor: never
            // leave the project muted after a session ends mid-toggle.
            if (Muted) Muted = false;
            AudioListener.volume = masterVolume;
        }

        private void Update()
        {
            // Edge-detect the held state instead of WasPressedThisFrame: direct device
            // polling then behaves the same for real input and for the play driver's
            // synthetic keyboard events queued from the editor tick.
            bool mutePressed = MuteHeld();
            if (mutePressed && !muteHeld) ToggleMute();
            muteHeld = mutePressed;

            if (ambientSource != null && ambientSource.clip != null)
            {
                float t = Time.unscaledTime;
                float gust = (Mathf.PerlinNoise(t * 0.075f, 0.37f) - 0.5f) * 2f;
                ambientSource.volume = ambienceVolume * (0.88f + 0.12f * (gust * 0.5f + 0.5f));
                ambientSource.pitch = 1f + 0.014f * (Mathf.PerlinNoise(0.61f, t * 0.045f) - 0.5f) * 2f;
            }

            UpdateToast();
        }

        private void LateUpdate()
        {
            if (player == null) return;

            bool grounded = player.Grounded;
            float vertical = player.VerticalSpeed;

            if (wasGrounded && !grounded && vertical > 1.5f)
            {
                TakeoffCount++;
                Play(jumpSource, jumpStartClip, jumpVolume * 0.9f, 1f + Random.Range(-0.03f, 0.03f));
            }
            else if (!wasGrounded && grounded)
            {
                float impact = Mathf.Clamp01(-previousVerticalSpeed / 12f);
                if (previousVerticalSpeed < -4f)
                {
                    LandingCount++;
                    Play(jumpSource, jumpLandClip, jumpVolume * Mathf.Lerp(0.55f, 1f, impact),
                        1f + Random.Range(-0.025f, 0.025f));
                }
            }

            UpdateFootsteps();
            wasGrounded = grounded;
            previousVerticalSpeed = vertical;
        }

        private void UpdateFootsteps()
        {
            bool moving = player.Grounded && player.HorizontalSpeed > 0.4f;
            if (!moving)
            {
                stepTimer = 0.12f; // first step lands quickly after starting again
                return;
            }

            stepTimer -= Time.deltaTime;
            if (stepTimer > 0f) return;

            float speed01 = Mathf.Clamp01((player.HorizontalSpeed - WalkSpeed) / (RunSpeed - WalkSpeed));
            float interval = Mathf.Lerp(StepIntervalWalk, StepIntervalRun, speed01) * Random.Range(0.92f, 1.08f);
            stepTimer = Mathf.Max(0.12f, interval);
            PlayFootstep(0.72f + 0.28f * speed01);
        }

        private void PlayFootstep(float speedScale)
        {
            if (footstepClips == null || footstepClips.Length == 0) return;
            int index = Random.Range(0, footstepClips.Length);
            if (footstepClips.Length > 1 && index == lastFootstepClip)
                index = (index + 1) % footstepClips.Length;
            AudioClip clip = footstepClips[index];
            if (clip == null) return;

            lastFootstepClip = index;
            FootstepCount++;
            AudioSource voice = footstepSources[footstepVoice];
            footstepVoice = (footstepVoice + 1) % footstepSources.Length;
            float volume = footstepVolume * speedScale * Random.Range(0.85f, 1.08f);
            voice.pitch = 1f + Random.Range(-0.055f, 0.045f);
            voice.PlayOneShot(clip, volume);
            SoundPlayed?.Invoke(clip, Mathf.Clamp01(volume), voice.pitch);
        }

        private void HandleDiscoveryUnlocked(string label)
        {
            DiscoveryChimeCount++;
            Play(eventSource, discoveryClip, eventVolume * 0.9f, 1f);
        }

        private void HandleDestinationReached()
        {
            ShrineChordCount++;
            Play(eventSource, shrineClip, eventVolume, 1f);
        }

        /// <summary>CP13: brighter, shorter chime used when a Light Shard is collected.</summary>
        public void PlayShardChime()
        {
            ShardChimeCount++;
            Play(eventSource, discoveryClip, eventVolume * 0.8f, 1.28f);
        }

        /// <summary>CP13: quiet chord that recalls an already-awakened shrine on load.</summary>
        public void PlayShrineRecall()
        {
            Play(eventSource, shrineClip, eventVolume * 0.45f, 0.86f);
        }

        /// <summary>CP14: warm layered completion chord for reaching 100% Sanctuary Harmony.</summary>
        public void PlayHarmonyFinale()
        {
            HarmonyChordCount++;
            Play(eventSource, harmonyClip, eventVolume, 1f);
        }

        private void ToggleMute()
        {
            Muted = !Muted;
            ApplyMasterVolume();
            toastUntil = Time.unscaledTime + ToastSeconds;
            if (muteText != null) muteText.text = Muted ? "Audio muted  ·  M" : "Audio on  ·  M";
            Debug.Log($"M03 audio mute={Muted} masterVolume={masterVolume:F2}", this);
        }

        private void ApplyMasterVolume()
        {
            AudioListener.volume = Muted ? 0f : Mathf.Clamp01(masterVolume);
        }

        private void UpdateToast()
        {
            if (muteGroup == null) return;
            float target = Time.unscaledTime < toastUntil ? 1f : 0f;
            float alpha = Mathf.MoveTowards(muteGroup.alpha, target, Time.unscaledDeltaTime * 6f);
            SetToastAlpha(alpha);
            if (toastUntil > 0f && target <= 0f && alpha <= 0.001f) toastUntil = -1f;
        }

        private void SetToastAlpha(float alpha)
        {
            if (muteGroup != null) muteGroup.alpha = alpha;
        }

        private AudioSource CreateSource(string sourceName, bool loop)
        {
            var go = new GameObject(sourceName);
            go.transform.SetParent(transform, false);
            var source = go.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.loop = loop;
            source.spatialBlend = 0f; // 2D: ambience and close foley, no attenuation
            source.volume = 1f;
            source.dopplerLevel = 0f;
            return source;
        }

        private static void Play(AudioSource source, AudioClip clip, float volume, float pitch)
        {
            if (source == null || clip == null) return;
            source.pitch = pitch;
            source.PlayOneShot(clip, Mathf.Clamp01(volume));
            SoundPlayed?.Invoke(clip, Mathf.Clamp01(volume), pitch);
        }

        private static bool MuteHeld()
        {
#if ENABLE_INPUT_SYSTEM
            Keyboard keyboard = Keyboard.current;
            return keyboard != null && keyboard.mKey.isPressed;
#elif ENABLE_LEGACY_INPUT_MANAGER
            return Input.GetKey(KeyCode.M);
#else
            return false;
#endif
        }

#if UNITY_EDITOR
        /// <summary>Batch-mode smoke check used by the editor builder.</summary>
        public bool HasCompleteWiring =>
            route != null && player != null && ambienceClip != null &&
            footstepClips != null && footstepClips.Length >= 2 &&
            footstepClips[0] != null && footstepClips[1] != null &&
            jumpStartClip != null && jumpLandClip != null &&
            discoveryClip != null && shrineClip != null && harmonyClip != null &&
            muteGroup != null && muteText != null;
#endif
    }
}
