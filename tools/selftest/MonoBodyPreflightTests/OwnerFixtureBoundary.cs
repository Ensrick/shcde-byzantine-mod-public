// Owned Run/Evidence boundary only; never a production lifecycle/persistence proof.
using System;
using System.Collections.Generic;

namespace ByzantineSelfTest
{
    // Explicit fixture boundary: no actual SelfTestRun lifecycle or Evidence disk output.
    internal sealed class SelfTestRun
    {
        internal static SelfTestRun Current;
        internal readonly GuardDecision Decision;
        internal readonly Evidence Ev = new Evidence();
        internal readonly string GameRoot = @"C:\OwnedDdsOwnerDiagnostics";
        internal SelfTestRun(bool enabled) { Decision = new GuardDecision { Mode = GuardMode.Active, Scenario = "S1", S1DdsBodyPreflight = enabled }; }
    }
    internal sealed class Evidence
    {
        internal int Passes, Failures;
        internal readonly List<Dictionary<string, object>> Rows = new List<Dictionary<string, object>>();
        internal void Pass(string name, string reason) { Passes++; }
        internal void Fail(string name, string reason) { Failures++; }
        internal void Json(params object[] values) { var row = new Dictionary<string, object>(StringComparer.Ordinal); for (int i = 0; i < values.Length; i += 2) row.Add((string)values[i], values[i + 1]); Rows.Add(row); }
    }
}
