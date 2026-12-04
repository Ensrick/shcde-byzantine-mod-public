// runtime/selftest/src/L1Report.cs
//
// PURPOSE: The pure rules of scenario L1 (ScenarioL1Landscape): the runner's arming argument, Landscape Framework's
// result.json (schema 1) and the verdict. No Unity, BepInEx or game reference: GuardTests compile this file.
//
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineSelfTest
{
    internal sealed class L1Result
    {
        internal bool Success;
        internal long Passes, Failures;
        internal List<string> Shots = new List<string>();
        internal Dictionary<string, object> Raw;
        internal object Field(string name) => Raw != null && Raw.TryGetValue(name, out object v) ? v : null;
    }

    /// <summary>The pure L1 rules (GuardTests compile this file's L1Report and L1Result).</summary>
    internal static class L1Report
    {
        internal const string Flag = "--landscape-verify-editor";

        /// <summary>Null when the runner armed LF with exactly the run's lf-out folder.</summary>
        internal static string ArmProblem(string[] args, string expectedDir)
        {
            int at = Array.IndexOf(args ?? new string[0], Flag);
            if (at < 0 || at + 1 >= args.Length) return "the runner did not arm Landscape Framework with " + Flag + " " + expectedDir;
            try
            {
                if (!string.Equals(Path.GetFullPath(args[at + 1]), Path.GetFullPath(expectedDir), StringComparison.OrdinalIgnoreCase))
                    return Flag + " names " + args[at + 1] + ", not the run folder's " + expectedDir;
            }
            catch (Exception ex) when (ex is ArgumentException || ex is NotSupportedException || ex is PathTooLongException)
            {
                return Flag + " value is not a usable path (" + ex.GetType().Name + "): " + args[at + 1];
            }
            return null;
        }

        /// <summary>LF's result.json (schema 1). Null with <paramref name="problem"/> while it is incomplete or malformed.</summary>
        internal static L1Result Parse(string json, out string problem)
        {
            problem = null;
            object parsed;
            try { parsed = S2Json.Parse(json); }
            catch (FormatException ex) { problem = "not JSON yet: " + ex.Message; return null; }
            if (!(parsed is Dictionary<string, object> d)) { problem = "not a JSON object"; return null; }
            if (!(d.TryGetValue("schema", out object schema) && Convert.ToInt64(schema) == 1)) { problem = "schema is not 1"; return null; }
            if (!(d.TryGetValue("success", out object success) && success is bool ok)) { problem = "no boolean success"; return null; }
            if (!d.TryGetValue("passes", out object passes) || !d.TryGetValue("failures", out object failures)) { problem = "no passes/failures"; return null; }
            var r = new L1Result { Success = ok, Passes = Convert.ToInt64(passes), Failures = Convert.ToInt64(failures), Raw = d };
            if (d.TryGetValue("shots", out object shots) && shots is List<object> list)
                r.Shots = list.Select(x => x as string).Where(x => !string.IsNullOrEmpty(x)).ToList();
            return r;
        }

        internal static (bool Pass, string Detail) Verdict(L1Result r)
        {
            bool pass = r.Success && r.Passes > 0 && r.Failures == 0;
            return (pass, $"LF self-test success={r.Success}, passes {r.Passes}, failures {r.Failures}" +
                (pass ? "" : r.Passes == 0 ? " (no check passed)" : r.Failures > 0 ? " (LF FAIL lines in lf-out\\result.txt)" : " (LF reported no success)"));
        }
    }
}
