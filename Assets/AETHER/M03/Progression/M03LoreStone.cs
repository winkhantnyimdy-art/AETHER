using Aether.M01;
using UnityEngine;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

namespace Aether.M03
{
    /// <summary>
    /// CP13 Ancient Lore Stone: standing inside the 2.4 m trigger shows the "[E] Read
    /// Inscription" HUD prompt. Pressing E opens a translucent inscription card; E, Esc or
    /// walking away dismisses it. Reading is persisted, so a visited inscription is marked.
    /// </summary>
    public sealed class M03LoreStone : MonoBehaviour
    {
        [SerializeField] private int loreId = -1;
        [SerializeField, TextArea] private string inscriptionTitle = "Inscription";
        [SerializeField, TextArea] private string inscriptionBody = "";
        [SerializeField, Min(0.1f)] private float interactionRadius = 2.4f;

        private M01PlayerController player;
        private M03ExplorationHUD hud;
        private bool inside;
        private bool wasOutside = true;
        private bool read;
        private bool openedByThisStone;
        private bool eHeld;

        public int LoreId => loreId;
        public string InscriptionTitle => inscriptionTitle;
        public bool HasBeenRead => read;
        public Vector3 WorldPosition => transform.position;

        private void Start()
        {
            player = FindFirstObjectByType<M01PlayerController>();
            hud = FindFirstObjectByType<M03ExplorationHUD>();
            read = M03SanctuarySave.IsLoreRead(loreId);
            wasOutside = true;
        }

        private void Update()
        {
            if (player == null)
            {
                player = FindFirstObjectByType<M01PlayerController>();
                if (player == null) return;
            }
            if (hud == null)
            {
                hud = FindFirstObjectByType<M03ExplorationHUD>();
                if (hud == null) return;
            }

            Vector3 chest = player.transform.position + Vector3.up * 0.6f;
            float sqrDistance = (chest - transform.position).sqrMagnitude;
            inside = sqrDistance <= interactionRadius * interactionRadius;

            if (inside && wasOutside)
            {
                hud.ShowLorePrompt(true, read);
                openedByThisStone = false;
            }
            else if (!inside && !wasOutside)
            {
                hud.ShowLorePrompt(false, read);
                if (openedByThisStone && hud.LoreOpen) hud.CloseLore();
                openedByThisStone = false;
            }
            wasOutside = !inside;

            bool ePressed = ReadEPressed();
            if (!inside || !ePressed) return;
            if (hud.LoreOpen)
            {
                hud.CloseLore();
                openedByThisStone = false;
            }
            else
            {
                hud.OpenLore(inscriptionTitle, inscriptionBody);
                openedByThisStone = true;
                if (!read)
                {
                    read = true;
                    M03SanctuarySave.MarkLoreRead(loreId);
                    hud.RefreshLorePrompt(read);
                }
            }
        }

        private void OnDisable()
        {
            if (hud != null && !wasOutside) hud.ShowLorePrompt(false, read);
            if (hud != null && openedByThisStone && hud.LoreOpen) hud.CloseLore();
            wasOutside = true;
            openedByThisStone = false;
        }

        private bool ReadEPressed()
        {
#if ENABLE_INPUT_SYSTEM
            Keyboard keyboard = Keyboard.current;
            bool now = keyboard != null && keyboard.eKey.isPressed;
#elif ENABLE_LEGACY_INPUT_MANAGER
            bool now = Input.GetKey(KeyCode.E);
#else
            bool now = false;
#endif
            bool pressed = now && !eHeld;
            eHeld = now;
            return pressed;
        }
    }
}
