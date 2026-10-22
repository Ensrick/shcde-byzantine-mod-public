// Finite Desktop managed fixtures of ACTUAL guard/entry source. No original target is loaded or invoked.
using System;
using System.Collections.Generic;
using System.Linq;
using ByzantineSelfTest;

internal static class GuardCases
{
    private const string RunId = "dds-body-offline-1";
    private static int _passed;
    internal static int Run()
    {
        Case("01-inactive-no-token-read", () => { int reads = 0; var d = SelfTestGuard.Decide(new string[0], false, k => { reads++; throw new Exception(); }, p => false); Check(d.Mode == GuardMode.Inactive && !d.S1DdsBodyPreflight && reads == 0); });
        Case("02-ordinary-refusal-no-token-read", () => { int reads = 0; var d = Decide("S1", null, false, false, ref reads, badOrdinary: true); Check(d.Mode == GuardMode.RefuseAndQuit && reads == 0 && !d.S1DdsBodyPreflight); });
        Case("03-active-S1-absent-off", () => Guard("S1", null, GuardMode.Active, false));
        Case("04-active-S1-empty-off", () => Guard("S1", "", GuardMode.Active, false));
        Case("05-active-S1-exact-on", () => Guard("S1", RunId, GuardMode.Active, true));
        Case("06-ordinal-case-refusal", () => Guard("S1", RunId.ToUpperInvariant(), GuardMode.RefuseAndQuit, false));
        Case("07-other-run-refusal", () => Guard("S1", "other-run", GuardMode.RefuseAndQuit, false));
        Case("08-whitespace-refusal", () => Guard("S1", " ", GuardMode.RefuseAndQuit, false));
        Case("09-S0-token-refusal", () => Guard("S0", RunId, GuardMode.RefuseAndQuit, false));
        Case("10-S2-token-refusal", () => Guard("S2", RunId, GuardMode.RefuseAndQuit, false));
        Case("11-verified-graphics-token-refusal", () => { int reads = 0; var d = Decide("S0", RunId, true, false, ref reads); Check(d.Mode == GuardMode.RefuseAndQuit && reads == 1 && !d.S1DdsBodyPreflight); });
        Case("12-token-reader-fixed-refusal", () => { int reads = 0; var d = Decide("S1", null, false, true, ref reads); Check(d.Mode == GuardMode.RefuseAndQuit && reads == 1 && d.Reason == SelfTestGuard.EnvS1DdsBodyRun + " cannot be read"); });
        Console.WriteLine("MONO_BODY_GUARD_SUMMARY groups=12 passed=" + _passed + " failed=" + (12 - _passed));
        return _passed;
    }
    private static void Case(string name, Action body)
    {
        try { body(); _passed++; Console.WriteLine("DDS_MONO_PREFLIGHT_CASE " + name + " PASS"); }
        catch (Exception error) { Console.WriteLine("DDS_MONO_PREFLIGHT_CASE " + name + " FAIL exception=" + error.GetType().FullName); }
    }
    private static void Check(bool yes) { if (!yes) throw new InvalidOperationException("Fixed fixture assertion failed."); }
    private static void Guard(string scenario, string token, GuardMode expected, bool enabled)
    { int reads = 0; var d = Decide(scenario, token, false, false, ref reads); Check(d.Mode == expected && d.S1DdsBodyPreflight == enabled && reads == 1); }
    private static GuardDecision Decide(string scenario, string token, bool graphics, bool readThrows, ref int reads, bool badOrdinary = false)
    {
        int count = 0;
        string desktop = "ByzSelfTest-" + RunId + "-" + new string('a', 32);
        var args = new List<string> { "-byz-selftest", @"C:\OwnedDdsPreflightFixture", "-byz-run", RunId, "-byz-scenario", scenario };
        if (graphics) args.Add("-byz-graphics-startup");
        var decision = SelfTestGuard.Decide(args.ToArray(), !graphics, k => {
            if (k == SelfTestGuard.EnvRun) return badOrdinary ? "wrong-run" : RunId;
            if (k == SelfTestGuard.EnvDesktop) return desktop;
            if (k == SelfTestGuard.EnvS1DdsBodyRun) { count++; if (readThrows) throw new InvalidOperationException("Unreported fixture sentinel."); return token; }
            return null;
        }, p => true, () => desktop);
        reads = count; return decision;
    }
}
