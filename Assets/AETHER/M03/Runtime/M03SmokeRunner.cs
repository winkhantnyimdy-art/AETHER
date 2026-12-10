using System;
using System.Collections;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Aether.M03
{
    /// <summary>
    /// CP19 standalone smoke test. Dormant in normal play: it arms itself only when the player is
    /// launched with <c>-aetherSmoke</c>, then lets the real M025 scene boot, settle for a few
    /// seconds and quit with an explicit process exit code (0 = clean, 1 = runtime errors) that
    /// the release script asserts on. The shipped game never arms it.
    /// </summary>
    public sealed class M03SmokeRunner : MonoBehaviour
    {
        private const string Flag = "-aetherSmoke";
        private const string OutFlag = "-aetherSmokeOut";

        private static bool booted;

        private int exceptionCount;
        private int errorCount;
        private readonly StringBuilder detail = new StringBuilder();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            if (booted) return;
            string[] args = Environment.GetCommandLineArgs();
            if (Array.IndexOf(args, Flag) < 0) return;
            booted = true;
            var go = new GameObject("CP19 Smoke Runner");
            DontDestroyOnLoad(go);
            go.AddComponent<M03SmokeRunner>();
        }

        private IEnumerator Start()
        {
            Application.logMessageReceived += OnLogMessage;

            string outPath = ArgValue(OutFlag);
            if (string.IsNullOrEmpty(outPath))
                outPath = Path.Combine(Application.persistentDataPath, "cp19_smoke.log");

            float start = Time.realtimeSinceStartup;
            yield return null;
            yield return new WaitForSecondsRealtime(6f);

            string scene = SceneManager.GetActiveScene().name;
            var sb = new StringBuilder();
            sb.AppendLine("CP19 SMOKE");
            sb.AppendLine("scene=" + scene);
            sb.AppendLine("seconds=" + (Time.realtimeSinceStartup - start)
                .ToString("F2", System.Globalization.CultureInfo.InvariantCulture));
            sb.AppendLine("exceptions=" + exceptionCount);
            sb.AppendLine("errors=" + errorCount);
            sb.AppendLine("save=" + M03SanctuarySave.Describe());
            sb.AppendLine("result=" + (exceptionCount == 0 && errorCount == 0 ? "PASS" : "FAIL"));
            if (detail.Length > 0) sb.AppendLine("detail=" + detail);

            Debug.Log("[CP19SMOKE] " + sb.ToString().Replace("\r", string.Empty).Replace("\n", " | "));
            try
            {
                string dir = Path.GetDirectoryName(outPath);
                if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
                File.WriteAllText(outPath, sb.ToString());
            }
            catch (Exception exception)
            {
                Debug.LogWarning("CP19 smoke report write failed: " + exception.Message);
            }

            Application.Quit(exceptionCount == 0 && errorCount == 0 ? 0 : 1);
        }

        private void OnLogMessage(string condition, string stackTrace, LogType type)
        {
            if (type != LogType.Exception && type != LogType.Error) return;
            if (type == LogType.Exception) exceptionCount++;
            else errorCount++;
            if (detail.Length < 4000)
                detail.Append('[').Append(type).Append("] ").Append(condition).Append("; ");
        }

        private static string ArgValue(string flag)
        {
            string[] args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, flag);
            return i >= 0 && i + 1 < args.Length ? args[i + 1] : null;
        }

        private void OnDestroy()
        {
            Application.logMessageReceived -= OnLogMessage;
        }
    }
}
