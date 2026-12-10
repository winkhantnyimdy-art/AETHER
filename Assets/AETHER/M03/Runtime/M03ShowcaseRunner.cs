using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using Aether.M01;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;

namespace Aether.M03
{
    /// <summary>
    /// CP19 showcase recorder. Dormant in normal play: it arms itself only when the player is
    /// launched with <c>-aetherShowcase</c>, then
    ///   1. wipes the save and reloads M025 so every collectible is present,
    ///   2. renders the real gameplay camera into a 1080x1920 render texture (UI canvases are
    ///      re-parented to that camera for the shot), at a fixed 1/30 s timestep so the frame
    ///      sequence is deterministic and independent of GPU speed,
    ///   3. plays a chill, zero-teleport walking tour (rope bridge -> woodland trail -> meadow
    ///      overlook -> Explorer Camp -> Woodland Lookout stair base -> north arc -> Ancient
    ///      Shrine) through synthetic Input System devices, along waypoint polylines measured
    ///      against the real collider set, collecting exactly the two shards on the path,
    ///   4. writes a JPEG frame per tick plus the audio event log the offline mixer needs, and
    ///   5. verifies the shot: max frame-to-frame displacement, shard count, runtime exceptions.
    /// Nothing here runs in the shipped game unless the command-line flag is present; the scene
    /// is never modified and the player is never re-positioned after the initial spawn.
    /// </summary>
    public sealed class M03ShowcaseRunner : MonoBehaviour
    {
        private const string Flag = "-aetherShowcase";
        private const string OutFlag = "-aetherShowcaseOut";
        private const int Width = 1080;
        private const int Height = 1920;
        private const float Fps = 30f;
        private const float EndTime = 89.5f;
        private const float StepCheckFrom = 2.5f;
        private const float MaxAllowedStep = 0.35f;
        private const float Arrive = 0.75f;

        private static bool booted;

        private string outputDir;
        private string framesDir;
        private RenderTexture target;
        private Camera view;
        private Texture2D readback;
        private M01PlayerController player;
        private M01OrbitCamera orbit;
        private M01Input input;
        private M03GameFlowUI flow;
        private M03AudioManager audio;
        private Keyboard keyboard;
        private Mouse mouse;
        private float t0;
        private int frameIndex;
        private bool finished;
        private bool bound;

        private Vector3 lastStepPos;
        private bool stepReady;
        private float maxStep;
        private float maxStepHorizontal;
        private float maxStepAt;
        private int exceptionCount;
        private int errorCount;
        private readonly StringBuilder exceptionLog = new StringBuilder();

        private int lastShardCount;
        private M03LightShard[] shardCache;
        private readonly HashSet<string> loggedShards = new HashSet<string>();

        private readonly StringBuilder timeline = new StringBuilder();
        private readonly StringBuilder ambientGains = new StringBuilder();
        private readonly List<(float T, string Clip, float Volume, float Pitch)> sounds =
            new List<(float, string, float, float)>();
        private readonly List<string> pickups = new List<string>();

        // Every polyline below is taken verbatim from the A* legs in Logs/CP17/route.txt, which
        // were solved on the real collider grid (0.5 m cells, capsule-clear, <=51 degree rises)
        // and re-validated by the CP19 focused probe. Nothing here is eyeballed.
        private static readonly Vector3[] ToTrailHead =
        {
            new Vector3(0.4f, 0f, 26.8f),
            new Vector3(0.5f, 0f, 24.0f),
            new Vector3(1.3f, 0f, 20.9f),
        };

        private static readonly Vector3[] ToMiddleShard =
        {
            new Vector3(1.2f, 0f, 21.2f),
            new Vector3(0.8f, 0f, 15.2f),
            new Vector3(-3.6f, 0f, 10.8f),
            new Vector3(-3.6f, 0f, 8.4f),
            new Vector3(-2.0f, 0f, 7.5f),
        };

        // Ends just north of the camp pad, inside the "DISCOVERY::Explorer camp" trigger
        // (x -11.5..-4.5, z -3..4). The pad itself is a separate collider island, so the walk
        // stops on the ground beside it rather than pinning against its edge.
        private static readonly Vector3[] ToCamp =
        {
            new Vector3(-2.0f, 0f, 7.6f),
            new Vector3(-6.4f, 0f, 3.6f),
        };

        // Ends inside the "DISCOVERY::Woodland lookout" trigger (x 9..15, z -7..-1).
        private static readonly Vector3[] ToLookoutBase =
        {
            new Vector3(-6.4f, 0f, 3.2f),
            new Vector3(2.0f, 0f, 1.2f),
            new Vector3(10.0f, 0f, -2.5f),
        };

        // The long scenic north arc, eastward to meadow then west to the meadow overlook at
        // (-12.6, -4.5), where the verified shrine path begins.
        private static readonly Vector3[] NorthLoop =
        {
            new Vector3(0.0f, 0f, 8.8f),
            new Vector3(-6.8f, 0f, 14.8f),
            new Vector3(-8.0f, 0f, 14.8f),
            new Vector3(-16.4f, 0f, 9.6f),
            new Vector3(-16.4f, 0f, 6.8f),
            new Vector3(-13.2f, 0f, 3.6f),
            new Vector3(-13.6f, 0f, -4.6f),
        };

        // The verified return path from the meadow overlook to the Ancient Shrine. It re-walks
        // the north arc (the only link between meadow and picnic valley), then drops south
        // through the open lane at x 1.5 that the CP19 capsule probe mapped as clear, instead of
        // the boulder maze at x -2.4 that pinned earlier captures. The meadow stretch stays at
        // x -13.6 so the tour never enters the pickup radius of the hidden-alcove shard at
        // (-11.4, -2.6) and ends the video at exactly 2/7.
        private static readonly Vector3[] ToShrineFinale =
        {
            new Vector3(-13.6f, 0f, -4.6f),
            new Vector3(-13.6f, 0f, 3.6f),
            new Vector3(-16.4f, 0f, 6.8f),
            new Vector3(-16.4f, 0f, 9.6f),
            new Vector3(-9.6f, 0f, 14.4f),
            new Vector3(-6.8f, 0f, 14.8f),
            new Vector3(-3.6f, 0f, 10.4f),
            new Vector3(0.0f, 0f, 9.5f),
            new Vector3(1.5f, 0f, 8.0f),
            new Vector3(1.75f, 0f, 7.0f),
            new Vector3(1.5f, 0f, 5.5f),
            new Vector3(1.5f, 0f, 4.5f),
            new Vector3(0.5f, 0f, 0.0f),
            new Vector3(0.0f, 0f, -8.0f),
            new Vector3(-2.0f, 0f, -8.5f),
        };

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            if (booted) return;
            string[] args = Environment.GetCommandLineArgs();
            if (Array.IndexOf(args, Flag) < 0) return;
            booted = true;
            var go = new GameObject("CP19 Showcase Recorder");
            DontDestroyOnLoad(go);
            go.AddComponent<M03ShowcaseRunner>();
        }

        private void Start()
        {
            outputDir = ArgValue(OutFlag);
            if (string.IsNullOrEmpty(outputDir)) outputDir = Path.GetFullPath("Logs/CP19/showcase");
            framesDir = Path.Combine(outputDir, "frames");
            Directory.CreateDirectory(framesDir);
            foreach (string stale in Directory.GetFiles(framesDir, "*.jpg")) File.Delete(stale);

            Line($"BOOT dir={outputDir} screen={Screen.width}x{Screen.height} " +
                 $"render={Width}x{Height}@{Fps}FPS");

            Application.runInBackground = true;
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = -1;
            Time.captureDeltaTime = 1f / Fps;
            M01Input.ForceGameplayActive = true;

            Application.logMessageReceived += OnLogMessage;

            SetupDevices();
            M03SanctuarySave.ResetProgress();
            Line("SAVE reset " + M03SanctuarySave.Describe());

            SceneManager.sceneLoaded += OnSceneLoaded;
            SceneManager.LoadScene(SceneManager.GetActiveScene().buildIndex);
        }

        private static string ArgValue(string flag)
        {
            string[] args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, flag);
            return i >= 0 && i + 1 < args.Length ? args[i + 1] : null;
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (bound) return;
            bound = true;
            SceneManager.sceneLoaded -= OnSceneLoaded;

            BindReferences();
            SetupCapture();
            Line($"SCENE {scene.path} camera={view.name} aspect={view.aspect:F3} " +
                 $"canvases={RedirectedCanvasCount}");
            StartCoroutine(CaptureLoop());
            StartCoroutine(Timeline());
        }

        private int RedirectedCanvasCount { get; set; }

        private void BindReferences()
        {
            player = UnityEngine.Object.FindFirstObjectByType<M01PlayerController>();
            orbit = UnityEngine.Object.FindFirstObjectByType<M01OrbitCamera>();
            input = UnityEngine.Object.FindFirstObjectByType<M01Input>();
            flow = UnityEngine.Object.FindFirstObjectByType<M03GameFlowUI>();
            audio = UnityEngine.Object.FindFirstObjectByType<M03AudioManager>();
            if (player == null || orbit == null) throw new InvalidOperationException("Gameplay refs missing");
            M03AudioManager.SoundPlayed += OnSoundPlayed;
            Line($"REFS player={player.transform.position:F2} flow={(flow != null)} " +
                 $"audio={(audio != null)} scene={SceneManager.GetActiveScene().name}");
        }

        private void SetupCapture()
        {
            view = orbit.GetComponent<Camera>();
            target = new RenderTexture(Width, Height, 24, RenderTextureFormat.ARGB32,
                RenderTextureReadWrite.sRGB)
            {
                name = "CP19 Showcase RT",
                antiAliasing = 4,
                filterMode = FilterMode.Bilinear,
            };
            target.Create();
            view.targetTexture = target;
            view.allowMSAA = true;
            view.aspect = (float)Width / Height;

            readback = new Texture2D(Width, Height, TextureFormat.RGB24, false) { name = "CP19 Readback" };

            // Screen Space - Overlay canvases render to the window backbuffer, never to a camera
            // target. For the capture they are switched to the gameplay camera so the HUD, title
            // and any prompt land inside the render texture.
            RedirectedCanvasCount = 0;
            foreach (Canvas canvas in UnityEngine.Object.FindObjectsByType<Canvas>(
                         FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (canvas == null || !canvas.isRootCanvas) continue;
                if (canvas.renderMode != RenderMode.ScreenSpaceOverlay) continue;
                canvas.renderMode = RenderMode.ScreenSpaceCamera;
                canvas.worldCamera = view;
                canvas.planeDistance = 0.4f;
                RedirectedCanvasCount++;
            }

            Cursor.visible = false;
        }

        // ------------------------------------------------------------------ capture

        private IEnumerator CaptureLoop()
        {
            while (!finished)
            {
                yield return new WaitForEndOfFrame();
                if (target == null) continue;
                var rtBackup = RenderTexture.active;
                RenderTexture.active = target;
                readback.ReadPixels(new Rect(0f, 0f, Width, Height), 0, 0, false);
                readback.Apply(false);
                RenderTexture.active = rtBackup;
                byte[] jpeg = readback.EncodeToJPG(90);
                File.WriteAllBytes(Path.Combine(framesDir, frameIndex.ToString("D5") + ".jpg"), jpeg);
                if (frameIndex > 0) ambientGains.Append(',');
                ambientGains.Append(audio != null
                    ? audio.AmbientVolume.ToString("F4", CultureInfo.InvariantCulture)
                    : "0");
                TrackStep();
                frameIndex++;
                if (frameIndex % 120 == 0)
                {
                    Line($"CAPTURE frames={frameIndex} t={Now:F2} pos={player.transform.position:F2} " +
                         $"stepMax={maxStep:F3}/{maxStepHorizontal:F3} " +
                         $"shards={M03SanctuarySave.CollectedShardCount}/7 " +
                         $"lore={M03SanctuarySave.ReadLoreCount}/3 " +
                         $"landmarks={M03SanctuarySave.LandmarkCount}/3 " +
                         $"shrine={(M03SanctuarySave.ShrineAwakened ? 1 : 0)}");
                    Flush();
                }
            }
        }

        private M03LightShard[] PickupCache()
        {
            if (shardCache == null)
                shardCache = UnityEngine.Object.FindObjectsByType<M03LightShard>(FindObjectsSortMode.None);
            return shardCache;
        }

        private void TrackStep()
        {
            if (player == null) return;

            // Pickups are logged from each shard's own Collected flag the first frame it flips,
            // never by sound name: the discovery chime is shared with lore and landmark stings.
            // Shard ids are not pickup-ordered, so track names rather than an id range.
            int shards = M03SanctuarySave.CollectedShardCount;
            if (shards > lastShardCount)
            {
                foreach (M03LightShard shard in PickupCache())
                    if (shard.Collected && loggedShards.Add(shard.name))
                        pickups.Add($"{Now:F2}s '{shard.name}'");
                lastShardCount = shards;
            }

            if (Now < StepCheckFrom) { lastStepPos = player.transform.position; stepReady = true; return; }
            Vector3 position = player.transform.position;
            if (stepReady)
            {
                Vector3 delta = position - lastStepPos;
                float horizontal = new Vector2(delta.x, delta.z).magnitude;
                float full = delta.magnitude;
                if (horizontal > maxStepHorizontal) maxStepHorizontal = horizontal;
                if (full > maxStep) { maxStep = full; maxStepAt = Now; }
            }
            lastStepPos = position;
            stepReady = true;
        }

        private float Now => Time.time - t0;

        private void OnLogMessage(string condition, string stackTrace, LogType type)
        {
            if (type == LogType.Warning || type == LogType.Log) return;
            if (type == LogType.Exception)
            {
                exceptionCount++;
                if (exceptionLog.Length < 6000)
                    exceptionLog.AppendLine($"{NowOrZero():F3} {condition}\n{stackTrace}");
            }
            else
            {
                errorCount++;
                if (exceptionLog.Length < 6000)
                    exceptionLog.AppendLine($"{NowOrZero():F3} [{type}] {condition}");
            }
        }

        // ------------------------------------------------------------------ timeline

        private IEnumerator Timeline()
        {
            t0 = Time.time;
            Line($"TIMELINE start t0={t0:F3}");

            // ---- 0:00.0 - 0:01.3 establishing orbit at the spawn point; the title is still up.
            yield return Orbit(0f, 1.3f, 168f, 176f, 14f, 5.6f, 5.0f, 5.0f);
            yield return Tap(Key.Enter);
            if (flow != null && flow.TitleVisible) yield return Tap(Key.Enter);
            Line($"TITLE visible={(flow != null && flow.TitleVisible)} " +
                 $"paused={(flow != null && flow.PausedVisible)}");
            yield return Orbit(1.3f, 2.6f, 176f, 180f, 12f, 4.9f, 4.6f, 4.6f);

            // ---- 0:02.6 - 0:05.0 onto the rope bridge and through the trail-head shard.
            yield return WalkRoute(ToTrailHead, 5.0f, 10f, 4.6f);
            Line($"SHOT bridge t={Now:F2} pos={player.transform.position:F2} " +
                 $"shards={M03SanctuarySave.CollectedShardCount}/7");
            yield return Hold(6.6f, () => Sweep(9f, 11f, 4.6f));
            Line($"SHOT trail-shard t={Now:F2} pos={player.transform.position:F2} " +
                 $"shards={M03SanctuarySave.CollectedShardCount}/7");

            // ---- 0:06.6 - 0:11.6 the woodland trail down to the meadow overlook shard.
            yield return WalkRoute(ToMiddleShard, 11.6f, 11f, 4.4f);
            Line($"SHOT meadow-shard t={Now:F2} pos={player.transform.position:F2} " +
                 $"shards={M03SanctuarySave.CollectedShardCount}/7");
            yield return Hold(14.6f, () => Sweep(8f, 12f, 4.4f));

            // ---- 0:14.6 - 0:20.0 west onto the Explorer Camp ground (landmark trigger).
            yield return WalkRoute(ToCamp, 20.0f, 10f, 4.6f);
            Line($"SHOT camp t={Now:F2} pos={player.transform.position:F2} " +
                 $"landmarks={M03SanctuarySave.LandmarkCount}/3");
            yield return Hold(22.6f, () => Sweep(10f, 11f, 4.6f));

            // ---- 0:22.6 - 0:29.0 east along the valley into the Woodland Lookout trigger.
            yield return WalkRoute(ToLookoutBase, 29.0f, 12f, 4.8f);
            Line($"SHOT lookout t={Now:F2} pos={player.transform.position:F2} " +
                 $"landmarks={M03SanctuarySave.LandmarkCount}/3");
            // The deck is a separate collider island, so the shot is a crane up the stairwell
            // rather than a walk onto a floor the capsule cannot reach.
            yield return Hold(31.4f, () => EaseCamera(orbit.OrbitYaw + 12f / Fps, 6.0f, 7.2f, 2.2f));

            // ---- 0:31.4 - 0:50.4 the long scenic north arc under the golden light.
            yield return WalkRoute(NorthLoop, 50.4f, 11f, 4.8f);
            Line($"SHOT meadow t={Now:F2} pos={player.transform.position:F2} " +
                 $"shards={M03SanctuarySave.CollectedShardCount}/7 " +
                 $"landmarks={M03SanctuarySave.LandmarkCount}/3");
            yield return Hold(53.0f, () => Sweep(8f, 12f, 6.0f));

            // ---- 0:53.0 - 1:13.0 the verified return path south to the Ancient Shrine gate.
            yield return WalkRoute(ToShrineFinale, 73.0f, 8f, 5.4f);
            Line($"SHOT shrine t={Now:F2} pos={player.transform.position:F2} " +
                 $"shards={M03SanctuarySave.CollectedShardCount}/7 " +
                 $"shrine={(M03SanctuarySave.ShrineAwakened ? 1 : 0)}");

            // ---- 1:13.0 - 1:29.5 calm scenic orbit around the Ancient Shrine.
            yield return Orbit(73.0f, 78.2f, 196f, 174f, 10f, 8f, 6.0f, 7.4f);
            yield return Orbit(78.2f, 83.8f, 174f, 190f, 8f, 10f, 7.4f, 6.2f);
            yield return Orbit(83.8f, EndTime, 190f, 176f, 10f, 9f, 6.2f, 5.6f);

            Line($"FINALE pos={player.transform.position:F2} " +
                 $"shards={M03SanctuarySave.CollectedShardCount}/7 " +
                 $"lore={M03SanctuarySave.ReadLoreCount}/3 " +
                 $"landmarks={M03SanctuarySave.LandmarkCount}/3 " +
                 $"shrine={(M03SanctuarySave.ShrineAwakened ? 1 : 0)} " +
                 $"completeCard={(flow != null && flow.CompletionVisible)} " +
                 $"title={(flow != null && flow.TitleVisible)}");
            Line("PICKUPS " + (pickups.Count == 0 ? "none" : string.Join(", ", pickups)));
            SetKeys("");
            finished = true;
            yield return null;
            yield return null;
            FlushOutputs();
            Application.Quit();
        }

        // ------------------------------------------------------------------ helpers

        private static float Smooth(float t) => t * t * (3f - 2f * t);

        private void EaseCamera(float yaw, float pitch, float distance, float speed)
        {
            float next = Mathf.LerpAngle(orbit.OrbitYaw, yaw, 1f - Mathf.Exp(-speed * (1f / Fps)));
            orbit.SetOrbitAngles(next, pitch);
            orbit.SetOrbitDistance(distance);
        }

        /// <summary>Slow automatic yaw sweep used while the explorer stands still.</summary>
        private void Sweep(float degreesPerSecond, float pitch, float distance)
        {
            orbit.SetOrbitAngles(orbit.OrbitYaw + degreesPerSecond / Fps, pitch);
            orbit.SetOrbitDistance(distance);
        }

        private static float Flat(Vector3 a, Vector3 b) =>
            new Vector2(a.x - b.x, a.z - b.z).magnitude;

        private IEnumerator Orbit(float from, float until, float yaw0, float yaw1,
            float pitch0, float pitch1, float distance0, float distance1)
        {
            while (Now < until)
            {
                float p = Mathf.Clamp01((Now - from) / Mathf.Max(0.01f, until - from));
                orbit.SetOrbitAngles(Mathf.LerpAngle(yaw0, yaw1, Smooth(p)), Mathf.Lerp(pitch0, pitch1, p));
                orbit.SetOrbitDistance(Mathf.Lerp(distance0, distance1, p));
                yield return null;
            }
        }

        private IEnumerator Hold(float until, Action perFrame)
        {
            SetKeys("");
            while (Now < until)
            {
                perFrame?.Invoke();
                yield return null;
            }
        }

        /// <summary>
        /// Walks a measured waypoint polyline with the real controller: camera-relative W/S/A/D,
        /// with the orbit camera easing behind the travel direction. A blocked corner is escaped
        /// with a short perpendicular slide, never a position write.
        /// </summary>
        private IEnumerator WalkRoute(Vector3[] points, float until, float pitch, float distance)
        {
            int index = 0;
            float stalledFor = 0f;
            float detourUntil = 0f;
            Vector3 detour = Vector3.zero;
            Vector3 lastPos = player.transform.position;

            while (index < points.Length && Now < until)
            {
                Vector3 position = player.transform.position;

                // A leg can begin mid-polyline when the previous one ran out of time; drop any
                // waypoint the body has already walked past so the tour rejoins the route ahead.
                while (index + 1 < points.Length && Flat(points[index + 1], position) + 0.5f
                       < Flat(points[index], position))
                    index++;

                Vector3 to = points[index] - position;
                to.y = 0f;

                if (Now < detourUntil)
                {
                    to = detour;
                }
                else if (to.magnitude <= Arrive)
                {
                    index++;
                    continue;
                }

                Vector3 direction = to.normalized;
                float yaw = Mathf.Atan2(direction.x, direction.z) * Mathf.Rad2Deg;
                EaseCamera(yaw, pitch, distance, 6.5f);

                Vector3 forward = orbit.transform.forward;
                forward.y = 0f;
                forward.Normalize();
                Vector3 right = orbit.transform.right;
                right.y = 0f;
                right.Normalize();
                float fw = Vector3.Dot(direction, forward);
                float rw = Vector3.Dot(direction, right);
                // Pressing only W while the camera trails keeps the capsule on a clean line;
                // diagonal keys are reserved for real turns, which removes the zig-zag that
                // cost ~30% of walk speed in earlier captures.
                var keys = new List<string>(2);
                if (fw > -0.2f) keys.Add("w");
                if (rw > 0.62f) keys.Add("d");
                else if (rw < -0.62f) keys.Add("a");
                if (fw < -0.62f) keys.Add("s");

                float moved = new Vector2(position.x - lastPos.x, position.z - lastPos.z).magnitude;
                stalledFor = moved < 0.01f ? stalledFor + 1f / Fps : 0f;
                if (stalledFor > 0.35f && Now >= detourUntil)
                {
                    Vector3 sidestep = Vector3.Cross(Vector3.up, direction);
                    if (Vector3.Dot(sidestep, position - points[index]) < 0f) sidestep = -sidestep;
                    detour = points[index] + sidestep * 2.0f - position;
                    detour.y = 0f;
                    detourUntil = Now + 0.5f;
                    stalledFor = 0f;
                    Line($"SIDESTEP t={Now:F2} at={position:F2} goal={points[index]:F2}");
                }
                lastPos = position;

                SetKeys(keys.Count > 0 ? string.Join("+", keys) : "");
                yield return null;
            }
            SetKeys("");
            if (index < points.Length)
                Line($"WALK incomplete index={index}/{points.Length} t={Now:F2} " +
                     $"pos={player.transform.position:F2} next={points[index]:F2}");
            yield return null;
        }

        // ------------------------------------------------------------------ input

        private void SetupDevices()
        {
            foreach (InputDevice device in InputSystem.devices.ToArray())
                if ((device is Keyboard || device is Mouse) && device.enabled)
                    InputSystem.DisableDevice(device);
            keyboard = InputSystem.AddDevice<Keyboard>("CP19 Keyboard");
            mouse = InputSystem.AddDevice<Mouse>("CP19 Mouse");
            keyboard.MakeCurrent();
            mouse.MakeCurrent();
            Line($"INPUT keyboard={keyboard.name} current={(Keyboard.current != null ? Keyboard.current.name : "null")}");
        }

        private IEnumerator Tap(Key key)
        {
            SetKeys(key.ToString().ToLowerInvariant());
            yield return null;
            yield return null;
            SetKeys("");
            yield return null;
            yield return null;
        }

        private void SetKeys(string text)
        {
            var keys = new List<Key>(4);
            foreach (string word in text.Split('+'))
            {
                switch (word.ToLowerInvariant())
                {
                    case "w": keys.Add(Key.W); break;
                    case "s": keys.Add(Key.S); break;
                    case "a": keys.Add(Key.A); break;
                    case "d": keys.Add(Key.D); break;
                    case "space": keys.Add(Key.Space); break;
                    case "shift": keys.Add(Key.LeftShift); break;
                    case "e": keys.Add(Key.E); break;
                    case "enter": keys.Add(Key.Enter); break;
                    case "": break;
                    default: throw new InvalidDataException("Unknown showcase key: " + word);
                }
            }
            InputSystem.QueueStateEvent(keyboard, new KeyboardState(keys.ToArray()));
        }

        private void OnSoundPlayed(AudioClip clip, float volume, float pitch)
        {
            if (clip == null) return;
            sounds.Add((Now, clip.name, volume, pitch));
        }

        // ------------------------------------------------------------------ logging

        private void Line(string text)
        {
            string line = string.Format(CultureInfo.InvariantCulture, "{0:F3} {1}", NowOrZero(), text);
            timeline.AppendLine(line);
            Debug.Log("[CP19SHOW] " + line);
        }

        private float NowOrZero() => t0 <= 0f ? 0f : Now;

        private void Flush()
        {
            Directory.CreateDirectory(outputDir);
            File.WriteAllText(Path.Combine(outputDir, "timeline.log"), timeline.ToString());
        }

        private void FlushOutputs()
        {
            Line($"STEP max={maxStep:F4} horizontal={maxStepHorizontal:F4} at={maxStepAt:F2} " +
                 $"limit={MaxAllowedStep:F2} pass={(maxStepHorizontal < MaxAllowedStep ? 1 : 0)}");
            Line($"EXCEPTIONS exceptions={exceptionCount} errors={errorCount}");
            if (exceptionLog.Length > 0)
                File.WriteAllText(Path.Combine(outputDir, "exceptions.log"), exceptionLog.ToString());

            Directory.CreateDirectory(outputDir);
            File.WriteAllText(Path.Combine(outputDir, "timeline.log"), timeline.ToString());

            var sb = new StringBuilder();
            sb.Append("{\"fps\":30,\"width\":1080,\"height\":1920,\"master\":")
              .Append((audio != null ? audio.MasterVolume : 1f).ToString("F4", CultureInfo.InvariantCulture))
              .Append(",\"sounds\":[").AppendLine();
            for (int i = 0; i < sounds.Count; i++)
            {
                var s = sounds[i];
                // Concatenated, not composite-formatted: Mono's string.Format trips over escaped
                // braces next to a format item and printed "pitch":F4 in the first CP16 capture.
                sb.Append("{\"t\":").Append(s.T.ToString("F4", CultureInfo.InvariantCulture));
                sb.Append(",\"clip\":\"").Append(s.Clip);
                sb.Append("\",\"volume\":").Append(s.Volume.ToString("F4", CultureInfo.InvariantCulture));
                sb.Append(",\"pitch\":").Append(s.Pitch.ToString("F4", CultureInfo.InvariantCulture));
                sb.Append(i + 1 < sounds.Count ? "}," : "}");
                sb.AppendLine();
            }
            sb.AppendLine("]}");
            File.WriteAllText(Path.Combine(outputDir, "audio-events.json"), sb.ToString());

            // Ambience gain envelope: one sample per captured frame, taken from the live source.
            File.WriteAllText(Path.Combine(outputDir, "ambient.json"), "[" + ambientGains + "]");
            M03AudioManager.SoundPlayed -= OnSoundPlayed;
        }

        private void OnDestroy()
        {
            Application.logMessageReceived -= OnLogMessage;
            M03AudioManager.SoundPlayed -= OnSoundPlayed;
            if (target != null)
            {
                if (view != null) view.targetTexture = null;
                target.Release();
            }
            if (readback != null) Destroy(readback);
        }
    }
}
