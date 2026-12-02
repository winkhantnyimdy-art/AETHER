using Aether.M01;
using UnityEngine;

namespace Aether.M03
{
    /// <summary>Runtime bridge between the M01/M02 player controller and the CP05
    /// Young Explorer Animator. Reads controller state every frame and writes the
    /// animator parameters defined by the CP05-08 handoff. Root motion is never
    /// applied: M01PlayerController owns the transform via CharacterController.Move,
    /// so the visual rig only plays in-place clips under it.</summary>
    [RequireComponent(typeof(Animator))]
    public sealed class M03ExplorerAnimator : MonoBehaviour
    {
        [SerializeField] private M01PlayerController player;
        [SerializeField, Min(0.005f)] private float speedDampTime = 0.08f;

        private static readonly int SpeedId = Animator.StringToHash("Speed");
        private static readonly int VerticalSpeedId = Animator.StringToHash("VerticalSpeed");
        private static readonly int IsGroundedId = Animator.StringToHash("IsGrounded");
        private static readonly int JumpId = Animator.StringToHash("Jump");
        private static readonly int RespawnId = Animator.StringToHash("Respawn");

        private Animator animator;
        private bool wasGrounded;

        public M01PlayerController Player { get => player; set => player = value; }

        private void Awake()
        {
            animator = GetComponent<Animator>();
            animator.applyRootMotion = false; // scripted movement owns the transform
            wasGrounded = player != null && player.Grounded;
        }

        private void OnEnable()
        {
            if (player != null) player.Respawned += OnRespawned;
        }

        private void OnDisable()
        {
            if (player != null) player.Respawned -= OnRespawned;
        }

        private void Update()
        {
            if (animator == null || player == null) return;
            animator.SetFloat(SpeedId, player.HorizontalSpeed, speedDampTime, Time.deltaTime);
            animator.SetFloat(VerticalSpeedId, player.VerticalSpeed);
            bool grounded = player.Grounded;
            animator.SetBool(IsGroundedId, grounded);
            // Edge-triggered jump: only on the frame the character leaves the ground
            // with upward velocity, so coyote-time falls never fire the Jump trigger.
            if (wasGrounded && !grounded && player.VerticalSpeed > 0f) animator.SetTrigger(JumpId);
            wasGrounded = grounded;
        }

        private void OnRespawned()
        {
            if (animator == null) return;
            animator.SetTrigger(RespawnId);
            wasGrounded = true; // respawn places the controller on the ground
        }

        /// <summary>Probe/diagnostic helper: current animator state and live parameters.</summary>
        public string DescribeState()
        {
            if (animator == null || !animator.isActiveAndEnabled) return "animator=inactive";
            var info = animator.GetCurrentAnimatorStateInfo(0);
            string next = animator.IsInTransition(0) ? "->" + StateName(animator.GetNextAnimatorStateInfo(0).shortNameHash) : "";
            string state = StateName(info.shortNameHash) + next;
            float speed = animator.GetFloat(SpeedId);
            bool grounded = animator.GetBool(IsGroundedId);
            return $"state={state} speed={speed:F2} grounded={grounded} rootMotion={animator.applyRootMotion}";
        }

        private static string StateName(int hash)
        {
            foreach (var (name, stateHash) in StateNames) if (stateHash == hash) return name;
            return "0x" + hash.ToString("X");
        }

        private static readonly (string Name, int Hash)[] StateNames =
        {
            ("Locomotion", Animator.StringToHash("Locomotion")),
            ("YE_Idle", Animator.StringToHash("YE_Idle")),
            ("YE_Walk", Animator.StringToHash("YE_Walk")),
            ("YE_Run", Animator.StringToHash("YE_Run")),
            ("YE_Jump_Start", Animator.StringToHash("YE_Jump_Start")),
            ("YE_Jump_Airborne", Animator.StringToHash("YE_Jump_Airborne")),
            ("YE_Fall_Loop", Animator.StringToHash("YE_Fall_Loop")),
            ("YE_Jump_Land", Animator.StringToHash("YE_Jump_Land")),
        };
    }
}
