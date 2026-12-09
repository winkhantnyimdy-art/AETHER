using Aether.M03;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Aether.M01
{
    /// <summary>Owns a private copy of the existing Player map; never changes project-wide actions.</summary>
    [DefaultExecutionOrder(-100)]
    public sealed class M01Input : MonoBehaviour
    {
        [SerializeField] private InputActionAsset sourceActions;
        private InputActionMap playerMap;
        private InputAction move, look, jump, sprint;
        private InputAction releaseCursor, captureCursor, reset, zoom;

        public bool GameplayActive => !SuppressGameplay && (ForceGameplayActive
            || (Application.isFocused && Cursor.lockState == CursorLockMode.Locked));
        /// <summary>CP18 Photo Mode owns the camera and keyboard; gameplay input is muted.</summary>
        public bool SuppressGameplay { get; set; }
        /// <summary>CP16 showcase capture only: an offline render runs windowed and may lose OS
        /// focus while frames are written, which must not freeze the player. Never set in play.</summary>
        public static bool ForceGameplayActive { get; set; }
        /// <summary>
        /// False while a full-screen overlay (title, pause, completion) owns the pointer; auto
        /// capture on click is then suppressed so a UI click cannot re-lock the cursor behind it.
        /// </summary>
        public bool AllowAutoCapture { get; set; } = true;
        public bool CursorCaptured => Cursor.lockState == CursorLockMode.Locked;
        public Vector2 Move => GameplayActive ? move.ReadValue<Vector2>() : Vector2.zero;
        public Vector2 Look => GameplayActive ? look.ReadValue<Vector2>() : Vector2.zero;
        public bool JumpPressed => GameplayActive && jump.WasPressedThisFrame();
        public bool Running => GameplayActive && sprint.IsPressed();
        public bool ResetPressed => GameplayActive && reset.WasPressedThisFrame();
        public float Zoom => GameplayActive ? zoom.ReadValue<Vector2>().y : 0f;

        private void Awake()
        {
            if (sourceActions == null)
            {
                Debug.LogError("M01 requires the existing InputSystem_Actions asset.", this);
                enabled = false;
                return;
            }

            playerMap = sourceActions.FindActionMap("Player", true).Clone();
            playerMap.bindingMask = InputBinding.MaskByGroup("Keyboard&Mouse");
            move = playerMap.FindAction("Move", true);
            look = playerMap.FindAction("Look", true);
            jump = playerMap.FindAction("Jump", true);
            sprint = playerMap.FindAction("Sprint", true);
            releaseCursor = new InputAction("Release cursor", InputActionType.Button, "<Keyboard>/escape");
            captureCursor = new InputAction("Capture cursor", InputActionType.Button, "<Mouse>/leftButton");
            reset = new InputAction("Restart route", InputActionType.Button, "<Keyboard>/r");
            zoom = new InputAction("Camera distance", InputActionType.Value, "<Mouse>/scroll");
        }

        private void OnEnable()
        {
            if (playerMap == null) return;
            playerMap.Enable();
            releaseCursor.Enable();
            captureCursor.Enable();
            reset.Enable();
            zoom.Enable();
            SetCursor(true);
        }

        private void Update()
        {
            // CP18: Photo Mode already consumed this frame's P/Esc; never release the cursor.
            if (M03PhotoMode.InputConsumedThisFrame == Time.frameCount) return;
            if (!AllowAutoCapture)
            {
                if (Cursor.lockState == CursorLockMode.Locked) SetCursor(false);
                return;
            }
            // CP13: Esc dismisses an open inscription card; it must not also release the
            // cursor, or reading a stone would drop the player out of gameplay. The closed-frame
            // check covers the frame where the HUD already consumed the press.
            if (releaseCursor.WasPressedThisFrame() && !M03ExplorationHUD.AnyLoreOpen
                && M03ExplorationHUD.LoreClosedFrame != Time.frameCount) SetCursor(false);
            else if (Application.isFocused && captureCursor.WasPressedThisFrame()) SetCursor(true);
        }

        private void OnApplicationFocus(bool focused)
        {
            // Never recapture automatically when the user returns from another window.
            if (!focused) SetCursor(false);
        }

        private static void SetCursor(bool captured)
        {
            Cursor.lockState = captured ? CursorLockMode.Locked : CursorLockMode.None;
            Cursor.visible = !captured;
        }

        private void OnDisable()
        {
            playerMap?.Disable();
            releaseCursor?.Disable();
            captureCursor?.Disable();
            reset?.Disable();
            zoom?.Disable();
            SetCursor(false);
        }

        private void OnDestroy()
        {
            playerMap?.Dispose();
            releaseCursor?.Dispose();
            captureCursor?.Dispose();
            reset?.Dispose();
            zoom?.Dispose();
        }
    }
}
