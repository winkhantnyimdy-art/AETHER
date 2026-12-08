using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Aether.M03.Editor
{
    /// <summary>
    /// Windows x64 Standalone gate. Builds exactly the enabled scene list (M025 first) and
    /// fails the batch run with a non-zero exit code when the BuildReport is not Succeeded.
    /// Batch entries:
    ///   -executeMethod Aether.M03.Editor.M03StandaloneBuild.BuildCP08
    ///   -executeMethod Aether.M03.Editor.M03StandaloneBuild.BuildCP11
    ///   -executeMethod Aether.M03.Editor.M03StandaloneBuild.BuildCP15
    /// </summary>
    public static class M03StandaloneBuild
    {
        private const string CP08OutputPath = "Builds/AETHER_CP08/AETHER.exe";
        private const string CP11OutputPath = "Builds/AETHER_CP11/AETHER.exe";
        private const string CP15OutputPath = "Builds/AETHER_CP15/AETHER.exe";
        private const string RequiredFirstScene = "Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";

        [MenuItem("AETHER/M03/Build Windows x64 (CP08 gate)")]
        public static void BuildMenu() => Build(CP08OutputPath);

        /// <summary>CP11 gate: camera foliage polish standalone.</summary>
        [MenuItem("AETHER/M03/Build Windows x64 (CP11 gate)")]
        public static void BuildCP11Menu() => BuildCP11();

        /// <summary>CP15 release: v1.0 Windows x64 package.</summary>
        [MenuItem("AETHER/M03/Build Windows x64 (CP15 release)")]
        public static void BuildCP15Menu() => BuildCP15();

        /// <summary>Batch-mode entry used by the CP08 checkpoint command line.</summary>
        public static void BuildCP08() => Build(CP08OutputPath);

        /// <summary>Batch-mode entry used by the CP11 checkpoint command line.</summary>
        public static void BuildCP11() => Build(CP11OutputPath);

        /// <summary>Batch-mode entry used by the CP15 release line.</summary>
        public static void BuildCP15() => Build(CP15OutputPath);

        private static void Build(string outputPath)
        {
            var scenes = new List<string>();
            foreach (EditorBuildSettingsScene scene in EditorBuildSettings.scenes)
                if (scene.enabled) scenes.Add(scene.path);

            if (scenes.Count == 0)
                throw new InvalidOperationException("No enabled scenes in EditorBuildSettings.");
            if (scenes[0] != RequiredFirstScene)
                throw new InvalidOperationException("Build index 0 must be " + RequiredFirstScene +
                                                    "; found " + scenes[0]);

            string output = Path.GetFullPath(outputPath);
            Directory.CreateDirectory(Path.GetDirectoryName(output));

            var options = new BuildPlayerOptions
            {
                scenes = scenes.ToArray(),
                locationPathName = output,
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.None,
            };

            BuildReport report = BuildPipeline.BuildPlayer(options);
            BuildSummary summary = report.summary;
            Debug.Log($"BUILD result={summary.result} errors={summary.totalErrors} " +
                      $"warnings={summary.totalWarnings} size={summary.totalSize} " +
                      $"time={summary.totalTime} output={outputPath} scenes={string.Join(",", scenes)}");

            if (summary.result != BuildResult.Succeeded)
                throw new Exception($"Windows build failed with {summary.totalErrors} error(s).");
        }
    }
}
