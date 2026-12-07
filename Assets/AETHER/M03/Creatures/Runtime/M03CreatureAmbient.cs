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
        HerdGraze = 3,    // MossDeer: graze head-dip cycles, alert head-raise, slow steps
        HopNest = 4,      // Puffling: low hop bobs with squash & stretch, curious looks
        SlowCrawl = 5,    // MossbackTurtle: slow ground-snapped amble, gentle rocking roll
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
        [Tooltip("MossDeer only: neck/head pivot driven by the graze dip and alert raise.")]
        [SerializeField] private Transform neckPivot;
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

        [Header("Herd Graze (MossDeer)")]
        [Tooltip("Player XZ distance under which the deer raises its head and watches.")]
        [SerializeField, Range(1.5f, 12f)] private float grazeAlertRadius = 6f;
        [SerializeField, Range(5f, 60f)] private float grazeDipDegrees = 32f;
        [SerializeField, Range(2f, 14f)] private float grazePeriod = 6.5f;
        [SerializeField, Range(0.5f, 6f)] private float grazeWalkRadius = 2.6f;
        [SerializeField, Range(0.1f, 2f)] private float grazeWalkSpeed = 0.55f;
        [Tooltip("Head raise above rest while alert (negative X pitch, head up).")]
        [SerializeField, Range(0f, 20f)] private float grazeAlertRaiseDegrees = 4f;

        [Header("Hop Nest (Puffling)")]
        [SerializeField, Range(0.02f, 0.5f)] private float hopHeight = 0.16f;
        [SerializeField, Range(0.2f, 3f)] private float hopPeriod = 0.9f;
        [SerializeField, Range(0.2f, 2f)] private float hopMoveSpeed = 0.55f;
        [SerializeField, Range(0.5f, 6f)] private float hopMoveRadius = 1.1f;
        [SerializeField, Range(1f, 8f)] private float hopExciteRadius = 3.4f;
        [SerializeField, Range(1f, 3f)] private float hopExciteHeightBoost = 1.6f;
        [SerializeField, Range(1f, 3f)] private float hopExciteFreqBoost = 1.4f;
        [Tooltip("Player XZ distance under which the puffling turns to look at the explorer.")]
        [SerializeField, Range(1f, 12f)] private float hopCuriousRadius = 7f;
        [SerializeField, Range(30f, 300f)] private float hopCuriousTurnSpeed = 140f;
        [SerializeField, Range(0f, 0.3f)] private float hopSquash = 0.09f;
        [SerializeField, Range(0f, 0.3f)] private float hopStretch = 0.07f;
        [SerializeField, Range(0f, 20f)] private float hopTiltDegrees = 7f;

        [Header("Slow Crawl (MossbackTurtle)")]
        [SerializeField, Range(0.5f, 6f)] private float crawlRadius = 2.2f;
        [SerializeField, Range(0.05f, 1f)] private float crawlSpeed = 0.32f;
        [SerializeField, Range(0.5f, 8f)] private float crawlWaitMin = 2f;
        [SerializeField, Range(0f, 8f)] private float crawlWaitVar = 2.5f;
        [SerializeField, Range(10f, 200f)] private float crawlTurnSpeed = 60f;
        [SerializeField, Range(0f, 8f)] private float crawlRockDegrees = 1.4f;
        [SerializeField, Range(0.5f, 6f)] private float crawlRockSpeed = 2f;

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
        private Quaternion neckBaseRotation = Quaternion.identity;
        private float grazePhase;
        private float grazeDipCurrent;
        private float grazeAlert;
        private float hopClock;
        private float hopExcite;
        private float hopGroundY;
        private Quaternion hopFacing = Quaternion.identity;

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
            if (neckPivot != null) neckBaseRotation = neckPivot.localRotation;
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
            hopGroundY = transform.position.y;
            hopFacing = Quaternion.Euler(0f, transform.rotation.eulerAngles.y, 0f);
            // Flying/drifting modes are grounded by definition; ground modes verify via raycast.
            grounded = mode == M03CreatureMode.EtherFloat || mode == M03CreatureMode.FlutterOrbit;
        }

        private void BuildWaypoints()
        {
            bool groundMode = mode == M03CreatureMode.MeadowPatrol
                || mode == M03CreatureMode.HerdGraze
                || mode == M03CreatureMode.HopNest
                || mode == M03CreatureMode.SlowCrawl;
            if (!groundMode) return;
            float radius = mode == M03CreatureMode.MeadowPatrol ? wanderRadius
                : mode == M03CreatureMode.HerdGraze ? grazeWalkRadius
                : mode == M03CreatureMode.HopNest ? hopMoveRadius
                : crawlRadius;
            const int count = 8;
            waypoints = new Vector3[count];
            for (int i = 0; i < count; i++)
            {
                float angle = seed + i * Mathf.PI * 2f / count;
                float r = radius * (0.55f + 0.45f * Mathf.PerlinNoise(seed + i * 0.37f, seed * 0.11f));
                waypoints[i] = new Vector3(
                    anchorPosition.x + Mathf.Cos(angle) * r,
                    anchorPosition.y,
                    anchorPosition.z + Mathf.Sin(angle) * r);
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
                case M03CreatureMode.HerdGraze:
                    UpdateHerdGraze(t);
                    break;
                case M03CreatureMode.HopNest:
                    UpdateHopNest(t);
                    break;
                case M03CreatureMode.SlowCrawl:
                    UpdateSlowCrawl(t);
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

            UpdateGroundProbe(position);
            SnapToGround(position);

            if (body != null)
            {
                float breath = 1f + Mathf.Sin(t * breathSpeed * Mathf.PI * 2f) * breathAmplitude;
                body.localScale = new Vector3(bodyBaseScale.x, bodyBaseScale.y * breath, bodyBaseScale.z);
            }
        }

        /// <summary>
        /// MossDeer: cosine graze-dip cycles gate slow steps between graze spots; an
        /// approaching explorer raises the head and turns the deer to watch them.
        /// </summary>
        private void UpdateHerdGraze(float t)
        {
            Vector3 position = transform.position;
            float alertTarget = DistanceToPlayer < grazeAlertRadius ? 1f : 0f;
            grazeAlert = Mathf.MoveTowards(grazeAlert, alertTarget, 3f * Time.deltaTime);

            if (grazeAlert > 0.5f)
            {
                // Alert: raise the head and face the explorer; nibbling slows to a creep.
                if (player != null)
                {
                    Vector3 toPlayer = player.transform.position - position;
                    toPlayer.y = 0f;
                    if (toPlayer.sqrMagnitude > 0.0001f)
                        transform.rotation = Quaternion.RotateTowards(transform.rotation,
                            Quaternion.LookRotation(toPlayer.normalized, Vector3.up), 110f * Time.deltaTime);
                }
                grazePhase += Time.deltaTime * 0.35f;
            }
            else
            {
                grazePhase += Time.deltaTime / grazePeriod;
                float u = Mathf.Repeat(grazePhase, 1f);
                float dipTarget = grazeDipDegrees * (0.5f - 0.5f * Mathf.Cos(u * 6.2831855f));
                grazeDipCurrent = Mathf.MoveTowards(grazeDipCurrent, dipTarget, 45f * Time.deltaTime);
                bool headDown = grazeDipCurrent > grazeDipDegrees * 0.3f;
                if (!headDown)
                {
                    // Head raised: step to the next graze spot.
                    Vector3 target = waypoints.Length > 0 ? waypoints[waypointIndex] : anchorPosition;
                    Vector3 delta = target - position;
                    delta.y = 0f;
                    if (delta.sqrMagnitude < 0.16f)
                        waypointIndex = (waypointIndex + 1) % Mathf.Max(1, waypoints.Length);
                    else
                    {
                        Vector3 dir = delta.normalized;
                        position += dir * (grazeWalkSpeed * Time.deltaTime);
                        FaceDirection(Quaternion.LookRotation(dir, Vector3.up));
                    }
                }
            }

            // Alert eases the head above rest; calm returns to the graze dip cycle.
            float headAngle = Mathf.Lerp(grazeDipCurrent, -grazeAlertRaiseDegrees, grazeAlert);
            if (neckPivot != null)
                neckPivot.localRotation = neckBaseRotation * Quaternion.AngleAxis(headAngle, Vector3.right);

            UpdateGroundProbe(position);
            SnapToGround(position);

            if (body != null)
            {
                float breath = 1f + Mathf.Sin(t * breathSpeed * Mathf.PI * 2f) * breathAmplitude;
                body.localScale = new Vector3(bodyBaseScale.x, bodyBaseScale.y * breath, bodyBaseScale.z);
            }
        }

        /// <summary>
        /// Puffling: parabolic hop bobs with squash on landing and stretch mid-air;
        /// curiosity turns the puffling toward a nearby explorer. Excitement near the
        /// player raises hop height and frequency (both eased back to rest).
        /// </summary>
        private void UpdateHopNest(float t)
        {
            Vector3 position = transform.position;
            float exciteTarget = DistanceToPlayer < hopExciteRadius ? 1f : 0f;
            hopExcite = Mathf.MoveTowards(hopExcite, exciteTarget, 2f * Time.deltaTime);

            hopClock += Time.deltaTime / hopPeriod * (1f + hopExcite * (hopExciteFreqBoost - 1f));
            float u = Mathf.Repeat(hopClock, 1f);
            float height = hopHeight * (1f + hopExcite * (hopExciteHeightBoost - 1f));
            float hop = 4f * height * u * (1f - u);

            // Shuffle between nest spots only during the airborne window.
            if (u > 0.25f && u < 0.7f)
            {
                Vector3 target = waypoints.Length > 0 ? waypoints[waypointIndex] : anchorPosition;
                Vector3 delta = target - position;
                delta.y = 0f;
                if (delta.sqrMagnitude < 0.09f)
                    waypointIndex = (waypointIndex + 1) % Mathf.Max(1, waypoints.Length);
                else
                {
                    Vector3 dir = delta.normalized;
                    position += dir * (hopMoveSpeed * Time.deltaTime);
                    hopFacing = Quaternion.LookRotation(dir, Vector3.up);
                }
            }

            // Curious: watch a nearby explorer; otherwise face the shuffle direction.
            Quaternion desired = hopFacing;
            if (DistanceToPlayer < hopCuriousRadius && player != null)
            {
                Vector3 toPlayer = player.transform.position - position;
                toPlayer.y = 0f;
                if (toPlayer.sqrMagnitude > 0.0001f)
                    desired = Quaternion.LookRotation(toPlayer.normalized, Vector3.up);
            }
            transform.rotation = Quaternion.RotateTowards(transform.rotation, desired,
                hopCuriousTurnSpeed * Time.deltaTime);

            // Nose-up tilt while airborne (positive X pitches forward down, so negate).
            float pitch = -hopTiltDegrees * Mathf.Sin(u * Mathf.PI);
            Vector3 yaw = transform.rotation.eulerAngles;
            transform.rotation = Quaternion.Euler(pitch, yaw.y, 0f);

            UpdateGroundProbe(position);
            hopGroundY = Mathf.Lerp(hopGroundY, lastGroundPosition.y, 6f * Time.deltaTime);
            transform.position = new Vector3(position.x, hopGroundY + hop, position.z);
            grounded = grounded && Mathf.Abs(hopGroundY - lastGroundPosition.y) < 0.1f;

            // Squash & stretch on the core body; always returns to rest at cycle ends.
            if (body != null)
            {
                float squash = 0f;
                if (u < 0.18f) squash = -hopSquash * (1f - u / 0.18f);                       // landing compress
                else if (u > 0.3f && u < 0.7f) squash = hopStretch * Mathf.Sin((u - 0.3f) / 0.4f * Mathf.PI); // mid-air
                float sy = 1f + squash;
                float sxz = 1f - squash * 0.5f; // rough volume preservation
                body.localScale = new Vector3(bodyBaseScale.x * sxz, bodyBaseScale.y * sy, bodyBaseScale.z * sxz);
            }
        }

        /// <summary>
        /// MossbackTurtle: slow deliberate amble between waypoints with long rests and
        /// a subtle rocking roll while moving; breathing on the carapace.
        /// </summary>
        private void UpdateSlowCrawl(float t)
        {
            Vector3 position = transform.position;
            bool moving = false;
            if (waitTimer > 0f)
            {
                waitTimer -= Time.deltaTime;
            }
            else
            {
                Vector3 target = waypoints.Length > 0 ? waypoints[waypointIndex] : anchorPosition;
                Vector3 delta = target - position;
                delta.y = 0f;
                if (delta.sqrMagnitude < 0.16f)
                {
                    waypointIndex = (waypointIndex + 1) % Mathf.Max(1, waypoints.Length);
                    waitTimer = crawlWaitMin + Mathf.Abs(Mathf.Sin(seed + waypointIndex * 1.7f)) * crawlWaitVar;
                }
                else
                {
                    Vector3 dir = delta.normalized;
                    position += dir * (crawlSpeed * Time.deltaTime);
                    float desiredYaw = Quaternion.LookRotation(dir, Vector3.up).eulerAngles.y;
                    float yaw = Mathf.MoveTowardsAngle(transform.rotation.eulerAngles.y, desiredYaw,
                        crawlTurnSpeed * Time.deltaTime);
                    float rock = Mathf.Sin(t * crawlRockSpeed) * crawlRockDegrees;
                    transform.rotation = Quaternion.Euler(0f, yaw, rock);
                    moving = true;
                }
            }

            UpdateGroundProbe(position);
            SnapToGround(position);

            if (moving && body != null)
            {
                float breath = 1f + Mathf.Sin(t * breathSpeed * Mathf.PI * 2f) * breathAmplitude;
                body.localScale = new Vector3(bodyBaseScale.x, bodyBaseScale.y * breath, bodyBaseScale.z);
            }
        }

        /// <summary>Throttled (5 Hz) non-alloc ground probe; updates <see cref="lastGroundPosition"/>.
        /// Probes from just above the creature's own head — never from a fixed anchor height, which
        /// can strike overhangs above narrow gorges and "ground" the creature onto a ceiling.</summary>
        private void UpdateGroundProbe(Vector3 position)
        {
            groundTimer -= Time.deltaTime;
            if (groundTimer > 0f) return;
            groundTimer = 0.2f;
            Vector3 probe = new Vector3(position.x, transform.position.y + 1.0f, position.z);
            if (Physics.Raycast(probe, Vector3.down, out RaycastHit hit, 24f,
                    Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
            {
                lastGroundPosition = new Vector3(position.x, hit.point.y, position.z);
                grounded = true;
            }
        }

        /// <summary>Eases the walker down onto the last probed ground height, preserving the
        /// caller's horizontal position (walk/shy movement happens in the caller's local copy).</summary>
        private void SnapToGround(Vector3 position)
        {
            float y = Mathf.Lerp(transform.position.y, lastGroundPosition.y, 6f * Time.deltaTime);
            transform.position = new Vector3(position.x, y, position.z);
            grounded = grounded && Mathf.Abs(y - lastGroundPosition.y) < 0.1f;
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
