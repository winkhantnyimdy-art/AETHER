using Aether.M01;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Aether.M03
{
    /// <summary>
    /// CP18 Photo Mode. <c>P</c> lifts the gameplay camera into a free-fly / orbit camera
    /// (WASD move, Q/E elevate, Shift for precision, mouse look, scroll FOV 30–75°) clamped
    /// inside a 45 m sphere around the island centre, with <c>Time.timeScale</c> pinned to 1.
    /// <c>H</c> hides the HUD, <c>F</c> cycles three subtle colour/mood presets, and <c>P</c> or
    /// <c>Esc</c> returns to gameplay. The pause screen never sees the press that toggles or
    /// exits Photo Mode: this component runs first (execution order −250) and publishes
    /// <see cref="InputConsumedThisFrame"/>.
    /// </summary>
    [DefaultExecutionOrder(-250)]
    public sealed class M03PhotoMode : MonoBehaviour
    {
        private struct MoodPreset
        {
            public readonly string name;
            public readonly Color fog;
            public readonly float fogDensityScale;
            public readonly Color ambientSky;
            public readonly Color ambientEquator;

            public MoodPreset(string name, Color fog, float fogDensityScale, Color ambientSky, Color ambientEquator)
            {
                this.name = name;
                this.fog = fog;
                this.fogDensityScale = fogDensityScale;
                this.ambientSky = ambientSky;
                this.ambientEquator = ambientEquator;
            }
        }

        private static readonly MoodPreset[] Presets =
        {
            // 0 is the scene's own golden hour: its targets are the values snapshotted on entry.
            new MoodPreset("Golden hour", Color.clear, 1f, Color.clear, Color.clear),
            new MoodPreset("Rose dusk", new Color(0.86f, 0.62f, 0.70f, 1f), 1.35f,
                new Color(0.93f, 0.72f, 0.80f, 1f), new Color(0.80f, 0.62f, 0.66f, 1f)),
            new MoodPreset("Clear light", new Color(0.92f, 0.86f, 0.84f, 1f), 0.60f,
                new Color(1f, 0.92f, 0.86f, 1f), new Color(0.92f, 0.84f, 0.76f, 1f)),
        };

        [Header("Scene references")]
        [SerializeField] private M01OrbitCamera orbitCamera;
        [SerializeField] private M01Input input;
        [SerializeField] private M01PlayerController player;
        [SerializeField] private M03GameFlowUI flow;
        [SerializeField] private M03ExplorationHUD hud;

        [Header("Flight")]
        [Tooltip("Island centre for the free-fly clamp. The builder settles this from the island mesh.")]
        [SerializeField] private Vector3 islandCenter = new Vector3(0f, -4f, 0.5f);
        [SerializeField, Min(1f)] private float islandRadius = 45f;
        [SerializeField, Min(0.5f)] private float moveSpeed = 6f;
        [SerializeField, Range(0.05f, 1f)] private float precisionScale = 0.3f;
        [SerializeField, Min(0.5f)] private float elevateSpeed = 4.5f;
        [SerializeField, Min(0.01f)] private float lookSensitivity = 0.10f;

        [Header("Lens and mood")]
        [SerializeField, Range(10f, 60f)] private float fovMin = 30f;
        [SerializeField, Range(40f, 120f)] private float fovMax = 75f;
        [SerializeField, Min(0.001f)] private float fovScrollStep = 0.025f;
        [SerializeField, Min(0.1f)] private float moodLerpPerSecond = 3f;

        private Camera view;
        private Canvas hudCanvas;

        private bool active;
        private bool hudHidden;
        private int presetIndex;

        private float yaw;
        private float pitch;
        private float fov;
        private float baseFov = 60f;

        private Color baseFogColor;
        private float baseFogDensity;
        private Color baseAmbientSky;
        private Color baseAmbientEquator;

        private bool pHeld, escHeld, hHeld, fHeld;

        /// <summary>The live photo-mode component, if any (the flow UI checks it).</summary>
        public static M03PhotoMode Instance { get; private set; }

        /// <summary>
        /// Frame on which Photo Mode handled P or Esc. The pause screen and the cursor-release
        /// action skip that frame so one press can never toggle two systems.
        /// </summary>
        public static int InputConsumedThisFrame { get; private set; } = -1;

        public bool IsActive => active;
        public bool HudHidden => hudHidden;
        public int PresetIndex => presetIndex;
        public string PresetName => Presets[presetIndex].name;
        /// <summary>Probe evidence: how many times Photo Mode was entered this session.</summary>
        public int ToggleCount { get; private set; }
        public float DistanceFromCenter => (transform.position - islandCenter).magnitude;

        public bool HasCompleteWiring =>
            orbitCamera != null && input != null && player != null && flow != null && hud != null;

        private void Awake()
        {
            if (orbitCamera == null) orbitCamera = GetComponent<M01OrbitCamera>();
            view = GetComponent<Camera>();
            if (player == null) player = FindFirstObjectByType<M01PlayerController>();
            if (input == null) input = player != null ? player.GetComponent<M01Input>() : FindFirstObjectByType<M01Input>();
            if (flow == null) flow = FindFirstObjectByType<M03GameFlowUI>();
            if (hud == null) hud = FindFirstObjectByType<M03ExplorationHUD>();
            if (hud != null) hudCanvas = hud.GetComponentInParent<Canvas>();
            if (hudCanvas == null)
            {
                GameObject hudRoot = GameObject.Find("Exploration HUD");
                if (hudRoot != null) hudCanvas = hudRoot.GetComponent<Canvas>();
            }
            if (view != null) baseFov = view.fieldOfView;
        }

        private void OnEnable()
        {
            Instance = this;
        }

        private void OnDisable()
        {
            if (Instance == this) Instance = null;
            if (active) HardExit();
        }

        private void Update()
        {
            Keyboard keyboard = Keyboard.current;
            if (keyboard == null) return;

            bool p = Pressed(keyboard.pKey.isPressed, ref pHeld);
            bool esc = Pressed(keyboard.escapeKey.isPressed, ref escHeld);
            bool h = Pressed(keyboard.hKey.isPressed, ref hHeld);
            bool f = Pressed(keyboard.fKey.isPressed, ref fHeld);

            if (!active)
            {
                // P belongs to Photo Mode; the pause press it would have made is consumed here.
                if (p)
                {
                    if (flow == null || flow.PlayingVisible) Enter();
                    InputConsumedThisFrame = Time.frameCount;
                }
                return;
            }

            if (p || esc)
            {
                Exit();
                InputConsumedThisFrame = Time.frameCount;
                return;
            }

            if (h) ToggleHud();
            if (f) presetIndex = (presetIndex + 1) % Presets.Length;
        }

        private void LateUpdate()
        {
            if (!active || view == null) return;

            // A menu or completion card must never be reachable underneath Photo Mode.
            if (flow != null && !flow.PlayingVisible)
            {
                Exit();
                InputConsumedThisFrame = Time.frameCount;
                return;
            }

            float dt = Mathf.Min(Time.deltaTime, 0.1f);

            Mouse mouse = Mouse.current;
            if (mouse != null)
            {
                Vector2 delta = mouse.delta.ReadValue();
                yaw += delta.x * lookSensitivity;
                pitch = Mathf.Clamp(pitch - delta.y * lookSensitivity, -85f, 85f);

                float scroll = mouse.scroll.ReadValue().y;
                if (Mathf.Abs(scroll) > 0.001f)
                    fov = Mathf.Clamp(fov - scroll * fovScrollStep, fovMin, fovMax);
                if (!Mathf.Approximately(view.fieldOfView, fov)) view.fieldOfView = fov;
            }

            transform.rotation = Quaternion.Euler(pitch, yaw, 0f);

            Keyboard keyboard = Keyboard.current;
            if (keyboard != null)
            {
                float x = (keyboard.dKey.isPressed ? 1f : 0f) - (keyboard.aKey.isPressed ? 1f : 0f);
                float z = (keyboard.wKey.isPressed ? 1f : 0f) - (keyboard.sKey.isPressed ? 1f : 0f);
                float y = (keyboard.eKey.isPressed ? 1f : 0f) - (keyboard.qKey.isPressed ? 1f : 0f);
                float scale = keyboard.leftShiftKey.isPressed ? precisionScale : 1f;

                if (x != 0f || z != 0f || y != 0f)
                {
                    Vector3 horizontal = Vector3.ClampMagnitude(transform.forward * z + transform.right * x, 1f);
                    Vector3 delta = horizontal * (moveSpeed * scale) + Vector3.up * (y * elevateSpeed * scale);
                    transform.position = ClampToIsland(transform.position + delta * dt);
                }
            }

            LerpMood(dt);
        }

        private Vector3 ClampToIsland(Vector3 position)
        {
            Vector3 offset = position - islandCenter;
            float magnitude = offset.magnitude;
            if (magnitude <= islandRadius) return position;
            return islandCenter + offset * (islandRadius / magnitude);
        }

        private void LerpMood(float dt)
        {
            MoodPreset preset = presetIndex == 0
                ? new MoodPreset("Golden hour", baseFogColor, 1f, baseAmbientSky, baseAmbientEquator)
                : Presets[presetIndex];

            float blend = 1f - Mathf.Exp(-moodLerpPerSecond * dt);
            RenderSettings.fogColor = Color.Lerp(RenderSettings.fogColor, preset.fog, blend);
            RenderSettings.fogDensity = Mathf.Lerp(RenderSettings.fogDensity,
                baseFogDensity * preset.fogDensityScale, blend);
            RenderSettings.ambientSkyColor = Color.Lerp(RenderSettings.ambientSkyColor, preset.ambientSky, blend);
            RenderSettings.ambientEquatorColor = Color.Lerp(RenderSettings.ambientEquatorColor,
                preset.ambientEquator, blend);
        }

        private void Enter()
        {
            if (active || view == null) return;
            active = true;
            ToggleCount++;

            baseFogColor = RenderSettings.fogColor;
            baseFogDensity = RenderSettings.fogDensity;
            baseAmbientSky = RenderSettings.ambientSkyColor;
            baseAmbientEquator = RenderSettings.ambientEquatorColor;

            baseFov = view.fieldOfView;
            fov = Mathf.Clamp(baseFov, fovMin, fovMax);

            Vector3 euler = transform.eulerAngles;
            yaw = euler.y;
            pitch = euler.x > 180f ? euler.x - 360f : euler.x;
            pitch = Mathf.Clamp(pitch, -85f, 85f);

            if (orbitCamera != null) orbitCamera.enabled = false;
            if (input != null) input.SuppressGameplay = true;
            Cursor.lockState = CursorLockMode.Locked;
            Cursor.visible = false;
            Time.timeScale = 1f;
            SetHudVisible(true);

            Debug.Log("M03 photo mode ON fov=" + fov.ToString("F1")
                      + " pos=" + transform.position.ToString("F2") + " preset=" + PresetName, this);
        }

        private void Exit()
        {
            if (!active) return;
            active = false;

            if (orbitCamera != null)
            {
                orbitCamera.enabled = true;
                orbitCamera.SnapToTarget();
            }
            if (view != null) view.fieldOfView = baseFov;
            if (input != null) input.SuppressGameplay = false;

            RenderSettings.fogColor = baseFogColor;
            RenderSettings.fogDensity = baseFogDensity;
            RenderSettings.ambientSkyColor = baseAmbientSky;
            RenderSettings.ambientEquatorColor = baseAmbientEquator;

            SetHudVisible(true);
            presetIndex = 0;
            Time.timeScale = 1f;
            Cursor.lockState = CursorLockMode.Locked;
            Cursor.visible = false;

            Debug.Log("M03 photo mode OFF; gameplay restored, timeScale=" + Time.timeScale.ToString("F1"), this);
        }

        /// <summary>Disable-path cleanup: restores everything without publishing an input frame.</summary>
        private void HardExit()
        {
            active = false;
            if (orbitCamera != null) orbitCamera.enabled = true;
            if (view != null) view.fieldOfView = baseFov;
            if (input != null) input.SuppressGameplay = false;
            RenderSettings.fogColor = baseFogColor;
            RenderSettings.fogDensity = baseFogDensity;
            RenderSettings.ambientSkyColor = baseAmbientSky;
            RenderSettings.ambientEquatorColor = baseAmbientEquator;
            SetHudVisible(true);
        }

        private void ToggleHud()
        {
            SetHudVisible(hudHidden);
            Debug.Log("M03 photo mode HUD hidden=" + hudHidden, this);
        }

        private void SetHudVisible(bool visible)
        {
            hudHidden = !visible;
            if (hudCanvas != null) hudCanvas.enabled = visible;
        }

        private static bool Pressed(bool now, ref bool held)
        {
            bool pressed = now && !held;
            held = now;
            return pressed;
        }

        /// <summary>Probe/diagnostic helper. Called only from the editor driver.</summary>
        public string DescribeState()
        {
            return "active=" + active
                   + " toggles=" + ToggleCount
                   + " preset=" + presetIndex + "[" + PresetName + "]"
                   + " hudHidden=" + hudHidden
                   + " fov=" + (view != null ? view.fieldOfView.ToString("F1") : "n/a")
                   + " pos=" + transform.position.ToString("F2")
                   + " distance=" + DistanceFromCenter.ToString("F2") + "/" + islandRadius
                   + " timeScale=" + Time.timeScale.ToString("F2");
        }
    }
}
