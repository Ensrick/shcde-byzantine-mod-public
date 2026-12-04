// runtime/selftest/src/CompanionReport.cs
//
// PURPOSE: The pure rules of scenarios H1 and T1 (0.1.66, ScenarioCompanionSelfTest): which companion self-test each
// runs, the runner's arming argument, the companion's result file and the verdict. H1 runs Crusader DE Handicap's
// test-only driver (CrusaderDEHandicap.SelfTest, -hc-selftest <result>), T1 the Crusader DE Tweaker's built-in self-test
// (-cdt-selftest <result>), both through the maintained runner instead of their own scripts/test_headless.ps1
// (ISSUES SELFTEST-OWNLAUNCH-01 items 3 and 4). No Unity, BepInEx or game reference: GuardTests compile this file.
//
// Result file shape (both drivers; read from their source, CrusaderDEHandicap 0024732 HeadlessSelfTest.cs and
// crusader-de-tweaker c5886d1 Tests/HeadlessSelfTest.cs): first line PASS or FAIL, then one line per note or check
// ("PASS <name>: <detail>", "FAIL ...", "SKIP ..."), ending with "END PASS|FAIL (...)" once the run is final. Handicap
// writes a provisional file at its start (first line FAIL, no END line); a file without an END line is not final.
//
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineSelfTest
{
    /// <summary>One companion self-test the harness can wrap.</summary>
    internal sealed class CompanionSpec
    {
        internal string Scenario, Name, Flag, ResultFile, PluginGuid;

        internal static readonly CompanionSpec Handicap = new CompanionSpec
        { Scenario = "H1", Name = "Crusader DE Handicap", Flag = "-hc-selftest", ResultFile = "hc-result.txt", PluginGuid = "CrusaderDEHandicap" };

        internal static readonly CompanionSpec Tweaker = new CompanionSpec
        { Scenario = "T1", Name = "Crusader DE Tweaker", Flag = "-cdt-selftest", ResultFile = "cdt-result.txt", PluginGuid = "CrusaderDETweaker" };

        internal static CompanionSpec For(string scenario) =>
            scenario == "H1" ? Handicap : scenario == "T1" ? Tweaker : null;

        internal string CheckVerdict => $"{Scenario} {Name} self-test verdict";
    }

    internal sealed class CompanionResult
    {
        internal string Head;               // the first line: PASS or FAIL
        internal string StartLine, EndLine;
        internal bool Final, EndPass;
        internal int Passes, Fails, Skips;
        internal List<string> FailLines = new List<string>(), SkipLines = new List<string>();
    }

    /// <summary>The pure H1/T1 rules (GuardTests compile this file).</summary>
    internal static class CompanionReport
    {
        /// <summary>Null when the runner armed the companion with exactly the run folder's result file.</summary>
        internal static string ArmProblem(string[] args, CompanionSpec spec, string expectedResult)
        {
            args = args ?? new string[0];
            int at = Array.IndexOf(args, spec.Flag);
            if (at < 0 || at + 1 >= args.Length) return $"the runner did not arm {spec.Name} with {spec.Flag} {expectedResult}";
            try
            {
                if (!string.Equals(Path.GetFullPath(args[at + 1]), Path.GetFullPath(expectedResult), StringComparison.OrdinalIgnoreCase))
                    return $"{spec.Flag} names {args[at + 1]}, not the run folder's {expectedResult}";
            }
            catch (Exception ex) when (ex is ArgumentException || ex is NotSupportedException || ex is PathTooLongException)
            {
                return $"{spec.Flag} value is not a usable path ({ex.GetType().Name}): {args[at + 1]}";
            }
            return null;
        }

        /// <summary>Parses a companion result file; null for no text.</summary>
        internal static CompanionResult Parse(string text)
        {
            if (text == null) return null;
            var r = new CompanionResult();
            var lines = text.Replace("\r\n", "\n").Split('\n').Select(l => l.TrimEnd('\r')).ToList();
            bool first = true;
            foreach (string line in lines)
            {
                if (line.Length == 0) continue;
                if (first) { r.Head = line.Trim(); first = false; continue; }
                if (line.StartsWith("START ", StringComparison.Ordinal) && r.StartLine == null) r.StartLine = line;
                else if (line.StartsWith("END PASS", StringComparison.Ordinal) || line.StartsWith("END FAIL", StringComparison.Ordinal))
                {
                    r.Final = true; r.EndLine = line; r.EndPass = line.StartsWith("END PASS", StringComparison.Ordinal);
                }
                else if (line.StartsWith("PASS ", StringComparison.Ordinal)) r.Passes++;
                else if (line.StartsWith("FAIL ", StringComparison.Ordinal)) { r.Fails++; r.FailLines.Add(line); }
                else if (line.StartsWith("SKIP ", StringComparison.Ordinal)) { r.Skips++; r.SkipLines.Add(line); }
            }
            return r;
        }

        /// <summary>PASS only for a final result whose first line and END line say PASS, with at least one PASS check and
        /// no FAIL line; anything else final is FAIL. A companion SKIP stays in the detail (it is the companion's own
        /// verdict whether a SKIP is acceptable).</summary>
        internal static (bool Pass, string Detail) Verdict(CompanionResult r)
        {
            if (r == null) return (false, "no result file");
            if (!r.Final) return (false, $"no final result (no END line; first line {r.Head ?? "none"})");
            string counts = $"{r.Passes} PASS, {r.Fails} FAIL, {r.Skips} SKIP line(s); {r.EndLine}";
            string fails = r.FailLines.Count > 0 ? "; FAIL: " + string.Join(" || ", r.FailLines.Take(10)) + (r.FailLines.Count > 10 ? $" (+{r.FailLines.Count - 10} more)" : "") : "";
            string skips = r.SkipLines.Count > 0 ? "; SKIP: " + string.Join(" || ", r.SkipLines.Take(5)) + (r.SkipLines.Count > 5 ? $" (+{r.SkipLines.Count - 5} more)" : "") : "";
            bool pass = r.Head == "PASS" && r.EndPass && r.Fails == 0 && r.Passes > 0;
            string why = pass ? "" : r.Head != "PASS" ? $"first line {r.Head}; " : !r.EndPass ? "END FAIL; " : r.Fails > 0 ? "" : r.Passes == 0 ? "no check passed; " : "";
            return (pass, why + counts + fails + skips);
        }

        /// <summary>0.1.68: the companion's own start line in LogOutput.log ("[Info   :<source>] [SelfTest] START <name> ...").
        /// The start signal, since the Tweaker writes its result file only at its end (rig run-20261204-114621: T1 engines was
        /// cut at 120 s while its engine stage ran); Handicap's provisional result file counts as well.</summary>
        internal static bool IsStartLine(string line, CompanionSpec spec) =>
            line != null && spec != null && line.IndexOf("[SelfTest] START " + spec.Name, StringComparison.Ordinal) >= 0;

        /// <summary>Whether the harness lets a quit request through: always once the harness itself finishes, otherwise
        /// only while no companion hold is active (H1/T1 hold the companion driver's own Application.Quit until the harness
        /// has mapped its final result and written its END line).</summary>
        internal static bool QuitAllowed(bool harnessFinishing, bool holdActive) => harnessFinishing || !holdActive;
    }
}
