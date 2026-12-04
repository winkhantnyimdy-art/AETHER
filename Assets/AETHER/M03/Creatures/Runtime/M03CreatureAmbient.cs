using System;
using UnityEngine;
using Aether.M01;

namespace Aether.M03
{
    public enum M03CreatureMode
    {
        EtherFloat = 0,   // SkyJelly: vertical bob + slow yaw + phase-offset tentacle sway
        FlutterOrbit = 1, // MoonMoth: figure-eight orbit + high-frequency wing flap
        MeadowPatrol = 2, // EmberFox: ground-snapped wander, breathing, shy player reaction
    }

    /// <summary>
    /// CP09 lightweight ambient wildlife. Drives named child part transforms procedurally:
    /// no NavMesh agents, no rigidbodies, no skinning, no per-frame allocations.
    /// The prefab root follows a mode-specific path around its serialized anchor;
    /// child pivots (built by M03CreatureBuilder) carry the part animation.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class M03CreatureAmbient : MonoBehaviour
    {
        [Serializable]
        public sealed class SwayPart
        {
            [Tooltip("Pivot transform created by the builder (wings / tentacles / tail / ears).")]
            public Transform pivot;
            [Tooltip("Local rotation axis used for the oscillation.")]
            public Vector3 axis = Vector3.forward;
            [Range(0f, 60f)] public float amplitudeDegrees = 8f;
            [Range(0f, 8f)] public float frequency = 0.6f;
            [Range(0f, 6.2831855f)] public float phase;
        }

        [Header("Mode")]
        [SerializeField] private M03CreatureMode mode = M03CreatureMode.EtherFloat;
        [SerializeField] private Transform anchor;
        [SerializeField] private M01PlayerController player;
        [SerializeField] private Transform body;
        [SerializeField] private SwayPart[] swayParts = Array.Empty<SwayPart>();

        [Header("Ether Float (SkyJelly)")]
        [SerializeField, Range(0f, 0.5f)] private float bobAmplitude = 0.16f;
        [SerializeField, Range(0.05f, 2f)] private float bobSpeed = 0.45f;
        [SerializeField, Range(0f, 30f)] private float yawDegreesPerSecond = 7f;
        [SerializeField, Range(0f, 0.5f)] private float driftRadius = 0.14f;

        [Header("Flutter Orbit (MoonMoth)")]
        [SerializeField, Range(0.4f, 4f)] private float orbitRadius = 1.45f;
        [SerializeField, Range(0.05f, 2f)] private float orbitSpeed = 0.28f;
        [SerializeField, Range(0f, 0.4f)] private float flutterBobAmplitude = 0.1f;
        [SerializeField, Range(0f, 25f)] private float flutterRoll = 7f;

        [Header("Meadow Patrol (EmberFox)")]
        [SerializeField, Range(0.5f, 6f)] private float wanderRadius = 3.2f;
        [SerializeField, Range(0.1f, 3f)] private float wanderSpeed = 0.8f;
        [SerializeField, Range(0.5f, 6f)] private float shyRadius = 3.5f;
        [SerializeField, Range(0.5f, 4f)] private float shyBackOffRadius = 2.4f;
        [SerializeField, Range(0.5f, 5f)] private float shySpeed = 2.1f;
        [SerializeField, Range(0f, 0.2f)] private float breathAmplitude = 0.018f;
        [SerializeField, Range(0.05f, 2f)] private float breathSpeed = 0.34f;

        private Vector3 anchorPosition;
        private Quaternion baseRotation;
        private Vector3 bodyBaseScale = Vector3.one;
        private Quaternion[] pivotBaseRotations = Array.Empty<Quaternion>();
        private Vector3[] waypoints = Array.Empty<Vector3>();
        private int waypointIndex;
        private float waitTimer;
        private float seed;
        private float groundTimer;
        private float shyTimer;
        private Vector3 lastGroundPosition;
        private bool grounded;

        public M03CreatureMode Mode => mode;
        public Vector3 AnchorPosition => anchorPosition;
        public int PartCount => swayParts != null ? swayParts.Length : 0;

        public float DistanceToPlayer
        {
            get
            {
                if (player == null) return float.PositiveInfinity;
                Vector3 a = transform.position;
                Vector3 b = player.transform.position;
                return Vector2.Distance(new Vector2(a.x, a.z), new Vector2(b.x, b.z));
            }
        }

        public string DescribeState()
        {
            Vector3 p = transform.position;
            return $"mode={mode} part={PartCount} pos=({p.x:F1},{p.y:F1},{p.z:F1}) " +
                   $"anchor=({anchorPosition.x:F1},{anchorPosition.y:F1},{anchorPosition.z:F1}) " +
                   $"player={DistanceToPlayer:F2} grounded={grounded}";
        }

        private void Awake()
        {
            seed = (transform.position.x * 12.9898f + transform.position.z * 78.233f) % 6.2831855f;
            baseRotation = transform.rotation;
            if (body != null) bodyBaseScale = body.localScale;
            int count = swayParts != null ? swayParts.Length : 0;
            pivotBaseRotations = new Quaternion[count];
            for (int i = 0; i < count; i++)
                if (swayParts[i].pivot != null)
                    pivotBaseRotations[i] = swayParts[i].pivot.localRotation;
        }

        private void Start()
        {
            anchorPosition = anchor != null ? anchor.position : transform.position;
            if (player == null) player = UnityEngine.Object.FindFirstObjectByType<M01PlayerController>();
            BuildWaypoints();
            lastGroundPosition = transform.position;
            grounded = mode != M03CreatureMode.MeadowPatrol;
        }

        private void BuildWaypoints()
        {
            if (mode != M03CreatureMode.MeadowPatrol) return;
            const int count = 8;
            waypoints = new Vector3[count];
            for (int i = 0; i < count; i++)
            {
                float angle = seed + i * Mathf.PI * 2f / count;
                float radius = wanderRadius * (0.55f + 0.45f * Mathf.PerlinNoise(seed + i * 0.37f, seed * 0.11f));
                waypoints[i] = new Vector3(
                    anchorPosition.x + Mathf.Cos(angle) * radius,
                    anchorPosition.y,
                    anchorPosition.z + Mathf.Sin(angle) * radius);
            }
            waypointIndex = 0;
            waitTimer = 0.8f;
        }

        private void Update()
        {
            float t = Time.time + seed;
            switch (mode)
            {
                case M03CreatureMode.EtherFloat:
                    UpdateEtherFloat(t);
                    break;
                case M03CreatureMode.FlutterOrbit:
                    UpdateFlutterOrbit(t);
                    break;
                case M03CreatureMode.MeadowPatrol:
                    UpdateMeadowPatrol(t);
                    break;
            }
            UpdateSway(t);
        }

        private void UpdateEtherFloat(float t)
        {
            float bob = Mathf.Sin(t * bobSpeed * Mathf.PI * 2f) * bobAmplitude;
            Vector3 drift = new Vector3(
                Mathf.Sin(t * 0.23f + seed) * driftRadius,
                0f,
                Mathf.Cos(t * 0.19f + seed) * driftRadius);
            transform.position = anchorPosition + drift + Vector3.up * bob;
            float yaw = baseRotation.eulerAngles.y + Time.time * yawDegreesPerSecond;
            transform.rotation = Quaternion.Euler(0f, yaw, Mathf.Sin(t * 0.4f) * 2f);
            grounded = true;
        }

        private void UpdateFlutterOrbit(float t)
        {
            // Figure-eight in the horizontal plane (Lissajous 1:2), meandering slowly.
            float a = Time.time * orbitSpeed * Mathf.PI * 2f + seed;
            float meander = Mathf.Sin(t * 0.13f) * 0.25f;
            Vector3 offset = new Vector3(
                Mathf.Sin(a) * (orbitRadius + meander),
                0f,
                Mathf.Sin(a * 2f) * orbitRadius * 0.55f);
            float bob = Mathf.Sin(t * 2.1f) * flutterBobAmplitude;
            transform.position = anchorPosition + offset + Vector3.up * bob;

            Vector3 forward = new Vector3(
                Mathf.Cos(a),
                0f,
                Mathf.Cos(a * 2f) * 0.55f);
            if (forward.sqrMagnitude > 0.0001f)
            {
                float yaw = Mathf.Atan2(forward.x, forward.z) * Mathf.Rad2Deg;
                transform.rotation = Quaternion.Euler(0f, yaw, Mathf.Sin(a) * flutterRoll);
            }
            grounded = true;
        }

        private void UpdateMeadowPatrol(float t)
        {
            Vector3 position = transform.position;
            float playerDistance = DistanceToPlayer;

            if (playerDistance < shyRadius)
            {
                // Shy: turn to watch the explorer; trot away if approached too closely.
                Vector3 away = position - player.transform.position;
                away.y = 0f;
                if (away.sqrMagnitude > 0.0001f) away.Normalize();
                float yawToPlayer = Mathf.Atan2(-away.x, -away.z) * Mathf.Rad2Deg;
                transform.rotation = Quaternion.RotateTowards(
                    transform.rotation, Quaternion.Euler(0f, yawToPlayer, 0f), 220f * Time.deltaTime);

                if (playerDistance < shyBackOffRadius)
                {
                    shyTimer = 1.2f;
                    position += away * (shySpeed * Time.deltaTime);
                }
            }
            else
            {
                shyTimer = Mathf.Max(0f, shyTimer - Time.deltaTime);
                if (waitTimer > 0f)
                {
                    waitTimer -= Time.deltaTime;
                    FaceDirection(Quaternion.Euler(0f, baseRotation.eulerAngles.y + Mathf.Sin(t * 0.3f) * 20f, 0f));
                }
                else
                {
                    Vector3 target = waypoints.Length > 0 ? waypoints[waypointIndex] : anchorPosition;
                    Vector3 delta = target - position;
                    delta.y = 0f;
                    if (delta.sqrMagnitude < 0.16f)
                    {
                        waypointIndex = (waypointIndex + 1) % Mathf.Max(1, waypoints.Length);
                        waitTimer = 1.2f + Mathf.Abs(Mathf.Sin(seed + waypointIndex * 1.7f)) * 2.2f;
                    }
                    else
                    {
                        Vector3 dir = delta.normalized;
                        position += dir * (wanderSpeed * Time.deltaTime);
                        FaceDirection(Quaternion.LookRotation(dir, Vector3.up));
                    }
                }
            }

            groundTimer -= Time.deltaTime;
            if (groundTimer <= 0f)
            {
                groundTimer = 0.2f;
                Vector3 probe = new Vector3(position.x, anchorPosition.y + 6f, position.z);
                if (Physics.Raycast(probe, Vector3.down, out RaycastHit hit, 24f,
                        Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
                {
                    lastGroundPosition = new Vector3(position.x, hit.point.y, position.z);
                    grounded = true;
                }
            }

            transform.position = new Vector3(position.x, Mathf.Lerp(transform.position.y, lastGroundPosition.y, 6f * Time.deltaTime), position.z);
            grounded = grounded && Mathf.Abs(transform.position.y - lastGroundPosition.y) < 0.1f;

            if (body != null)
            {
                float breath = 1f + Mathf.Sin(t * breathSpeed * Mathf.PI * 2f) * breathAmplitude;
                body.localScale = new Vector3(bodyBaseScale.x, bodyBaseScale.y * breath, bodyBaseScale.z);
            }
        }

        private void FaceDirection(Quaternion desired)
        {
            if (shyTimer > 0f) return;
            transform.rotation = Quaternion.RotateTowards(transform.rotation, desired, 150f * Time.deltaTime);
        }

        private void UpdateSway(float t)
        {
            int count = swayParts != null ? swayParts.Length : 0;
            for (int i = 0; i < count; i++)
            {
                SwayPart part = swayParts[i];
                if (part == null || part.pivot == null) continue;
                float angle = Mathf.Sin(t * part.frequency * Mathf.PI * 2f + part.phase) * part.amplitudeDegrees;
                part.pivot.localRotation = pivotBaseRotations[i] * Quaternion.AngleAxis(angle, part.axis);
            }
        }
    }
}
