using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Aether.M01;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;using UnityEngine.InputSystem.LowLevel;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace Aether.M02.Editor
{
    /// <summary>Opt-in live-editor observation driver. Never active during ordinary play.
    /// Input goes through real Input System devices/actions; navigation never moves the transform.
    /// Explicit teleport is reserved for isolated collision probes, not route traversal.</summary>
    [InitializeOnLoad]
    public static class M02PlayDriver
    {
        private const string ActiveKey="AETHER.M02.DriverActive";
        private const string SceneKey="AETHER.M02.DriverScene";
        private const string QuitKey="AETHER.M02.QuitAfterPlay";
        private const string RootKey="AETHER.M02.DriverRoot";
        // Session-root is held in SessionState so it survives the play-mode domain reload.
        private static string Root=>SessionState.GetString(RootKey,Path.GetFullPath("Logs/M02"));
        [Serializable] public sealed class Command
        {
            public string op,keys,tag,file; public float seconds,x,y,z,dx,dy,yaw;
        }
        [Serializable] public sealed class Batch {public Command[] commands;}
        private static readonly Queue<Command> Queue=new Queue<Command>();
        private static readonly List<InputDevice> Disabled=new List<InputDevice>();
        private static Keyboard keyboard;
        private static Mouse mouse;
        private static Command running;
        private static double end,idleSince;
        private static int lastFrame=-1,frames,jumps,landings,overlaps;
        private static int peakTris,peakDraws,peakSetPass,peakBatched;
        private static float maxSpeed,minY=float.PositiveInfinity,maxY=float.NegativeInfinity;
        private static bool wasGrounded;
        private static double sampleStart;
        private static M01PlayerController player;
        private static M01OrbitCamera orbit;
        private static M01Input input;
        private static Aether.M03.M03ExplorerAnimator characterBridge;
        private static string keysHeld="";
        // CP15: runtime error budget for the release probe.
        private static int loggedErrors,loggedExceptions;

        static M02PlayDriver()
        {
            EditorApplication.update+=Update;
            EditorApplication.playModeStateChanged+=StateChanged;
            AssemblyReloadEvents.beforeAssemblyReload+=Cleanup;
            EditorApplication.quitting+=Cleanup;
        }
        public static void RunSession()=>Start(M02SceneBuilder.ScenePath);
        public static void RunM01Session()=>Start("Assets/AETHER/M01/Scenes/M01_PlayableIsland.unity");
        public const string M025ScenePath="Assets/AETHER/M02/Scenes/M02_ForestSanctuary_M025.unity";
        /// <summary>CP04 unattended windowed probe on M025: artifacts go to Logs/CP04/driver,
        /// the scene is never saved, and the editor quits when the batch ends.</summary>
        public static void RunM025Session()
        {
            SessionState.SetString(RootKey,Path.GetFullPath("Logs/CP04/driver"));
            SessionState.SetBool(QuitKey,true);
            Start(M025ScenePath);
        }
        /// <summary>CP05 verification probe: same M025 scene, artifacts under Logs/CP05/driver.</summary>
        public static void RunM025SessionCP05()
        {
            SessionState.SetString(RootKey,Path.GetFullPath("Logs/CP05/driver"));
            SessionState.SetBool(QuitKey,true);
            Start(M025ScenePath);
        }
        /// <summary>CP06 verification probe: HUD screenshots + discovery banner under Logs/CP06/driver.</summary>
        public static void RunM025SessionCP06()
        {
            SessionState.SetString(RootKey,Path.GetFullPath("Logs/CP06/driver"));
            SessionState.SetBool(QuitKey,true);
            Start(M025ScenePath);
        }
        /// <summary>CP07 verification probe: audio-source state + mute toggle under Logs/CP07/driver.</summary>
        public static void RunM025SessionCP07()
        {
            SessionState.SetString(RootKey,Path.GetFullPath("Logs/CP07/driver"));
            SessionState.SetBool(QuitKey,true);
            Start(M025ScenePath);
        }
        /// <summary>CP08 verification probe: title / pause / completion flow under Logs/CP08/driver.</summary>
        public static void RunM025SessionCP08()
        {
            SessionState.SetString(RootKey,Path.GetFullPath("Logs/CP08/driver"));
            SessionState.SetBool(QuitKey,true);
            Start(M025ScenePath);
        }
        /// <summary>CP09 verification probe: ambient wildlife modes under Logs/CP09/driver.</summary>
        public static void RunM025SessionCP09()
        {
            SessionState.SetString(RootKey,Path.GetFullPath("Logs/CP09/driver"));
            SessionState.SetBool(QuitKey,true);
            Start(M025ScenePath);
        }
        /// <summary>CP10 verification probe: second wildlife wave (deer/puffling/turtle) under Logs/CP10/driver.</summary>
        public static void RunM025SessionCP10()
        {
            SessionState.SetString(RootKey,Path.GetFullPath("Logs/CP10/driver"));
            SessionState.SetBool(QuitKey,true);
            Start(M025ScenePath);
        }
        /// <summary>CP11 verification probe: near-camera foliage occlusion + close-up wildlife under Logs/CP11/driver.</summary>
        public static void RunM025SessionCP11()
        {
            SessionState.SetString(RootKey,Path.GetFullPath("Logs/CP11/driver"));
            SessionState.SetBool(QuitKey,true);
            Start(M025ScenePath);
        }
        /// <summary>CP12 verification probe: scene optimization + close-up overdraw under Logs/CP12/driver.</summary>
        public static void RunM025SessionCP12()
        {
            SessionState.SetString(RootKey,Path.GetFullPath("Logs/CP12/driver"));
            SessionState.SetBool(QuitKey,true);
            Start(M025ScenePath);
        }
        /// <summary>CP13 verification probe: shards, lore stones and save persistence under Logs/CP13/driver.</summary>
        public static void RunM025SessionCP13()
        {
            SessionState.SetString(RootKey,Path.GetFullPath("Logs/CP13/driver"));
            SessionState.SetBool(QuitKey,true);
            Start(M025ScenePath);
        }
        /// <summary>CP14 verification probe: 100% Sanctuary Harmony finale under Logs/CP14/driver.</summary>
        public static void RunM025SessionCP14()
        {
            SessionState.SetString(RootKey,Path.GetFullPath("Logs/CP14/driver"));
            SessionState.SetBool(QuitKey,true);
            Start(M025ScenePath);
        }
        /// <summary>CP15 release probe: clean player visual + full progression checklist under Logs/CP15/driver.</summary>
        public static void RunM025SessionCP15()
        {
            SessionState.SetString(RootKey,Path.GetFullPath("Logs/CP15/driver"));
            SessionState.SetBool(QuitKey,true);
            Start(M025ScenePath);
        }
        /// <summary>CP18 probe: shard lighting ramp, footstep dust, and Photo Mode under Logs/CP18/driver.</summary>
        public static void RunM025SessionCP18()
        {
            SessionState.SetString(RootKey,Path.GetFullPath("Logs/CP18/driver"));
            SessionState.SetBool(QuitKey,true);
            Start(M025ScenePath);
        }
        private static void Start(string path)
        {
            if(EditorApplication.isPlaying) throw new InvalidOperationException("Stop play before starting a driver session.");
            Directory.CreateDirectory(Root+"/inbox");Directory.CreateDirectory(Root+"/processed");Directory.CreateDirectory(Root+"/shots");
            SessionState.SetString(SceneKey,path);SessionState.SetBool(ActiveKey,true);
            EditorSceneManager.OpenScene(path,OpenSceneMode.Single);
            EditorApplication.delayCall+=()=>{Focus();EditorApplication.EnterPlaymode();};
        }
        private static void StateChanged(PlayModeStateChange state)
        {
            if(state==PlayModeStateChange.ExitingPlayMode) Cleanup();
            if(state==PlayModeStateChange.EnteredEditMode && SessionState.GetBool(ActiveKey,false))
            {
                SessionState.SetBool(ActiveKey,false);
                Log("Driver stopped in edit mode; scene was not saved from play.");
                string next=SessionState.GetString("AETHER.M02.NextScene","");
                SessionState.SetString("AETHER.M02.NextScene","");
                if(!string.IsNullOrEmpty(next))EditorApplication.delayCall+=()=>Start(next);
            }
            if(state==PlayModeStateChange.EnteredEditMode && SessionState.GetBool(QuitKey,false))
            {
                SessionState.SetBool(QuitKey,false);
                EditorApplication.Exit(0);
            }
        }
        private static void Focus()
        {
            EditorApplication.ExecuteMenuItem("Window/General/Game");
            var type=typeof(UnityEditor.Editor).Assembly.GetType("UnityEditor.GameView");
            if(type!=null) EditorWindow.GetWindow(type).Focus();
        }
        private static void Setup()
        {
            if(SceneManager.GetActiveScene().path!=SessionState.GetString(SceneKey,"")) throw new InvalidOperationException("Wrong driver scene.");
            player=UnityEngine.Object.FindFirstObjectByType<M01PlayerController>();
            orbit=UnityEngine.Object.FindFirstObjectByType<M01OrbitCamera>();
            input=UnityEngine.Object.FindFirstObjectByType<M01Input>();
            characterBridge=UnityEngine.Object.FindFirstObjectByType<Aether.M03.M03ExplorerAnimator>();
            if(player==null||orbit==null||input==null) throw new InvalidOperationException("Missing live gameplay components.");
            loggedErrors=loggedExceptions=0;
            Application.logMessageReceivedThreaded+=HandleLogMessage;
            foreach(var device in InputSystem.devices.ToArray())
                if((device is Keyboard || device is Mouse) && device.enabled){Disabled.Add(device);InputSystem.DisableDevice(device);}
            keyboard=InputSystem.AddDevice<Keyboard>("M02ObservationKeyboard");
            mouse=InputSystem.AddDevice<Mouse>("M02ObservationMouse");
            // Scripts that read Keyboard.current / Mouse.current directly (M03 flow and the lore
            // stones) must see the synthetic devices, not the disabled physical ones.
            keyboard.MakeCurrent();mouse.MakeCurrent();
            Log("INPUT keyboard="+(keyboard!=null?keyboard.name:"null")
                +" current="+(Keyboard.current!=null?Keyboard.current.name:"null")
                +" mouseCurrent="+(Mouse.current!=null?Mouse.current.name:"null"));
            Focus();Cursor.lockState=CursorLockMode.Locked;Cursor.visible=false;
            // Probe-only: remove any editor/display frame cap so the FPS sample measures the
            // scene's real cost rather than a 60 Hz refresh lock.
            QualitySettings.vSyncCount=0;Application.targetFrameRate=1000;
            Application.runInBackground=true;
            sampleStart=Time.realtimeSinceStartupAsDouble;idleSince=sampleStart;wasGrounded=player.Grounded;
            var liveCamera=orbit.GetComponent<Camera>();
            Log("LIVE START scene="+SceneManager.GetActiveScene().path+" focus="+Application.isFocused
                +" vSync="+QualitySettings.vSyncCount+" targetFps="+Application.targetFrameRate
                +" screen="+Screen.width+"x"+Screen.height
                +" farClip="+(liveCamera!=null?liveCamera.farClipPlane:0f)
                +" clutterCull="+(liveCamera!=null&&liveCamera.layerCullDistances.Length>6?liveCamera.layerCullDistances[6]:0f)
                +" sceneViews="+Resources.FindObjectsOfTypeAll<UnityEditor.SceneView>().Length);
        }
        private static void Update()
        {
            if(!SessionState.GetBool(ActiveKey,false)||!EditorApplication.isPlaying||EditorApplication.isCompiling) return;
            try
            {
                if(keyboard==null){if(Time.frameCount<10)return;Setup();}
                // A UI-driven reload (Pause → Reset Progress) swaps the scene without going through
                // the reload op, so the cached gameplay references die with the old scene. Rebind
                // before touching them, or the probe itself throws into the driver error path.
                if(player==null||orbit==null||input==null){Rebind();if(player==null||orbit==null||input==null)return;}
                if(lastFrame==Time.frameCount)return;lastFrame=Time.frameCount;
                frames++;maxSpeed=Mathf.Max(maxSpeed,player.HorizontalSpeed);
                // Per-frame peak render load between samples: a single frame's triangle spike is
                // what stalls the GPU, so capture the max rather than the sample-instant value.
                peakTris=Mathf.Max(peakTris,UnityStats.triangles);
                peakDraws=Mathf.Max(peakDraws,UnityStats.drawCalls);
                peakSetPass=Mathf.Max(peakSetPass,UnityStats.setPassCalls);
                peakBatched=Mathf.Max(peakBatched,UnityStats.staticBatchedDrawCalls+UnityStats.dynamicBatchedDrawCalls+UnityStats.instancedBatchedDrawCalls);
                minY=Mathf.Min(minY,player.transform.position.y);maxY=Mathf.Max(maxY,player.transform.position.y);
                if(wasGrounded&&!player.Grounded&&player.VerticalSpeed>1)jumps++;
                if(!wasGrounded&&player.Grounded)landings++;
                wasGrounded=player.Grounded;
                if(Physics.CheckSphere(orbit.transform.position,.25f,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore))overlaps++;
                double now=Time.realtimeSinceStartupAsDouble;
                if(running!=null)
                {
                    if(running.op=="goto")
                    {
                        Vector3 delta=new Vector3(running.x-player.transform.position.x,0,running.z-player.transform.position.z);
                        if(delta.magnitude<.22f){Log("WAYPOINT reached "+running.tag+" "+player.transform.position.ToString("F3"));SetKeys("");running=null;end=now+.3;return;}
                        if(now>=end){Log("WAYPOINT TIMEOUT "+running.tag+" "+player.transform.position.ToString("F3"));SetKeys("");running=null;end=now+.3;return;}
                        Vector3 f=orbit.transform.forward;f.y=0;f.Normalize();Vector3 r=orbit.transform.right;r.y=0;r.Normalize();
                        float fw=Vector3.Dot(delta.normalized,f),right=Vector3.Dot(delta.normalized,r);
                        var keys=new List<string>();
                        if(fw>.28f)keys.Add("w");if(fw<-.28f)keys.Add("s");
                        if(right>.28f)keys.Add("d");if(right<-.28f)keys.Add("a");
                        SetKeys(string.Join("+",keys));return;
                    }
                    if(now<end)return;
                    SetKeys("");running=null;end=now+.3;return;
                }
                if(now<end)return;
                if(Queue.Count==0)
                {
                    var files=Directory.GetFiles(Root+"/inbox","*.json");Array.Sort(files,StringComparer.Ordinal);
                    foreach(string path in files)
                    {
                        var batch=JsonUtility.FromJson<Batch>(File.ReadAllText(path));
                        if(batch?.commands==null)throw new InvalidDataException("Expected commands array: "+path);
                        foreach(var command in batch.commands)Queue.Enqueue(command);
                        File.Move(path,Root+"/processed/"+DateTime.UtcNow.ToString("HHmmssfff")+"-"+Path.GetFileName(path));
                    }
                    if(Queue.Count==0){if(now-idleSince>900){Log("Idle timeout");Cleanup();SessionState.SetBool(ActiveKey,false);}return;}
                }
                idleSince=now;Execute(Queue.Dequeue(),now);
            }
            catch(Exception ex){Log("DRIVER ERROR "+ex);Cleanup();SessionState.SetBool(ActiveKey,false);}
        }
        private static void Execute(Command c,double now)
        {
            Log("COMMAND "+JsonUtility.ToJson(c));
            switch(c.op)
            {
                case "hold":SetKeys(c.keys??"");running=c;end=now+Math.Max(.02,c.seconds);break;
                case "wait":running=c;end=now+Math.Max(.1,c.seconds);break;
                case "goto":running=c;end=now+(c.seconds>0?c.seconds:20);break;
                case "focus":Focus();Cursor.lockState=CursorLockMode.Locked;Cursor.visible=false;end=now+.5;break;
                case "look":InputSystem.QueueStateEvent(mouse,new MouseState{delta=new Vector2(c.dx,c.dy)});end=now+.4;break;
                case "zoom":InputSystem.QueueStateEvent(mouse,new MouseState{scroll=new Vector2(0,c.dy)});end=now+.6;break;
                case "sample":Sample(c.tag);break;
                case "screenshot":
                    string name=Path.GetFileName(c.file);
                    if(string.IsNullOrEmpty(name)||File.Exists(Root+"/shots/"+name))throw new IOException("Screenshot name missing or already exists.");
                    ScreenCapture.CaptureScreenshot(Root+"/shots/"+name);end=now+1;break;
                case "teleport":
                    SetKeys("");var cc=player.GetComponent<CharacterController>();cc.enabled=false;
                    player.transform.SetPositionAndRotation(new Vector3(c.x,c.y,c.z),Quaternion.Euler(0,c.yaw,0));
                    cc.enabled=true;Physics.SyncTransforms();orbit.SnapToTarget();end=now+.4;
                    Log("ISOLATED PROBE teleport (not route evidence)");break;
                case "respawn":player.Respawn();end=now+.5;break;
                // CP13 progression probes -------------------------------------------------
                case "shard":
                {
                    var shards=UnityEngine.Object.FindObjectsByType<Aether.M03.M03LightShard>(FindObjectsSortMode.None);
                    Array.Sort(shards,(a,b)=>a.ShardId.CompareTo(b.ShardId));
                    int index=Mathf.RoundToInt(c.x);
                    if(index<0||index>=shards.Length)throw new InvalidDataException("Shard index out of range: "+index+" count="+shards.Length);
                    var shard=shards[index];
                    if(shard.Collected){Log("SHARD "+index+" already collected; skipped");running=null;end=now+.4;break;}
                    MoveProbe("SHARD "+index+" @"+shard.WorldPosition.ToString("F2"),
                        shard.WorldPosition+Vector3.down*.3f);
                    end=now+.8;break;
                }
                case "lore":
                {
                    var stones=UnityEngine.Object.FindObjectsByType<Aether.M03.M03LoreStone>(FindObjectsSortMode.None);
                    Array.Sort(stones,(a,b)=>a.LoreId.CompareTo(b.LoreId));
                    int index=Mathf.RoundToInt(c.x);
                    if(index<0||index>=stones.Length)throw new InvalidDataException("Lore index out of range: "+index+" count="+stones.Length);
                    var stone=stones[index];
                    Vector3 stand=stone.WorldPosition+new Vector3(0f,0.7f,-1.2f);
                    MoveProbe("LORE "+index+" '"+stone.InscriptionTitle+"' @"+stone.WorldPosition.ToString("F2"),stand);
                    end=now+.8;break;
                }
                case "save":
                    Log("SAVE "+Aether.M03.M03SanctuarySave.Describe()
                        +" file="+Aether.M03.M03SanctuarySave.SavePath
                        +" exists="+File.Exists(Aether.M03.M03SanctuarySave.SavePath)
                        +" bytes="+(File.Exists(Aether.M03.M03SanctuarySave.SavePath)?new FileInfo(Aether.M03.M03SanctuarySave.SavePath).Length:0)
                        +" content="+(File.Exists(Aether.M03.M03SanctuarySave.SavePath)?File.ReadAllText(Aether.M03.M03SanctuarySave.SavePath).Replace("\n"," ").Replace("\r"," "):"none"));
                    end=now+.5;break;
                case "landmark":
                {
                    // CP14: the discovery triggers are box colliders, so standing inside one is the
                    // deterministic way to exercise them. c.tag holds an optional label substring.
                    // Shard/lore teleports can incidentally cross a trigger, so match every child,
                    // not just the still-pending ones, and report whether it was already unlocked.
                    var landmarkRoute=UnityEngine.Object.FindFirstObjectByType<M02Route>();
                    if(landmarkRoute==null||landmarkRoute.DiscoveryRoot==null)throw new InvalidDataException("M02Route discovery root missing.");
                    string want=(c.tag??"").Trim();
                    BoxCollider landmarkBox=null;string landmarkLabel=null;
                    foreach(Transform child in landmarkRoute.DiscoveryRoot)
                    {
                        int split=child.name.IndexOf("::",StringComparison.Ordinal);
                        if(split<=0)continue;
                        string label=child.name.Substring(split+2);
                        if(want.Length>0&&label.IndexOf(want,StringComparison.OrdinalIgnoreCase)<0)continue;
                        var box=child.GetComponent<BoxCollider>();
                        if(box==null)continue;
                        landmarkBox=box;landmarkLabel=label;break;
                    }
                    if(landmarkBox==null)throw new InvalidDataException("No landmark matches '"+want+"'.");
                    bool wasPending=landmarkRoute.PendingDiscoveries.Contains(landmarkLabel);
                    Bounds bounds=landmarkBox.bounds;
                    Vector3 stand=new Vector3(bounds.center.x,bounds.center.y,bounds.center.z);
                    if(Physics.Raycast(bounds.center+Vector3.up*3f,Vector3.down,out RaycastHit groundHit,12f,~0,QueryTriggerInteraction.Ignore))
                        stand.y=groundHit.point.y+.05f;
                    MoveProbe("LANDMARK '"+landmarkLabel+"' pending="+wasPending+" @"+bounds.center.ToString("F2"),stand);
                    end=now+1.2;break;
                }
                case "awaken":
                {
                    // CP14: stand inside the shrine destination trigger; the route only fires once
                    // M01PlayerController reports Grounded, so aim at the trigger volume's centre
                    // (a downward ray can land on the shrine's overhang above the trigger) and let
                    // the controller settle before sampling.
                    var shrineRoute=UnityEngine.Object.FindFirstObjectByType<M02Route>();
                    if(shrineRoute==null)throw new InvalidDataException("M02Route missing.");
                    Bounds bounds=shrineRoute.DestinationBounds;
                    Vector3 stand=bounds.center+Vector3.up*.1f;
                    MoveProbe("SHRINE awake bounds="+bounds+" -> "+stand.ToString("F2"),stand);
                    end=now+3.0;break;
                }
                case "resetprogress":
                    Aether.M03.M03SanctuarySave.ResetProgress();
                    Log("RESETPROGRESS "+(Aether.M03.M03SanctuarySave.Describe()));
                    end=now+.5;break;
                case "reload":
                    SetKeys("");running=null;
                    Aether.M03.M03GameFlowUI.SkipTitleOnce=c.x>=0.5f;
                    SceneManager.sceneLoaded+=HandleReloadedScene;
                    SceneManager.LoadScene(SceneManager.GetActiveScene().buildIndex);
                    end=now+1.2;break;
                case "audit":Audit();break;
                case "cp15check":
                {
                    int wildlife=UnityEngine.Object.FindObjectsByType<Aether.M03.M03CreatureAmbient>(FindObjectsSortMode.None).Length;
                    int shardTotal=UnityEngine.Object.FindObjectsByType<Aether.M03.M03LightShard>(FindObjectsSortMode.None).Length;
                    int loreTotal=UnityEngine.Object.FindObjectsByType<Aether.M03.M03LoreStone>(FindObjectsSortMode.None).Length;
                    Transform visual=player!=null?player.transform.Find("YoungExplorer"):null;
                    int meshOutside=0,renderersOutside=0,skinned=0;
                    if(player!=null)
                    {
                        foreach(var filter in player.GetComponentsInChildren<MeshFilter>(true))
                            if(visual==null||!filter.transform.IsChildOf(visual))meshOutside++;
                        foreach(var renderer in player.GetComponentsInChildren<Renderer>(true))
                            if(visual==null||!renderer.transform.IsChildOf(visual))renderersOutside++;
                        if(visual!=null)skinned=visual.GetComponentsInChildren<SkinnedMeshRenderer>(true).Length;
                    }
                    bool rigOnly=visual!=null&&skinned>0&&meshOutside==0&&renderersOutside==0;
                    bool progression=Aether.M03.M03SanctuarySave.CollectedShardCount==7
                        &&Aether.M03.M03SanctuarySave.ReadLoreCount==3
                        &&Aether.M03.M03SanctuarySave.HarmonyAchieved;
                    bool clean=loggedErrors==0&&loggedExceptions==0;
                    bool pass=rigOnly&&wildlife==10&&progression&&clean;
                    Log($"CP15CHECK pass={pass} rigOnly={rigOnly} visual={(visual!=null?visual.name:"missing")} skinnedRenderers={skinned}"
                        +$" meshFiltersOutsideRig={meshOutside} renderersOutsideRig={renderersOutside}"
                        +$" wildlife={wildlife} shards={Aether.M03.M03SanctuarySave.CollectedShardCount}/{shardTotal}"
                        +$" lore={Aether.M03.M03SanctuarySave.ReadLoreCount}/{loreTotal}"
                        +$" landmarks={Aether.M03.M03SanctuarySave.LandmarkCount}/3"
                        +$" shrine={(Aether.M03.M03SanctuarySave.ShrineAwakened?1:0)} harmony={(Aether.M03.M03SanctuarySave.HarmonyAchieved?1:0)}"
                        +$" errors={loggedErrors} exceptions={loggedExceptions} compiling={EditorApplication.isCompiling}"+(pass?" PASS":" FAIL"));
                    end=now+.5;break;
                }
                // CP18 polish probes ------------------------------------------------------
                case "atmosphere":
                {
                    var atmosphere=UnityEngine.Object.FindFirstObjectByType<Aether.M03.M03ShardAtmosphere>();
                    Log("ATMOSPHERE ["+(c.tag??"")+"] "+(atmosphere!=null?atmosphere.DescribeState():"missing"));
                    end=now+.5;break;
                }
                case "dust":
                {
                    var dust=UnityEngine.Object.FindFirstObjectByType<Aether.M03.M03FootstepDust>();
                    Log("DUST ["+(c.tag??"")+"] "+(dust!=null?dust.DescribeState():"missing"));
                    end=now+.5;break;
                }
                case "photo":
                {
                    var photo=UnityEngine.Object.FindFirstObjectByType<Aether.M03.M03PhotoMode>();
                    Log("PHOTO ["+(c.tag??"")+"] "+(photo!=null?photo.DescribeState():"missing")+" flow="+DescribeFlow());
                    end=now+.5;break;
                }
                case "cp18check":
                {
                    var atmosphere=UnityEngine.Object.FindFirstObjectByType<Aether.M03.M03ShardAtmosphere>();
                    var dust=UnityEngine.Object.FindFirstObjectByType<Aether.M03.M03FootstepDust>();
                    var photo=UnityEngine.Object.FindFirstObjectByType<Aether.M03.M03PhotoMode>();
                    var flow=UnityEngine.Object.FindFirstObjectByType<Aether.M03.M03GameFlowUI>();
                    int wildlife=UnityEngine.Object.FindObjectsByType<Aether.M03.M03CreatureAmbient>(FindObjectsSortMode.None).Length;
                    int shards=Aether.M03.M03SanctuarySave.CollectedShardCount;
                    bool atmosphereWired=atmosphere!=null&&atmosphere.HasCompleteWiring;
                    bool atmosphereGoal=atmosphere!=null&&atmosphere.ShardTarget==7&&atmosphere.Progress01>.95f;
                    bool dustWired=dust!=null&&dust.HasCompleteWiring;
                    bool dustEmitted=dust!=null&&dust.EmissionCount>0&&dust.PeakParticles>0;
                    bool photoWired=photo!=null&&photo.HasCompleteWiring;
                    bool photoClosed=photo==null||!photo.IsActive;
                    bool photoToggled=photo!=null&&photo.ToggleCount>=1;
                    bool paused=flow!=null&&flow.PausedVisible;
                    bool timeScaleOk=Mathf.Approximately(Time.timeScale,1f);
                    bool clean=loggedErrors==0&&loggedExceptions==0;
                    bool pass=shards==7&&wildlife==10&&timeScaleOk&&!paused
                        &&atmosphereWired&&atmosphereGoal&&dustWired&&dustEmitted
                        &&photoWired&&photoClosed&&photoToggled&&clean;
                    Log($"CP18CHECK pass={pass} shards={shards}/7 wildlife={wildlife}"
                        +$" atmosphereWired={atmosphereWired} shardTarget={(atmosphere!=null?atmosphere.ShardTarget:-1)}"
                        +$" progress={(atmosphere!=null?atmosphere.Progress01:0f):F3} fireflies={(atmosphere!=null?atmosphere.FireflyParticles:-1)}"
                        +$" dustWired={dustWired} dustEmissions={(dust!=null?dust.EmissionCount:-1)}"
                        +$" dustPeak={(dust!=null?dust.PeakParticles:-1)} dustLive={(dust!=null?dust.LiveParticles:-1)}"
                        +$" photoWired={photoWired} photoClosed={photoClosed} photoToggles={(photo!=null?photo.ToggleCount:-1)}"
                        +$" paused={paused} timeScale={Time.timeScale:F2}"
                        +$" errors={loggedErrors} exceptions={loggedExceptions} compiling={EditorApplication.isCompiling}"
                        +(pass?" PASS":" FAIL"));
                    end=now+.5;break;
                }
                case "sceneview":SetSceneViews(c.x>=0.5f);end=now+.4;break;
                case "distance":orbit.SetOrbitDistance(c.x);end=now+.6;break;
                case "shadowdist":QualitySettings.shadowDistance=c.x;Log("SHADOWDIST "+QualitySettings.shadowDistance);end=now+.8;break;
                case "urpshadow":
                    if(GraphicsSettings.currentRenderPipeline is UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset urp)
                        urp.shadowDistance=c.x;
                    Log("URPSHADOW "+c.x);end=now+.8;break;
                case "casters":SetCasters(c.x>=0.5f&&c.x<1.5f,c.x>=1.5f);end=now+.8;break;
                case "ssao":SetSsao(c.x>=0.5f);end=now+.8;break;
                case "switchM01":SessionState.SetString("AETHER.M02.NextScene","Assets/AETHER/M01/Scenes/M01_PlayableIsland.unity");Cleanup();EditorApplication.ExitPlaymode();break;
                case "switchM02":SessionState.SetString("AETHER.M02.NextScene",M02SceneBuilder.ScenePath);Cleanup();EditorApplication.ExitPlaymode();break;
                case "exit":Cleanup();EditorApplication.ExitPlaymode();break;
                case "shutdown":Log("SHUTDOWN requested");SessionState.SetBool(QuitKey,true);Cleanup();EditorApplication.ExitPlaymode();break;
                default:throw new InvalidDataException("Unknown driver op: "+c.op);
            }
        }
        private static void MoveProbe(string label,Vector3 position)
        {
            // Only the progression probes reposition the player: shard pickup and lore prompts are
            // distance based, so standing on the item is the deterministic way to exercise them.
            SetKeys("");
            var cc=player.GetComponent<CharacterController>();cc.enabled=false;
            player.transform.SetPositionAndRotation(position,Quaternion.identity);
            cc.enabled=true;Physics.SyncTransforms();orbit.SnapToTarget();
            Log("PROBE TELEPORT "+label+" -> "+player.transform.position.ToString("F3"));
        }
        private static void Rebind()
        {
            player=UnityEngine.Object.FindFirstObjectByType<M01PlayerController>();
            orbit=UnityEngine.Object.FindFirstObjectByType<M01OrbitCamera>();
            input=UnityEngine.Object.FindFirstObjectByType<M01Input>();
            characterBridge=UnityEngine.Object.FindFirstObjectByType<Aether.M03.M03ExplorerAnimator>();
        }
        private static void HandleReloadedScene(Scene scene,LoadSceneMode mode)
        {
            SceneManager.sceneLoaded-=HandleReloadedScene;
            Rebind();
            Cursor.lockState=CursorLockMode.Locked;Cursor.visible=false;
            Log("RELOAD rebind player="+(player!=null)+" orbit="+(orbit!=null)+" input="+(input!=null)
                +" save="+Aether.M03.M03SanctuarySave.Describe());
        }
        private static void SetKeys(string text)
        {
            if(text==keysHeld)return;keysHeld=text;
            var keys=new List<Key>();
            foreach(string word in text.Split('+'))
            {
                switch(word.ToLowerInvariant())
                {
                    case "w":keys.Add(Key.W);break;case "s":keys.Add(Key.S);break;case "a":keys.Add(Key.A);break;case "d":keys.Add(Key.D);break;
                    case "space":keys.Add(Key.Space);break;case "shift":keys.Add(Key.LeftShift);break;case "r":keys.Add(Key.R);break;case "escape":keys.Add(Key.Escape);break;
                    case "tab":keys.Add(Key.Tab);break;
                    case "m":keys.Add(Key.M);break;
                    case "p":keys.Add(Key.P);break;
                    case "e":keys.Add(Key.E);break;
                    case "h":keys.Add(Key.H);break;
                    case "f":keys.Add(Key.F);break;
                    case "q":keys.Add(Key.Q);break;
                    case "enter":keys.Add(Key.Enter);break;
                    case "up":keys.Add(Key.UpArrow);break;
                    case "down":keys.Add(Key.DownArrow);break;
                    case "left":keys.Add(Key.LeftArrow);break;
                    case "right":keys.Add(Key.RightArrow);break;
                    case "":break;default:throw new InvalidDataException("Unknown key: "+word);
                }
            }
            InputSystem.QueueStateEvent(keyboard,new KeyboardState(keys.ToArray()));
        }
        private static void Sample(string tag)
        {
            var route=UnityEngine.Object.FindFirstObjectByType<M02Route>();var oldRoute=UnityEngine.Object.FindFirstObjectByType<M01Route>();
            double elapsed=Time.realtimeSinceStartupAsDouble-sampleStart;
            Log($"SAMPLE {tag} pos={player.transform.position:F3} grounded={player.Grounded} speed={player.HorizontalSpeed:F3} vertical={player.VerticalSpeed:F3} active={input.GameplayActive} camera={orbit.ActualDistance:F3}/{orbit.RequestedDistance:F3} yaw={orbit.transform.eulerAngles.y:F1} goal={(route!=null?route.ReachedDestination:oldRoute!=null&&oldRoute.ReachedDestination)} found={(route!=null?route.DiscoveredCount+" / "+route.TotalDiscoveries:"n/a")} pending={(route!=null?string.Join("|",route.PendingDiscoveries):"n/a")} progression={DescribeProgression()} audio={DescribeAudio()} flow={DescribeFlow()} wildlife={DescribeWildlife()} renderedTris={UnityStats.triangles} vertices={UnityStats.vertices} draws={UnityStats.drawCalls} setPass={UnityStats.setPassCalls} batchedDraws={UnityStats.staticBatchedDrawCalls + UnityStats.dynamicBatchedDrawCalls + UnityStats.instancedBatchedDrawCalls} animator={(characterBridge!=null?characterBridge.DescribeState():"none")} observedFPS={frames/Math.Max(.001,elapsed):F1} intervalMaxSpeed={maxSpeed:F3} minY={minY:F3} maxY={maxY:F3} takeoffs={jumps} landings={landings} cameraOverlapFrames={overlaps} foliage={orbit.FoliageHiddenCount}/{orbit.FoliageCandidateCount} hideRadius={orbit.FoliageHideRadius:F2} peakTris={peakTris} peakDraws={peakDraws} peakSetPass={peakSetPass} peakBatched={peakBatched}");
            sampleStart=Time.realtimeSinceStartupAsDouble;frames=jumps=landings=overlaps=0;maxSpeed=0;minY=float.PositiveInfinity;maxY=float.NegativeInfinity;
            peakTris=peakDraws=peakSetPass=peakBatched=0;
        }
        private static string DescribeProgression()
        {
            var hud=UnityEngine.Object.FindFirstObjectByType<Aether.M03.M03ExplorationHUD>();
            var shards=UnityEngine.Object.FindObjectsByType<Aether.M03.M03LightShard>(FindObjectsSortMode.None);
            int collected=0;
            foreach(var shard in shards)if(shard!=null&&shard.Collected)collected++;
            var stones=UnityEngine.Object.FindObjectsByType<Aether.M03.M03LoreStone>(FindObjectsSortMode.None);
            int readStones=0;
            foreach(var stone in stones)if(stone!=null&&stone.HasBeenRead)readStones++;
            var harmony=UnityEngine.Object.FindFirstObjectByType<Aether.M03.M03SanctuaryHarmony>();
            return $"shards={Aether.M03.M03SanctuarySave.CollectedShardCount}/7 sceneCollected={collected}/{shards.Length}"
                +$" lore={Aether.M03.M03SanctuarySave.ReadLoreCount}/3 sceneRead={readStones}/{stones.Length}"
                +$" landmarks={Aether.M03.M03SanctuarySave.LandmarkCount}/3"
                +$" camp={(Aether.M03.M03SanctuarySave.CampDiscovered?1:0)}"
                +$" lookout={(Aether.M03.M03SanctuarySave.LookoutDiscovered?1:0)}"
                +$" gorge={(Aether.M03.M03SanctuarySave.GorgeDiscovered?1:0)}"
                +$" shrine={(Aether.M03.M03SanctuarySave.ShrineAwakened?1:0)}"
                +$" harmony={(Aether.M03.M03SanctuarySave.HarmonyAchieved?1:0)}"
                +$" requirements={(Aether.M03.M03SanctuarySave.HarmonyRequirementsMet?1:0)}"
                +$" harmonyApplied={(harmony!=null&&harmony.HarmonyApplied?1:0)}"
                +$" hasSave={(Aether.M03.M03SanctuarySave.HasAnyProgress?1:0)}"
                +$" file={(File.Exists(Aether.M03.M03SanctuarySave.SavePath)?1:0)}"
                +$" hudShards={(hud!=null?hud.ShardCount:-1)} hudLore={(hud!=null&&hud.LoreOpen?1:0)}"
                +$" hudHarmony={(hud!=null&&hud.HarmonyBadgeVisible?1:0)}";
        }
        private static string DescribeAudio()
        {
            var listener=UnityEngine.Object.FindFirstObjectByType<AudioListener>();
            var manager=UnityEngine.Object.FindFirstObjectByType<Aether.M03.M03AudioManager>();
            int playing=0;var names=new List<string>();
            if(manager!=null)
                foreach(var source in manager.GetComponentsInChildren<AudioSource>(true))
                    if(source.isPlaying){playing++;names.Add(source.clip!=null?source.clip.name:"?");}
            return $"listener={(listener!=null&&listener.enabled)} manager={(manager!=null)} muted={(manager!=null&&manager.Muted)} ambient={(manager!=null&&manager.AmbientPlaying)} playing={playing}[{string.Join(",",names)}] master={AudioListener.volume:F2} steps={(manager!=null?manager.FootstepCount:0)} takeoffs={(manager!=null?manager.TakeoffCount:0)} landings={(manager!=null?manager.LandingCount:0)} chimes={(manager!=null?manager.DiscoveryChimeCount:0)} shardChimes={(manager!=null?manager.ShardChimeCount:0)} shrine={(manager!=null?manager.ShrineChordCount:0)} harmonyChords={(manager!=null?manager.HarmonyChordCount:0)}";
        }
        private static string DescribeFlow()
        {
            var flow=UnityEngine.Object.FindFirstObjectByType<Aether.M03.M03GameFlowUI>();
            if(flow==null)return "none";
            return $"title={(flow.TitleVisible?1:0)} paused={(flow.PausedVisible?1:0)} complete={(flow.CompletionVisible?1:0)} timeScale={Time.timeScale:F2} cursorLocked={(Cursor.lockState==CursorLockMode.Locked?1:0)} volume={flow.Volume01:F2} sensitivity={flow.Sensitivity01:F2} camSensitivity={(orbit!=null?orbit.MouseSensitivity:0f):F3} found={flow.DiscoveriesFound}/{flow.DiscoveriesTotal} rank=[{flow.RankText}]";
        }
        private static string DescribeWildlife()
        {
            var all=UnityEngine.Object.FindObjectsByType<Aether.M03.M03CreatureAmbient>(FindObjectsSortMode.None);
            if(all==null||all.Length==0)return "none";
            int jelly=0,moth=0,fox=0,deer=0,puffling=0,turtle=0,grounded=0;float foxDist=float.PositiveInfinity;
            foreach(var c in all)
            {
                if(c==null)continue;
                switch(c.Mode)
                {
                    case Aether.M03.M03CreatureMode.EtherFloat:jelly++;break;
                    case Aether.M03.M03CreatureMode.FlutterOrbit:moth++;break;
                    case Aether.M03.M03CreatureMode.MeadowPatrol:fox++;foxDist=Mathf.Min(foxDist,c.DistanceToPlayer);break;
                    case Aether.M03.M03CreatureMode.HerdGraze:deer++;break;
                    case Aether.M03.M03CreatureMode.HopNest:puffling++;break;
                    case Aether.M03.M03CreatureMode.SlowCrawl:turtle++;break;
                }
                if(c.isActiveAndEnabled)grounded++;
            }
            string states=string.Join("; ",all.Where(c=>c!=null).Select(c=>c.DescribeState()));
            return $"count={all.Length} jelly={jelly} moth={moth} fox={fox} deer={deer} puffling={puffling} turtle={turtle} foxPlayerDist={(float.IsInfinity(foxDist)?"inf":foxDist.ToString("F2"))} active={grounded} states=[{states}]";
        }
        private static readonly List<Renderer> casterRenderers=new List<Renderer>();
        private static readonly List<UnityEngine.Rendering.ShadowCastingMode> casterModes=new List<UnityEngine.Rendering.ShadowCastingMode>();
        private static void SetCasters(bool on,bool decorativeOnly)
        {
            // Diagnostic only: toggles renderer shadow-caster flags so a sample can attribute the
            // shadow-pass triangle share. decorativeOnly=off applies to foliage/clutter only.
            if(casterRenderers.Count==0)
                foreach(var r in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                { if(r==null)continue; casterRenderers.Add(r); casterModes.Add(r.shadowCastingMode); }
            int n=0;
            for(int i=0;i<casterRenderers.Count;i++)
            {
                var r=casterRenderers[i]; if(r==null)continue;
                var mode=on?casterModes[i]:UnityEngine.Rendering.ShadowCastingMode.Off;
                if(!on&&decorativeOnly&&!IsDecorativeClutter(r.transform))continue;
                if(r.shadowCastingMode==mode)continue;
                r.shadowCastingMode=mode;n++;
            }
            Log("CASTERS on="+on+" decorative="+decorativeOnly+" changed="+n);
        }
        private static readonly string[] DecorativeTokens={"grass","fern","bush","shrub","leaf","leaves","flower","wildflower","mushroom","pebble","clover","weed","plant","ivy","vine","sapling","glint"};
        private static bool IsDecorativeClutter(Transform t)
        {
            for(;t!=null;t=t.parent)
            {
                string n=t.name;
                if(n.StartsWith("AE_CRE_",StringComparison.OrdinalIgnoreCase)||n.Contains("Wildlife",StringComparison.OrdinalIgnoreCase))return false;
                if(n.StartsWith("AE_CH_",StringComparison.OrdinalIgnoreCase)||n.Contains("YoungExplorer",StringComparison.OrdinalIgnoreCase))return false;
                if(n.Contains("AncientTwistedTree",StringComparison.OrdinalIgnoreCase)||n.Contains("Perimeter",StringComparison.OrdinalIgnoreCase))return false;
                for(int i=0;i<DecorativeTokens.Length;i++)
                    if(n.IndexOf(DecorativeTokens[i],StringComparison.OrdinalIgnoreCase)>=0)return true;
            }
            return false;
        }
        private static void SetSsao(bool enable)
        {
            // Diagnostic only: toggles the SSAO renderer feature's depth-normals prepass at runtime
            // so a sample can attribute rendered-triangle cost between shadow, SSAO and base passes.
            int changed=0;
            foreach(var feature in Resources.FindObjectsOfTypeAll<UnityEngine.Rendering.Universal.ScriptableRendererFeature>())
            {
                if(feature==null)continue;
                if(feature.GetType().Name.IndexOf("ScreenSpaceAmbientOcclusion",StringComparison.OrdinalIgnoreCase)<0)continue;
                feature.SetActive(enable);changed++;
            }
            Log("SSAO "+enable+" features="+changed);
        }
        private static void SetSceneViews(bool show)
        {
            // The Scene view renders the play-mode scene a second time, so UnityStats counts it.
            // Closing it isolates the game camera for an honest render measurement (probe only).
            var windows=Resources.FindObjectsOfTypeAll<UnityEditor.SceneView>();
            int existing=0;
            foreach(var window in windows){if(window==null)continue;existing++;
                if(show)window.Repaint();else window.Close();}
            if(show&&existing==0)EditorWindow.GetWindow(typeof(UnityEditor.SceneView));
            Log("SCENEVIEWS now="+existing+" show="+show);
        }
        private static void Audit()
        {
            var lines=new List<string>();long triangles=0;int missing=0;
            foreach(var filter in UnityEngine.Object.FindObjectsByType<MeshFilter>(FindObjectsSortMode.None))
            {
                if(filter.sharedMesh!=null)for(int i=0;i<filter.sharedMesh.subMeshCount;i++)triangles+=(long)filter.sharedMesh.GetIndexCount(i)/3;
                var r=filter.GetComponent<Renderer>();if(r==null)continue;
                if(r.sharedMaterials.Any(m=>m==null||m.shader==null||m.shader.name.Contains("Error")))missing++;
            }
            lines.Add($"Scene triangles (all instances, all submeshes)={triangles}; missing/error material renderers={missing}");
            foreach(var collider in UnityEngine.Object.FindObjectsByType<Collider>(FindObjectsSortMode.None))
                if(!collider.isTrigger)lines.Add($"COLLIDER {collider.GetType().Name} {collider.transform.root.name} bounds={collider.bounds}");
            for(float z=3;z>=-13;z-=.25f)
            {
                var hits=Physics.RaycastAll(new Vector3(.5f,20,z),Vector3.down,60,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore);
                Array.Sort(hits,(a,b)=>a.distance.CompareTo(b.distance));
                lines.Add($"PATH x=.5 z={z:F2}: "+string.Join("; ",hits.Select(h=>$"{h.collider.transform.root.name} y={h.point.y:F3} n={h.normal:F2}")));
            }
            string path=Root+"/scene-audit-"+DateTime.UtcNow.ToString("HHmmss")+".txt";File.WriteAllLines(path,lines);Log("AUDIT "+path+" "+lines[0]);
        }
        private static void Cleanup()
        {
            Application.logMessageReceivedThreaded-=HandleLogMessage;
            if(keyboard!=null){InputSystem.QueueStateEvent(keyboard,new KeyboardState());InputSystem.RemoveDevice(keyboard);keyboard=null;}
            if(mouse!=null){InputSystem.RemoveDevice(mouse);mouse=null;}
            foreach(var device in Disabled)if(device.added)InputSystem.EnableDevice(device);
            Disabled.Clear();keysHeld="";running=null;Queue.Clear();
        }
        private static void HandleLogMessage(string condition,string stackTrace,LogType type)
        {
            if(type==LogType.Exception)loggedExceptions++;
            else if(type==LogType.Error||type==LogType.Assert)loggedErrors++;
        }
        private static void Log(string text)
        {
            Directory.CreateDirectory(Root);
            File.AppendAllText(Root+"/play-observations.log",DateTime.UtcNow.ToString("O")+" "+text+Environment.NewLine);
        }
    }
}
