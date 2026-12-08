using System;
using System.Collections.Generic;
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
        [SerializeField] private Vector2 distanceLimits = new Vector2(1.2f, 9f);
        [SerializeField] private Vector2 pitchLimits = new Vector2(-20f, 70f);
        [SerializeField] private float mouseSensitivity = 0.12f;
        [SerializeField] private float scrollSensitivity = 0.012f;
        [SerializeField, Min(0.01f)] private float followSmoothTime = 0.08f;
        [SerializeField, Min(0.01f)] private float orbitSmoothTime = 0.035f;
        [SerializeField, Min(0.01f)] private float releaseSmoothTime = 0.18f;
        [SerializeField, Min(0.1f)] private float collisionRadius = 0.28f;
        [SerializeField] private LayerMask collisionMask = Physics.DefaultRaycastLayers;

        [Header("Near-camera foliage occlusion")]
        [SerializeField] private bool foliageOcclusion = true;
        [Tooltip("Hide decorative leaf/bush renderers whose bounds come within this radius of the camera.")]
        [SerializeField, Min(0.1f)] private float foliageHideDistance = 1.35f;
        [Tooltip("Reveal them again once the camera pulls beyond this radius (hysteresis).")]
        [SerializeField, Min(0.1f)] private float foliageRestoreDistance = 1.75f;
        [Tooltip("Delay before a culled renderer is re-enabled, to avoid popping at the threshold.")]
        [SerializeField, Min(0f)] private float foliageRestoreDelay = 0.15f;
        [Tooltip("Distance checks run at this cadence; the hot loop allocates nothing.")]
        [SerializeField, Min(0.01f)] private float foliageCheckInterval = 0.05f;
        [Tooltip("Near plane is clamped to at most this value so close-up framing never clips props.")]
        [SerializeField, Range(0.01f, 0.2f)] private float nearClipCeiling = 0.05f;
        [Tooltip("Hide radius smoothly expands to this value at the closest orbit distance so dense grass at the lens is culled.")]
        [SerializeField, Min(0.1f)] private float foliageCloseUpHideDistance = 1.85f;
        [Tooltip("Orbit distance at or beyond which the normal hide radius applies.")]
        [SerializeField, Min(0.2f)] private float foliageCloseUpRange = 2.0f;

        private Vector3 focus, focusVelocity;
        private float yaw, pitch = 22f, smoothYaw, smoothPitch;
        private float yawVelocity, pitchVelocity, distanceVelocity;
        private Camera view;

        // Cached once on Start; the per-frame pass only reads these arrays and never allocates.
        private Renderer[] foliage;
        private Bounds[] foliageBounds;
        private bool[] foliageWasEnabled;
        private bool[] foliageHidden;
        private float[] foliageRestoreAt;
        private float foliageTimer;
        private float foliageCloseUpBlend;
        private float foliageCloseUpVelocity;

        // Decorative clutter layer assigned by the CP12 scene optimizer. Camera.layerCullDistances
        // is not serialized with the scene, so it is applied on every load here instead.
        private const int SmallClutterLayer = 6;
        private const float SmallClutterCullDistance = 48f;

        public float ActualDistance { get; private set; }
        public float RequestedDistance => followDistance;
        /// <summary>Set the orbit distance as if the player had scrolled there (probe hook).</summary>
        public void SetOrbitDistance(float value) =>
            followDistance = Mathf.Clamp(value, distanceLimits.x, distanceLimits.y);
        /// <summary>CP16 showcase hook: aim the orbit (degrees) without synthesising pointer
        /// deltas. The existing smoothing in LateUpdate still eases the move.</summary>
        public void SetOrbitAngles(float yawDegrees, float pitchDegrees)
        {
            yaw = yawDegrees;
            pitch = Mathf.Clamp(pitchDegrees, pitchLimits.x, pitchLimits.y);
        }
        /// <summary>Target orbit yaw in degrees (smoothing not applied).</summary>
        public float OrbitYaw => yaw;
        /// <summary>Target orbit pitch in degrees (smoothing not applied).</summary>
        public float OrbitPitch => pitch;
        /// <summary>Cached decorative foliage/shrub renderers eligible for near-camera culling.</summary>
        public int FoliageCandidateCount => foliage != null ? foliage.Length : 0;
        /// <summary>Renderers currently hidden by the near-camera occlusion guard.</summary>
        public int FoliageHiddenCount { get; private set; }
        /// <summary>Hide radius in effect this check; expands at the closest orbit distance.</summary>
        public float FoliageHideRadius { get; private set; } = 1.35f;
        /// <summary>Degrees per pointer count; the pause menu slider drives this at runtime.</summary>
        public float MouseSensitivity
        {
            get => mouseSensitivity;
            set => mouseSensitivity = Mathf.Clamp(value, 0.02f, 0.5f);
        }

        private void Awake()
        {
            view = GetComponent<Camera>();
            if (view != null)
            {
                // A close-up camera can nose into a bush/rock; a small near plane keeps the
                // first geometry from being sliced by the frustum. Never raise it, only cap it.
                float near = view.nearClipPlane > 0f ? view.nearClipPlane : nearClipCeiling;
                view.nearClipPlane = Mathf.Min(near, nearClipCeiling);

                // Distance-cull the decorative clutter layer; the scene optimizer puts those props
                // on layer 6 and this keeps them from drawing past 48 m (they are sub-4 m props).
                float[] layerCulls = view.layerCullDistances;
                if (layerCulls == null || layerCulls.Length < 32) layerCulls = new float[32];
                if (!Mathf.Approximately(layerCulls[SmallClutterLayer], SmallClutterCullDistance))
                {
                    layerCulls[SmallClutterLayer] = SmallClutterCullDistance;
                    view.layerCullDistances = layerCulls;
                }
            }
        }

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
            BuildFoliageCache();
        }

        private void OnDisable()
        {
            if (player != null) player.Respawned -= SnapToTarget;
            RestoreAllFoliage();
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
            UpdateFoliageOcclusion(dt);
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

        // ---- Near-camera foliage occlusion ------------------------------------------------
        // Decorative leaf/bush renderers near the lens are hidden while the camera is close and
        // restored (with hysteresis) as it pulls away. Terrain, shrine architecture, the player
        // and every wildlife renderer are excluded at cache-build time; the hot loop is a flat
        // array over cached AABBs and performs no allocations.

        private void BuildFoliageCache()
        {
            if (!foliageOcclusion) { foliage = Array.Empty<Renderer>(); return; }

            var found = new List<Renderer>(256);
            Renderer[] all = UnityEngine.Object.FindObjectsByType<Renderer>(
                FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < all.Length; i++)
            {
                Renderer candidate = all[i];
                if (candidate == null || !candidate.enabled) continue;
                if (!IsDecorativeFoliage(candidate)) continue;
                found.Add(candidate);
            }

            foliage = found.ToArray();
            foliageBounds = new Bounds[foliage.Length];
            foliageWasEnabled = new bool[foliage.Length];
            foliageHidden = new bool[foliage.Length];
            foliageRestoreAt = new float[foliage.Length];
            for (int i = 0; i < foliage.Length; i++)
            {
                foliageBounds[i] = foliage[i].bounds;
                foliageWasEnabled[i] = true;
            }
        }

        private void UpdateFoliageOcclusion(float dt)
        {
            if (!foliageOcclusion || foliage == null || foliage.Length == 0) return;

            // Expand the hide radius as the camera reaches its closest orbit distance. Damped so
            // the radius eases in through the 2 m threshold instead of popping.
            float closeUpTarget = Mathf.Clamp01((foliageCloseUpRange - ActualDistance) /
                Mathf.Max(0.01f, foliageCloseUpRange - distanceLimits.x));
            foliageCloseUpBlend = Mathf.SmoothDamp(foliageCloseUpBlend, closeUpTarget,
                ref foliageCloseUpVelocity, 0.12f, Mathf.Infinity, dt);

            foliageTimer += dt;
            if (foliageTimer < foliageCheckInterval) return;
            foliageTimer = 0f;

            Vector3 camPos = transform.position;
            float hideDistance = Mathf.Lerp(foliageHideDistance, foliageCloseUpHideDistance,
                foliageCloseUpBlend);
            float restoreDistance = hideDistance + (foliageRestoreDistance - foliageHideDistance);
            FoliageHideRadius = hideDistance;
            float hideSqr = hideDistance * hideDistance;
            float restoreSqr = restoreDistance * restoreDistance;
            int hidden = 0;

            for (int i = 0; i < foliage.Length; i++)
            {
                Renderer renderer = foliage[i];
                if (renderer == null) continue;

                // Closest point on the cached world AABB — accurate for large trees as well as
                // low grass clumps, and allocation-free.
                Bounds bounds = foliageBounds[i];
                Vector3 closest = new Vector3(
                    Mathf.Clamp(camPos.x, bounds.min.x, bounds.max.x),
                    Mathf.Clamp(camPos.y, bounds.min.y, bounds.max.y),
                    Mathf.Clamp(camPos.z, bounds.min.z, bounds.max.z));
                float sqrDistance = (closest - camPos).sqrMagnitude;

                if (foliageHidden[i])
                {
                    if (sqrDistance <= restoreSqr)
                    {
                        foliageRestoreAt[i] = 0f;
                        hidden++;
                        continue;
                    }
                    foliageRestoreAt[i] += foliageCheckInterval;
                    if (foliageRestoreAt[i] < foliageRestoreDelay)
                    {
                        hidden++;
                        continue;
                    }
                    foliageHidden[i] = false;
                    foliageRestoreAt[i] = 0f;
                    if (renderer != null) renderer.enabled = foliageWasEnabled[i];
                }
                else if (sqrDistance <= hideSqr)
                {
                    foliageHidden[i] = true;
                    foliageRestoreAt[i] = 0f;
                    renderer.enabled = false;
                    hidden++;
                }
            }

            FoliageHiddenCount = hidden;
        }

        private void RestoreAllFoliage()
        {
            if (foliage == null || foliageHidden == null) return;
            for (int i = 0; i < foliage.Length; i++)
            {
                if (!foliageHidden[i]) continue;
                if (foliage[i] != null) foliage[i].enabled = foliageWasEnabled[i];
                foliageHidden[i] = false;
                foliageRestoreAt[i] = 0f;
            }
            FoliageHiddenCount = 0;
        }

        private static bool IsDecorativeFoliage(Renderer renderer)
        {
            if (!(renderer is MeshRenderer) && !(renderer is SkinnedMeshRenderer)) return false;
            // Never touch the player avatar, the camera rig, a creature, or the terrain itself.
            if (renderer.GetComponentInParent<M01PlayerController>() != null) return false;
            if (renderer.GetComponentInParent<Camera>() != null) return false;
            if (renderer.GetComponentInParent<Terrain>() != null) return false;
            if (renderer.GetComponentInParent<Aether.M03.M03CreatureAmbient>() != null) return false;

            for (Transform t = renderer.transform; t != null; t = t.parent)
            {
                string name = t.name;
                if (string.IsNullOrEmpty(name)) continue;
                if (IsExcludedName(name)) return false;
                if (IsFoliageName(name)) return true;
            }
            return false;
        }

        private static bool IsFoliageName(string name) =>
            name.StartsWith("AE_FOR_", StringComparison.OrdinalIgnoreCase) ||
            ContainsAny(name, FoliageNameTokens);

        private static bool IsExcludedName(string name) =>
            name.StartsWith("AE_TRN_", StringComparison.OrdinalIgnoreCase) ||
            name.StartsWith("AE_NAT_", StringComparison.OrdinalIgnoreCase) ||
            name.StartsWith("AE_EXP_", StringComparison.OrdinalIgnoreCase) ||
            name.StartsWith("AE_ARC_", StringComparison.OrdinalIgnoreCase) ||
            name.StartsWith("AE_CRE_", StringComparison.OrdinalIgnoreCase) ||
            name.StartsWith("PF_CRE_", StringComparison.OrdinalIgnoreCase) ||
            ContainsAny(name, ExcludedNameTokens);

        private static bool ContainsAny(string text, string[] tokens)
        {
            for (int i = 0; i < tokens.Length; i++)
                if (text.IndexOf(tokens[i], StringComparison.OrdinalIgnoreCase) >= 0) return true;
            return false;
        }

        private static readonly string[] FoliageNameTokens =
        {
            "bush", "fern", "shrub", "grass", "foliage", "leaf", "leaves", "wildflower",
            "mushroom", "sapling", "pine", "twistedtree", "rootcluster", "stump", "log",
            "hedge", "ivy", "vine", "plant",
        };

        private static readonly string[] ExcludedNameTokens =
        {
            "terrain", "shrine", "beacon", "plateau", "slope", "bridge", "boulder", "rock",
            "stone", "cliff", "wall", "ground", "step", "creature", "wildlife", "player",
            "camera", "hud", "canvas", "lantern", "glow",
        };
    }
}
