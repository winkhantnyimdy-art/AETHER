using Aether.M01;
using UnityEngine;

namespace Aether.M03
{
    /// <summary>
    /// CP13 collectible Light Shard: a warm emissive crystal that bobs and turns, picked up by
    /// proximity, confirmed with the procedural discovery chime, a short scale burst, the HUD
    /// shard counter and an immediate save. Collected shards are restored (hidden) on load.
    /// </summary>
    public sealed class M03LightShard : MonoBehaviour
    {
        [SerializeField] private int shardId = -1;
        [SerializeField, Tooltip("Spinning/bobbing crystal child. Falls back to this transform.")]
        private Transform visual;
        [SerializeField] private Light glow;
        [SerializeField, Min(0f)] private float pickupRadius = 1.6f;
        [SerializeField, Min(0f)] private float bobHeight = 0.12f;
        [SerializeField, Min(0f)] private float bobSpeed = 1.35f;
        [SerializeField, Min(0f)] private float spinDegreesPerSecond = 38f;
        [SerializeField, Min(0.01f)] private float burstSeconds = 0.26f;

        private Vector3 visualBasePosition;
        private Vector3 visualBaseScale;
        private float bobPhase;
        private float burstTimer = -1f;
        private M01PlayerController player;
        private M03AudioManager audioManager;
        private bool collected;

        public int ShardId => shardId;
        public bool Collected => collected;
        public Vector3 WorldPosition => transform.position;

        private void Awake()
        {
            if (visual == null) visual = transform;
            visualBasePosition = visual.localPosition;
            visualBaseScale = visual.localScale;
            bobPhase = Mathf.Repeat(shardId * 0.87f, Mathf.PI * 2f);
        }

        private void Start()
        {
            player = FindFirstObjectByType<M01PlayerController>();
            audioManager = FindFirstObjectByType<M03AudioManager>();
            if (M03SanctuarySave.IsShardCollected(shardId)) SetCollectedImmediate();
        }

        private void Update()
        {
            if (collected)
            {
                UpdateBurst();
                return;
            }

            float dt = Time.deltaTime;
            bobPhase += dt * bobSpeed;
            if (visual != null)
            {
                visual.localPosition = visualBasePosition + Vector3.up * (Mathf.Sin(bobPhase) * bobHeight);
                visual.Rotate(0f, spinDegreesPerSecond * dt, 0f, Space.Self);
            }

            if (player == null)
            {
                player = FindFirstObjectByType<M01PlayerController>();
                return;
            }

            Vector3 chest = player.transform.position + Vector3.up * 0.6f;
            if ((chest - transform.position).sqrMagnitude <= pickupRadius * pickupRadius) Collect();
        }

        private void Collect()
        {
            collected = true;
            M03SanctuarySave.CollectShard(shardId);
            if (audioManager != null) audioManager.PlayShardChime();
            burstTimer = 0f;
            var trigger = GetComponent<Collider>();
            if (trigger != null) trigger.enabled = false;
        }

        private void SetCollectedImmediate()
        {
            collected = true;
            burstTimer = -1f;
            var trigger = GetComponent<Collider>();
            if (trigger != null) trigger.enabled = false;
            if (visual != null && visual != transform) visual.gameObject.SetActive(false);
            else
            {
                foreach (var renderer in GetComponentsInChildren<Renderer>(true)) renderer.enabled = false;
            }
            if (glow != null) glow.enabled = false;
        }

        private void UpdateBurst()
        {
            if (burstTimer < 0f || visual == null) return;
            burstTimer += Time.deltaTime;
            float t = Mathf.Clamp01(burstTimer / burstSeconds);
            float scale = t < 0.35f
                ? Mathf.Lerp(1f, 1.45f, t / 0.35f)
                : Mathf.Lerp(1.45f, 0f, (t - 0.35f) / 0.65f);
            visual.localScale = visualBaseScale * scale;
            if (glow != null) glow.intensity = Mathf.Lerp(glow.intensity, 0f, t);
            if (t >= 1f) SetCollectedImmediate();
        }
    }
}
