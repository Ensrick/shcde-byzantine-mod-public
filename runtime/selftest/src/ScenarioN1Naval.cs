// runtime/selftest/src/ScenarioN1Naval.cs
//
// PURPOSE: Scenario N1 (2026-12-03, FWP-COINST-01 / APIShared #200 acceptance): hand the run to ByzantineNaval's own
// movement fixture and turn its output into harness checks. The runner arms the fixture with
// -naval-movement-test -naval-test-result <run>\naval-result.txt; ByzantineNaval 0.2.9.4+ then creates its own
// disposable editor map, spawns ships plus stock speech controls, clicks through the real input path and writes its
// result and trace into the run folder. Under -byz-selftest the fixture leaves the exit to this driver.
// N1 runs after the S0 census at the main menu; the harness creates no editor map of its own (the fixture does).
//
// IMPORTANT FOR AI AGENTS:
// - This class never touches the map, units or input; it only reads the run folder (NavalFixtureReport).
// - A fixture that never starts is FAIL; unobservable speech is SKIP (INCOMPLETE), never PASS.
//
using System;
using System.IO;
using System.Linq;
using BepInEx.Bootstrap;

namespace ByzantineSelfTest
{
    internal sealed class ScenarioN1Naval
    {
        internal const string CheckFixture = "N1 naval movement fixture verdict";
        internal const string CheckSpeechObservable = "N1 unit speech observable (stock Archer/Catapult controls)";
        internal const string CheckShipSpeech = "N1 valid ship order acknowledged by speech";
        internal const string CheckMoveStager = "N1 move stager input at 0x195F4B on the valid ship order";
        internal static readonly string[] Expected = { CheckFixture, CheckSpeechObservable, CheckShipSpeech, CheckMoveStager };
        private const float StartGraceSeconds = 90f;

        private readonly SelfTestRun _run;
        private readonly string _result, _trace;
        private readonly float _started;
        private readonly string _armProblem;
        private float _next;

        internal string Progress { get; private set; } = "waiting for the naval fixture";

        internal ScenarioN1Naval(SelfTestRun run)
        {
            _run = run;
            _result = Path.Combine(run.Decision.RunDir, NavalFixtureReport.ResultFile);
            _trace = _result + NavalFixtureReport.TraceSuffix;
            _started = UnityEngine.Time.realtimeSinceStartup;
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-naval-test-result");
            if (!args.Contains("-naval-movement-test") || at < 0 || at + 1 >= args.Length)
                _armProblem = "the runner did not arm the fixture with -naval-movement-test -naval-test-result " + _result;
            else
            {
                // A malformed value fails CheckFixture with its reason instead of throwing out of the Census stage.
                try
                {
                    if (!string.Equals(Path.GetFullPath(args[at + 1]), Path.GetFullPath(_result), StringComparison.OrdinalIgnoreCase))
                        _armProblem = "-naval-test-result names " + args[at + 1] + ", not the run folder's " + _result;
                }
                catch (Exception ex) when (ex is ArgumentException || ex is NotSupportedException || ex is PathTooLongException || ex is System.Security.SecurityException)
                {
                    _armProblem = "-naval-test-result value is not a usable path (" + ex.GetType().Name + "): " + args[at + 1];
                }
            }
            string naval = Chainloader.PluginInfos.TryGetValue("ByzantineNaval", out var info) ? info.Metadata.Version.ToString() : "not loaded";
            run.Ev.Note($"N1: ByzantineNaval {naval}; fixture result {_result}");
            run.Ev.Bz("registry", false, "topic", "n1-naval", "writer", "ByzantineNaval movement fixture", "harness_writes", "none",
                "note", "the fixture creates its disposable editor map, units, clicks and save; N1 reads its result and trace only");
        }

        /// <summary>Returns true when N1 is finished (all four checks reported).</summary>
        internal bool Tick(float now)
        {
            if (_armProblem != null) return Report(null, null, _armProblem);
            if (now < _next) return false;
            _next = now + 1f;
            if (!File.Exists(_trace) && now - _started > StartGraceSeconds)
                return Report(null, null, $"no fixture trace {StartGraceSeconds:0} s after N1 started: ByzantineNaval did not arm its movement fixture");
            if (!NavalFixtureReport.TryReadResult(ReadShared(_result), out string verdict, out string details))
            {
                Progress = File.Exists(_trace) ? "fixture running (" + NavalFixtureReport.MachineLines(ReadShared(_trace)).Count + " SPEECH-/BROKER- lines)" : "waiting for the fixture trace";
                return false;
            }
            return Report(verdict, details, null);
        }

        private bool Report(string verdict, string details, string problem)
        {
            var lines = NavalFixtureReport.MachineLines(ReadShared(_trace));
            foreach (string line in lines)
            {
                _run.Ev.Note("N1 " + line);
                _run.Ev.Bz("naval", false, "topic", "n1-fixture-line", "line", line);
            }
            if (problem != null) _run.Ev.Fail(CheckFixture, problem);
            else Apply(CheckFixture, NavalFixtureReport.Fixture(verdict, details));
            Apply(CheckSpeechObservable, NavalFixtureReport.SpeechObservable(lines));
            Apply(CheckShipSpeech, NavalFixtureReport.ShipSpeech(lines));
            Apply(CheckMoveStager, NavalFixtureReport.MoveStager(lines));
            Progress = "done";
            return true;
        }

        private void Apply(string name, NavalFixtureReport.Mapped mapped)
        {
            if (mapped.Status == "PASS") _run.Ev.Pass(name, mapped.Detail);
            else if (mapped.Status == "FAIL") _run.Ev.Fail(name, mapped.Detail);
            else _run.Ev.Skip(name, mapped.Detail, mapped.Required);
        }

        // The fixture may still be appending; read with sharing and treat a failed read as "not yet".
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
