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
        private enum Stage { WaitLibrary, MainMenu, Census, EditorMap, WaitEditor, EditorTicks, Scenario, Done }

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
        private ScenarioS1 _s1;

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

        private SelfTestRun(GuardDecision decision, ManualLogSource log, PluginInfo info)
        {
            Decision = decision;
            Log = log;
            GameRoot = Paths.GameRootPath;
            string location = info?.Location ?? typeof(SelfTestRun).Assembly.Location;
            string version = typeof(SelfTestRun).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion ?? SelfTestPlugin.Version;
            Ev = new Evidence(log, decision.RunDir, decision.RunId, decision.Scenario, version, Evidence.Sha256File(location));
            Capture = LogCapture.Install(log.SourceName);
            EngineLock = typeof(global::EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)?.GetValue(null);
            _hardDeadlineSeconds = decision.DeadlineSeconds > 0 ? decision.DeadlineSeconds : SelfTestGuard.DefaultDeadlineSeconds;
            _hardDeadline = Time.realtimeSinceStartup + _hardDeadlineSeconds;
            _deadline = Time.realtimeSinceStartup + 300f;
        }

        /// <summary>Called once from the plugin's Awake for an Active guard decision.</summary>
        internal static void Arm(GuardDecision decision, ManualLogSource log, PluginInfo info)
        {
            if (Current != null) return;
            Current = new SelfTestRun(decision, log, info);
            Current.Begin(info);
        }

        private void Begin(PluginInfo info)
        {
            Ev.Header($"RUN {Decision.RunId} scenario {Decision.Scenario}{(Decision.ScenarioDefaulted ? " (default)" : "")} armed {Evidence.Utc()} (batch mode {Application.isBatchMode}; deadline {_hardDeadlineSeconds:0} s)");
            Ev.Header($"harness {Path.GetFileName(info?.Location ?? "ByzantineSelfTest.dll")} {SelfTestPlugin.Guid} {Ev.Version} sha256 {Ev.Sha256}");
            Ev.Expect(CheckLibrary, CheckMainMenu, CheckRefused, CheckDeclared, CheckCompanionErrors, CheckCrossErrors, CheckAbiGuard, CheckEditorMap, CheckLateErrors);
            if (Decision.Scenario == "S1") Ev.Expect(ScenarioS1.CheckPerf02, ScenarioS1.CheckTab);
            Ev.Json("type", "run", "scenario", Decision.Scenario, "run_dir", Decision.RunDir, "harness_version", Ev.Version, "harness_sha256", Ev.Sha256, "utc", Evidence.Utc());
            Ev.Bz("registry", false, "topic", "writer", "writer", SelfTestPlugin.Guid, "fields", "none", "keys", "none", "hook", "none",
                "note", "the harness writes no unit field; S1 places units through the editor routes and reads them back");
            if (EngineLock == null) Ev.Note("EngineInterface.threadLock not found: native reads run without the simulation lock");
            Ev.WriteResult(provisional: true);

            // The intro video ending late switches the game to the front end (Handicap/Tweaker self-tests).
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
                GameTimeManagerAPI.Instance.OnTick += OnSimTick;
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
        }

        internal static string SeVersion()
        {
            try { return Chainloader.PluginInfos.TryGetValue("000shcdese", out var se) ? se.Metadata.Version.ToString() : "not loaded"; }
            catch { return "?"; }
        }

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
                if (now > _hardDeadline) { Ev.Fail("Run time", $"the whole run passed its {_hardDeadlineSeconds:0} s deadline at stage {_stage}{(_s1 != null ? " (" + _s1.Progress + ")" : "")}"); Finish(); return; }
                if (_stage != Stage.Scenario && now > _deadline) { Ev.Fail("Stage " + _stage, "did not complete in time"); Finish(); return; }
                if (_stage == Stage.Scenario) { if (_s1.Tick(now)) Finish(); return; }
                if (now < _next) return;
                _next = now + 0.25f;

                var vm = global::CrusaderDE.MainViewModel.Instance;
                switch (_stage)
                {
                    case Stage.WaitLibrary:
                        return;

                    case Stage.MainMenu:
                        if (vm == null || !global::CrusaderDE.MainViewModel.viewModelLoaded || vm.HUDmain == null || vm.IngameUI == null ||
                            global::Director.instance == null || global::EditorDirector.instance == null || global::GameMap.instance == null) return;
                        if (vm.Intro_Sequence != null) vm.Intro_Sequence.ForceStopVideo();
                        Ev.Pass(CheckMainMenu, $"{(DateTime.UtcNow - _armedUtc).TotalSeconds:0.0} s after the harness armed (view model, HUD, Director, EditorDirector, GameMap present)");
                        Advance(Stage.Census, 60f);
                        return;

                    case Stage.Census:
                        Census();
                        Advance(Stage.EditorMap, 30f);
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
                    "informational", informational ?? "-", "path", rel, "sha256_file", sha, "companion", companion, "instance", p.Instance != null);
            }
            Ev.Note($"Loaded BepInEx plugins: {infos.Count} ({byzantineNames.Count} Byzantine/companion: {string.Join(", ", byzantineNames)})");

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

            // LogOutput.log on disk: complete since the launch.
            List<LogCapture.DiskEntry> disk = LogCapture.ReadDiskLog(out string diskError);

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
            foreach (var l in Capture.Lines(0).Where(l => l.Cross && l.Source == "BepInEx" && (l.Level == "Error" || l.Level == "Fatal")))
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
                var seErrors = new List<string>();
                string abiLine = null;
                foreach (var e in disk)
                {
                    if (!bySource.TryGetValue(e.Source, out int[] c)) bySource[e.Source] = c = new int[6];
                    c[LogCapture.LevelIndex(e.Level)]++;
                    bool bad = e.Level == "Error" || e.Level == "Fatal";
                    if (bad && Capture.IsCompanion(e.Source)) errors.Add($"line {e.LineNumber} [{e.Level}:{e.Source}] {e.Text}");
                    else if (bad && e.Source.IndexOf("SHCDE-SE", StringComparison.Ordinal) >= 0) seErrors.Add($"line {e.LineNumber} {e.Text}");
                    if (e.Text.StartsWith("ABI guard:", StringComparison.Ordinal)) abiLine = e.Text;
                }
                foreach (var kv in bySource)
                    Ev.Bz("counter", false, "topic", "log-source", "from", "LogOutput.log", "source", kv.Key, "companion", Capture.IsCompanion(kv.Key),
                        "fatal", kv.Value[0], "error", kv.Value[1], "warning", kv.Value[2], "message", kv.Value[3], "info", kv.Value[4]);
                Ev.Note($"LogOutput.log at census: {disk.Count} entries from {bySource.Count} sources");
                if (errors.Count == 0) Ev.Pass(CheckCompanionErrors, $"{bySource.Count(kv => Capture.IsCompanion(kv.Key))} companion sources checked in LogOutput.log up to the main menu");
                else
                {
                    foreach (string e in errors) Ev.Bz("fault", true, "topic", "log-error", "line", e);
                    Ev.Fail(CheckCompanionErrors, $"{errors.Count} line(s), verbatim: " + string.Join(" || ", errors));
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
            var packaging = new List<string>();
            if (diskError == null)
                foreach (var e in disk)
                {
                    if (e.Source != "SHCDE-SE" || (e.Level != "Error" && e.Level != "Fatal") || !LogCapture.ByzantineText.IsMatch(e.Text)) continue;
                    if (LogCapture.IsSeAssetModNote(e.Source, e.Text)) packaging.Add(e.Text);
                    else cross.Add($"LogOutput.log line {e.LineNumber} [{e.Level}:SHCDE-SE] {e.Text}");
                }
            foreach (var l in Capture.Lines(0).Where(l => l.Cross && l.Source != "BepInEx" && (l.Level == "Error" || l.Level == "Fatal")))
                cross.Add($"listener {l.Utc} [{l.Level}:{l.Source}] {l.Text}");
            cross = cross.Distinct().ToList();
            foreach (string p in packaging) Ev.Note("Packaging (Script Extender asset-mod scan, not a plugin error): " + p);
            if (cross.Count == 0) Ev.Pass(CheckCrossErrors, "no Error/Fatal naming a Byzantine plugin from Unity Log (listener since this plugin's Awake; earlier ones are checked in unity.log by the runner) or SHCDE-SE (LogOutput.log and listener)");
            else
            {
                foreach (string e in cross.Take(50)) Ev.Bz("fault", true, "topic", "log-error", "line", e);
                Ev.Fail(CheckCrossErrors, $"{cross.Count} line(s), verbatim: " + string.Join(" || ", cross.Take(20)));
            }

            BatchScope(disk);

            _censusSeq = Capture.LastSeq;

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

            var missing = new List<string>();
            foreach (var d in declared)
            {
                bool loaded = Chainloader.PluginInfos.TryGetValue(d.Key, out PluginInfo info) && info?.Instance != null;
                Ev.Json("type", "declared_plugin", "guid", d.Key, "dll", d.Value, "loaded", loaded);
                if (!loaded) missing.Add($"{d.Key} ({d.Value}): {(info == null ? "not in Chainloader.PluginInfos" : "no plugin instance")}");
            }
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
            _stage = Stage.Done;
            try
            {
                // Long frames and simulation gaps outside the S1 placement windows (loading, menus, waits):
                // bzstat.log and result.jsonl only (S1 logged its windowed ones when each window closed).
                int outsideFrames = 0, outsideGaps = 0;
                foreach (var f in SelfTestDriver.AllFrames())
                {
                    if (f.Window >= 0) continue;
                    outsideFrames++;
                    Ev.BzQuiet("counter", "topic", "frame", "frame", f.Frame, "frame_utc", f.Utc, "dt_ms", f.DeltaMs, "sw_ms", f.StopwatchMs, "script_ms", f.ScriptMs, "window", -1);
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
                    var late = Capture.Lines(_censusSeq).Where(l => l.Level == "Error" || l.Level == "Fatal").ToList();
                    if (late.Count == 0) Ev.Pass(CheckLateErrors, $"{Capture.LastSeq - _censusSeq} companion lines captured after the census (editor map{(Decision.Scenario == "S1" ? " and S1" : "")}), including BepInEx/Unity Log/SHCDE-SE lines naming a Byzantine plugin");
                    else
                    {
                        foreach (var l in late.Take(50)) Ev.Bz("fault", true, "topic", "log-error", "source", l.Source, "level", l.Level, "line_utc", l.Utc, "window", l.Window, "cross", l.Cross, "text", l.Text);
                        Ev.Fail(CheckLateErrors, $"{late.Count} line(s), verbatim: " + string.Join(" || ", late.Take(20).Select(l => $"[{l.Level}:{l.Source}{(l.Cross ? " cross" : "")}] w={l.Window} {l.Text}")));
                    }
                }
                Capture.WriteCaptured(Ev.PathOf("captured-log.txt"));
            }
            catch (Exception ex) { Log.LogError("[ByzSelfTest] finishing: " + ex.Message); }
            Ev.End();
            Log.LogInfo("[ByzSelfTest] Result written; quitting the game.");
            Application.Quit();
        }

        internal static string Ms(double ms) => ms.ToString("0.###", CultureInfo.InvariantCulture);
    }
}
