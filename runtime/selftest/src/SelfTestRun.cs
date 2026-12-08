// runtime/selftest/src/SelfTestRun.cs
//
// PURPOSE: One self-test run, driven a step per frame (SelfTestDriver.Update):
//   Boot      Script Extender LibraryLoaded (subscribed in the plugin's Awake), then wait for the main menu
//             (the Handicap self-test's condition, hc/support 56c9488 HeadlessSelfTest.cs).
//   S0        boot census: one BZSTAT line per loaded BepInEx plugin (GUID, version, DLL path relative to the
//             game, SHA-256 computed from disk), every Byzantine DLL's SHA-256 in the result header, per-source
//             Info/Warning/Error counts (LogOutput.log on disk since the launch, plus the listener), Error and
//             Fatal lines of Byzantine/companion sources verbatim, the ABI guard line; every BepInPlugin GUID a
//             Byzantine/companion DLL on disk declares must be loaded with an instance (BepInEx drops a plugin
//             whose load throws WITHOUT a DependencyErrors entry, Chainloader 5.4.23); BepInEx, Unity Log and
//             Script Extender errors that name a Byzantine plugin FAIL; the batch-mode scope (subsystems the
//             installed plugins do not install in batch mode) is stated; then a disposable editor map
//             (EditorDirector.createNewMap(160, BUILD), never saved) and whether its simulation ticks.
//   S1        S0, then ScenarioS1 (placement timing and stat readback on that editor map).
//   S2        S0, then ScenarioS2 (measured travel speed on that editor map: probe, placements, eight move legs
//             sampled every SE OnTick, per-unit pace, ratios and the speed-field change series).
//   S5        S0 census, then ScenarioS5Stress at the main menu (no editor map): an ordinary skirmish with N computer
//             opponents, staged military spawns, mass move/attack orders, save + load, tick/memory measurements.
//   M1        S0 census, then ScenarioM1MapperStart at the main menu (no harness editor map): APIShared #204 in a
//             skirmish (Garrison mapper start, family-building camera policy) through the mapperstart fixture.
//   M2        S0 census, the disposable editor map, then one editor mapper start (APIShared #204, SDK OnStarted).
//   L1        S0 census, then ScenarioL1Landscape at the main menu (no harness editor map): Landscape Framework's own
//             editor self-test (armed by the runner, --landscape-verify-editor <run>\lf-out) runs and writes lf-out.
//   N1        S0 census, then ScenarioN1Naval at the main menu (no harness editor map): ByzantineNaval's own movement
//             fixture (armed by the runner) runs and writes <run>\naval-result.txt; N1 maps its verdict lines to checks.
//   H1, T1    S0 census, then ScenarioCompanionSelfTest at the main menu (0.1.66, no harness editor map): Crusader DE
//             Handicap's test-only driver (H1, -hc-selftest) or the Crusader DE Tweaker's built-in self-test (T1,
//             -cdt-selftest), both armed by the runner, drive the game and write their result into the run folder; the
//             harness maps its END line and holds the companion's own Application.Quit (CompanionQuitHold).
//   Finish    result.txt "END PASS|FAIL|INCOMPLETE", captured-log.txt, then Application.Quit().
//
// IMPORTANT FOR AI AGENTS:
// - Anything the harness cannot measure is SKIP with the reason, never PASS.
// - A stage that does not complete in time is a FAIL naming the stage; the run always ends with a result.
// - Native calls run under EngineInterface.threadLock (the game's simulation lock), as the plugins do.
//
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using BepInEx;
using BepInEx.Bootstrap;
using BepInEx.Logging;
using Mono.Cecil;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using UnityEngine;

namespace ByzantineSelfTest
{
    internal sealed class SelfTestRun
    {
        private enum Stage { WaitLibrary, MainMenu, Census, GraphicsStartup, EditorMap, WaitEditor, EditorTicks, Scenario, Done }

        internal static SelfTestRun Current;

        internal readonly Evidence Ev;
        internal readonly ManualLogSource Log;
        internal readonly LogCapture Capture;
        internal readonly GuardDecision Decision;
        internal readonly object EngineLock;
        internal readonly string GameRoot;

        private Stage _stage = Stage.WaitLibrary;
        private float _next, _deadline, _stageStart;
        private readonly float _hardDeadline;
        private readonly DateTime _armedUtc = DateTime.UtcNow;
        private bool _done;
        private int _editorTicksAt;
        private long _censusSeq = -1;   // listener sequence at the census: later companion errors are checked at the end
        private KnownIssues _known = new KnownIssues();   // <run>/known-issues.json (KnownIssues.cs), loaded at the census
        private readonly HashSet<string> _knownSeen = new HashSet<string>(StringComparer.Ordinal);   // rows that matched a line in any check
        private KnownLogMerge _knownMerge;   // one disk snapshot and capture lifetime; shared known budget accounting
        private long _readEndSeq = -1;   // listener sequence right after the census read LogOutput.log
        private ScenarioS1 _s1;
        private volatile ScenarioS2 _s2;   // read by the simulation thread (OnSimTick)
        private S3EconomicFixture _s3;
        private ScenarioS4GarrisonEditor _s4;
        private volatile ScenarioS5Stress _s5;   // read by the simulation thread (OnSimTick)
        private ScenarioN1Naval _n1;
        private ScenarioL1Landscape _l1;
        private ScenarioM1MapperStart _m1;
        private ScenarioCompanionSelfTest _companion;
        private S1DdsFactoryProfile _ddsFactoryProfile;
        private bool _graphicsWitnessReported;
        private bool _graphicsMenuSnapshotReported;

        private readonly float _hardDeadlineSeconds;   // -byz-deadline (runner: its timeout minus 90 s), default 400

        // Check names every run must report (Evidence.Expect: one never reported makes the verdict INCOMPLETE).
        internal const string CheckLibrary = "Script Extender LibraryLoaded";
        internal const string CheckMainMenu = "Main menu reached";
        internal const string CheckRefused = "No Byzantine plugin refused by BepInEx";
        internal const string CheckDeclared = "Every Byzantine plugin declared on disk is loaded";
        internal const string CheckCompanionErrors = "Byzantine/companion sources logged no Error/Fatal line";
        internal const string CheckCrossErrors = "No Unity or Script Extender error naming a Byzantine plugin";
        internal const string CheckAbiGuard = "ABI guard";
        internal const string CheckEditorMap = "Disposable editor map";
        internal const string CheckLateErrors = "Byzantine/companion sources logged no Error/Fatal line after the main menu";
        internal const string CheckGraphicsWitness = "UU DX11 initialization witness";
        internal const string CheckGraphicsProgress = "Present hook and Unity frame progress after graphics witness";

        private SelfTestRun(GuardDecision decision, ManualLogSource log, PluginInfo info)
        {
            Decision = decision;
            Log = log;
            GameRoot = Paths.GameRootPath;
            string location = info?.Location ?? typeof(SelfTestRun).Assembly.Location;
            string version = typeof(SelfTestRun).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion ?? SelfTestPlugin.Version;
            Ev = new Evidence(log, decision.RunDir, decision.RunId, decision.Scenario, version, Evidence.Sha256File(location));
            Capture = LogCapture.Install(log.SourceName, decision.GraphicsStartup);
            EngineLock = decision.GraphicsStartup ? null : typeof(global::EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)?.GetValue(null);
            _hardDeadlineSeconds = decision.DeadlineSeconds > 0 ? decision.DeadlineSeconds : SelfTestGuard.DefaultDeadlineSeconds;
            _hardDeadline = Time.realtimeSinceStartup + _hardDeadlineSeconds;
            _deadline = Time.realtimeSinceStartup + 300f;
        }

        /// <summary>Called once from the plugin's Awake for an Active guard decision.</summary>
        internal static void Arm(GuardDecision decision, ManualLogSource log, PluginInfo info)
        {
            if (Current != null) return;
            try
            {
                Current = new SelfTestRun(decision, log, info);
                Current.Begin(info);
            }
            catch
            {
                // Install may have succeeded even if the constructor/Begin failed.
                LogCapture.Instance?.RolloverWitness?.StopG0();
                throw;
            }
        }

        private void Begin(PluginInfo info)
        {
            Ev.Header($"RUN {Decision.RunId} scenario {Decision.Scenario}{(Decision.ScenarioDefaulted ? " (default)" : "")} armed {Evidence.Utc()} (batch mode {Application.isBatchMode}; deadline {_hardDeadlineSeconds:0} s)");
            Ev.Header($"harness {Path.GetFileName(info?.Location ?? "ByzantineSelfTest.dll")} {SelfTestPlugin.Guid} {Ev.Version} sha256 {Ev.Sha256}");
            Ev.Expect(CheckLibrary, CheckMainMenu, CheckRefused, CheckDeclared, CheckCompanionErrors, CheckCrossErrors, CheckAbiGuard, CheckLateErrors);
            if (Decision.GraphicsStartup) Ev.Expect(CheckGraphicsWitness, CheckGraphicsProgress);
            else if (Decision.Scenario != "S3" && Decision.Scenario != "S5" && Decision.Scenario != "N1" && Decision.Scenario != "L1" && Decision.Scenario != "M1" && CompanionSpec.For(Decision.Scenario) == null && !Decision.S3PreparedProbe) Ev.Expect(CheckEditorMap);
            if (Decision.Scenario == "N1") Ev.Expect(ScenarioN1Naval.Expected);
            if (Decision.Scenario == "L1") Ev.Expect(ScenarioL1Landscape.Expected);
            if (CompanionSpec.For(Decision.Scenario) != null) Ev.Expect(CompanionSpec.For(Decision.Scenario).CheckVerdict);
            if (Decision.Scenario == "M1") Ev.Expect(Decision.M1Baseline ? ScenarioM1MapperStart.ExpectedM1Baseline : ScenarioM1MapperStart.ExpectedM1);
            if (Decision.Scenario == "M2") Ev.Expect(ScenarioM1MapperStart.ExpectedM2);
            if (Decision.S3PreparedProbe) Ev.Expect(S3PreparedIdentityProbe.CheckName);
            if (Decision.Scenario == "S1") Ev.Expect(ScenarioS1.CheckPerf02, ScenarioS1.CheckTab);
            if (Decision.S1DdsBodyPreflight) Ev.Expect(S1DdsLoadedBodyPreflight.CheckName);
            if (Decision.S1DdsFactoryProfile) Ev.Expect(S1DdsFactoryProfile.CheckName);
            if (Decision.Scenario == "S2") Ev.Expect(S2Checks.Expected);
            if (Decision.Scenario == "S3" && Decision.S3MakeSkirmishMap) Ev.Expect(S3SkirmishMapMaker.Checks);
            else if (Decision.Scenario == "S3" && Decision.S3MakeMap) Ev.Expect(S3FixtureMapMaker.Checks);
            else if (Decision.Scenario == "S3") Ev.Expect(S3EconomicFixture.CheckMap, ScenarioS3.CheckSetup, ScenarioS3.CheckEmployment);
            if (Decision.S3RetainedCargo) Ev.Expect(S3Cargo.S3CargoRules.ChecksFor(Decision.S3CargoDemolishFaded, Decision.S3CargoNoReload, Decision.S3CargoVanilla));
            if (Decision.S3RetainedCargo) Ev.Expect(S3EconomicContract.CheckWildlifeClear);
            if (Decision.Scenario == "S5")
            {
                Ev.Expect(ScenarioS5Stress.Expected);
                if (Decision.S5PaidRecruitmentSha != null) Ev.Expect(S5PaidRecruitmentAction.CheckPurchase);
            }
            if (Decision.Scenario == "S4") Ev.Expect(ScenarioS4GarrisonEditor.CheckInputs, ScenarioS4GarrisonEditor.CheckControl, ScenarioS4GarrisonEditor.CheckGarrison, ScenarioS4GarrisonEditor.CheckCleanup);
            Ev.Json("type", "run", "scenario", Decision.Scenario, "run_dir", Decision.RunDir, "harness_version", Ev.Version, "harness_sha256", Ev.Sha256,
                "mode", Decision.GraphicsStartup ? "G0-private-desktop-graphics-startup" : Decision.S3StorageSnapshot ? "S3-storage-raw-cells" : Decision.S3PrepareOnly ? "S3-helper-prepare-only" : "batch", "graphics_flag", Decision.GraphicsStartup,
                "s3_prepare_only", Decision.S3PrepareOnly, "s3_storage_snapshot", Decision.S3StorageSnapshot, "s3_prepare_cohort_sha256", Decision.S3PrepareCohortSha,
                "batch_mode", Application.isBatchMode, "private_desktop", Decision.DesktopName, "utc", Evidence.Utc());
            Ev.Bz("registry", false, "topic", "writer", "writer", SelfTestPlugin.Guid, "fields", "none", "keys", "none", "hook", "none",
                "note", "S1 and S2 place units through the editor routes and read them back; S2 orders moves through the SE move APIs (GameTribeManagerAPI.IssueMoveHereCommand; or GameUnitManagerAPI.MoveToTile plus r_AIState=101 when the route was accepted, the installed plugins' pattern, declared in topic=s2-order-route); S3 places native economic prefabs and supplies popularity/food/iron through public APIs, then only observes employment links; no population or worker-link field is written; S5 starts a skirmish and spawns/orders/saves/loads per its own registry line (topic=s5-writes)");
            if (EngineLock == null && !Decision.GraphicsStartup && !Decision.S3PreparedProbe) Ev.Note("EngineInterface.threadLock not found: native reads run without the simulation lock");
            if (Decision.GraphicsStartup) Ev.Note("G0 boot only: no editor, input, intro bypass or simulation mutation. A UU initialization log is an entry witness; later Unity frames do not prove pixels or Present completion.");
            if (Decision.S3PrepareOnly) Ev.Note("Prepare-only: inactive typed detour identity only; no editor, capture, getter/receiver reads, Original/helper calls or Enable. Missing lock/cohort/preimage refuses.");
            if (Decision.S3StorageSnapshot) Ev.Note("Storage snapshot: separate explicit S0 opt-in; seven leased sequential raw module cells only, no world/coherence/placement authority, editor, capture, Original/helper call or Enable.");
            Ev.WriteResult(provisional: true);

            if (Decision.GraphicsStartup)
            {
                Application.runInBackground = true; // owned process only; the private desktop is never activated
                PresentCallbackProbe.Register();
                Ev.Json("type", "graphics-observer", "uu_assembly", PresentCallbackProbe.AssemblyPath,
                    "uu_sha256", PresentCallbackProbe.AssemblySha256, "always_renderer_enabled", true,
                    "run_in_background", Application.runInBackground, "draws", false);
            }

            // The intro video ending late switches the game to the front end (Handicap/Tweaker self-tests).
            if (!Decision.GraphicsStartup)
                try { global::CrusaderDE.IntroSequence.forceSkipIntro = true; } catch (Exception ex) { Ev.Note("IntroSequence.forceSkipIntro not set: " + ex.Message); }

            CrusaderLibrary.Instance.LibraryLoaded += _ => OnLibraryLoaded();
            Log.LogInfo("[ByzSelfTest] Armed: waiting for the Script Extender's LibraryLoaded.");
            SelfTestDriver.Run(Tick);
        }

        private void OnLibraryLoaded()
        {
            if (_stage != Stage.WaitLibrary) return;
            try
            {
                if (!Decision.GraphicsStartup) GameTimeManagerAPI.Instance.OnTick += OnSimTick;
                Ev.Pass(CheckLibrary, $"observed {(DateTime.UtcNow - _armedUtc).TotalSeconds:0.0} s after the harness armed; SE {SeVersion()}");
            }
            catch (Exception ex)
            {
                Ev.Fail(CheckLibrary, "the simulation tick subscription failed: " + ex.Message);
            }
            Advance(Stage.MainMenu, 300f);
        }

        private void OnSimTick(int tick)
        {
            SelfTestDriver.OnSimTick(tick);
            Ev.SimTick = SelfTestDriver.Ticks;
            _s2?.OnSimTick(tick, SelfTestDriver.Ticks);
            _s5?.OnSimTick(tick);
        }

        internal static string SeVersion()
        {
            try { return Chainloader.PluginInfos.TryGetValue("000shcdese", out var se) ? se.Metadata.Version.ToString() : "not loaded"; }
            catch { return "?"; }
        }

        /// <summary>Seconds until the run's hard deadline (-byz-deadline).</summary>
        internal float SecondsLeft => _hardDeadline - Time.realtimeSinceStartup;

        private string ScenarioProgress => _s1 != null ? _s1.Progress : _s2 != null ? _s2.Progress : _s3 != null ? _s3.Progress : _s4 != null ? _s4.Progress : _s5 != null ? _s5.Progress : _n1 != null ? _n1.Progress : _l1 != null ? _l1.Progress : _m1 != null ? _m1.Progress : _companion != null ? _companion.Progress : null;

        private void Advance(Stage stage, float seconds)
        {
            _stage = stage;
            _stageStart = Time.realtimeSinceStartup;
            _deadline = _stageStart + seconds;
        }

        // ------------------------------------------------------------------ driver

        private void Tick()
        {
            if (_done) return;
            try
            {
                float now = Time.realtimeSinceStartup;
                if (Decision.GraphicsStartup && !_graphicsMenuSnapshotReported && Capture.MenuLinked)
                {
                    _graphicsMenuSnapshotReported = true;
                    ReportGraphicsMenuSnapshot("first-menu-link");
                }
                if (now > _hardDeadline) { if (Decision.GraphicsStartup) ReportGraphicsMenuSnapshot("hard-deadline"); Ev.Fail("Run time", $"the whole run passed its {_hardDeadlineSeconds:0} s deadline at stage {_stage}{(ScenarioProgress != null ? " (" + ScenarioProgress + ")" : "")}"); Finish(); return; }
                if (_stage != Stage.Scenario && now > _deadline) { if (Decision.GraphicsStartup) ReportGraphicsMenuSnapshot("stage-deadline"); Ev.Fail("Stage " + _stage, "did not complete in time"); Finish(); return; }
                if (_stage == Stage.Scenario) { if (_s1 != null ? _s1.Tick(now) : _s2 != null ? _s2.Tick(now) : _s3 != null ? _s3.Tick(now) : _s5 != null ? _s5.Tick(now) : _n1 != null ? _n1.Tick(now) : _l1 != null ? _l1.Tick(now) : _m1 != null ? _m1.Tick(now) : _companion != null ? _companion.Tick(now) : _s4.Tick(now)) Finish(); return; }
                bool graphicsStage = _stage == Stage.GraphicsStartup;
                if (now < _next)
                {
                    if (graphicsStage) TickGraphicsStartup();
                    return;
                }
                _next = now + 0.25f;

                var vm = ViewModelReadiness.ReadLoaded();
                Capture.RolloverWitness?.Observe(vm, global::CrusaderDE.MainViewModel.viewModelLoaded, SelfTestDriver.FrameNumber,
                    DateTime.UtcNow.Ticks, LogCapture.Clock.ElapsedTicks, System.Threading.Thread.CurrentThread.ManagedThreadId);
                if (graphicsStage) { TickGraphicsStartup(); return; }
                switch (_stage)
                {
                    case Stage.WaitLibrary:
                        return;

                    case Stage.MainMenu:
                        if (vm == null || !global::CrusaderDE.MainViewModel.viewModelLoaded || vm.HUDmain == null || vm.IngameUI == null ||
                            global::Director.instance == null || global::EditorDirector.instance == null || global::GameMap.instance == null) return;
                        if (Decision.GraphicsStartup && !GraphicsMenuReady()) return;
                        if (!Decision.GraphicsStartup && vm.Intro_Sequence != null) vm.Intro_Sequence.ForceStopVideo();
                        Ev.Pass(CheckMainMenu, $"{(DateTime.UtcNow - _armedUtc).TotalSeconds:0.0} s after the harness armed (view model, HUD, Director, EditorDirector, GameMap present)");
                        Advance(Stage.Census, 60f);
                        return;

                    case Stage.Census:
                        Census();
                        if (Decision.S3PreparedProbe)
                        {
                            S3PreparedIdentityProbe.Run(this);
                            Finish(); // Boot-only: no EditorMap, ScenarioS3, capture or helper call.
                            return;
                        }
                        if (Decision.S1DdsFactoryProfile && !S1DdsFactoryProfile.TryStart(this, out _ddsFactoryProfile)) { Finish(); return; }
                        if (Decision.S1DdsBodyPreflight && !S1DdsLoadedBodyPreflight.Run(this)) { Finish(); return; }
                        if (Decision.Scenario == "S3")
                        {
                            _s3 = new S3EconomicFixture(this);
                            _stage = Stage.Scenario;
                            return;
                        }
                        if (Decision.Scenario == "S5")
                        {
                            _s5 = new ScenarioS5Stress(this);
                            _stage = Stage.Scenario;
                            return;
                        }
                        if (Decision.Scenario == "N1")
                        {
                            _n1 = new ScenarioN1Naval(this); // the naval fixture creates its own editor map
                            _stage = Stage.Scenario;
                            return;
                        }
                        if (Decision.Scenario == "M1")
                        {
                            _m1 = new ScenarioM1MapperStart(this, editorStage: false); // starts its own skirmish
                            _stage = Stage.Scenario;
                            return;
                        }
                        if (CompanionSpec.For(Decision.Scenario) != null)
                        {
                            _companion = new ScenarioCompanionSelfTest(this, CompanionSpec.For(Decision.Scenario)); // the companion drives the game itself
                            _stage = Stage.Scenario;
                            return;
                        }
                        if (Decision.Scenario == "L1")
                        {
                            _l1 = new ScenarioL1Landscape(this); // Landscape Framework's self-test creates its own editor map
                            _stage = Stage.Scenario;
                            return;
                        }
                        Advance(Decision.GraphicsStartup ? Stage.GraphicsStartup : Stage.EditorMap, 30f);
                        return;

                    case Stage.EditorMap:
                        if (global::Director.instance.SimRunning) throw new InvalidOperationException("a map is already running at the main menu");
                        global::Director.instance.SetWaitCursor();
                        vm.InitNewScene(global::Enums.SceneIDS.MapEditor);
                        global::EditorDirector.instance.createNewMap(160, global::Enums.GameModes.BUILD, false, false);
                        Ev.Note("Created a disposable editor map (160, BUILD; never saved)");
                        Advance(Stage.WaitEditor, 120f);
                        _next = now + 2f;
                        return;

                    case Stage.WaitEditor:
                        if (!vm.IsMapEditorMode || !global::Director.instance.SimRunning) return;
                        Ev.Pass(CheckEditorMap, $"editor mode and simulation running {now - _stageStart:0.0} s after createNewMap; editor player {(global::EditorDirector.instance.ActivePlayerID)}");
                        _editorTicksAt = SelfTestDriver.Ticks;
                        Advance(Stage.EditorTicks, 30f);
                        _next = now + 3f;
                        return;

                    case Stage.EditorTicks:
                        int ticks = SelfTestDriver.Ticks - _editorTicksAt;
                        Ev.Note($"Editor simulation: {ticks} SE OnTick calls in the 3 s after the editor map started (paused {(global::Director.instance.Paused)})");
                        Ev.Bz("counter", false, "topic", "editor-sim", "ticks_3s", ticks, "paused", global::Director.instance.Paused);
                        if (Decision.Scenario == "S1")
                        {
                            _s1 = new ScenarioS1(this);
                            _stage = Stage.Scenario;
                            return;
                        }
                        if (Decision.Scenario == "S2")
                        {
                            _s2 = new ScenarioS2(this);
                            _stage = Stage.Scenario;
                            return;
                        }
                        if (Decision.Scenario == "S4")
                        {
                            _s4 = new ScenarioS4GarrisonEditor(this);
                            _stage = Stage.Scenario;
                            return;
                        }
                        if (Decision.Scenario == "M2")
                        {
                            _m1 = new ScenarioM1MapperStart(this, editorStage: true);
                            _stage = Stage.Scenario;
                            return;
                        }
                        Finish();
                        return;
                }
            }
            catch (Exception ex)
            {
                Ev.Bz("fault", true, "topic", "exception", "stage", _stage.ToString(), "error", ex.GetType().Name, "message", ex.Message);
                Ev.Fail("Stage " + _stage, "exception: " + ex);
                Finish();
            }
        }

        // ------------------------------------------------------------------ S0 census
        private bool GraphicsMenuReady()
        {
            return ReadGraphicsMenuSnapshot().Ready;
        }

        private GraphicsMenuSnapshot ReadGraphicsMenuSnapshot()
        {
            var vm = ViewModelReadiness.ReadLoaded();
            var director = global::Director.instance;
            return new GraphicsMenuSnapshot(Capture.MenuLinked, vm != null, global::CrusaderDE.MainViewModel.viewModelLoaded,
                vm?.HUDmain != null, vm?.IngameUI != null, director != null,
                global::EditorDirector.instance != null, global::GameMap.instance != null,
                vm?.IsMapEditorMode, director?.SimRunning);
        }

        private void ReportGraphicsMenuSnapshot(string reason)
        {
            var state = ReadGraphicsMenuSnapshot();
            Ev.Json("type", "graphics-menu-readiness", "reason", reason, "ready", state.Ready,
                "menu_linked", state.MenuLinked, "view_model_present", state.ViewModelPresent,
                "view_model_loaded", state.ViewModelLoaded, "hud_present", state.HudPresent,
                "ingame_ui_present", state.IngameUiPresent, "director_present", state.DirectorPresent,
                "editor_director_present", state.EditorDirectorPresent, "game_map_present", state.GameMapPresent,
                "is_map_editor_mode", state.IsMapEditorMode, "simulation_running", state.SimulationRunning,
                "frame", SelfTestDriver.FrameNumber, "stage", _stage.ToString());
        }

        private void TickGraphicsStartup()
        {
            var progress = Capture.GraphicsStartup;
            PresentCallbackProbe.Sample(progress);
            var status = progress.Sample(GraphicsMenuReady(), SelfTestDriver.FrameNumber, LogCapture.Clock.Elapsed.TotalSeconds);
            if (progress.MarkerSeen && !_graphicsWitnessReported)
            {
                _graphicsWitnessReported = true;
                Ev.Pass(CheckGraphicsWitness, "observed exact passive [UU-ImGUI API] dx11 init ok log; this is not Present completion");
            }
            if (status == GraphicsStartupStatus.Waiting) return;
            if (status == GraphicsStartupStatus.Passed)
                Ev.Pass(CheckGraphicsProgress, $"main menu ready; {progress.FramesAfterMarker} Unity Updates and {progress.LaterPresentCallbacks} later same-thread Present-hook callbacks over {progress.PresentSeconds:0.000}s; no pixels/current-Present-completion claim");
            else
            {
                if (!_graphicsWitnessReported) Ev.Fail(CheckGraphicsWitness, progress.FailureReason);
                Ev.Fail(CheckGraphicsProgress, progress.FailureReason);
            }
            Finish();
        }


        /// <summary>
        /// GitHub #60: each plugin loaded after this one, from its BepInEx "Loading [..]" line to the next one (its
        /// constructor and Awake; Start runs after the chainloader), then the chainloader end to the SE frontend link.
        /// Batch mode: no rendering, so the game's own share differs from a windowed start.
        /// </summary>
        private void StartupTimeline()
        {
            var marks = Capture.StartupMarks();
            if (marks.Count == 0)
            {
                Ev.Note("Startup timeline (GitHub #60): no plugin-load line was captured (the capture starts in this plugin's Awake)");
                return;
            }
            double Ms(StartupMark a, StartupMark b) => (b.StopwatchTicks - a.StopwatchTicks) * 1000.0 / System.Diagnostics.Stopwatch.Frequency;
            var loads = new List<(string Name, double Ms)>();
            for (int i = 0; i + 1 < marks.Count; i++)
            {
                if (!marks[i].Text.StartsWith("Loading [", StringComparison.Ordinal)) continue;
                string name = marks[i].Text.Substring("Loading [".Length).TrimEnd(']');
                double ms = Ms(marks[i], marks[i + 1]);
                loads.Add((name, ms));
                Ev.Bz("summary", false, "topic", "startup", "plugin", name, "load_ms", Math.Round(ms, 1), "utc", marks[i].Utc);
            }
            StartupMark done = marks.FirstOrDefault(m => m.Text.StartsWith("Chainloader startup complete", StringComparison.Ordinal));
            StartupMark link = marks.FirstOrDefault(m => m.Text == LogCapture.MenuLinkText);
            string tail = done != null && link != null ? $"; chainloader complete -> frontend link {Ms(done, link) / 1000:0.000} s (plugin Start, game init)"
                : link == null ? "; frontend link not seen yet" : "";
            string slowest = string.Join(", ", loads.OrderByDescending(l => l.Ms).Take(6).Select(l => $"{l.Name} {l.Ms:0} ms"));
            Ev.Note($"Startup timeline (batch mode, GitHub #60): {loads.Count} plugins loaded after this one in {loads.Sum(l => l.Ms) / 1000:0.000} s " +
                $"(constructor and Awake each); slowest: {slowest}{tail}");
            if (done != null && link != null)
                Ev.Bz("summary", false, "topic", "startup", "plugin", "(chainloader complete -> frontend link)", "load_ms", Math.Round(Ms(done, link), 1), "utc", done.Utc);
        }

        private void Census()
        {
            // Loaded plugins.
            var infos = Chainloader.PluginInfos.Values.Where(p => p != null).OrderBy(p => p.Metadata.GUID, StringComparer.Ordinal).ToList();
            var byzantineNames = new List<string>();
            foreach (PluginInfo p in infos)
            {
                string location = p.Location ?? "";
                string rel = Relative(location);
                string sha = File.Exists(location) ? Evidence.Sha256File(location) : "missing";
                string informational = null;
                try { informational = p.Instance?.GetType().Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion; } catch { }
                bool companion = IsCompanionPlugin(p);
                if (companion)
                {
                    Capture.AddCompanionSource(p.Metadata.Name);
                    byzantineNames.Add(p.Metadata.GUID);
                }
                Ev.Bz("summary", false, "topic", "plugin", "guid", p.Metadata.GUID, "name", p.Metadata.Name, "version", p.Metadata.Version.ToString(),
                    "informational", informational ?? "-", "path", rel, "sha256_file", sha, "companion", companion,
                    "instance", !ReferenceEquals(p.Instance, null), "unity_alive", UnityAlive(p));
            }
            Ev.Note($"Loaded BepInEx plugins: {infos.Count} ({byzantineNames.Count} Byzantine/companion: {string.Join(", ", byzantineNames)})");
            StartupTimeline();

            // Every Byzantine/companion DLL on disk, with its SHA-256, in the result header.
            var dlls = new List<string>();
            try
            {
                foreach (string f in Directory.GetFiles(Paths.PluginPath, "*.dll", SearchOption.AllDirectories))
                {
                    string name = Path.GetFileNameWithoutExtension(f);
                    if (name.StartsWith("Byzantine", StringComparison.OrdinalIgnoreCase) || name == "StrongholdStaticPreview" || name == "HospitallerTest")
                        dlls.Add(f);
                }
            }
            catch (Exception ex) { Ev.Note("Plugin folder scan failed: " + ex.Message); }
            dlls.Sort(StringComparer.OrdinalIgnoreCase);
            foreach (string f in dlls)
            {
                PluginInfo owner = infos.FirstOrDefault(p => string.Equals(Path.GetFullPath(p.Location ?? ""), Path.GetFullPath(f), StringComparison.OrdinalIgnoreCase));
                string sha = Evidence.Sha256File(f);
                Ev.Header($"dll {Relative(f)} sha256 {sha}{(owner != null ? $" plugin {owner.Metadata.GUID} {owner.Metadata.Version}" : " (not a loaded plugin: library or not loaded)")}");
                Ev.Json("type", "dll", "path", Relative(f), "sha256", sha, "plugin", owner?.Metadata.GUID, "version", owner?.Metadata.Version.ToString());
            }

            // Every BepInPlugin GUID a Byzantine/companion DLL on disk declares must be loaded with an instance.
            DeclaredVersusLoaded();

            LoadKnownIssues();

            // The census cut: listener lines up to censusSeq belong to the census checks, later ones to CheckLateErrors
            // (Finish). Taken BEFORE the disk read, so a line logged while LogOutput.log is read or the DLLs are hashed
            // falls after the cut instead of between the two (review 2026-10-13). The read-end cut is retained as
            // timing context; it does not prove disk/listener occurrence identity or a completed writer flush.
            long censusSeq = Capture.LastSeq;

            // Observed LogOutput.log entries since launch; a concurrent writer/flush is not a completeness fence.
            List<LogCapture.DiskEntry> disk = LogCapture.ReadDiskLog(out string diskError);
            _readEndSeq = Capture.LastSeq;
            _knownMerge = new KnownLogMerge(_known, _readEndSeq);

            // Plugins BepInEx refused. Chainloader.DependencyErrors holds missing/incompatible dependencies only; a
            // plugin whose assembly load or AddComponent throws is removed from PluginInfos and logged as
            // "Error loading [<name> <version>] : ..." under the source BepInEx, without a DependencyErrors entry.
            List<string> depErrors = Chainloader.DependencyErrors ?? new List<string>();
            var refused = depErrors.Where(e => LogCapture.ByzantineText.IsMatch(e)).Select(e => "DependencyErrors: " + e).ToList();
            if (diskError == null)
                foreach (var e in disk)
                    if (e.Source == "BepInEx" && LogCapture.ByzantineText.IsMatch(e.Text) &&
                        (e.Level == "Error" || e.Level == "Fatal" || (e.Level == "Warning" && (e.Text.StartsWith("Skipping", StringComparison.Ordinal) || e.Text.StartsWith("Could not load", StringComparison.Ordinal)))))
                        refused.Add($"LogOutput.log line {e.LineNumber} [{e.Level}:BepInEx] {e.Text}");
            foreach (var l in Capture.Lines(0).Where(l => l.Seq <= censusSeq && l.Cross && l.Source == "BepInEx" && (l.Level == "Error" || l.Level == "Fatal")))
                refused.Add($"listener [{l.Level}:BepInEx] {l.Text}");
            refused = refused.Distinct().ToList();
            string refusedBasis = $"Chainloader.DependencyErrors ({depErrors.Count} in total) and BepInEx's own Error/Fatal/'Skipping'/'Could not load' lines naming a Byzantine plugin" +
                                  (diskError == null ? " in LogOutput.log and the listener" : " in the listener only (LogOutput.log unreadable: " + diskError + ")");
            if (refused.Count > 0) Ev.Fail(CheckRefused, string.Join(" | ", refused));
            else if (diskError != null) Ev.Skip(CheckRefused, refusedBasis);
            else Ev.Pass(CheckRefused, "none in " + refusedBasis);
            foreach (string e in depErrors.Where(e => !LogCapture.ByzantineText.IsMatch(e))) Ev.Note("BepInEx dependency error (not Byzantine): " + e);

            if (diskError != null)
            {
                Ev.Skip(CheckCompanionErrors, "LogOutput.log not readable: " + diskError);
                Ev.Skip(CheckAbiGuard, "LogOutput.log not readable: " + diskError);
            }
            else
            {
                var bySource = new SortedDictionary<string, int[]>(StringComparer.Ordinal);
                var errors = new List<string>();
                var known = new List<string>();
                var ambiguous = new List<string>();
                var seErrors = new List<string>();
                string abiLine = null;
                foreach (var e in disk)
                {
                    if (!bySource.TryGetValue(e.Source, out int[] c)) bySource[e.Source] = c = new int[6];
                    c[LogCapture.LevelIndex(e.Level)]++;
                    bool bad = e.Level == "Error" || e.Level == "Fatal";
                    if (bad && Capture.IsCompanion(e.Source))
                    {
                        string verbatim = $"line {e.LineNumber} [{e.Level}:{e.Source}] {e.Text}";
                        if (IsLogError(_knownMerge.Disk(e.LineNumber, e.Source, e.Level, e.Text), verbatim,
                            CheckCompanionErrors, "disk", e.LineNumber, known, ambiguous)) errors.Add(verbatim);
                    }
                    else if (bad && e.Source.IndexOf("SHCDE-SE", StringComparison.Ordinal) >= 0) seErrors.Add($"line {e.LineNumber} {e.Text}");
                    if (e.Text.StartsWith("ABI guard:", StringComparison.Ordinal)) abiLine = e.Text;
                }
                // The listener may include unflushed events or copies of disk entries. Equal text alone cannot
                // distinguish those cases, including a disk event from before our listener was attached.
                foreach (var l in Capture.Lines(0).Where(l => l.Seq <= censusSeq && !l.Cross && Capture.IsCompanion(l.Source) && (l.Level == "Error" || l.Level == "Fatal")))
                {
                    string verbatim = $"listener {l.Utc} [{l.Level}:{l.Source}] {l.Text}";
                    if (IsLogError(_knownMerge.Listener(l.Seq, l.Source, l.Level, l.Text, KnownLogPhase.CompanionCensus),
                        verbatim, CheckCompanionErrors, "listener", l.Seq, known, ambiguous)) errors.Add(verbatim);
                }
                foreach (var kv in bySource)
                    Ev.Bz("counter", false, "topic", "log-source", "from", "LogOutput.log", "source", kv.Key, "companion", Capture.IsCompanion(kv.Key),
                        "fatal", kv.Value[0], "error", kv.Value[1], "warning", kv.Value[2], "message", kv.Value[3], "info", kv.Value[4]);
                Ev.Note($"LogOutput.log at census: {disk.Count} entries from {bySource.Count} sources");
                if (KnownLogMerge.Verdict(errors.Count, ambiguous.Count) == KnownLogCheckVerdict.Incomplete)
                    Ev.Skip(CheckCompanionErrors, "Occurrence accounting incomplete" + AmbiguitySuffix(ambiguous));
                else if (errors.Count == 0) Ev.Pass(CheckCompanionErrors, $"{bySource.Count(kv => Capture.IsCompanion(kv.Key))} companion sources checked in LogOutput.log and retained listener records up to the main menu" + KnownSuffix(known));
                else
                {
                    foreach (string e in errors) Ev.Bz("fault", true, "topic", "log-error", "line", e);
                    Ev.Fail(CheckCompanionErrors, $"{errors.Count} line(s), verbatim: " + string.Join(" || ", errors) + KnownSuffix(known) + AmbiguitySuffix(ambiguous));
                }
                foreach (string e in seErrors.Take(20)) Ev.Note("Script Extender error line (not a Byzantine source): " + e);
                if (abiLine == null) Ev.Skip(CheckAbiGuard, "no 'ABI guard:' line in LogOutput.log (ByzantineAbiGuard not installed or not run yet)");
                else if (abiLine.IndexOf("INCOMPATIBLE", StringComparison.OrdinalIgnoreCase) >= 0) Ev.Fail(CheckAbiGuard, abiLine);
                else Ev.Pass(CheckAbiGuard, abiLine);
            }

            // Errors of other sources that name a Byzantine plugin: Unity Log (exceptions thrown in a Byzantine
            // Awake/Update/hook; only the listener sees them, BepInEx.cfg WriteUnityLog=false) and the Script
            // Extender (subscriber exceptions) on disk and in the listener. The SE asset-mod "no info.json" scan
            // line is a packaging NOTE (LogCapture.IsSeAssetModNote).
            var cross = new List<string>();
            var crossKnown = new List<string>();
            var crossAmbiguous = new List<string>();
            var packaging = new List<string>();
            if (diskError == null)
                foreach (var e in disk)
                {
                    if (e.Source != "SHCDE-SE" || (e.Level != "Error" && e.Level != "Fatal") || !LogCapture.ByzantineText.IsMatch(e.Text)) continue;
                    if (LogCapture.IsSeAssetModNote(e.Source, e.Text)) { packaging.Add(e.Text); continue; }
                    string verbatim = $"LogOutput.log line {e.LineNumber} [{e.Level}:SHCDE-SE] {e.Text}";
                    if (IsLogError(_knownMerge.Disk(e.LineNumber, e.Source, e.Level, e.Text), verbatim,
                        CheckCrossErrors, "disk", e.LineNumber, crossKnown, crossAmbiguous)) cross.Add(verbatim);
                }
            foreach (var l in Capture.Lines(0).Where(l => l.Seq <= censusSeq && l.Cross && l.Source != "BepInEx" && (l.Level == "Error" || l.Level == "Fatal")))
            {
                string verbatim = $"listener {l.Utc} [{l.Level}:{l.Source}] {l.Text}";
                if (IsLogError(_knownMerge.Listener(l.Seq, l.Source, l.Level, l.Text, KnownLogPhase.CrossCensus),
                    verbatim, CheckCrossErrors, "listener", l.Seq, crossKnown, crossAmbiguous)) cross.Add(verbatim);
            }
            cross = cross.Distinct().ToList();
            foreach (string p in packaging) Ev.Note("Packaging (Script Extender asset-mod scan, not a plugin error): " + p);
            if (KnownLogMerge.Verdict(cross.Count, crossAmbiguous.Count) == KnownLogCheckVerdict.Incomplete)
                Ev.Skip(CheckCrossErrors, "Occurrence accounting incomplete" + AmbiguitySuffix(crossAmbiguous));
            else if (cross.Count == 0) Ev.Pass(CheckCrossErrors, "no Error/Fatal naming a Byzantine plugin from Unity Log (listener since this plugin's Awake; earlier ones are checked in unity.log by the runner) or SHCDE-SE (LogOutput.log and listener)" + KnownSuffix(crossKnown));
            else
            {
                foreach (string e in cross.Take(50)) Ev.Bz("fault", true, "topic", "log-error", "line", e);
                Ev.Fail(CheckCrossErrors, $"{cross.Count} line(s), verbatim: " + string.Join(" || ", cross.Take(20)) + KnownSuffix(crossKnown) + AmbiguitySuffix(crossAmbiguous));
            }

            if (!Decision.GraphicsStartup) BatchScope(disk);

            _censusSeq = censusSeq;

            // Listener view (lines after this plugin's Awake).
            foreach (var kv in Capture.CountsSnapshot().OrderBy(k => k.Key, StringComparer.Ordinal))
                Ev.BzQuiet("counter", "topic", "log-source", "from", "listener", "source", kv.Key, "companion", Capture.IsCompanion(kv.Key),
                    "fatal", kv.Value[0], "error", kv.Value[1], "warning", kv.Value[2], "message", kv.Value[3], "info", kv.Value[4]);
            Ev.WriteResult(provisional: true);
        }

        /// <summary>
        /// Every BepInPlugin GUID declared by a Byzantine/companion DLL under BepInEx\plugins (read with the Mono.Cecil
        /// that BepInEx itself ships, metadata only) must be in Chainloader.PluginInfos with a live instance.
        /// </summary>
        private void DeclaredVersusLoaded()
        {
            var declared = new List<KeyValuePair<string, string>>();
            var unreadable = new List<string>();
            try
            {
                foreach (string f in Directory.GetFiles(Paths.PluginPath, "*.dll", SearchOption.AllDirectories))
                {
                    if (!LogCapture.ByzantineText.IsMatch(Relative(f))) continue;
                    try
                    {
                        using (var asm = AssemblyDefinition.ReadAssembly(f, new ReaderParameters { ReadingMode = ReadingMode.Deferred, InMemory = true }))
                            foreach (TypeDefinition t in asm.MainModule.Types)
                                foreach (CustomAttribute ca in t.CustomAttributes)
                                    if (ca.AttributeType.FullName == "BepInEx.BepInPlugin" && ca.ConstructorArguments.Count > 0 && ca.ConstructorArguments[0].Value is string guid)
                                        declared.Add(new KeyValuePair<string, string>(guid, Relative(f)));
                    }
                    catch (BadImageFormatException) { }   // a native DLL
                    catch (Exception ex) { unreadable.Add(Relative(f) + ": " + ex.GetType().Name + " " + ex.Message); }
                }
            }
            catch (Exception ex) { unreadable.Add("plugin folder scan: " + ex.Message); }

            // "Loaded" is a REFERENCE check: PluginInfo.Instance is a BaseUnityPlugin, and `== null` would be Unity's operator,
            // which reads a destroyed MonoBehaviour as null (run-20261013-011246: 21 loaded plugins read "no plugin instance").
            var missing = new List<string>();
            var notAlive = new List<string>();
            foreach (var d in declared)
            {
                bool loaded = Chainloader.PluginInfos.TryGetValue(d.Key, out PluginInfo info) && info != null && !ReferenceEquals(info.Instance, null);
                bool alive = loaded && UnityAlive(info);
                Ev.Json("type", "declared_plugin", "guid", d.Key, "dll", d.Value, "loaded", loaded, "unity_alive", alive);
                if (!loaded) missing.Add($"{d.Key} ({d.Value}): {(info == null ? "not in Chainloader.PluginInfos" : "no plugin instance (true null)")}");
                else if (!alive) notAlive.Add(d.Key);
            }
            if (notAlive.Count > 0)
                Ev.Note($"Unity reports {notAlive.Count} loaded plugin object(s) as destroyed (UnityEngine.Object bool operator false: Unity calls the component destroyed, so its own Unity callbacks would not run [unverified which plugins rely on them]; the managed instances, their SE hooks and events stay): {string.Join(", ", notAlive)}");
            foreach (string u in unreadable) Ev.Note("Plugin DLL not readable for its BepInPlugin attribute: " + u);
            string basis = $"{declared.Count} BepInPlugin declarations in {declared.Select(d => d.Value).Distinct().Count()} Byzantine/companion DLL(s) under BepInEx/plugins";
            if (missing.Count > 0) Ev.Fail(CheckDeclared, $"{missing.Count} declared but not loaded: {string.Join("; ", missing)}; {basis}");
            else if (declared.Count == 0 || unreadable.Count > 0) Ev.Skip(CheckDeclared, $"{basis}; {unreadable.Count} unreadable");
            else Ev.Pass(CheckDeclared, basis + ", every one in Chainloader.PluginInfos with an instance");
        }

        /// <summary>
        /// The subsystems the installed plugins do not install, or install silent, in batch mode (read in the
        /// decompiles of the installed bytes, 2026-10-12): what a batch-mode run does NOT exercise.
        /// </summary>
        private static readonly (string Plugin, string Sha256Prefix, string Subsystems)[] BatchModeGated =
        {
            ("ByzantineUnits", "178aedb3", "unit voices of Varangian, Sentinel, Vanguard, Icon Bearer, Fire Siphoner and Cataphract (TryRegister skipped), the ArmorOrders audio runtime and the Icon Bearer AuraRing (UnitsPlugin start-up: !Application.isBatchMode)"),
            ("ByzantineCombatAudio", "8f383ba7", "combat audio swaps and the hurt filter ('Combat audio swaps bypassed in batch mode.')"),
            ("ByzantinePreview", "4f4908f8", "Hoplite voice audio and spear impact audio run silent (silent = Application.isBatchMode)"),
        };

        private void BatchScope(List<LogCapture.DiskEntry> disk)
        {
            bool combatBypassSeen = disk.Any(e => e.Text.IndexOf("Combat audio swaps bypassed in batch mode.", StringComparison.Ordinal) >= 0)
                                    || Capture.Lines(0).Any(l => l.Text.IndexOf("Combat audio swaps bypassed in batch mode.", StringComparison.Ordinal) >= 0);
            foreach (var g in BatchModeGated)
            {
                string sha = "not loaded";
                if (Chainloader.PluginInfos.TryGetValue(g.Plugin, out PluginInfo info) && info?.Location != null) sha = Evidence.Sha256File(info.Location);
                bool same = sha.StartsWith(g.Sha256Prefix, StringComparison.Ordinal);
                Ev.Bz("summary", false, "topic", "batch-scope", "subject", g.Plugin, "not_exercised", g.Subsystems, "dll_sha256", sha,
                    "derived_from", g.Sha256Prefix, "observed", g.Plugin == "ByzantineCombatAudio" ? (object)combatBypassSeen : "-");
                Ev.Note($"Batch-mode scope: {g.Plugin} does not exercise {g.Subsystems}" +
                        (same ? "" : $" (list derived from bytes {g.Sha256Prefix}..., installed {sha.Substring(0, Math.Min(8, sha.Length))}...: re-verify)"));
            }
            Ev.Note("Batch-mode scope: PERF-02 and the error checks cover the batch-mode subset only; a freeze or error inside the subsystems above is not measured here");
        }

        /// <summary>UnityEngine.Object's bool operator on the plugin object: false when Unity destroyed it (or it is null).</summary>
        private static bool UnityAlive(PluginInfo p)
        {
            try { return p != null && (bool)p.Instance; } catch { return false; }
        }

        /// <summary>Reads &lt;run&gt;/known-issues.json (KnownIssues.cs); a missing or bad file leaves no line known.</summary>
        private void LoadKnownIssues()
        {
            string path = Path.Combine(Decision.RunDir, KnownIssues.FileName);
            try
            {
                if (!File.Exists(path)) { Ev.Header($"known issues: {KnownIssues.FileName} not in the run folder (the runner copies tools/selftest/known_issues.json); every Error/Fatal line counts"); return; }
                _known = KnownIssues.Parse(File.ReadAllText(path, System.Text.Encoding.UTF8));
                Ev.Header($"known issues {KnownIssues.FileName} sha256 {Evidence.Sha256File(path)}: {_known.Issues.Count} entries: {_known.Describe()}");
                foreach (string e in _known.Errors) Ev.Note("Known-issue list: " + e);
            }
            catch (Exception ex) { _known = new KnownIssues(); Ev.Note("Known-issue list unreadable, every Error/Fatal line counts: " + ex.Message); }
        }

        /// <summary>Report a merge decision without quoting exception text in ambiguity diagnostics. Raw disk and
        /// capture artifacts remain authoritative. Definite errors stay in their original check's FAIL evidence.</summary>
        private bool IsLogError(KnownLogDecision decision, string verbatim, string check, string origin, long id,
            List<string> known, List<string> ambiguous)
        {
            if (decision.Kind == KnownLogKind.Known)
            {
                _knownSeen.Add(decision.Row);
                Ev.Bz("fault", true, "topic", "log-error", "known", decision.Row, "check", check, "line", verbatim);
                Ev.Note($"KNOWN {decision.Row} ({check}): {verbatim}");
                known.Add(decision.Row + ": " + verbatim);
            }
            else if (decision.Kind == KnownLogKind.Ambiguous)
            {
                string locator = origin + " " + id + ": " + decision.Reason;
                ambiguous.Add(locator);
                Ev.Bz("counter", false, "topic", "log-occurrence-ambiguity", "check", check, "origin", origin,
                    "record_id", id, "reason", decision.Reason);
            }
            return decision.Kind == KnownLogKind.Error;
        }

        private static string AmbiguitySuffix(List<string> ambiguous) => ambiguous.Count == 0 ? "" :
            $"; {ambiguous.Count} unresolved disk/listener observation(s): " + string.Join(" || ", ambiguous.Take(10)) +
            "; raw LogOutput.log and captured-log.txt retained; text equality is not occurrence identity";

        private static string KnownSuffix(List<string> known) =>
            known.Count == 0 ? "" : $"; {known.Count} KNOWN line(s), not counted: " + string.Join(" || ", known.Take(10));

        private static bool IsCompanionPlugin(PluginInfo p)
        {
            if (p.Metadata.GUID == SelfTestPlugin.Guid) return false;
            string s = (p.Metadata.GUID ?? "") + "|" + (p.Metadata.Name ?? "") + "|" + Path.GetFileName(p.Location ?? "");
            return s.IndexOf("Byzantin", StringComparison.OrdinalIgnoreCase) >= 0
                || s.IndexOf("StrongholdStaticPreview", StringComparison.OrdinalIgnoreCase) >= 0
                || s.IndexOf("HospitallerTest", StringComparison.OrdinalIgnoreCase) >= 0
                || s.IndexOf("Landscape", StringComparison.OrdinalIgnoreCase) >= 0;
        }

        internal string Relative(string path)
        {
            try
            {
                string full = Path.GetFullPath(path);
                string root = Path.GetFullPath(GameRoot).TrimEnd('\\', '/') + Path.DirectorySeparatorChar;
                return full.StartsWith(root, StringComparison.OrdinalIgnoreCase) ? full.Substring(root.Length).Replace('\\', '/') : full;
            }
            catch { return path; }
        }

        // ------------------------------------------------------------------ end

        internal void Finish()
        {
            if (_done) return;
            _done = true;
            Capture.RolloverWitness?.StopG0();
            if (Decision.GraphicsStartup) PresentCallbackProbe.Stop();
            _stage = Stage.Done;
            try { _s4?.Dispose(); } catch (Exception ex) { Log.LogError("[ByzSelfTest] S4 cleanup: " + ex.Message); }
            try { _s5?.Dispose(); } catch (Exception ex) { Log.LogError("[ByzSelfTest] S5 cleanup: " + ex.Message); }
            try { _s3?.Dispose(); } catch (Exception ex) { Log.LogError("[ByzSelfTest] S3 cleanup: " + ex.Message); }
            try { _s2?.Abort("the run finished before S2 did"); } catch (Exception ex) { Log.LogError("[ByzSelfTest] S2 early stop: " + ex.Message); }
            try
            {
                if (Decision.GraphicsStartup)
                {
                    var graphics = Capture.GraphicsStartup;
                    Ev.Json("type", "graphics-startup", "mode", "G0-private-desktop-graphics-startup", "private_desktop", Decision.DesktopName,
                        "marker_seen", graphics.MarkerSeen, "marker_frame", graphics.MarkerFrame, "main_menu_seen", graphics.MainMenuSeen,
                        "frames_after_marker", graphics.FramesAfterMarker, "seconds_after_marker", graphics.SecondsAfterMarker,
                        "later_present_callbacks", graphics.LaterPresentCallbacks, "present_seconds", graphics.PresentSeconds,
                        "present_thread", graphics.PresentThreadId, "swap_chain", graphics.SwapChain,
                        "capture_status", graphics.Status.ToString(), "failure", graphics.FailureReason,
                        "pixels_verified", false, "present_completion_verified", false);
                }
                // Long frames and simulation gaps outside the S1 placement windows (loading, menus, waits):
                // bzstat.log and result.jsonl only (S1 logged its windowed ones when each window closed).
                int outsideFrames = 0, outsideGaps = 0;
                foreach (var f in SelfTestDriver.AllFrames())
                {
                    if (f.Window >= 0) continue;
                    outsideFrames++;
                    Ev.BzQuiet("counter", "topic", "frame", "frame", f.Frame, "unity_frame", f.UnityFrame, "frame_utc", f.Utc, "dt_ms", f.DeltaMs, "sw_ms", f.StopwatchMs, "script_ms", f.ScriptMs,
                    "driver_interval", f.IntervalFrame, "clock_domain", f.ClockDomain, "clock_frequency", f.ClockFrequency,
                    "interval_start_timestamp", f.IntervalStartTimestamp, "interval_end_timestamp", f.IntervalEndTimestamp,
                    "interval_start_thread_id", f.IntervalStartThreadId, "interval_end_thread_id", f.IntervalEndThreadId, "interval_clock_valid", f.IntervalClockValid,
                    "previous_late_update_timestamp", f.PreviousLateUpdateTimestamp, "previous_late_update_thread_id", f.PreviousLateUpdateThreadId,
                    "previous_late_update_available", f.PreviousLateUpdateAvailable,
                    "window", -1);
                }
                foreach (var g in SelfTestDriver.GapsSince(0, out _))
                {
                    if (g.Window >= 0) continue;
                    outsideGaps++;
                    Ev.BzQuiet("counter", "topic", "sim-gap", "sim_tick", g.Tick, "gap_utc", g.Utc, "gap_ms", g.GapMs, "window", -1);
                }
                Ev.Note($"Outside placement windows: {outsideFrames} frames over {SelfTestDriver.LongFrameMs:0} ms and {outsideGaps} simulation tick gaps over {SelfTestDriver.LongTickMs:0} ms (bzstat.log, window=-1)");
                if (SelfTestDriver.FramesCapped) Ev.Note($"Frame logger capped at {SelfTestDriver.MaxFrames} long frames");
                if (SelfTestDriver.GapsCapped) Ev.Note($"Simulation gap logger capped at {SelfTestDriver.MaxGaps} gaps");
                Ev.Note($"Totals: {SelfTestDriver.FrameNumber} frames, {SelfTestDriver.Ticks} simulation ticks, {Capture.LastSeq} companion log lines captured since the harness armed");
                if (_censusSeq < 0) Ev.Skip(CheckLateErrors, "the run ended before the census");
                else
                {
                    var lateKnown = new List<string>();
                    var lateAmbiguous = new List<string>();
                    var late = new List<CapturedLine>();
                    foreach (var l in Capture.Lines(_censusSeq).Where(l => l.Level == "Error" || l.Level == "Fatal"))
                    {
                        string verbatim = $"[{l.Level}:{l.Source}{(l.Cross ? " cross" : "")}] w={l.Window} {l.Text}";
                        // A delayed callback can overlap census disk content even after _readEndSeq.
                        if (IsLogError(_knownMerge.Listener(l.Seq, l.Source, l.Level, l.Text, KnownLogPhase.Late),
                            verbatim, CheckLateErrors, "listener", l.Seq, lateKnown, lateAmbiguous)) late.Add(l);
                    }
                    if (KnownLogMerge.Verdict(late.Count, lateAmbiguous.Count) == KnownLogCheckVerdict.Incomplete)
                        Ev.Skip(CheckLateErrors, "Occurrence accounting incomplete" + AmbiguitySuffix(lateAmbiguous));
                    else if (late.Count == 0) Ev.Pass(CheckLateErrors, $"{Capture.LastSeq - _censusSeq} companion lines captured after the census (editor map{(Decision.Scenario != "S0" ? " and " + Decision.Scenario : "")}), including BepInEx/Unity Log/SHCDE-SE lines naming a Byzantine plugin" + KnownSuffix(lateKnown));
                    else
                    {
                        foreach (var l in late.Take(50)) Ev.Bz("fault", true, "topic", "log-error", "source", l.Source, "level", l.Level, "line_utc", l.Utc, "window", l.Window, "cross", l.Cross, "text", l.Text);
                        Ev.Fail(CheckLateErrors, $"{late.Count} line(s), verbatim: " + string.Join(" || ", late.Take(20).Select(l => $"[{l.Level}:{l.Source}{(l.Cross ? " cross" : "")}] w={l.Window} {l.Text}")) + KnownSuffix(lateKnown) + AmbiguitySuffix(lateAmbiguous));
                    }
                }
                foreach (var k in _known.Issues.Where(k => !_knownSeen.Contains(k.Row)))
                    Ev.Note($"Known issue {k.Row} did not occur in this run ([{k.Level}:{k.Source}] '{k.Contains}'): if its row is fixed, remove the entry from tools/selftest/known_issues.json");
                Capture.WriteCaptured(Ev.PathOf("captured-log.txt"));
            }
            catch (Exception ex) { Log.LogError("[ByzSelfTest] finishing: " + ex.Message); }
            try { Capture.RolloverWitness?.WriteOnce(Ev.PathOf("rollover-witness.json")); } catch { }
            if (Decision.S1DdsFactoryProfile) S1DdsFactoryProfile.FinishRequested(this, _ddsFactoryProfile);
            Ev.End();
            Log.LogInfo("[ByzSelfTest] Result written; quitting the game.");
            CompanionQuitHold.HarnessFinishing();
            Application.Quit();
        }

        internal static string Ms(double ms) => ms.ToString("0.###", CultureInfo.InvariantCulture);
    }
}
