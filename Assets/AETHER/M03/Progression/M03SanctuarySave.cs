using System;
using System.IO;
using UnityEngine;

namespace Aether.M03
{
    /// <summary>
    /// CP13 cross-session progression store. One versioned, human-readable JSON file in
    /// <see cref="Application.persistentDataPath"/>; every write is atomic (temp file then
    /// rename, previous file kept as <c>.bak</c>) and every read is validated and falls back
    /// to the backup. All state changes are event driven, so nothing here allocates per frame.
    /// </summary>
    public static class M03SanctuarySave
    {
        // Version 2 adds "harmonyAchieved". Older (v1) files load with it false and the
        // runtime harmony detector grants it once the three shrine requirements are met.
        public const int CurrentVersion = 2;
        public const int ShardCount = 7;
        public const int LoreCount = 3;
        public const int LandmarkTotal = 3;

        /// <summary>Landmark labels used by M02Route, mapped to stable save ids.</summary>
        public const string LandmarkCamp = "Camp";
        public const string LandmarkLookout = "Lookout";
        public const string LandmarkGorge = "Gorge";

        [Serializable]
        private sealed class SaveData
        {
            public int version = CurrentVersion;
            public bool camp;
            public bool lookout;
            public bool gorge;
            public bool shrineAwakened;
            public bool harmonyAchieved;
            public bool[] shards = new bool[ShardCount];
            public bool[] lore = new bool[LoreCount];
        }

        private static SaveData data;
        private static bool loaded;

        /// <summary>Raised after a shard is collected (id 0..6) and persisted.</summary>
        public static event Action<int> ShardCollected;
        /// <summary>Raised after a lore stone is read (id 0..2) and persisted.</summary>
        public static event Action<int> LoreRead;
        /// <summary>Raised after a landmark discovery is persisted (stable save id).</summary>
        public static event Action<string> LandmarkDiscovered;
        /// <summary>Raised after the Ancient Shrine awakening is persisted.</summary>
        public static event Action ShrineAwakenedEvent;
        /// <summary>Raised the first time 100% Sanctuary Harmony is persisted.</summary>
        public static event Action HarmonyRestored;
        /// <summary>Raised after the save has been erased to a fresh state.</summary>
        public static event Action ProgressReset;

        public static string SavePath => Path.Combine(Application.persistentDataPath, "aether_save.json");
        public static string BackupPath => SavePath + ".bak";

        public static bool CampDiscovered { get { EnsureLoaded(); return data.camp; } }
        public static bool LookoutDiscovered { get { EnsureLoaded(); return data.lookout; } }
        public static bool GorgeDiscovered { get { EnsureLoaded(); return data.gorge; } }
        public static bool ShrineAwakened { get { EnsureLoaded(); return data.shrineAwakened; } }
        /// <summary>CP14: true once the 100% Sanctuary Harmony finale has been persisted.</summary>
        public static bool HarmonyAchieved { get { EnsureLoaded(); return data.harmonyAchieved; } }

        public static int LandmarkCount
        {
            get
            {
                EnsureLoaded();
                int count = 0;
                if (data.camp) count++;
                if (data.lookout) count++;
                if (data.gorge) count++;
                return count;
            }
        }

        /// <summary>CP14: all three finale requirements — shrine awakened, 7 shards, 3 inscriptions.</summary>
        public static bool HarmonyRequirementsMet
        {
            get
            {
                return ShrineAwakened && CollectedShardCount >= ShardCount && ReadLoreCount >= LoreCount;
            }
        }

        public static int CollectedShardCount
        {
            get
            {
                EnsureLoaded();
                int count = 0;
                for (int i = 0; i < data.shards.Length; i++)
                    if (data.shards[i]) count++;
                return count;
            }
        }

        public static int ReadLoreCount
        {
            get
            {
                EnsureLoaded();
                int count = 0;
                for (int i = 0; i < data.lore.Length; i++)
                    if (data.lore[i]) count++;
                return count;
            }
        }

        public static bool HasAnyProgress
        {
            get
            {
                EnsureLoaded();
                return data.camp || data.lookout || data.gorge || data.shrineAwakened
                       || CollectedShardCount > 0 || ReadLoreCount > 0;
            }
        }

        public static bool IsShardCollected(int shardId)
        {
            EnsureLoaded();
            return shardId >= 0 && shardId < data.shards.Length && data.shards[shardId];
        }

        public static bool IsLoreRead(int loreId)
        {
            EnsureLoaded();
            return loreId >= 0 && loreId < data.lore.Length && data.lore[loreId];
        }

        public static bool IsLandmarkDiscovered(string landmarkId)
        {
            EnsureLoaded();
            switch (landmarkId)
            {
                case LandmarkCamp: return data.camp;
                case LandmarkLookout: return data.lookout;
                case LandmarkGorge: return data.gorge;
                default: return false;
            }
        }

        /// <summary>Collect and persist a shard. Returns false if it was already collected.</summary>
        public static bool CollectShard(int shardId)
        {
            EnsureLoaded();
            if (shardId < 0 || shardId >= data.shards.Length || data.shards[shardId]) return false;
            data.shards[shardId] = true;
            Save();
            ShardCollected?.Invoke(shardId);
            return true;
        }

        /// <summary>Mark and persist a lore inscription as read. False if already read.</summary>
        public static bool MarkLoreRead(int loreId)
        {
            EnsureLoaded();
            if (loreId < 0 || loreId >= data.lore.Length || data.lore[loreId]) return false;
            data.lore[loreId] = true;
            Save();
            LoreRead?.Invoke(loreId);
            return true;
        }

        /// <summary>Persist a landmark discovery. Accepts a save id or an M02Route label.</summary>
        public static bool MarkLandmarkDiscovered(string landmark)
        {
            EnsureLoaded();
            string id = NormalizeLandmark(landmark);
            switch (id)
            {
                case LandmarkCamp:
                    if (data.camp) return false;
                    data.camp = true;
                    break;
                case LandmarkLookout:
                    if (data.lookout) return false;
                    data.lookout = true;
                    break;
                case LandmarkGorge:
                    if (data.gorge) return false;
                    data.gorge = true;
                    break;
                default:
                    return false;
            }
            Save();
            LandmarkDiscovered?.Invoke(id);
            return true;
        }

        public static bool MarkShrineAwakened()
        {
            EnsureLoaded();
            if (data.shrineAwakened) return false;
            data.shrineAwakened = true;
            Save();
            ShrineAwakenedEvent?.Invoke();
            return true;
        }

        /// <summary>
        /// CP14: persist 100% Sanctuary Harmony. Returns true only on the first transition, so
        /// the celebration fanfare/banner fires once and a reload restores the world quietly.
        /// </summary>
        public static bool MarkHarmonyAchieved()
        {
            EnsureLoaded();
            if (data.harmonyAchieved) return false;
            data.harmonyAchieved = true;
            Save();
            HarmonyRestored?.Invoke();
            return true;
        }

        /// <summary>Erase the save file (and its backup) and start a fresh journey.</summary>
        public static void ResetProgress()
        {
            data = new SaveData();
            loaded = true;
            try
            {
                if (File.Exists(SavePath)) File.Delete(SavePath);
                if (File.Exists(BackupPath)) File.Delete(BackupPath);
                string temp = SavePath + ".tmp";
                if (File.Exists(temp)) File.Delete(temp);
                Debug.Log("M03 save reset: " + SavePath);
            }
            catch (Exception exception)
            {
                Debug.LogWarning("M03 save reset failed: " + exception.Message);
            }
            ProgressReset?.Invoke();
        }

        /// <summary>Force a reload from disk. The driver uses this to verify persistence.</summary>
        public static void ReloadFromDisk()
        {
            loaded = false;
            EnsureLoaded();
        }

        public static string Describe()
        {
            EnsureLoaded();
            return "version=" + data.version
                   + " shards=" + CollectedShardCount + "/" + ShardCount
                   + " lore=" + ReadLoreCount + "/" + LoreCount
                   + " landmarks=" + LandmarkCount + "/" + LandmarkTotal
                   + " camp=" + (data.camp ? "1" : "0") + (data.lookout ? "1" : "0") + (data.gorge ? "1" : "0")
                   + " shrine=" + (data.shrineAwakened ? "1" : "0")
                   + " harmony=" + (data.harmonyAchieved ? "1" : "0")
                   + " path=" + SavePath;
        }

        public static string LabelForLandmark(string landmarkId)
        {
            switch (landmarkId)
            {
                case LandmarkCamp: return "Explorer camp";
                case LandmarkLookout: return "Woodland lookout";
                case LandmarkGorge: return "Gorge passage";
                default: return null;
            }
        }

        private static string NormalizeLandmark(string landmark)
        {
            if (string.IsNullOrEmpty(landmark)) return null;
            if (landmark == LandmarkCamp || landmark == LandmarkLookout || landmark == LandmarkGorge)
                return landmark;
            if (landmark.IndexOf("camp", StringComparison.OrdinalIgnoreCase) >= 0) return LandmarkCamp;
            if (landmark.IndexOf("lookout", StringComparison.OrdinalIgnoreCase) >= 0) return LandmarkLookout;
            if (landmark.IndexOf("gorge", StringComparison.OrdinalIgnoreCase) >= 0) return LandmarkGorge;
            return null;
        }

        private static void EnsureLoaded()
        {
            if (loaded) return;
            loaded = true;
            SaveData primary = Read(SavePath);
            data = primary ?? Read(BackupPath) ?? new SaveData();
        }

        private static SaveData Read(string path)
        {
            try
            {
                if (!File.Exists(path)) return null;
                string json = File.ReadAllText(path);
                if (string.IsNullOrWhiteSpace(json)) return null;
                SaveData parsed = JsonUtility.FromJson<SaveData>(json);
                if (parsed == null) return null;
                if (parsed.version > CurrentVersion)
                {
                    Debug.LogWarning("M03 save " + path + " is version " + parsed.version
                                     + ", newer than supported " + CurrentVersion + "; ignoring it.");
                    return null;
                }
                return Normalize(parsed);
            }
            catch (Exception exception)
            {
                Debug.LogWarning("M03 save read failed (" + path + "): " + exception.Message);
                return null;
            }
        }

        private static SaveData Normalize(SaveData parsed)
        {
            parsed.version = CurrentVersion;
            parsed.shards = Resize(parsed.shards, ShardCount);
            parsed.lore = Resize(parsed.lore, LoreCount);
            return parsed;
        }

        private static bool[] Resize(bool[] source, int length)
        {
            if (source != null && source.Length == length) return source;
            var result = new bool[length];
            if (source != null)
                for (int i = 0; i < length && i < source.Length; i++) result[i] = source[i];
            return result;
        }

        private static void Save()
        {
            EnsureLoaded();
            string temp = SavePath + ".tmp";
            try
            {
                File.WriteAllText(temp, JsonUtility.ToJson(data, true));
                if (File.Exists(SavePath))
                {
                    try { File.Copy(SavePath, BackupPath, true); }
                    catch (Exception) { /* the new file is still valid without a backup */ }
                    File.Delete(SavePath);
                }
                File.Move(temp, SavePath);
            }
            catch (Exception exception)
            {
                Debug.LogWarning("M03 save write failed: " + exception.Message);
            }
        }
    }
}
