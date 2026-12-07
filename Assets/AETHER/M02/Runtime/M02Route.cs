using System.Collections.Generic;
using Aether.M01;
using UnityEngine;

namespace Aether.M02
{
    /// <summary>
    /// M02 objective overlay: destination (shrine beacon) plus optional discoveries
    /// (camp, lookout, gorge passage). Discovery triggers are children of
    /// <see cref="discoveryRoot"/> named "DISCOVERY::<label>" with a BoxCollider trigger.
    /// </summary>
    public sealed class M02Route : MonoBehaviour
    {
        [SerializeField] private M01PlayerController player;
        [SerializeField] private M01Input input;
        [SerializeField] private M01OrbitCamera orbitCamera;
        [SerializeField] private BoxCollider destination;
        [SerializeField] private Transform discoveryRoot;
        [SerializeField] private string sceneTitle = "AETHER  /  M02 — Sunset Isle";
        [SerializeField, TextArea] private string routeInstruction = "Follow the gold markers across the rope bridge to the ancient shrine.";
        private readonly List<string> pendingDiscoveries = new List<string>();
        private readonly List<string> discoveredLabels = new List<string>();
        private GUIStyle titleStyle, bodyStyle, statusStyle;
        [SerializeField] private bool legacyDebugOverlay;
        public bool ReachedDestination { get; private set; }
        public IReadOnlyList<string> PendingDiscoveries => pendingDiscoveries;
        /// <summary>CP06: labels already unlocked this run, in unlock order.</summary>
        public IReadOnlyList<string> DiscoveredLabels => discoveredLabels;
        public int TotalDiscoveries { get; private set; }
        public int DiscoveredCount => TotalDiscoveries - pendingDiscoveries.Count;
        /// <summary>CP06: fired once per discovery, with the discovery label.</summary>
        public event System.Action<string> OnDiscoveryUnlocked;
        /// <summary>CP06: fired once when the destination trigger first completes.</summary>
        public event System.Action OnDestinationReached;
        /// <summary>CP06: fired after each discovery with (found, total).</summary>
        public event System.Action<int, int> OnProgressChanged;

        private void OnEnable()
        {
            if (player != null) player.Respawned += ResetRoute;
            pendingDiscoveries.Clear();
            discoveredLabels.Clear();
            if (discoveryRoot == null)
            {
                TotalDiscoveries = 0;
                return;
            }
            foreach (Transform child in discoveryRoot)
            {
                int split = child.name.IndexOf("::");
                if (split > 0) pendingDiscoveries.Add(child.name.Substring(split + 2));
            }
            TotalDiscoveries = pendingDiscoveries.Count;
        }

        private void OnDisable()
        {
            if (player != null) player.Respawned -= ResetRoute;
        }

        private void ResetRoute() => ReachedDestination = false;

        /// <summary>CP13: replay a saved discovery without firing the unlock stinger again.</summary>
        public void RestoreDiscovery(string label)
        {
            if (string.IsNullOrEmpty(label)) return;
            if (!pendingDiscoveries.Remove(label)) return;
            if (!discoveredLabels.Contains(label)) discoveredLabels.Add(label);
            OnProgressChanged?.Invoke(DiscoveredCount, TotalDiscoveries);
        }

        /// <summary>CP13: keep a loaded save from re-triggering the shrine completion card.</summary>
        public void RestoreDestinationReached() => ReachedDestination = true;

        /// <summary>CP14: world bounds of the shrine destination trigger, for probe teleports.</summary>
        public Bounds DestinationBounds => destination != null ? destination.bounds : new Bounds(Vector3.zero, Vector3.zero);

        /// <summary>CP14: parent of the "DISCOVERY::&lt;label&gt;" trigger objects.</summary>
        public Transform DiscoveryRoot => discoveryRoot;

        private void LateUpdate()
        {
            if (player == null) return;
            if (!ReachedDestination && destination != null && player.Grounded
                && destination.bounds.Contains(player.transform.position + Vector3.up * 0.5f))
            {
                ReachedDestination = true;
                Debug.Log($"M02 destination reached at {player.transform.position:F2}.", this);
                OnDestinationReached?.Invoke();
            }

            if (discoveryRoot == null || pendingDiscoveries.Count == 0) return;
            Vector3 chest = player.transform.position + Vector3.up * 0.5f;
            for (int i = pendingDiscoveries.Count - 1; i >= 0; i--)
            {
                Transform child = discoveryRoot.Find("DISCOVERY::" + pendingDiscoveries[i]);
                if (child == null) continue;
                var box = child.GetComponent<BoxCollider>();
                if (box == null || !box.bounds.Contains(chest)) continue;
                string label = pendingDiscoveries[i];
                pendingDiscoveries.RemoveAt(i);
                discoveredLabels.Add(label);
                Debug.Log($"M02 discovery: {label}", this);
                OnDiscoveryUnlocked?.Invoke(label);
                OnProgressChanged?.Invoke(DiscoveredCount, TotalDiscoveries);
            }
        }

        private void OnGUI()
        {
            // CP06: the stylized M03ExplorationHUD replaces this overlay; keep it as opt-in debug.
            if (!legacyDebugOverlay) return;
            if (player == null || input == null || orbitCamera == null) return;
            if (titleStyle == null)
            {
                titleStyle = new GUIStyle(GUI.skin.label) { fontSize = 21, fontStyle = FontStyle.Bold };
                titleStyle.normal.textColor = new Color(1f, 0.84f, 0.45f);
                bodyStyle = new GUIStyle(GUI.skin.label) { fontSize = 15, wordWrap = true };
                bodyStyle.normal.textColor = Color.white;
                statusStyle = new GUIStyle(bodyStyle) { fontSize = 13 };
            }

            float scale = Mathf.Min(Mathf.Clamp(Screen.height / 800f, 0.6f, 1.5f), Screen.width / 470f);
            const float contentWidth = 400f;
            string instruction = ReachedDestination
                ? "The shrine beacon is lit!  Explore the side paths, or R to walk again."
                : routeInstruction;
            string discoveries = DiscoveriesText();
            const string controls = "WASD  Move    Shift  Run    Space  Jump\nMouse  Orbit    Wheel  Zoom    R  Reset\nEsc  Release cursor    Click  Resume controls";
            float contentHeight = titleStyle.CalcHeight(new GUIContent(sceneTitle), contentWidth)
                + bodyStyle.CalcHeight(new GUIContent(instruction), contentWidth)
                + bodyStyle.CalcHeight(new GUIContent(discoveries), contentWidth)
                + bodyStyle.CalcHeight(new GUIContent(controls), contentWidth) + 34f;
            Matrix4x4 oldMatrix = GUI.matrix;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1f));
            Color oldColor = GUI.color;
            GUI.color = new Color(0.035f, 0.07f, 0.1f, 0.9f);
            GUI.DrawTexture(new Rect(16, 16, 430, contentHeight + 20f), Texture2D.whiteTexture);
            GUI.color = oldColor;
            GUILayout.BeginArea(new Rect(30, 26, contentWidth, contentHeight));
            GUILayout.Label(sceneTitle, titleStyle);
            GUILayout.Label(instruction, bodyStyle);
            GUILayout.Space(6);
            GUILayout.Label(discoveries, bodyStyle);
            GUILayout.Space(4);
            GUILayout.Label(controls, bodyStyle);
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

        private string DiscoveriesText()
        {
            if (pendingDiscoveries.Count == 0) return "All discoveries found!  Camp · Lookout · Gorge";
            var names = new List<string>(pendingDiscoveries);
            for (int i = 0; i < names.Count; i++)
                names[i] = names[i].Split(' ')[0];
            return $"Optional: find the " + string.Join(", ", names)
                + $"  ({3 - pendingDiscoveries.Count}/3)";
        }
    }
}
