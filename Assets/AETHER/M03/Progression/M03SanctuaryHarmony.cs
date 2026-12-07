using UnityEngine;

namespace Aether.M03
{
    /// <summary>
    /// CP14 finale detector and payoff. Watches the persisted progression and, the moment the
    /// shrine is awakened while all 7 Light Shards and all 3 Lore Stones are complete, persists
    /// 100% Sanctuary Harmony once: the Ancient Shrine beacon flares, the golden-hour light
    /// warms, gentle motes rise, the completion chord plays, the HUD shows a gold badge and the
    /// discovery banner celebrates. Reloading an already-complete save restores the harmonious
    /// world state without replaying the fanfare.
    /// </summary>
    /// <remarks>
    /// All state changes are event driven. The only per-frame work while the ramp is running is
    /// cached light/material writes; afterwards a single sine pulse drives the aura light, so the
    /// component allocates nothing after Awake.
    /// </remarks>
    public sealed class M03SanctuaryHarmony : MonoBehaviour
    {
        private const string BeaconName = "Shrine beacon";

        [Header("Scene references")]
        [SerializeField] private Transform beacon;
        [SerializeField] private M03AudioManager audioManager;
        [SerializeField] private M03ExplorationHUD hud;
        [SerializeField] private M03GameFlowUI flow;

        [Header("Celebration visuals")]
        [SerializeField, Min(0.1f)] private float rampSeconds = 2.6f;
        [SerializeField, Min(1f)] private float lightBoost = 2.4f;
        [SerializeField, Min(1f)] private float rangeBoost = 1.5f;
        [SerializeField] private Color haloColor = new Color(1f, 0.80f, 0.46f, 1f);
        [SerializeField, Min(0f)] private float sunBoost = 0.10f;
        [SerializeField] private Color warmAmbient = new Color(0.60f, 0.54f, 0.42f, 1f);
        [SerializeField] private bool spawnMotes = true;
        [SerializeField, Min(0f)] private float moteRate = 7f;

        private static readonly Color ShrineEmission = new Color(1f, 0.74f, 0.36f, 1f);

        private Renderer[] beaconRenderers;
        private Light[] beaconLights;
        private float[] beaconBaseIntensity;
        private float[] beaconBaseRange;
        private MaterialPropertyBlock emissionBlock;
        private Light auraLight;
        private const float AuraBaseIntensity = 2.4f;
        private ParticleSystem motes;
        private Light sun;
        private float sunBaseIntensity = 1f;
        private Color ambientBase;
        private float ramp;
        private float pulsePhase;
        private bool visualActive;
        private bool snapPending;
        private bool materialsPrepared;
        private bool started;

        /// <summary>True once the harmonious visuals have been applied this session.</summary>
        public bool HarmonyApplied => visualActive;

        /// <summary>Batch-mode smoke check used by the CP14 builder before it saves the scene.</summary>
        public bool HasCompleteWiring => beacon != null && audioManager != null && hud != null && flow != null;

        private void Awake()
        {
            if (beacon == null)
            {
                GameObject found = GameObject.Find(BeaconName);
                if (found != null) beacon = found.transform;
            }
            if (beacon == null)
            {
                Debug.LogWarning("M03SanctuaryHarmony: '" + BeaconName + "' not found; finale visuals skipped.", this);
                return;
            }

            // Cache before creating the aura/mote children so they are not treated as shader targets.
            beaconRenderers = beacon.GetComponentsInChildren<Renderer>(true);
            beaconLights = beacon.GetComponentsInChildren<Light>(true);
            beaconBaseIntensity = new float[beaconLights.Length];
            beaconBaseRange = new float[beaconLights.Length];
            for (int i = 0; i < beaconLights.Length; i++)
            {
                beaconBaseIntensity[i] = beaconLights[i].intensity;
                beaconBaseRange[i] = beaconLights[i].range;
            }

            emissionBlock = new MaterialPropertyBlock();
            CreateAuraLight();
            if (spawnMotes) CreateMotes();

            sun = RenderSettings.sun;
            if (sun != null) sunBaseIntensity = sun.intensity;
            ambientBase = RenderSettings.ambientEquatorColor;
        }

        private void OnEnable()
        {
            M03SanctuarySave.ShardCollected += HandleProgressInt;
            M03SanctuarySave.LoreRead += HandleProgressInt;
            M03SanctuarySave.LandmarkDiscovered += HandleProgressLabel;
            M03SanctuarySave.ShrineAwakenedEvent += HandleProgress;
        }

        private void Start()
        {
            if (audioManager == null) audioManager = FindFirstObjectByType<M03AudioManager>();
            if (hud == null) hud = M03ExplorationHUD.Active;
            if (flow == null) flow = FindFirstObjectByType<M03GameFlowUI>();
            started = true;

            if (M03SanctuarySave.HarmonyAchieved) ApplyHarmony(false);
            else Evaluate();
        }

        private void OnDisable()
        {
            M03SanctuarySave.ShardCollected -= HandleProgressInt;
            M03SanctuarySave.LoreRead -= HandleProgressInt;
            M03SanctuarySave.LandmarkDiscovered -= HandleProgressLabel;
            M03SanctuarySave.ShrineAwakenedEvent -= HandleProgress;
        }

        private void HandleProgressInt(int unused)
        {
            if (started) Evaluate();
        }

        private void HandleProgressLabel(string unused)
        {
            if (started) Evaluate();
        }

        private void HandleProgress()
        {
            if (started) Evaluate();
        }

        private void Evaluate()
        {
            if (visualActive) return;
            if (M03SanctuarySave.HarmonyAchieved)
            {
                ApplyHarmony(false);
                return;
            }
            if (M03SanctuarySave.HarmonyRequirementsMet) ApplyHarmony(true);
        }

        /// <summary>
        /// Apply the world payoff. <paramref name="celebrate"/> is false when a completed save is
        /// simply restored on load: visuals snap to full strength and no fanfare is replayed.
        /// </summary>
        private void ApplyHarmony(bool celebrate)
        {
            PrepareMaterials();
            visualActive = true;

            bool firstTime = celebrate && M03SanctuarySave.MarkHarmonyAchieved();
            if (firstTime)
            {
                ramp = 0f;
                ApplyIntensity(0f);
                pulsePhase = 0f;
            }
            else
            {
                // A restored 100% save snaps straight to the harmonious world state. Defer the
                // write to the first Update: M03ProgressionRestore also re-applies the shrine's
                // awakened emission and light multipliers in Start, and Start order is undefined.
                ramp = 1f;
                snapPending = true;
            }

            if (motes != null)
            {
                ParticleSystem.EmissionModule emission = motes.emission;
                emission.rateOverTime = moteRate;
                if (!motes.isPlaying) motes.Play();
            }

            if (audioManager == null) audioManager = FindFirstObjectByType<M03AudioManager>();
            if (hud == null) hud = M03ExplorationHUD.Active;
            if (flow == null) flow = FindFirstObjectByType<M03GameFlowUI>();

            if (firstTime && audioManager != null) audioManager.PlayHarmonyFinale();
            if (hud != null) hud.ShowHarmonyBadge(firstTime);
            if (firstTime && flow != null) flow.RefreshCompletionStats();

            Debug.Log("M03 sanctuary harmony applied celebrate=" + firstTime
                      + " version=" + M03SanctuarySave.Describe(), this);
        }

        private void PrepareMaterials()
        {
            if (materialsPrepared || beaconRenderers == null) return;
            materialsPrepared = true;
            for (int i = 0; i < beaconRenderers.Length; i++)
            {
                Renderer renderer = beaconRenderers[i];
                if (renderer == null) continue;
                Material material = renderer.material; // instance: emission keyword is per material
                if (material == null || !material.HasProperty("_EmissionColor")) continue;
                material.EnableKeyword("_EMISSION");
                material.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            }
        }

        private void Update()
        {
            if (!visualActive) return;
            float dt = Time.deltaTime;

            if (snapPending)
            {
                snapPending = false;
                PrepareMaterials();
                ApplyIntensity(1f);
            }

            if (ramp < 1f)
            {
                ramp = Mathf.Min(1f, ramp + dt / Mathf.Max(0.01f, rampSeconds));
                ApplyIntensity(Mathf.SmoothStep(0f, 1f, ramp));
                return;
            }

            if (auraLight != null)
            {
                pulsePhase += dt * 0.9f;
                auraLight.intensity = AuraBaseIntensity * (0.86f + 0.14f * Mathf.Sin(pulsePhase));
            }
        }

        private void ApplyIntensity(float t)
        {
            if (beaconRenderers != null && emissionBlock != null)
            {
                emissionBlock.SetColor("_EmissionColor", ShrineEmission * Mathf.Lerp(2.6f, 3.6f, t));
                for (int i = 0; i < beaconRenderers.Length; i++)
                {
                    Renderer renderer = beaconRenderers[i];
                    if (renderer != null) renderer.SetPropertyBlock(emissionBlock);
                }
            }

            if (beaconLights != null)
            {
                for (int i = 0; i < beaconLights.Length; i++)
                {
                    Light light = beaconLights[i];
                    if (light == null) continue;
                    light.intensity = beaconBaseIntensity[i] * Mathf.Lerp(1.35f, lightBoost, t);
                    light.range = beaconBaseRange[i] * Mathf.Lerp(1.15f, rangeBoost, t);
                }
            }

            if (auraLight != null) auraLight.intensity = AuraBaseIntensity * t;
            if (sun != null) sun.intensity = sunBaseIntensity * (1f + sunBoost * t);
            RenderSettings.ambientEquatorColor = Color.Lerp(ambientBase, warmAmbient, t * 0.6f);
        }

        private void CreateAuraLight()
        {
            var go = new GameObject("Harmony aura");
            go.transform.SetParent(beacon, false);
            go.transform.localPosition = new Vector3(0f, 0.2f, 0f);
            auraLight = go.AddComponent<Light>();
            auraLight.type = LightType.Point;
            auraLight.color = haloColor;
            auraLight.intensity = 0f;
            auraLight.range = 9f;
            auraLight.shadows = LightShadows.None;
            auraLight.renderMode = LightRenderMode.Auto;
        }

        private void CreateMotes()
        {
            Shader shader = Shader.Find("Universal Render Pipeline/Particles/Unlit");
            if (shader == null) shader = Shader.Find("Sprites/Default");
            if (shader == null) return;

            var go = new GameObject("Harmony motes");
            go.transform.SetParent(beacon, false);
            go.transform.localPosition = new Vector3(0f, 0.3f, 0f);
            motes = go.AddComponent<ParticleSystem>();

            ParticleSystem.MainModule main = motes.main;
            main.loop = true;
            main.startLifetime = 3.4f;
            main.startSpeed = 0.16f;
            main.startSize = 0.07f;
            main.startColor = new Color(1f, 0.86f, 0.56f, 0.9f);
            main.maxParticles = 48;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.gravityModifier = -0.008f;

            ParticleSystem.EmissionModule emission = motes.emission;
            emission.rateOverTime = 0f;

            ParticleSystem.ShapeModule shape = motes.shape;
            shape.shapeType = ParticleSystemShapeType.Sphere;
            shape.radius = 0.32f;

            var gradient = new Gradient();
            gradient.SetKeys(
                new[] { new GradientColorKey(haloColor, 0f), new GradientColorKey(haloColor, 1f) },
                new[]
                {
                    new GradientAlphaKey(0f, 0f),
                    new GradientAlphaKey(0.9f, 0.25f),
                    new GradientAlphaKey(0f, 1f),
                });
            ParticleSystem.ColorOverLifetimeModule colorOverLifetime = motes.colorOverLifetime;
            colorOverLifetime.enabled = true;
            colorOverLifetime.color = gradient;

            var renderer = go.GetComponent<ParticleSystemRenderer>();
            if (renderer != null)
            {
                var material = new Material(shader) { name = "Harmony mote" };
                if (material.HasProperty("_BaseColor")) material.SetColor("_BaseColor", haloColor);
                if (material.HasProperty("_Color")) material.SetColor("_Color", haloColor);
                renderer.sharedMaterial = material;
                renderer.renderMode = ParticleSystemRenderMode.Billboard;
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                renderer.receiveShadows = false;
            }

            motes.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
        }
    }
}
