using Aether.M01;
using UnityEngine;

namespace Aether.M03
{
    /// <summary>
    /// CP18 footstep and landing dust. Drives one pre-configured world-space particle system
    /// (a child of the explorer, <c>maxParticles = 32</c>) — no runtime Instantiate, no pooled
    /// objects. Stride puffs fire in lockstep with <see cref="M03AudioManager"/>'s footstep
    /// counters so sight and sound land on the same frame; jump landings emit a slightly larger,
    /// slower burst. When no audio manager exists a distance-based cadence is used instead.
    /// </summary>
    public sealed class M03FootstepDust : MonoBehaviour
    {
        [Header("Scene references")]
        [SerializeField] private M01PlayerController player;
        [SerializeField] private M03AudioManager audioManager;
        [Tooltip("Single world-space dust system created and wired by M03CP18AtmosphereBuilder.")]
        [SerializeField] private ParticleSystem dust;
        [SerializeField] private Color dustColor = new Color(0.78f, 0.72f, 0.60f, 0.55f);

        [Header("Fallback cadence (used only without an audio manager)")]
        [SerializeField, Min(0.2f)] private float strideDistance = 2.0f;

        private const int MaxParticles = 32;

        private int lastFootsteps = -1;
        private int lastLandings = -1;
        private bool wasGrounded;
        private float strideAccumulator;

        /// <summary>Number of puffs emitted this session (probe evidence).</summary>
        public int EmissionCount { get; private set; }
        /// <summary>Live particles in the dust system.</summary>
        public int LiveParticles => dust != null ? dust.particleCount : 0;
        /// <summary>Peak live particle count observed by the probe.</summary>
        public int PeakParticles { get; private set; }

        public bool HasCompleteWiring => player != null && dust != null;

        private void Awake()
        {
            if (player == null) player = GetComponent<M01PlayerController>();
            if (dust != null)
            {
                ParticleSystem.MainModule main = dust.main;
                if (main.maxParticles != MaxParticles) main.maxParticles = MaxParticles;
                main.simulationSpace = ParticleSystemSimulationSpace.World;
                EnsureMaterial();
                if (!dust.isPlaying) dust.Play();
            }
            else
            {
                Debug.LogWarning("M03FootstepDust: no dust particle system wired; puffs skipped.", this);
            }
        }

        private void Start()
        {
            if (audioManager == null) audioManager = FindFirstObjectByType<M03AudioManager>();
            if (player == null) player = FindFirstObjectByType<M01PlayerController>();
            if (player != null) wasGrounded = player.Grounded;
            if (audioManager != null)
            {
                lastFootsteps = audioManager.FootstepCount;
                lastLandings = audioManager.LandingCount;
            }
        }

        private void Update()
        {
            if (player == null || dust == null) return;

            bool grounded = player.Grounded;

            if (audioManager != null)
            {
                int steps = audioManager.FootstepCount;
                if (steps != lastFootsteps)
                {
                    lastFootsteps = steps;
                    EmitPuff(false);
                }

                int landings = audioManager.LandingCount;
                if (landings != lastLandings)
                {
                    lastLandings = landings;
                    EmitPuff(true);
                }
            }
            else
            {
                // Fallback: a stride every `strideDistance` metres of grounded travel.
                if (grounded && player.HorizontalSpeed > 0.4f)
                {
                    strideAccumulator += player.HorizontalSpeed * Time.deltaTime;
                    if (strideAccumulator >= strideDistance)
                    {
                        strideAccumulator = 0f;
                        EmitPuff(false);
                    }
                }
                else
                {
                    strideAccumulator = 0f;
                }

                if (!wasGrounded && grounded) EmitPuff(true);
            }

            wasGrounded = grounded;

            int live = dust.particleCount;
            if (live > PeakParticles) PeakParticles = live;
        }

        /// <summary>One-time fallback so a scene-authored dust system always has a drawable material.</summary>
        private void EnsureMaterial()
        {
            var renderer = dust.GetComponent<ParticleSystemRenderer>();
            if (renderer == null || renderer.sharedMaterial != null) return;
            Shader shader = Shader.Find("Universal Render Pipeline/Particles/Unlit");
            if (shader == null) shader = Shader.Find("Sprites/Default");
            if (shader == null) return;
            var material = new Material(shader) { name = "Footstep dust" };
            if (material.HasProperty("_BaseColor")) material.SetColor("_BaseColor", dustColor);
            if (material.HasProperty("_Color")) material.SetColor("_Color", dustColor);
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            renderer.receiveShadows = false;
        }

        private void EmitPuff(bool landing)
        {
            Vector3 origin = player.transform.position + Vector3.up * 0.02f;
            int count = landing ? 7 : 3;

            for (int i = 0; i < count; i++)
            {
                Vector3 jitter = new Vector3(Random.Range(-0.12f, 0.12f), 0f, Random.Range(-0.12f, 0.12f));
                var emit = new ParticleSystem.EmitParams
                {
                    position = origin + jitter,
                    velocity = Vector3.up * Random.Range(0.24f, landing ? 0.85f : 0.5f) + jitter * 1.4f,
                    startSize = Random.Range(0.10f, landing ? 0.30f : 0.20f),
                    startLifetime = Random.Range(landing ? 0.55f : 0.40f, landing ? 1.05f : 0.80f),
                    startColor = (Color32)dustColor,
                };
                dust.Emit(emit, 1);
            }

            EmissionCount++;
        }

        /// <summary>Probe/diagnostic helper. Called only from the editor driver.</summary>
        public string DescribeState()
        {
            return "emitted=" + EmissionCount
                   + " live=" + LiveParticles
                   + " peak=" + PeakParticles
                   + " maxParticles=" + (dust != null ? dust.main.maxParticles : 0)
                   + " audioSteps=" + (audioManager != null ? audioManager.FootstepCount : -1)
                   + " audioLandings=" + (audioManager != null ? audioManager.LandingCount : -1)
                   + " grounded=" + (player != null && player.Grounded);
        }
    }
}
