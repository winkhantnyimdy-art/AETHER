using UnityEngine;

namespace Aether.M03
{
    /// <summary>
    /// CP18 dynamic shard lighting. Watches the persisted Light Shard count (0..7) and eases the
    /// whole island's golden-hour mood toward a warmer, brighter, mistier world as the explorer
    /// gathers shards: directional sun colour/intensity, ambient sky/equator/ground colours, fog
    /// colour/density and the firefly emission rate all lerp from the 0/7 baseline to the 7/7
    /// reward. A reload of a partial save reproduces the matching mood without a flash.
    /// </summary>
    /// <remarks>
    /// Everything is cached in Awake and every per-frame write is a struct lerp on cached values,
    /// so Update allocates nothing. The only event-driven work is the ShardCollected subscription.
    /// </remarks>
    public sealed class M03ShardAtmosphere : MonoBehaviour
    {
        [Header("Scene references")]
        [Tooltip("Directional light that paints the golden hour. Falls back to RenderSettings.sun.")]
        [SerializeField] private Light sun;

        [Header("Mood ramp")]
        [SerializeField, Min(0.1f)] private float rampSeconds = 1.6f;
        [SerializeField] private Color sunColorBase = new Color(1f, 0.78f, 0.57f, 1f);
        [SerializeField] private Color sunColorFull = new Color(1f, 0.84f, 0.60f, 1f);
        [SerializeField, Min(0f)] private float sunIntensityBoost = 0.15f;
        [SerializeField] private Color ambientSkyFull = new Color(0.95f, 0.83f, 0.68f, 1f);
        [SerializeField] private Color ambientEquatorFull = new Color(0.85f, 0.74f, 0.60f, 1f);
        [SerializeField] private Color ambientGroundFull = new Color(0.46f, 0.41f, 0.44f, 1f);
        [SerializeField] private Color fogColorFull = new Color(0.90f, 0.75f, 0.62f, 1f);
        [SerializeField, Range(0.02f, 1f)] private float fogDensityScale = 0.86f;

        [Header("Fireflies")]
        [Tooltip("Firefly cloud centre. The builder settles this onto the island top.")]
        [SerializeField] private Vector3 fireflyCenter = new Vector3(0f, -3f, 0.5f);
        [SerializeField, Min(0.5f)] private float fireflyRadius = 12f;
        [SerializeField, Min(0f)] private float fireflyMaxRate = 20f;
        [SerializeField, Min(0.01f)] private float fireflySize = 0.06f;
        [SerializeField] private Color fireflyColor = new Color(1f, 0.90f, 0.52f, 0.96f);

        // Cached scene values (never re-read per frame).
        private float sunBaseIntensity = 1f;
        private Color sunBaseColor;
        private Color ambientSkyBase;
        private Color ambientEquatorBase;
        private Color ambientGroundBase;
        private Color fogBaseColor;
        private float fogBaseDensity;
        private bool fogEnabled;

        private ParticleSystem fireflies;
        private float fireflyRate;
        private float progress;
        private float target;
        private int targetShards = -1;
        private bool started;

        /// <summary>Eased 0..1 lighting progress (shard ratio, smoothed).</summary>
        public float Progress01 => progress;
        /// <summary>Raw shard ratio the ramp is chasing.</summary>
        public float ShardRatio => target;
        /// <summary>Collected shards the atmosphere is reacting to.</summary>
        public int ShardTarget => targetShards;
        /// <summary>Firefly emission rate currently requested, particles per second.</summary>
        public float FireflyRate => fireflyRate;
        /// <summary>Live firefly particle count (probe evidence).</summary>
        public int FireflyParticles => fireflies != null ? fireflies.particleCount : 0;

        public bool HasCompleteWiring => sun != null && fireflyMaxRate > 0f;

        private void Awake()
        {
            if (sun == null) sun = RenderSettings.sun;
            if (sun == null)
            {
                GameObject found = GameObject.Find("Sun - golden hour");
                if (found != null) sun = found.GetComponent<Light>();
            }

            if (sun != null)
            {
                sunBaseIntensity = sun.intensity;
                sunBaseColor = sun.color;
                // The 0/7 mood is whatever the scene author painted; the ramp must start there
                // exactly, so the serialized base is pinned to the live light instead of drifting.
                sunColorBase = sunBaseColor;
            }
            else
            {
                Debug.LogWarning("M03ShardAtmosphere: no directional sun found; lighting ramp skipped.", this);
            }

            ambientSkyBase = RenderSettings.ambientSkyColor;
            ambientEquatorBase = RenderSettings.ambientEquatorColor;
            ambientGroundBase = RenderSettings.ambientGroundColor;
            fogBaseColor = RenderSettings.fogColor;
            fogBaseDensity = RenderSettings.fogDensity;
            fogEnabled = RenderSettings.fog;

            CreateFireflies();
        }

        private void OnEnable()
        {
            M03SanctuarySave.ShardCollected += HandleShardCollected;
            M03SanctuarySave.ProgressReset += HandleProgressReset;
        }

        private void Start()
        {
            started = true;
            // A reload of a partial or complete save starts at the matching mood with no flash.
            progress = target = ShardRatioFor(M03SanctuarySave.CollectedShardCount);
            targetShards = M03SanctuarySave.CollectedShardCount;
            Apply(progress);
            SetFireflyRate(progress);
        }

        private void OnDisable()
        {
            M03SanctuarySave.ShardCollected -= HandleShardCollected;
            M03SanctuarySave.ProgressReset -= HandleProgressReset;
        }

        private void HandleProgressReset()
        {
            targetShards = 0;
            target = 0f;
        }

        private void HandleShardCollected(int shardId)
        {
            if (!started) return;
            int count = M03SanctuarySave.CollectedShardCount;
            targetShards = count;
            target = ShardRatioFor(count);
        }

        private void Update()
        {
            // One MoveTowards per frame; once settled the component is a no-op.
            if (progress != target)
            {
                progress = Mathf.MoveTowards(progress, target, Time.deltaTime / Mathf.Max(0.1f, rampSeconds));
                Apply(progress);
                SetFireflyRate(progress);
            }
        }

        private static float ShardRatioFor(int shards)
        {
            if (shards <= 0) return 0f;
            return Mathf.Clamp01(shards / (float)M03SanctuarySave.ShardCount);
        }

        /// <summary>Blend every cached baseline toward the 7/7 target by <paramref name="t"/>.</summary>
        private void Apply(float t)
        {
            float eased = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(t));

            if (sun != null)
            {
                sun.intensity = sunBaseIntensity * (1f + sunIntensityBoost * eased);
                sun.color = Color.Lerp(sunColorBase, sunColorFull, eased);
            }

            RenderSettings.ambientSkyColor = Color.Lerp(ambientSkyBase, ambientSkyFull, eased);
            RenderSettings.ambientEquatorColor = Color.Lerp(ambientEquatorBase, ambientEquatorFull, eased);
            RenderSettings.ambientGroundColor = Color.Lerp(ambientGroundBase, ambientGroundFull, eased);

            if (fogEnabled)
            {
                RenderSettings.fogColor = Color.Lerp(fogBaseColor, fogColorFull, eased);
                RenderSettings.fogDensity = fogBaseDensity * Mathf.Lerp(1f, fogDensityScale, eased);
            }
        }

        private void SetFireflyRate(float t)
        {
            if (fireflies == null) return;
            float rate = Mathf.Lerp(0f, fireflyMaxRate, Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(t)));
            if (Mathf.Approximately(rate, fireflyRate)) return;
            fireflyRate = rate;
            ParticleSystem.EmissionModule emission = fireflies.emission;
            emission.rateOverTime = rate;
            if (rate > 0f && !fireflies.isPlaying) fireflies.Play();
        }

        private void CreateFireflies()
        {
            Shader shader = Shader.Find("Universal Render Pipeline/Particles/Unlit");
            if (shader == null) shader = Shader.Find("Sprites/Default");
            if (shader == null) return;

            var go = new GameObject("Fireflies");
            go.transform.SetParent(transform, false);
            go.transform.position = fireflyCenter;
            fireflies = go.AddComponent<ParticleSystem>();

            ParticleSystem.MainModule main = fireflies.main;
            main.loop = true;
            main.playOnAwake = true;
            main.startLifetime = new ParticleSystem.MinMaxCurve(4.5f, 7.5f);
            main.startSpeed = 0f;
            main.startSize = new ParticleSystem.MinMaxCurve(fireflySize * 0.7f, fireflySize);
            main.startColor = fireflyColor;
            main.maxParticles = 160;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.gravityModifier = -0.004f;

            ParticleSystem.EmissionModule emission = fireflies.emission;
            emission.rateOverTime = 0f;

            ParticleSystem.ShapeModule shape = fireflies.shape;
            shape.shapeType = ParticleSystemShapeType.Sphere;
            shape.radius = fireflyRadius;
            shape.radiusThickness = 1f;

            // Slow, wandering drift: a gentle noise field reads as fireflies without per-particle work.
            ParticleSystem.NoiseModule noise = fireflies.noise;
            noise.enabled = true;
            noise.strength = 0.18f;
            noise.frequency = 0.35f;
            noise.scrollSpeed = 0.12f;

            var gradient = new Gradient();
            gradient.SetKeys(
                new[] { new GradientColorKey(fireflyColor, 0f), new GradientColorKey(fireflyColor, 1f) },
                new[]
                {
                    new GradientAlphaKey(0f, 0f),
                    new GradientAlphaKey(0.95f, 0.3f),
                    new GradientAlphaKey(0.75f, 0.7f),
                    new GradientAlphaKey(0f, 1f),
                });
            ParticleSystem.ColorOverLifetimeModule colorOverLifetime = fireflies.colorOverLifetime;
            colorOverLifetime.enabled = true;
            colorOverLifetime.color = gradient;

            var renderer = go.GetComponent<ParticleSystemRenderer>();
            if (renderer != null)
            {
                var material = new Material(shader) { name = "Firefly glow" };
                if (material.HasProperty("_BaseColor")) material.SetColor("_BaseColor", fireflyColor);
                if (material.HasProperty("_Color")) material.SetColor("_Color", fireflyColor);
                renderer.sharedMaterial = material;
                renderer.renderMode = ParticleSystemRenderMode.Billboard;
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                renderer.receiveShadows = false;
            }

            fireflies.Play();
        }

        /// <summary>Probe/diagnostic helper. Called only from the editor driver.</summary>
        public string DescribeState()
        {
            return "shards=" + M03SanctuarySave.CollectedShardCount + "/" + M03SanctuarySave.ShardCount
                   + " target=" + targetShards
                   + " ratio=" + target.ToString("F3")
                   + " progress=" + progress.ToString("F3")
                   + " fireflyRate=" + fireflyRate.ToString("F2")
                   + " fireflyParticles=" + FireflyParticles
                   + " sunIntensity=" + (sun != null ? sun.intensity.ToString("F3") : "n/a")
                   + " sunColor=" + (sun != null ? sun.color.ToString() : "n/a")
                   + " fogDensity=" + RenderSettings.fogDensity.ToString("F4")
                   + " ambientEquator=" + RenderSettings.ambientEquatorColor.ToString();
        }
    }
}
