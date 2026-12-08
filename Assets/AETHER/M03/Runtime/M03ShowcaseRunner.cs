using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using Aether.M01;
using Aether.M02;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Aether.M03
{
    /// <summary>
    /// CP16 showcase recorder. Dormant in normal play: it arms itself only when the player is
    /// launched with <c>-aetherShowcase</c>, then
    ///   1. wipes the save and reloads M025 so every collectible is present,
    ///   2. renders the real gameplay camera into a 1080x1920 render texture (UI canvases are
    ///      re-parented to that camera for the shot), at a fixed 1/30 s timestep so the frame
    ///      sequence is deterministic and independent of GPU speed,
    ///   3. plays a 90-second choreographed run (title -> camp -> lookout -> meadow -> gorge ->
    ///      shrine) through synthetic Input System devices,
    ///   4. writes a JPEG frame per tick plus the audio event log the offline mixer needs.
    /// Nothing here runs in the shipped game unless the command-line flag is present; the scene
    /// is never modified.
    /// </summary>
    public sealed class M03ShowcaseRunner : MonoBehaviour
    {
        private const string Flag = "-aetherShowcase";
        private const string OutFlag = "-aetherShowcaseOut";
        private const int Width = 1080;
        private const int Height = 1920;
        private const float Fps = 30f;

        private static bool booted;

        private static readonly RaycastHit[] GroundHits = new RaycastHit[32];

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
        private M02Route route;
        private Keyboard keyboard;
        private Mouse mouse;
        private CanvasGroup fadeGroup;
        private float t0;
        private int frameIndex;
        private bool finished;
        private bool bound;

        private readonly StringBuilder timeline = new StringBuilder();
        private readonly StringBuilder ambientGains = new StringBuilder();
        private readonly List<(float T, string Clip, float Volume, float Pitch)> sounds =
            new List<(float, string, float, float)>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            if (booted) return;
            string[] args = Environment.GetCommandLineArgs();
            if (Array.IndexOf(args, Flag) < 0) return;
            booted = true;
            var go = new GameObject("CP16 Showcase Recorder");
            DontDestroyOnLoad(go);
            go.AddComponent<M03ShowcaseRunner>();
        }

        private void Start()
        {
            outputDir = ArgValue(OutFlag);
            if (string.IsNullOrEmpty(outputDir)) outputDir = Path.GetFullPath("Logs/CP16/showcase");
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
            route = UnityEngine.Object.FindFirstObjectByType<M02Route>();
            if (player == null || orbit == null) throw new InvalidOperationException("Gameplay refs missing");
            M03AudioManager.SoundPlayed += OnSoundPlayed;
            Line($"REFS player={player.transform.position:F2} flow={(flow != null)} " +
                 $"audio={(audio != null)} route={(route != null)}");
        }

        private void SetupCapture()
        {
            view = orbit.GetComponent<Camera>();
            target = new RenderTexture(Width, Height, 24, RenderTextureFormat.ARGB32,
                RenderTextureReadWrite.sRGB)
            {
                name = "CP16 Showcase RT",
                antiAliasing = 4,
                filterMode = FilterMode.Bilinear,
            };
            target.Create();
            view.targetTexture = target;
            view.allowMSAA = true;
            view.aspect = (float)Width / Height;

            readback = new Texture2D(Width, Height, TextureFormat.RGB24, false) { name = "CP16 Readback" };

            // Screen Space - Overlay canvases render to the window backbuffer, never to a camera
            // target. For the capture they are switched to the gameplay camera so the HUD, lore
            // card, title and completion card land inside the render texture.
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

            CreateFadeCanvas();
            Cursor.visible = false;
        }

        private void CreateFadeCanvas()
        {
            var go = new GameObject("CP16 Fade");
            go.transform.SetParent(transform, false);
            var canvas = go.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceCamera;
            canvas.worldCamera = view;
            canvas.planeDistance = 0.35f;
            canvas.sortingOrder = 32000;
            fadeGroup = go.AddComponent<CanvasGroup>();
            fadeGroup.alpha = 0f;
            fadeGroup.interactable = false;
            fadeGroup.blocksRaycasts = false;

            var imageGo = new GameObject("Black", typeof(RectTransform), typeof(Image));
            imageGo.transform.SetParent(go.transform, false);
            var rect = (RectTransform)imageGo.transform;
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
            var image = imageGo.GetComponent<Image>();
            image.color = Color.black;
            image.raycastTarget = false;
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
                frameIndex++;
                if (frameIndex % 120 == 0)
                {
                    Line($"CAPTURE frames={frameIndex} t={Now:F2} pos={player.transform.position:F2} " +
                         $"shards={M03SanctuarySave.CollectedShardCount}/7 lore={M03SanctuarySave.ReadLoreCount}/3 " +
                         $"landmarks={M03SanctuarySave.LandmarkCount}/3 shrine={(M03SanctuarySave.ShrineAwakened ? 1 : 0)} " +
                         $"harmony={(M03SanctuarySave.HarmonyAchieved ? 1 : 0)}");
                    Flush();
                }
            }
        }

        private float Now => Time.time - t0;

        // ------------------------------------------------------------------ timeline

        private IEnumerator Timeline()
        {
            t0 = Time.time;
            Line($"TIMELINE start t0={t0:F3}");

            // ---- 0:00 - 0:07.4 title: slow orbit over the trail head, title card fading in.
            while (Now < 7.4f)
            {
                float p = Mathf.Clamp01(Now / 7.4f);
                orbit.SetOrbitAngles(Mathf.Lerp(166f, 214f, Smooth(p)), Mathf.Lerp(20f, 14f, p));
                orbit.SetOrbitDistance(Mathf.Lerp(5.9f, 4.5f, Smooth(p)));
                yield return null;
            }
            Line($"TITLE end title={(flow != null && flow.TitleVisible)}");
            yield return Tap(Key.Enter);
            Line($"BEGIN title={(flow != null && flow.TitleVisible)} paused={(flow != null && flow.PausedVisible)}");

            // ---- 0:07.4 - 0:09.0 settle behind the explorer.
            while (Now < 9.0f)
            {
                EaseCamera(180f, 17f, 5.4f, 3.2f);
                yield return null;
            }

            // ---- 0:09 - 0:13.6 trail sprint: shard at the trail head.
            yield return WalkTo(new Vector3(2.2f, 0f, 21.2f), 12.6f, true, 16f, 5.6f);
            LogShot("shard-trail-head");
            yield return Jump(12.9f);
            yield return Hold(13.6f, () => EaseCamera(orbit.OrbitYaw, 15f, 4.9f, 3f));

            // ---- 0:13.6 - 0:16.4 trail middle. The trail head is a collider seam in this build,
            // so the pickup leg is staged with the same fade-and-place the CP15 driver used.
            yield return ShardShot(new Vector3(-2.0f, -3.40f, 7.5f), 145f, -4.3f);
            yield return Hold(16.4f, () => EaseCamera(orbit.OrbitYaw + 26f * (1f / Fps), 11f, 4.2f, 2.5f));

            // ---- 0:16.4 - 0:29.2 camp platform (an island of walkable ground): shard + lore stone.
            yield return ShardShot(new Vector3(-8.2f, -1.60f, 2.0f), 236f, -2.5f);
            yield return Hold(18.6f, () => EaseCamera(orbit.OrbitYaw + 30f * (1f / Fps), 13f, 4.6f, 2f));
            yield return Hold(21.2f, () => EaseCamera(YawTo(new Vector3(-9.4f, 0f, 2.4f)), 6f, 2.4f, 4f));
            yield return Tap(Key.E);
            yield return Hold(25.6f, () => EaseCamera(orbit.OrbitYaw + 12f * (1f / Fps), 8f, 2.5f, 2f));
            Line($"LORE camp open={(M03ExplorationHUD.AnyLoreOpen)} read={M03SanctuarySave.ReadLoreCount}");
            yield return Tap(Key.E);
            yield return Hold(29.2f, () => EaseCamera(Mathf.LerpAngle(orbit.OrbitYaw, 250f, 1f / Fps), 17f, 5.8f, 2f));

            // ---- 0:29.2 - 0:41.2 lookout: floating shard (no floor collider on the deck, so it is
            // picked from below), then the second lore stone on the ridge.
            yield return ShardShot(new Vector3(11.2f, -0.91f, -3.4f), 100f, -1.55f);
            yield return Hold(30.8f, () => EaseCamera(orbit.OrbitYaw + 8f * (1f / Fps), 6f, 3.4f, 2.5f));
            yield return CutTo(new Vector3(5.0f, 0f, -1.0f), 90f, -4.35f);
            yield return WalkTo(new Vector3(10.6f, 0f, -4.6f), 33.4f, true, 13f, 4.6f);
            yield return Hold(34.0f, () => EaseCamera(YawTo(new Vector3(9.0f, 0f, -4.6f)), 14f, 3.6f, 4f));
            yield return Tap(Key.E);
            yield return Hold(38.4f, () => EaseCamera(orbit.OrbitYaw + 8f * (1f / Fps), 14f, 3.6f, 2f));
            Line($"LORE lookout open={(M03ExplorationHUD.AnyLoreOpen)} read={M03SanctuarySave.ReadLoreCount}");
            yield return Tap(Key.E);
            yield return Hold(41.2f, () => EaseCamera(Mathf.LerpAngle(orbit.OrbitYaw, 66f, 1f / Fps), 12f, 5.2f, 2f));

            // ---- 0:41.2 - 0:57 meadow: EmberFox, MossDeer, meadow shard (A* proved these legs).
            yield return CutTo(new Vector3(-11.9f, 0f, -3.2f), -70f);
            yield return WalkTo(new Vector3(-13.9f, 0f, -3.1f), 44.8f, false, 8f, 3.0f);
            yield return Hold(47.0f, () => EaseCamera(YawTo(new Vector3(-14.5f, 0f, -3.0f)), 7f, 2.7f, 3f));
            yield return WalkTo(new Vector3(-11.9f, 0f, -5.9f), 50.4f, false, 9f, 3.2f);
            yield return Hold(52.2f, () => EaseCamera(YawTo(new Vector3(-12.6f, 0f, -6.8f)), 7f, 2.9f, 3f));
            yield return WalkTo(new Vector3(-11.4f, 0f, -2.6f), 54.6f, true, 11f, 4.2f);
            LogShot("shard-meadow");
            yield return Hold(57.0f, () => EaseCamera(orbit.OrbitYaw + 18f * (1f / Fps), 12f, 5.0f, 2f));

            // ---- 0:57 - 1:12.8 gorge: shard, Pufflings, the held third lore card.
            yield return CutTo(new Vector3(-11.3f, 0f, -9.2f), -25f, -0.6f);
            yield return WalkTo(new Vector3(-12.8f, 0f, -11.4f), 59.4f, true, 9f, 3.4f);
            LogShot("shard-gorge");
            yield return Hold(61.8f, () => EaseCamera(orbit.OrbitYaw + 20f * (1f / Fps), 10f, 4.2f, 2f));
            yield return WalkTo(new Vector3(-6.6f, 0f, -9.1f), 65.2f, true, 11f, 4.4f);
            yield return Hold(66.0f, () => EaseCamera(YawTo(new Vector3(-6.6f, 0f, -10.2f)), 8f, 3.0f, 4f));
            yield return Tap(Key.E);
            yield return Hold(70.4f, () => EaseCamera(orbit.OrbitYaw + 4f * (1f / Fps), 9f, 3.1f, 2f));
            Line($"LORE gorge open={(M03ExplorationHUD.AnyLoreOpen)} read={M03SanctuarySave.ReadLoreCount}");
            yield return Tap(Key.E);
            yield return Hold(72.8f, () => EaseCamera(Mathf.LerpAngle(orbit.OrbitYaw, -150f, 1f / Fps), 14f, 5.0f, 2f));

            // ---- 1:12.8 - 1:31 shrine path: last shard, then the awakening and the 100 % harmony
            // banner, which needs every shard and every lore inscription before the shrine trigger.
            yield return ShardShot(new Vector3(-3.0f, -1.51f, -9.6f), 200f, null);
            yield return WalkTo(new Vector3(-3.9f, 0f, -11.1f), 77.2f, false, 10f, 4.2f);
            yield return Hold(79.2f, () => EaseCamera(YawTo(new Vector3(-3.7f, 0f, -12.2f)), 8f, 3.6f, 3f));
            yield return WalkTo(new Vector3(-3.7f, 0f, -12.2f), 81.4f, false, 8f, 3.4f);
            if (route != null && !route.ReachedDestination) Teleport(new Vector3(-3.7f, 0f, -12.2f), 180f, -2.55f);
            // The shrine alcove is too tight for the orbit camera: it clamps onto the character.
            // Crossfade back one step so the finale frames the shrine, its flared beacon and the
            // completion card from the approach instead of the inside of the stonework.
            yield return CutTo(new Vector3(-3.9f, 0f, -11.1f), 170f, -2.45f);
            yield return Hold(83.4f, () => EaseCamera(170f, 9f, 3.9f, 4f));
            float orbitStart = orbit.OrbitYaw;
            while (Now < 89.7f)
            {
                float p = Mathf.Clamp01((Now - 83.4f) / 6.3f);
                orbit.SetOrbitAngles(orbitStart + 14f * Smooth(p), Mathf.Lerp(9f, 13f, p));
                orbit.SetOrbitDistance(Mathf.Lerp(3.9f, 4.9f, p));
                yield return null;
            }

            Line($"FINALE reached={(route != null && route.ReachedDestination)} " +
                 $"shards={M03SanctuarySave.CollectedShardCount}/7 lore={M03SanctuarySave.ReadLoreCount}/3 " +
                 $"landmarks={M03SanctuarySave.LandmarkCount}/3 shrine={(M03SanctuarySave.ShrineAwakened ? 1 : 0)} " +
                 $"harmony={(M03SanctuarySave.HarmonyAchieved ? 1 : 0)} " +
                 $"completeCard={(flow != null && flow.CompletionVisible)} rank=[{(flow != null ? flow.RankText : "")}]");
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

        private float YawTo(Vector3 target)
        {
            Vector3 d = target - player.transform.position;
            d.y = 0f;
            return Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
        }

        private IEnumerator Hold(float until, Action perFrame)
        {
            while (Now < until)
            {
                perFrame?.Invoke();
                yield return null;
            }
        }

        private IEnumerator WalkTo(Vector3 targetXZ, float until, bool run, float pitch, float distance,
            float stop = 0.5f)
        {
            while (Now < until)
            {
                Vector3 pos = player.transform.position;
                Vector3 d = targetXZ - pos;
                d.y = 0f;
                if (d.magnitude <= stop) break;
                Vector3 dir = d.normalized;
                float yaw = Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg;
                EaseCamera(yaw, pitch, distance, 4.5f);

                Vector3 f = orbit.transform.forward;
                f.y = 0f;
                f.Normalize();
                Vector3 r = orbit.transform.right;
                r.y = 0f;
                r.Normalize();
                float fw = Vector3.Dot(dir, f);
                float rw = Vector3.Dot(dir, r);
                var keys = new List<string>(3);
                if (fw > 0.28f) keys.Add("w");
                else if (fw < -0.28f) keys.Add("s");
                if (rw > 0.28f) keys.Add("d");
                else if (rw < -0.28f) keys.Add("a");
                if (run) keys.Add("shift");
                SetKeys(keys.Count > 0 ? string.Join("+", keys) : "");
                yield return null;
            }
            SetKeys("");
            yield return null;
        }

        private IEnumerator Jump(float until)
        {
            while (Now < until) yield return null;
            SetKeys("shift+space");
            yield return null;
            yield return null;
            yield return null;
            SetKeys("shift");
            yield return null;
        }

        /// <summary>
        /// Fade out, place the explorer on (or above) the pickup, fade back in, and make sure the
        /// shard actually landed in the save. A shard with no floor under it (the lookout deck has
        /// no collider) is picked with the feet 0.62 m below its centre, so the 0.6 m chest probe
        /// sits on it. If the regular placement missed, that fallback always collects.
        /// </summary>
        private IEnumerator ShardShot(Vector3 shardXZ, float yaw, float? y)
        {
            int before = M03SanctuarySave.CollectedShardCount;
            yield return CutTo(shardXZ, yaw, y);
            for (int i = 0; i < 10 && M03SanctuarySave.CollectedShardCount == before; i++) yield return null;
            if (M03SanctuarySave.CollectedShardCount == before)
            {
                Line($"PICKUP retry {shardXZ:F2} fromY={player.transform.position.y:F2}");
                yield return Fade(1f, 0.18f);
                Teleport(shardXZ, yaw, shardXZ.y - 0.62f);
                yield return Fade(0f, 0.30f);
                for (int i = 0; i < 10; i++) yield return null;
            }
            LogShot("shard+" + (M03SanctuarySave.CollectedShardCount - before));
        }

        private IEnumerator CutTo(Vector3 position, float yaw, float? y = null)
        {
            yield return Fade(1f, 0.22f);
            Teleport(position, yaw, y);
            yield return Fade(0f, 0.34f);
        }

        private IEnumerator Fade(float to, float seconds)
        {
            float start = fadeGroup.alpha;
            float begin = Now;
            while (Now - begin < seconds)
            {
                fadeGroup.alpha = Mathf.Lerp(start, to, (Now - begin) / seconds);
                yield return null;
            }
            fadeGroup.alpha = to;
        }

        private void Teleport(Vector3 positionXZ, float yaw, float? y = null)
        {
            SetKeys("");
            float height = y ?? GroundHeight(positionXZ.x, positionXZ.z);
            var cc = player.GetComponent<CharacterController>();
            cc.enabled = false;
            player.transform.SetPositionAndRotation(new Vector3(positionXZ.x, height + 0.05f, positionXZ.z),
                Quaternion.Euler(0f, yaw, 0f));
            cc.enabled = true;
            Physics.SyncTransforms();
            orbit.SnapToTarget();
            orbit.SetOrbitAngles(yaw, 15f);
            Line($"TELEPORT {positionXZ:F2} -> y={height:F2} yaw={yaw:F1}");
        }

        private static float GroundHeight(float x, float z)
        {
            int count = Physics.RaycastNonAlloc(new Vector3(x, 60f, z), Vector3.down, GroundHits,
                160f, ~0, QueryTriggerInteraction.Ignore);
            float best = float.NegativeInfinity;
            for (int i = 0; i < count; i++)
                if (GroundHits[i].normal.y > 0.7f)
                    best = Mathf.Max(best, GroundHits[i].point.y);
            return best > float.NegativeInfinity ? best : 0f;
        }

        private void LogShot(string tag) =>
            Line($"SHOT {tag} t={Now:F2} pos={player.transform.position:F2} " +
                 $"shards={M03SanctuarySave.CollectedShardCount}/7 lore={M03SanctuarySave.ReadLoreCount}/3 " +
                 $"landmarks={M03SanctuarySave.LandmarkCount}/3");

        // ------------------------------------------------------------------ input

        private void SetupDevices()
        {
            foreach (InputDevice device in InputSystem.devices.ToArray())
                if ((device is Keyboard || device is Mouse) && device.enabled)
                    InputSystem.DisableDevice(device);
            keyboard = InputSystem.AddDevice<Keyboard>("CP16 Keyboard");
            mouse = InputSystem.AddDevice<Mouse>("CP16 Mouse");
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
            Debug.Log("[CP16SHOW] " + line);
        }

        private float NowOrZero() => t0 <= 0f ? 0f : Now;

        private void Flush()
        {
            Directory.CreateDirectory(outputDir);
            File.WriteAllText(Path.Combine(outputDir, "timeline.log"), timeline.ToString());
        }

        private void FlushOutputs()
        {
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
