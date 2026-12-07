using System;
using System.IO;
using Aether.M01;
using Aether.M02;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Aether.M03.Editor
{
    /// <summary>
    /// CP07 asset builder: procedurally synthesizes the stylized forest audio set as 44.1 kHz
    /// 16-bit PCM WAVs, applies clean import settings, and wires <see cref="M03AudioManager"/>
    /// plus a mute toast into M025. Everything is generated deterministically (fixed seeds),
    /// so re-running produces byte-identical clips and only re-imports them.
    /// Batch entry: <c>-executeMethod Aether.M03.Editor.M03AudioBuilder.BuildCP07</c>.
    /// </summary>
    public static class M03AudioBuilder
    {
        private const string ScenePath = "Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";
        private const string AudioFolder = "Assets/AETHER/M03/Audio";
        private const string ClipFolder = "Assets/AETHER/M03/Audio/Clips";
        private const string AudioRootName = "Audio Manager";
        private const string HudRootName = "Exploration HUD";
        private const string ToastName = "Audio Toast";
        private const int SampleRate = 44100;

        private static readonly Color Gold = new Color(0.949f, 0.839f, 0.620f, 1f);   // #F2D69E
        private static readonly Color BadgeBacking = new Color(0.031f, 0.075f, 0.080f, 0.55f);

        private static Font cachedFont;

        [MenuItem("AETHER/M03/Build CP07 Audio (clips + scene wiring)")]
        public static void BuildMenu()
        {
            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                return;
            Build();
        }

        /// <summary>Batch entry used by the checkpoint command line.</summary>
        public static void BuildCP07() => Build();

        private static void Build()
        {
            EnsureFolder("Assets/AETHER/M03/Audio");
            EnsureFolder(ClipFolder);

            Clips clips = GenerateClips();
            AssetDatabase.Refresh();

            Scene scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            if (!scene.IsValid()) throw new InvalidOperationException("Could not open " + ScenePath);

            M02Route route = UnityEngine.Object.FindFirstObjectByType<M02Route>();
            M01PlayerController player = UnityEngine.Object.FindFirstObjectByType<M01PlayerController>();
            if (route == null) throw new InvalidOperationException("M02Route not found in M025.");
            if (player == null) throw new InvalidOperationException("M01PlayerController not found in M025.");
            if (UnityEngine.Object.FindFirstObjectByType<AudioListener>() == null)
                Debug.LogWarning("CP07: M025 has no AudioListener; playback will be silent.");

            WireScene(route, player, clips);

            EditorSceneManager.MarkSceneDirty(scene);
            if (!EditorSceneManager.SaveScene(scene, ScenePath))
                throw new InvalidOperationException("Saving " + ScenePath + " failed.");
            AssetDatabase.SaveAssets();
            Debug.Log("CP07 BUILD OK scene=" + ScenePath +
                      " audio=" + AudioRootName + " clips=" + ClipFolder +
                      " ambience=" + clips.Ambience.length.ToString("F2") + "s");
        }

        // ------------------------------------------------------------------ scene wiring

        private static void WireScene(M02Route route, M01PlayerController player, Clips clips)
        {
            GameObject existing = GameObject.Find(AudioRootName);
            if (existing != null) UnityEngine.Object.DestroyImmediate(existing);

            var root = new GameObject(AudioRootName);
            var manager = root.AddComponent<M03AudioManager>();

            CanvasGroup toastGroup = null;
            Text toastText = null;
            GameObject hud = GameObject.Find(HudRootName);
            if (hud != null)
            {
                BuildToast(hud.transform, out toastGroup, out toastText);
            }
            else
            {
                Debug.LogWarning("CP07: " + HudRootName + " not found; mute confirmation is log-only.");
            }

            var so = new SerializedObject(manager);
            Assign(so, "route", route);
            Assign(so, "player", player);
            Assign(so, "ambienceClip", clips.Ambience);
            AssignArray(so, "footstepClips", new UnityEngine.Object[] { clips.FootstepA, clips.FootstepB });
            Assign(so, "jumpStartClip", clips.JumpStart);
            Assign(so, "jumpLandClip", clips.JumpLand);
            Assign(so, "discoveryClip", clips.DiscoveryChime);
            Assign(so, "shrineClip", clips.ShrineAwakened);
            Assign(so, "harmonyClip", clips.HarmonyFinale);
            if (toastGroup != null) Assign(so, "muteGroup", toastGroup);
            if (toastText != null) Assign(so, "muteText", toastText);
            so.ApplyModifiedPropertiesWithoutUndo();

            if (!manager.HasCompleteWiring)
                throw new InvalidOperationException("CP07 audio wiring incomplete.");
        }

        private static void BuildToast(Transform hudCanvas, out CanvasGroup group, out Text text)
        {
            Transform old = hudCanvas.Find(ToastName);
            if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);

            RectTransform rt = NewRect(ToastName, hudCanvas);
            Anchor(rt, Vector2.zero, Vector2.zero, new Vector2(40f, 74f), new Vector2(300f, 34f));

            var backing = rt.gameObject.AddComponent<Image>();
            backing.color = BadgeBacking;
            backing.raycastTarget = false;

            group = rt.gameObject.AddComponent<CanvasGroup>();
            group.alpha = 0f;
            group.interactable = false;
            group.blocksRaycasts = false;

            text = NewText("Label", rt, "Audio muted  ·  M", 16, Gold, TextAnchor.MiddleLeft);
            Stretch((RectTransform)text.transform, 14f, 10f, 0f, 0f);
        }

        // ------------------------------------------------------------------ clip generation

        private sealed class Clips
        {
            public AudioClip Ambience, FootstepA, FootstepB, JumpStart, JumpLand, DiscoveryChime, ShrineAwakened, HarmonyFinale;
        }

        private static Clips GenerateClips()
        {
            var clips = new Clips
            {
                Ambience = Bake("amb_forest_breeze", Breeze(9)),
                FootstepA = Bake("sfx_footstep_01", Footstep(4101, 88f, 810f)),
                FootstepB = Bake("sfx_footstep_02", Footstep(4102, 79f, 930f)),
                JumpStart = Bake("sfx_jump_start", JumpStart()),
                JumpLand = Bake("sfx_jump_land", JumpLand()),
                DiscoveryChime = Bake("sfx_discovery_chime", Chime()),
                ShrineAwakened = Bake("sfx_shrine_awakened", ShrineChord()),
                // CP14 finale: a warm, layered major-add9 completion chord.
                HarmonyFinale = Bake("AE_SFX_HarmonyFinale", HarmonyFinaleChord()),
            };
            return clips;
        }

        private static AudioClip Bake(string name, float[] samples)
        {
            string path = ClipFolder + "/" + name + ".wav";
            WriteWav(path, samples);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
            ConfigureImporter(path);

            float peak = 0f;
            double sum = 0;
            foreach (float s in samples)
            {
                peak = Mathf.Max(peak, Mathf.Abs(s));
                sum += s * s;
            }
            float rms = Mathf.Sqrt((float)(sum / Mathf.Max(1, samples.Length)));
            Debug.Log($"CP07 clip {name} {samples.Length / (float)SampleRate:F2}s peak={peak:F3} rms={rms:F3}");

            AudioClip clip = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
            if (clip == null) throw new InvalidOperationException("Failed to import " + path);
            return clip;
        }

        private static void ConfigureImporter(string path)
        {
            var importer = AssetImporter.GetAtPath(path) as AudioImporter;
            if (importer == null) throw new InvalidOperationException("Not an audio asset: " + path);

            AudioImporterSampleSettings settings = importer.defaultSampleSettings;
            settings.loadType = AudioClipLoadType.DecompressOnLoad;
            settings.compressionFormat = AudioCompressionFormat.PCM;
            settings.quality = 1f;
            settings.sampleRateSetting = AudioSampleRateSetting.PreserveSampleRate;
            settings.preloadAudioData = true;
            importer.defaultSampleSettings = settings;
            importer.forceToMono = true;
            importer.loadInBackground = false;
            importer.SaveAndReimport();
        }

        /// <summary>Seamless 9 s breeze: low-passed noise body with periodic gusts and rustle.</summary>
        private static float[] Breeze(int seconds)
        {
            int n = SampleRate * seconds;
            int fade = SampleRate / 2;
            int total = n + fade;
            var rng = new System.Random(6007);

            var white = new float[total];
            for (int i = 0; i < total; i++) white[i] = (float)(rng.NextDouble() * 2.0 - 1.0);

            float[] body = LowPass(white, 420f);
            body = LowPass(body, 1400f);
            float[] rustle = HighPass(white, 1900f);
            rustle = LowPass(rustle, 5200f);

            var mixed = new float[total];
            for (int i = 0; i < total; i++)
            {
                float t = (float)i / n;
                float gust = 0.56f + 0.28f * Mathf.Sin(Tau * 3f * t + 0.7f)
                                    + 0.16f * Mathf.Sin(Tau * 7f * t + 2.1f);
                float shimmer = 0.5f + 0.5f * Mathf.Sin(Tau * 13f * t + 1.3f);
                mixed[i] = body[i] * gust * 0.92f + rustle[i] * (0.055f + 0.045f * shimmer);
            }

            var loop = new float[n];
            for (int i = 0; i < n; i++)
            {
                if (i < fade)
                {
                    float k = (float)i / fade;
                    loop[i] = mixed[i] * k + mixed[n + i] * (1f - k);
                }
                else loop[i] = mixed[i];
            }

            Normalize(loop, 0.62f);
            return loop;
        }

        /// <summary>Soft earthy step: low thud + damped noise body + faint grit, no click.</summary>
        private static float[] Footstep(int seed, float thudHz, float bodyCutoff)
        {
            int n = (int)(0.24f * SampleRate);
            var rng = new System.Random(seed);
            var thud = new float[n];
            var noise = new float[n];
            for (int i = 0; i < n; i++) noise[i] = (float)(rng.NextDouble() * 2.0 - 1.0);

            float[] body = LowPass(noise, bodyCutoff);
            float[] grit = LowPass(HighPass(noise, 1900f), 4300f);
            float phase = 0f;

            for (int i = 0; i < n; i++)
            {
                float t = (float)i / SampleRate;
                float freq = thudHz * (1f + 0.28f * Mathf.Exp(-t / 0.03f));
                phase += Tau * freq / SampleRate;
                float thudEnv = Mathf.Exp(-t / 0.052f);
                float bodyEnv = Mathf.Clamp01(t / 0.004f) * Mathf.Exp(-t / 0.078f);
                float gritEnv = Mathf.Exp(-t / 0.032f);
                thud[i] = Mathf.Sin(phase) * thudEnv * 0.55f
                          + body[i] * bodyEnv * 0.52f
                          + grit[i] * gritEnv * 0.10f;
            }

            Soften(thud);
            Normalize(thud, 0.62f);
            FadeEdges(thud, 0.003f, 0.02f);
            return thud;
        }

        /// <summary>Cloth/air lift: a soft filtered noise swell with a thin upward breath.</summary>
        private static float[] JumpStart()
        {
            int n = (int)(0.38f * SampleRate);
            var rng = new System.Random(4201);
            var noise = new float[n];
            for (int i = 0; i < n; i++) noise[i] = (float)(rng.NextDouble() * 2.0 - 1.0);
            noise = LowPass(noise, 1100f);

            var buffer = new float[n];
            float phase = 0f;
            for (int i = 0; i < n; i++)
            {
                float t = (float)i / SampleRate;
                float env = Mathf.Clamp01(t / 0.075f) * Mathf.Exp(-Mathf.Max(0f, t - 0.075f) / 0.13f);
                float freq = 165f + 85f * Mathf.Clamp01(t / 0.22f);
                phase += Tau * freq / SampleRate;
                buffer[i] = noise[i] * env * 0.38f + Mathf.Sin(phase) * env * 0.07f;
            }

            Normalize(buffer, 0.5f);
            FadeEdges(buffer, 0.004f, 0.03f);
            return buffer;
        }

        /// <summary>Soft landing: low thump with an earthy noise skirt.</summary>
        private static float[] JumpLand()
        {
            int n = (int)(0.44f * SampleRate);
            var rng = new System.Random(4202);
            var noise = new float[n];
            for (int i = 0; i < n; i++) noise[i] = (float)(rng.NextDouble() * 2.0 - 1.0);
            noise = LowPass(noise, 680f);

            var buffer = new float[n];
            float phase = 0f;
            for (int i = 0; i < n; i++)
            {
                float t = (float)i / SampleRate;
                float freq = 74f - 22f * Mathf.Clamp01(t / 0.12f);
                phase += Tau * freq / SampleRate;
                float thudEnv = Mathf.Exp(-t / 0.105f);
                float skirtEnv = Mathf.Clamp01(t / 0.003f) * Mathf.Exp(-t / 0.075f);
                buffer[i] = Mathf.Sin(phase) * thudEnv * 0.62f + noise[i] * skirtEnv * 0.5f;
            }

            Soften(buffer);
            Normalize(buffer, 0.68f);
            FadeEdges(buffer, 0.004f, 0.03f);
            return buffer;
        }

        /// <summary>Warm two-note golden chime: A4 then E5, harmonic, with a soft echo tail.</summary>
        private static float[] Chime()
        {
            var buffer = Chord(new[] { 440f, 659.25f }, new[] { 0f, 0.20f },
                new[] { 0.55f, 0.62f }, 2.2f, 7001, 0.006f);
            AddEcho(buffer, 0.16f, 0.32f, 2);
            LowPassInPlace(buffer, 6200f);
            Normalize(buffer, 0.6f);
            FadeEdges(buffer, 0.002f, 0.12f);
            return buffer;
        }

        /// <summary>Resonant sanctuary chord: D3 + A3 + D4, slow swell, long decay.</summary>
        private static float[] ShrineChord()
        {
            var buffer = Chord(new[] { 146.83f, 220f, 293.66f }, new[] { 0f, 0.07f, 0.14f },
                new[] { 0.95f, 0.85f, 1.05f }, 3.4f, 7002, 0.055f);
            AddEcho(buffer, 0.22f, 0.36f, 3);
            LowPassInPlace(buffer, 5200f);
            Normalize(buffer, 0.62f);
            FadeEdges(buffer, 0.004f, 0.18f);
            return buffer;
        }

        /// <summary>
        /// CP14 celebration: a warm D-major add9 stack (D2, D3, A3, D4, F#4, A4) layered with
        /// staggered onsets and long decays, then softened with a hall-like echo tail.
        /// </summary>
        private static float[] HarmonyFinaleChord()
        {
            var buffer = Chord(
                new[] { 73.42f, 146.83f, 220f, 293.66f, 369.99f, 440f },
                new[] { 0f, 0.03f, 0.10f, 0.17f, 0.26f, 0.34f },
                new[] { 2.6f, 2.2f, 1.9f, 1.7f, 1.5f, 1.4f },
                4.9f, 7003, 0.09f);
            AddEcho(buffer, 0.23f, 0.34f, 3);
            LowPassInPlace(buffer, 6000f);
            Normalize(buffer, 0.62f);
            FadeEdges(buffer, 0.005f, 0.55f);
            return buffer;
        }

        private static float[] Chord(float[] freqs, float[] onsets, float[] decays,
            float totalSeconds, int seed, float attack)
        {
            int n = (int)(totalSeconds * SampleRate);
            var buffer = new float[n];
            var rng = new System.Random(seed);
            float[] harmonicGain = { 1f, 0.34f, 0.17f, 0.08f };

            for (int note = 0; note < freqs.Length; note++)
            {
                int start = (int)(onsets[note] * SampleRate);
                float detune = 1f + (float)((rng.NextDouble() - 0.5) * 0.004);
                for (int h = 1; h <= harmonicGain.Length; h++)
                {
                    float freq = freqs[note] * h * detune;
                    if (freq > 8000f) continue;
                    float amp = harmonicGain[h - 1] * 0.26f;
                    float phase = (float)(rng.NextDouble() * Tau);
                    float decay = Mathf.Max(0.08f, decays[note] / h);
                    for (int i = start; i < n; i++)
                    {
                        float t = (float)(i - start) / SampleRate;
                        float env = Mathf.Clamp01(t / attack) * Mathf.Exp(-t / decay);
                        if (env < 0.0006f && t > 0.05f) break;
                        buffer[i] += Mathf.Sin(phase + Tau * freq * t) * env * amp;
                    }
                }
            }
            return buffer;
        }

        private static void AddEcho(float[] buffer, float delaySeconds, float gain, int repeats)
        {
            int delay = Mathf.Max(1, (int)(delaySeconds * SampleRate));
            var source = (float[])buffer.Clone();
            for (int r = 1; r <= repeats; r++)
            {
                int shift = delay * r;
                float g = Mathf.Pow(gain, r);
                for (int i = shift; i < buffer.Length; i++) buffer[i] += source[i - shift] * g * 0.5f;
            }
        }

        // ------------------------------------------------------------------ DSP helpers

        private const float Tau = Mathf.PI * 2f;

        private static float[] LowPass(float[] input, float cutoff) => Biquad(input, cutoff, false);

        private static float[] HighPass(float[] input, float cutoff) => Biquad(input, cutoff, true);

        private static void LowPassInPlace(float[] buffer, float cutoff)
        {
            float[] filtered = Biquad(buffer, cutoff, false);
            Array.Copy(filtered, buffer, buffer.Length);
        }

        /// <summary>RBJ cookbook biquad, Q = 0.7071 (Butterworth response).</summary>
        private static float[] Biquad(float[] input, float cutoff, bool highPass)
        {
            cutoff = Mathf.Clamp(cutoff, 20f, SampleRate * 0.45f);
            float w0 = Tau * cutoff / SampleRate;
            float cosw = Mathf.Cos(w0);
            float alpha = Mathf.Sin(w0) / (2f * 0.70710678f);

            float b0, b1, b2;
            if (highPass)
            {
                b0 = (1f + cosw) * 0.5f;
                b1 = -(1f + cosw);
                b2 = b0;
            }
            else
            {
                b0 = (1f - cosw) * 0.5f;
                b1 = 1f - cosw;
                b2 = b0;
            }
            float a0 = 1f + alpha;
            float a1 = -2f * cosw;
            float a2 = 1f - alpha;

            b0 /= a0; b1 /= a0; b2 /= a0; a1 /= a0; a2 /= a0;

            var output = new float[input.Length];
            float x1 = 0f, x2 = 0f, y1 = 0f, y2 = 0f;
            for (int i = 0; i < input.Length; i++)
            {
                float x = input[i];
                float y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
                x2 = x1; x1 = x;
                y2 = y1; y1 = y;
                output[i] = y;
            }
            return output;
        }

        private static void Normalize(float[] buffer, float peakTarget)
        {
            float peak = 0f;
            foreach (float s in buffer) peak = Mathf.Max(peak, Mathf.Abs(s));
            if (peak < 1e-5f) return;
            float scale = peakTarget / peak;
            for (int i = 0; i < buffer.Length; i++) buffer[i] *= scale;
        }

        /// <summary>Soft saturation keeps the transient rounded instead of clipping.</summary>
        private static void Soften(float[] buffer)
        {
            for (int i = 0; i < buffer.Length; i++) buffer[i] = (float)Math.Tanh(buffer[i] * 1.6f) * 0.82f;
        }

        private static void FadeEdges(float[] buffer, float fadeIn, float fadeOut)
        {
            int inSamples = Mathf.Max(1, (int)(fadeIn * SampleRate));
            int outSamples = Mathf.Max(1, (int)(fadeOut * SampleRate));
            for (int i = 0; i < inSamples && i < buffer.Length; i++)
                buffer[i] *= (float)i / inSamples;
            for (int i = 0; i < outSamples && i < buffer.Length; i++)
                buffer[buffer.Length - 1 - i] *= (float)i / outSamples;
        }

        private static void WriteWav(string assetPath, float[] samples)
        {
            string full = Path.GetFullPath(assetPath);
            Directory.CreateDirectory(Path.GetDirectoryName(full));
            int dataBytes = samples.Length * 2;

            using var stream = new FileStream(full, FileMode.Create, FileAccess.Write);
            using var writer = new BinaryWriter(stream);
            writer.Write(Ascii("RIFF"));
            writer.Write(36 + dataBytes);
            writer.Write(Ascii("WAVE"));
            writer.Write(Ascii("fmt "));
            writer.Write(16);                     // PCM header size
            writer.Write((short)1);               // PCM
            writer.Write((short)1);               // mono
            writer.Write(SampleRate);
            writer.Write(SampleRate * 2);         // byte rate
            writer.Write((short)2);               // block align
            writer.Write((short)16);              // bits per sample
            writer.Write(Ascii("data"));
            writer.Write(dataBytes);
            foreach (float sample in samples)
            {
                short value = (short)Mathf.Round(Mathf.Clamp(sample, -1f, 1f) * 32767f);
                writer.Write(value);
            }
        }

        private static byte[] Ascii(string text) => System.Text.Encoding.ASCII.GetBytes(text);

        // ------------------------------------------------------------------ scene helpers

        private static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            string parent = Path.GetDirectoryName(path)?.Replace('\\', '/');
            string leaf = Path.GetFileName(path);
            if (!string.IsNullOrEmpty(parent) && !AssetDatabase.IsValidFolder(parent)) EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, leaf);
        }

        private static RectTransform NewRect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return (RectTransform)go.transform;
        }

        private static void Anchor(RectTransform rt, Vector2 anchor, Vector2 pivot, Vector2 position, Vector2 size)
        {
            rt.anchorMin = anchor;
            rt.anchorMax = anchor;
            rt.pivot = pivot;
            rt.anchoredPosition = position;
            rt.sizeDelta = size;
        }

        private static void Stretch(RectTransform rt, float left, float right, float top, float bottom)
        {
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.offsetMin = new Vector2(left, bottom);
            rt.offsetMax = new Vector2(-right, -top);
        }

        private static Text NewText(string name, Transform parent, string content, int size, Color color, TextAnchor alignment)
        {
            RectTransform rt = NewRect(name, parent);
            var text = rt.gameObject.AddComponent<Text>();
            text.font = Font;
            text.fontSize = size;
            text.color = color;
            text.alignment = alignment;
            text.text = content;
            text.raycastTarget = false;
            text.horizontalOverflow = HorizontalWrapMode.Overflow;
            text.verticalOverflow = VerticalWrapMode.Overflow;
            var shadow = rt.gameObject.AddComponent<Shadow>();
            shadow.effectColor = new Color(0f, 0f, 0f, 0.55f);
            shadow.effectDistance = new Vector2(1f, -1f);
            return text;
        }

        private static Font Font
        {
            get
            {
                if (cachedFont != null) return cachedFont;
                cachedFont = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf")
                             ?? Resources.GetBuiltinResource<Font>("Arial.ttf");
                if (cachedFont == null) throw new InvalidOperationException("No built-in UI font available.");
                return cachedFont;
            }
        }

        private static void Assign(SerializedObject so, string propertyName, UnityEngine.Object value)
        {
            SerializedProperty property = so.FindProperty(propertyName);
            if (property == null) throw new InvalidOperationException("Missing serialized field: " + propertyName);
            property.objectReferenceValue = value;
        }

        private static void AssignArray(SerializedObject so, string propertyName, UnityEngine.Object[] values)
        {
            SerializedProperty property = so.FindProperty(propertyName);
            if (property == null) throw new InvalidOperationException("Missing serialized field: " + propertyName);
            property.arraySize = values.Length;
            for (int i = 0; i < values.Length; i++)
                property.GetArrayElementAtIndex(i).objectReferenceValue = values[i];
        }
    }
}
