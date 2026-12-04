// runtime/selftest/src/ScenarioCompanionSelfTest.cs
//
// PURPOSE: Scenarios H1 and T1 (0.1.66, lead's SELFTEST-OWNLAUNCH-01 item): run a companion mod's own windowless
// self-test through the maintained runner instead of its scripts/test_headless.ps1. H1 = Crusader DE Handicap's test-only
// driver plugin (the runner installs CrusaderDEHandicap.SelfTest.dll into the test plugin folder, writes the Handicap's
// test configs right before the launch and arms it with -hc-selftest <run>\hc-result.txt); T1 = the installed Crusader
// DE Tweaker's built-in self-test (-cdt-selftest <run>\cdt-result.txt, optional -cdt-selftest-only / -quick). The
// companion drives the game from the main menu (its editor map, skirmish, save into the run folder); the harness runs
// the S0 census first and then only reads the result file (CompanionReport).
//
// QUIT HOLD: both drivers end with Application.Quit() after writing their final result, which would race the harness's
// own END line (Landscape Framework and the naval fixture were changed to leave the exit to the harness; these two are
// used unchanged). While H1/T1 run, CompanionQuitHold answers Unity's Application.wantsToQuit with false for any quit the
// harness did not ask for, records it, and lets the harness's own Finish through.
//
// IMPORTANT FOR AI AGENTS:
// - This class never touches the map, units or input; it only reads the run folder.
// - No start signal 120 s after the scenario started (0.1.68: the companion's "[SelfTest] START <name>" line in
//   LogOutput.log, or its result file), or no final result before the run's deadline (less a margin), is FAIL; so is a
//   companion quit request without a final result.
//
using System;
using System.IO;
using BepInEx.Bootstrap;
using BepInEx.Logging;
using UnityEngine;

namespace ByzantineSelfTest
{
    /// <summary>Holds a companion driver's Application.Quit while H1/T1 run (Unity's wantsToQuit).</summary>
    internal static class CompanionQuitHold
    {
        private static bool _installed, _active, _finishing;
        private static ManualLogSource _log;
        internal static int Requests { get; private set; }
        internal static float FirstRequestAt { get; private set; } = -1f;

        internal static void Activate(ManualLogSource log)
        {
            _log = log;
            _active = true;
            if (_installed) return;
            _installed = true;
            Application.wantsToQuit += OnWantsToQuit;
        }

        /// <summary>The harness's own Finish: from now on every quit goes through.</summary>
        internal static void HarnessFinishing() => _finishing = true;

        private static bool OnWantsToQuit()
        {
            if (CompanionReport.QuitAllowed(_finishing, _active)) return true;
            Requests++;
            if (FirstRequestAt < 0) FirstRequestAt = Time.realtimeSinceStartup;
            _log?.LogInfo($"[ByzSelfTest] companion quit request {Requests} held: the harness ends the run after mapping its result");
            return false;
        }
    }

    internal sealed class ScenarioCompanionSelfTest
    {
        private const float StartGraceSeconds = 120f, DeadlineMarginSeconds = 45f, QuitWithoutResultSeconds = 15f;

        private readonly SelfTestRun _run;
        private readonly CompanionSpec _spec;
        private readonly string _result;
        private readonly float _started, _cap;
        private readonly string _armProblem;
        private float _next;
        private long _logOffset;
        private string _startLine;

        internal string Progress { get; private set; }
        internal string[] Expected => new[] { _spec.CheckVerdict };

        internal ScenarioCompanionSelfTest(SelfTestRun run, CompanionSpec spec)
        {
            _run = run;
            _spec = spec;
            _result = Path.Combine(run.Decision.RunDir, spec.ResultFile);
            _started = Time.realtimeSinceStartup;
            _cap = Math.Max(StartGraceSeconds, run.SecondsLeft - DeadlineMarginSeconds);
            _armProblem = CompanionReport.ArmProblem(Environment.GetCommandLineArgs(), spec, _result);
            Progress = $"waiting for the {spec.Name} self-test";
            string version = Chainloader.PluginInfos.TryGetValue(spec.PluginGuid, out var info) ? info.Metadata.Version.ToString() : "not loaded";
            string driver = spec.Scenario == "H1" ? (Chainloader.PluginInfos.TryGetValue("CrusaderDEHandicap.SelfTest", out var d) ? "driver " + d.Metadata.Version : "driver not loaded") : "built-in self-test";
            run.Ev.Note($"{spec.Scenario}: {spec.Name} {version} ({driver}); result {_result}; waits up to {_cap:0} s");
            run.Ev.Bz("registry", false, "topic", spec.Scenario.ToLowerInvariant() + "-companion", "writer", spec.Name + " self-test", "harness_writes", "none",
                "note", "the companion drives the game from the main menu and writes its result into the run folder; the harness reads it and holds its quit");
            CompanionQuitHold.Activate(run.Log);
        }

        /// <summary>Returns true when the scenario is finished (its check reported).</summary>
        internal bool Tick(float now)
        {
            if (_armProblem != null) return Done(false, _armProblem, null);
            if (now < _next) return false;
            _next = now + 1f;
            var r = CompanionReport.Parse(ReadShared(_result));
            if (r != null && r.Final) return Done(CompanionReport.Verdict(r).Pass, CompanionReport.Verdict(r).Detail, r);
            float elapsed = now - _started;
            if (_startLine == null && r == null) ScanLogForStart();
            if (r == null && _startLine == null && elapsed > StartGraceSeconds)
                return Done(false, $"no {_spec.ResultFile} and no \"[SelfTest] START {_spec.Name}\" line in LogOutput.log {StartGraceSeconds:0} s after {_spec.Scenario} started: the {_spec.Name} self-test did not start (is it installed and armed?)", null);
            if (CompanionQuitHold.Requests > 0 && now - CompanionQuitHold.FirstRequestAt > QuitWithoutResultSeconds)
                return Done(false, $"the {_spec.Name} self-test asked to quit {QuitWithoutResultSeconds:0} s ago without a final result: {CompanionReport.Verdict(r).Detail}", r);
            if (elapsed > _cap)
                return Done(false, $"no final result {_cap:0} s after {_spec.Scenario} started (the run's deadline less {DeadlineMarginSeconds:0} s): {CompanionReport.Verdict(r).Detail}", r);
            Progress = r == null ? (_startLine != null ? $"{_spec.Name} self-test running (started; no result file yet)" : $"waiting for {_spec.Name} to start") : $"{_spec.Name} self-test running ({r.Passes} PASS, {r.Fails} FAIL, {r.Skips} SKIP so far)";
            return false;
        }

        /// <summary>0.1.68: looks for the companion's start line in BepInEx\LogOutput.log, reading only what was added since
        /// the last look (with a 4 KiB overlap, so a line being written is read whole next time).</summary>
        private void ScanLogForStart()
        {
            string path = Path.Combine(BepInEx.Paths.BepInExRootPath, "LogOutput.log");
            try
            {
                if (!File.Exists(path)) return;
                using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                {
                    if (stream.Length < _logOffset) _logOffset = 0;
                    stream.Seek(_logOffset, SeekOrigin.Begin);
                    using (var reader = new StreamReader(stream))
                    {
                        string line;
                        while ((line = reader.ReadLine()) != null)
                            if (CompanionReport.IsStartLine(line, _spec)) { _startLine = line.Trim(); break; }
                        _logOffset = Math.Max(0, stream.Length - 4096);
                    }
                }
                if (_startLine != null) _run.Ev.Note($"{_spec.Scenario}: the {_spec.Name} self-test started: {_startLine}");
            }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
        }

        private bool Done(bool pass, string detail, CompanionResult r)
        {
            string quit = CompanionQuitHold.Requests > 0 ? $"; its quit request held {CompanionQuitHold.Requests} time(s)" : "; no quit request seen";
            if (pass) _run.Ev.Pass(_spec.CheckVerdict, detail + quit); else _run.Ev.Fail(_spec.CheckVerdict, detail + quit);
            if (r != null)
                _run.Ev.Bz("companion", false, "topic", _spec.Scenario.ToLowerInvariant() + "-result", "head", r.Head, "final", r.Final, "passes", r.Passes,
                    "fails", r.Fails, "skips", r.Skips, "start", r.StartLine, "end", r.EndLine, "quitRequests", CompanionQuitHold.Requests);
            Progress = "done";
            return true;
        }

        private static string ReadShared(string path)
        {
            try
            {
                if (!File.Exists(path)) return null;
                using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                using (var reader = new StreamReader(stream))
                    return reader.ReadToEnd();
            }
            catch (IOException) { return null; }
            catch (UnauthorizedAccessException) { return null; }
        }
    }
}
