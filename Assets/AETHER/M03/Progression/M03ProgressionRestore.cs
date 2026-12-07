using Aether.M02;
using UnityEngine;

namespace Aether.M03
{
    /// <summary>
    /// CP13 load-time restore: replays saved landmark discoveries into M02Route, keeps the
    /// completion card from firing again once the shrine is awakened, and re-applies the
    /// shrine's awakened visuals plus a quiet recall chord. Shards and lore stones restore
    /// themselves from <see cref="M03SanctuarySave"/> in their own Start.
    /// </summary>
    public sealed class M03ProgressionRestore : MonoBehaviour
    {
        private void Start()
        {
            var route = FindFirstObjectByType<M02Route>();
            if (route != null)
            {
                if (M03SanctuarySave.CampDiscovered)
                    route.RestoreDiscovery(M03SanctuarySave.LabelForLandmark(M03SanctuarySave.LandmarkCamp));
                if (M03SanctuarySave.LookoutDiscovered)
                    route.RestoreDiscovery(M03SanctuarySave.LabelForLandmark(M03SanctuarySave.LandmarkLookout));
                if (M03SanctuarySave.GorgeDiscovered)
                    route.RestoreDiscovery(M03SanctuarySave.LabelForLandmark(M03SanctuarySave.LandmarkGorge));
                if (M03SanctuarySave.ShrineAwakened) route.RestoreDestinationReached();
            }

            if (!M03SanctuarySave.ShrineAwakened) return;
            ApplyAwakenedShrineVisuals();
            var audio = FindFirstObjectByType<M03AudioManager>();
            if (audio != null) audio.PlayShrineRecall();
        }

        private static void ApplyAwakenedShrineVisuals()
        {
            GameObject beacon = GameObject.Find("Shrine beacon");
            if (beacon == null) return;
            foreach (var renderer in beacon.GetComponentsInChildren<Renderer>(true))
            {
                Material material = renderer.material;
                if (material == null || !material.HasProperty("_EmissionColor")) continue;
                material.EnableKeyword("_EMISSION");
                material.SetColor("_EmissionColor", new Color(1f, 0.72f, 0.34f) * 2.6f);
            }
            foreach (var light in beacon.GetComponentsInChildren<Light>(true))
            {
                light.intensity *= 1.35f;
                light.range *= 1.15f;
            }
        }
    }
}
