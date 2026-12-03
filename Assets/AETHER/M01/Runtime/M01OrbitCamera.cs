using UnityEngine;

namespace Aether.M01
{
    [RequireComponent(typeof(Camera))]
    public sealed class M01OrbitCamera : MonoBehaviour
    {
        [SerializeField] private M01PlayerController player;
        [SerializeField] private M01Input input;
        [SerializeField] private Vector3 focusOffset = new Vector3(0f, 1.4f, 0f);
        [SerializeField, Range(2f, 10f)] private float followDistance = 6f;
        [SerializeField] private Vector2 distanceLimits = new Vector2(2.5f, 9f);
        [SerializeField] private Vector2 pitchLimits = new Vector2(-20f, 70f);
        [SerializeField] private float mouseSensitivity = 0.12f;
        [SerializeField] private float scrollSensitivity = 0.012f;
        [SerializeField, Min(0.01f)] private float followSmoothTime = 0.08f;
        [SerializeField, Min(0.01f)] private float orbitSmoothTime = 0.035f;
        [SerializeField, Min(0.01f)] private float releaseSmoothTime = 0.18f;
        [SerializeField, Min(0.1f)] private float collisionRadius = 0.28f;
        [SerializeField] private LayerMask collisionMask = Physics.DefaultRaycastLayers;

        private Vector3 focus, focusVelocity;
        private float yaw, pitch = 22f, smoothYaw, smoothPitch;
        private float yawVelocity, pitchVelocity, distanceVelocity;
        private Camera view;
        public float ActualDistance { get; private set; }
        public float RequestedDistance => followDistance;
        /// <summary>Degrees per pointer count; the pause menu slider drives this at runtime.</summary>
        public float MouseSensitivity
        {
            get => mouseSensitivity;
            set => mouseSensitivity = Mathf.Clamp(value, 0.02f, 0.5f);
        }

        private void Awake() => view = GetComponent<Camera>();

        private void OnEnable()
        {
            if (player != null) player.Respawned += SnapToTarget;
        }

        private void Start()
        {
            if (player == null || input == null)
            {
                Debug.LogError("M01 camera requires its player and input references.", this);
                enabled = false;
                return;
            }
            SnapToTarget();
        }

        private void OnDisable()
        {
            if (player != null) player.Respawned -= SnapToTarget;
        }

        public void SnapToTarget()
        {
            if (player == null) return;
            focus = player.transform.position + focusOffset;
            focusVelocity = Vector3.zero;
            yaw = smoothYaw = player.transform.eulerAngles.y;
            pitch = smoothPitch = 22f;
            yawVelocity = pitchVelocity = distanceVelocity = 0f;
            ActualDistance = followDistance;
            PlaceCamera(0f);
        }

        private void LateUpdate()
        {
            float dt = Mathf.Min(Time.deltaTime, 0.1f);
            Vector2 look = input.Look;
            // Pointer delta is already a per-frame displacement: do not multiply by deltaTime.
            yaw += look.x * mouseSensitivity;
            pitch = Mathf.Clamp(pitch - look.y * mouseSensitivity, pitchLimits.x, pitchLimits.y);
            followDistance = Mathf.Clamp(followDistance - input.Zoom * scrollSensitivity,
                distanceLimits.x, distanceLimits.y);
            smoothYaw = Mathf.SmoothDampAngle(smoothYaw, yaw, ref yawVelocity,
                orbitSmoothTime, Mathf.Infinity, dt);
            smoothPitch = Mathf.SmoothDampAngle(smoothPitch, pitch, ref pitchVelocity,
                orbitSmoothTime, Mathf.Infinity, dt);
            Vector3 targetFocus = player.transform.position + focusOffset;
            focus = Vector3.SmoothDamp(focus, targetFocus, ref focusVelocity,
                followSmoothTime, Mathf.Infinity, dt);

            // A damped pivot must not trail through a wall while the player rounds a corner.
            Vector3 lag = focus - targetFocus;
            if (lag.sqrMagnitude > 0.0001f && Physics.SphereCast(targetFocus, collisionRadius,
                    lag.normalized, out RaycastHit pivotHit, lag.magnitude, collisionMask,
                    QueryTriggerInteraction.Ignore))
            {
                focus = targetFocus + lag.normalized * Mathf.Max(0f, pivotHit.distance - 0.04f);
                focusVelocity = Vector3.zero;
            }
            PlaceCamera(dt);
        }

        private void PlaceCamera(float dt)
        {
            Quaternion orbit = Quaternion.Euler(smoothPitch, smoothYaw, 0f);
            Vector3 backward = orbit * Vector3.back;
            // Protect the near plane at wide aspect ratios, not only the camera's centre ray.
            float nearHalfHeight = view.nearClipPlane * Mathf.Tan(view.fieldOfView * 0.5f * Mathf.Deg2Rad);
            float radius = Mathf.Max(collisionRadius,
                nearHalfHeight * Mathf.Sqrt(1f + view.aspect * view.aspect) + 0.02f);
            float allowedDistance = followDistance;
            if (Physics.SphereCast(focus, radius, backward, out RaycastHit hit,
                followDistance, collisionMask, QueryTriggerInteraction.Ignore))
                allowedDistance = Mathf.Max(0f, hit.distance - 0.06f);

            // Immediate inward correction prevents a smoothing frame inside geometry;
            // only the unobstructed outward recovery is damped.
            if (allowedDistance < ActualDistance || dt <= 0f)
            {
                ActualDistance = allowedDistance;
                distanceVelocity = 0f;
            }
            else
            {
                ActualDistance = Mathf.SmoothDamp(ActualDistance, allowedDistance,
                    ref distanceVelocity, releaseSmoothTime, Mathf.Infinity, dt);
            }
            transform.SetPositionAndRotation(focus + backward * ActualDistance, orbit);
        }
    }
}
