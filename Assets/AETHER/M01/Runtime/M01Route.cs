using UnityEngine;

namespace Aether.M01
{
    /// <summary>Small, scene-local objective and controls overlay. No save system or progression.</summary>
    public sealed class M01Route : MonoBehaviour
    {
        [SerializeField] private M01PlayerController player;
        [SerializeField] private M01Input input;
        [SerializeField] private M01OrbitCamera orbitCamera;
        [SerializeField] private BoxCollider destination;
        private GUIStyle titleStyle, bodyStyle, statusStyle;
        public bool ReachedDestination { get; private set; }

        private void OnEnable()
        {
            if (player != null) player.Respawned += ResetRoute;
        }

        private void OnDisable()
        {
            if (player != null) player.Respawned -= ResetRoute;
        }

        private void ResetRoute() => ReachedDestination = false;

        private void LateUpdate()
        {
            if (!ReachedDestination && player != null && destination != null && player.Grounded
                && destination.bounds.Contains(player.transform.position + Vector3.up * 0.5f))
            {
                ReachedDestination = true;
                Debug.Log($"M01 destination reached at {player.transform.position:F2}.", this);
            }
        }

        private void OnGUI()
        {
            if (player == null || input == null || orbitCamera == null) return;
            if (titleStyle == null)
            {
                titleStyle = new GUIStyle(GUI.skin.label) { fontSize = 21, fontStyle = FontStyle.Bold };
                titleStyle.normal.textColor = new Color(1f, 0.84f, 0.45f);
                bodyStyle = new GUIStyle(GUI.skin.label) { fontSize = 15, wordWrap = true };
                bodyStyle.normal.textColor = Color.white;
                statusStyle = new GUIStyle(bodyStyle) { fontSize = 13 };
            }

            float scale = Mathf.Clamp(Screen.height / 800f, 0.6f, 1.5f);
            Matrix4x4 oldMatrix = GUI.matrix;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1f));
            Color oldColor = GUI.color;
            GUI.color = new Color(0.035f, 0.07f, 0.1f, 0.9f);
            GUI.DrawTexture(new Rect(16, 16, 425, 157), Texture2D.whiteTexture);
            GUI.color = oldColor;
            GUILayout.BeginArea(new Rect(30, 26, 395, 145));
            GUILayout.Label("AETHER  /  M01", titleStyle);
            GUILayout.Label(ReachedDestination ? "Destination reached!  R to try the route again."
                : "Follow the gold stones. Jump up to the beacon.", bodyStyle);
            GUILayout.Space(7);
            GUILayout.Label("WASD  Move    Shift  Run    Space  Jump\nMouse  Orbit    Wheel  Zoom    R  Reset\nEsc  Release cursor    Click  Resume controls", bodyStyle);
            GUILayout.EndArea();

            float height = Screen.height / scale;
            if (!input.GameplayActive)
                GUI.Label(new Rect(30, height - 78, 600, 28), "Click the Game view to capture the mouse and explore.", bodyStyle);
            Vector3 p = player.transform.position;
            GUI.Label(new Rect(30, height - 46, 900, 28),
                $"{(player.Grounded ? "Grounded" : "Airborne")}   |   Speed {player.HorizontalSpeed:F1} m/s   |   " +
                $"Camera {orbitCamera.ActualDistance:F1}/{orbitCamera.RequestedDistance:F1} m   |   " +
                $"Position {p.x:F1}, {p.y:F1}, {p.z:F1}", statusStyle);
            GUI.matrix = oldMatrix;
        }
    }
}
