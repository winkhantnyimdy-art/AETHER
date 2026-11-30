using System;
using UnityEngine;

namespace Aether.M01
{
    [RequireComponent(typeof(CharacterController), typeof(M01Input))]
    public sealed class M01PlayerController : MonoBehaviour
    {
        [Header("Scene references")]
        [SerializeField] private Transform movementCamera;
        [SerializeField] private Transform spawnPoint;
        [Header("Locomotion (metres / seconds)")]
        [SerializeField, Min(0.1f)] private float walkSpeed = 4.2f;
        [SerializeField, Min(0.1f)] private float runSpeed = 7f;
        [SerializeField, Min(0.1f)] private float acceleration = 30f;
        [SerializeField, Min(0.1f)] private float deceleration = 38f;
        [SerializeField, Min(0.1f)] private float airAcceleration = 16f;
        [SerializeField, Min(0.01f)] private float rotationSmoothTime = 0.09f;
        [Header("Jump and ground")]
        [SerializeField, Min(0.1f)] private float jumpHeight = 1.7f;
        [SerializeField] private float gravity = -24f;
        [SerializeField, Min(0f)] private float coyoteTime = 0.1f;
        [SerializeField, Min(0f)] private float jumpBuffer = 0.12f;
        [SerializeField] private LayerMask groundMask = Physics.DefaultRaycastLayers;
        [SerializeField] private float fallResetHeight = -12f;

        private CharacterController controller;
        private M01Input input;
        private Vector3 horizontalVelocity;
        private float verticalVelocity, rotationVelocity, originalStepOffset;
        private float lastGrounded = float.NegativeInfinity;
        private float lastJumpPressed = float.NegativeInfinity;
        private Vector3 initialPosition;
        private Quaternion initialRotation;

        public bool Grounded { get; private set; }
        public float HorizontalSpeed { get; private set; }
        public float VerticalSpeed => verticalVelocity;
        public event Action Respawned;

        private void Awake()
        {
            controller = GetComponent<CharacterController>();
            input = GetComponent<M01Input>();
            originalStepOffset = controller.stepOffset;
            initialPosition = transform.position;
            initialRotation = transform.rotation;
            if (movementCamera == null)
            {
                Debug.LogError("M01 player is missing its movement camera.", this);
                enabled = false;
            }
        }

        private void Update()
        {
            if (input.ResetPressed || transform.position.y < fallResetHeight)
            {
                Respawn();
                return;
            }

            if (input.JumpPressed) lastJumpPressed = Time.time;
            Vector2 intent = Vector2.ClampMagnitude(input.Move, 1f);
            Vector3 forward = Vector3.ProjectOnPlane(movementCamera.forward, Vector3.up).normalized;
            Vector3 right = Vector3.Cross(Vector3.up, forward);
            Vector3 direction = forward * intent.y + right * intent.x;
            Vector3 desiredVelocity = direction * (input.Running ? runSpeed : walkSpeed);
            float frameTime = Mathf.Min(Time.deltaTime, 0.1f);
            // CharacterController is kinematic, not a Rigidbody. Small Move substeps keep
            // contact/jump behavior consistent at 30/60/120 Hz and bound long-frame motion.
            int steps = Mathf.Max(1, Mathf.CeilToInt(frameTime / (1f / 60f)));
            float dt = frameTime / steps;
            Vector3 before = transform.position;
            for (int i = 0; i < steps; i++) Simulate(desiredVelocity, dt);
            Vector3 actual = transform.position - before;
            actual.y = 0f;
            HorizontalSpeed = frameTime > 0f ? actual.magnitude / frameTime : 0f;

            if (direction.sqrMagnitude > 0.001f)
            {
                float targetYaw = Mathf.Atan2(direction.x, direction.z) * Mathf.Rad2Deg;
                float yaw = Mathf.SmoothDampAngle(transform.eulerAngles.y, targetYaw,
                    ref rotationVelocity, rotationSmoothTime, Mathf.Infinity, frameTime);
                transform.rotation = Quaternion.Euler(0f, yaw, 0f);
            }
        }

        private void Simulate(Vector3 desiredVelocity, float dt)
        {
            Grounded = verticalVelocity <= 0f && (controller.isGrounded || ProbeGround());
            if (Grounded)
            {
                lastGrounded = Time.time;
                verticalVelocity = -2f;
            }

            if (Time.time - lastJumpPressed <= jumpBuffer && Time.time - lastGrounded <= coyoteTime)
            {
                verticalVelocity = Mathf.Sqrt(-2f * gravity * jumpHeight);
                lastJumpPressed = lastGrounded = float.NegativeInfinity;
                Grounded = false;
            }

            controller.stepOffset = Grounded ? originalStepOffset : 0f;
            float rate = Grounded
                ? (desiredVelocity.sqrMagnitude > 0.001f ? acceleration : deceleration)
                : airAcceleration;
            horizontalVelocity = Vector3.MoveTowards(horizontalVelocity, desiredVelocity, rate * dt);
            float dy = verticalVelocity * dt + 0.5f * gravity * dt * dt;
            verticalVelocity = Mathf.Max(verticalVelocity + gravity * dt, -40f);
            CollisionFlags hit = controller.Move(horizontalVelocity * dt + Vector3.up * dy);
            if ((hit & CollisionFlags.Above) != 0 && verticalVelocity > 0f) verticalVelocity = 0f;
            if ((hit & CollisionFlags.Below) != 0 && verticalVelocity <= 0f)
            {
                Grounded = true;
                verticalVelocity = -2f;
            }
        }

        private bool ProbeGround()
        {
            // Player is on the built-in Ignore Raycast layer; triggers never count as ground.
            Vector3 origin = transform.position + controller.center
                + Vector3.down * (controller.height * 0.5f - controller.radius) + Vector3.up * 0.08f;
            return Physics.SphereCast(origin, controller.radius * 0.9f, Vector3.down,
                out RaycastHit hit, 0.18f, groundMask, QueryTriggerInteraction.Ignore)
                && Vector3.Angle(hit.normal, Vector3.up) <= controller.slopeLimit;
        }

        public void Respawn()
        {
            controller.enabled = false;
            transform.SetPositionAndRotation(spawnPoint != null ? spawnPoint.position : initialPosition,
                spawnPoint != null ? spawnPoint.rotation : initialRotation);
            controller.enabled = true;
            horizontalVelocity = Vector3.zero;
            verticalVelocity = rotationVelocity = HorizontalSpeed = 0f;
            lastJumpPressed = lastGrounded = float.NegativeInfinity;
            Grounded = false;
            Respawned?.Invoke();
        }
    }
}
