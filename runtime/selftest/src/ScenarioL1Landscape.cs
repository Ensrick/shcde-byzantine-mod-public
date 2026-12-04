// runtime/selftest/src/ScenarioL1Landscape.cs
//
// PURPOSE: Scenario L1 (2026-12-04, framework-stack; lead approval): run Landscape Framework's own windowless editor
// self-test (LandscapeFramework.Game EditorSelfTest, 0.3.10+) through the maintained runner instead of LF's own launcher
// (tools/verify_editor_ingame.ps1 lacks the CONVENTIONS section 10 claim, runner lock, commit headroom and job cap;
// ISSUES SELFTEST-OWNLAUNCH-01). The runner arms it with --landscape-verify-editor <run>\lf-out. LF then creates its own
// disposable editor map at the main menu, paints through the real dropdown and tool buttons and writes
// lf-out\result.txt and result.json. Under -byz-selftest LF 0.3.10+ leaves the exit to this driver.
// L1 runs after the S0 census at the main menu; the harness creates no editor map of its own (LF does).
//
// IMPORTANT FOR AI AGENTS:
// - This class never touches the map or input; it only reads the run folder.
// - No result within LF's own 900 s cap (plus a start grace) is FAIL; LF's own FAIL is FAIL; PASS needs success with
//   passes > 0 and failures 0.
//
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using BepInEx.Bootstrap;

namespace ByzantineSelfTest
{
    internal sealed class ScenarioL1Landscape
    {
        internal const string CheckVerdict = "L1 Landscape Framework editor self-test verdict";
        internal static readonly string[] Expected = { CheckVerdict };
        internal const string OutputFolder = "lf-out";
        private const float StartGraceSeconds = 120f, LfRunCapSeconds = 900f, ShotWaitSeconds = 3f;

        private readonly SelfTestRun _run;
        private readonly string _dir, _json, _txt;
        private readonly float _started;
        private readonly string _armProblem;
        private float _next, _resultSeenAt = -1f;
        private L1Result _result;

        internal string Progress { get; private set; } = "waiting for the Landscape Framework self-test";

        internal ScenarioL1Landscape(SelfTestRun run)
        {
            _run = run;
            _dir = Path.Combine(run.Decision.RunDir, OutputFolder);
            _json = Path.Combine(_dir, "result.json");
            _txt = Path.Combine(_dir, "result.txt");
            _started = UnityEngine.Time.realtimeSinceStartup;
            _armProblem = L1Report.ArmProblem(Environment.GetCommandLineArgs(), _dir);
            string lf = Chainloader.PluginInfos.Values.FirstOrDefault(p => p.Location != null &&
                Path.GetFileName(p.Location).Equals("LandscapeFramework.Game.dll", StringComparison.OrdinalIgnoreCase))?.Metadata.Version.ToString() ?? "not loaded";
            run.Ev.Note($"L1: LandscapeFramework.Game {lf}; LF self-test output {_dir}");
            run.Ev.Bz("registry", false, "topic", "l1-landscape", "writer", "Landscape Framework EditorSelfTest", "harness_writes", "none",
                "note", "LF creates its disposable editor map, paints through the real UI and writes lf-out; L1 reads it only");
        }

        /// <summary>Returns true when L1 is finished (its check reported).</summary>
        internal bool Tick(float now)
        {
            if (_armProblem != null) { _run.Ev.Fail(CheckVerdict, _armProblem); return true; }
            if (now < _next) return false;
            _next = now + 1f;
            if (_result == null)
            {
                if (!Directory.Exists(_dir) && now - _started > StartGraceSeconds)
                    return Done(false, $"no {OutputFolder} folder {StartGraceSeconds:0} s after L1 started: Landscape Framework did not schedule its self-test (LF 0.3.10+ installed? its LF_TEST stage=refused line is in LogOutput.log)");
                if (now - _started > StartGraceSeconds + LfRunCapSeconds)
                    return Done(false, $"no {OutputFolder}\\result.json {StartGraceSeconds + LfRunCapSeconds:0} s after L1 started (LF caps its own run at 900 s)");
                string text = ReadShared(_json);
                if (text == null) { Progress = Directory.Exists(_dir) ? "LF self-test running" : "waiting for LF to schedule"; return false; }
                _result = L1Report.Parse(text, out string problem);
                if (_result == null) { Progress = "result.json not complete yet: " + problem; return false; }
                _resultSeenAt = now;
            }
            // result.json is written before pending end-of-frame screenshots; give them a moment, then report.
            var missing = _result.Shots.Where(s => !File.Exists(Path.Combine(_dir, s + ".jpg"))).ToList();
            if (missing.Count > 0 && now - _resultSeenAt < ShotWaitSeconds) { Progress = $"waiting for {missing.Count} LF screenshot(s)"; return false; }
            string firstLine = (ReadShared(_txt) ?? "").Split('\n').FirstOrDefault()?.Trim() ?? "";
            var verdict = L1Report.Verdict(_result);
            string detail = $"{verdict.Detail}; result.txt: {firstLine}; screenshots {_result.Shots.Count - missing.Count}/{_result.Shots.Count}" +
                (missing.Count > 0 ? " (missing " + string.Join(", ", missing.Take(5)) + ")" : "");
            return Done(verdict.Pass, detail);
        }

        private bool Done(bool pass, string detail)
        {
            if (pass) _run.Ev.Pass(CheckVerdict, detail); else _run.Ev.Fail(CheckVerdict, detail);
            if (_result != null)
                _run.Ev.Bz("landscape", false, "topic", "l1-result", "success", _result.Success, "passes", _result.Passes, "failures", _result.Failures,
                    "european_ground_cells", _result.Field("european_ground_cells"), "european_trees", _result.Field("european_trees"));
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
