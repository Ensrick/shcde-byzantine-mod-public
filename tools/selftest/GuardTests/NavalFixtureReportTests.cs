// tools/selftest/GuardTests/NavalFixtureReportTests.cs
//
// PURPOSE: Offline proof of N1's reading of ByzantineNaval's movement fixture output
//          (runtime/selftest/src/NavalFixtureReport.cs): the result-file completeness rule and the mapping of each
//          SPEECH-/BROKER- verdict line onto PASS, FAIL or SKIP. The trace lines below have the exact shape the
//          fixture writes (shcde-naval-mod runtime/src/HeadlessMovementTest.cs and HeadlessObserverBindings.cs, 0.2.9.4).
//
using System;
using System.Collections.Generic;

namespace ByzantineSelfTest.GuardTests
{
    internal static class NavalFixtureReportTests
    {
        private static int _passed, _failed;

        internal static (int Passed, int Failed) Run()
        {
            // Result completeness: the fixture writes the whole file once, at its end.
            T("empty result is incomplete", !NavalFixtureReport.TryReadResult("", out _, out _));
            T("verdict without details is incomplete", !NavalFixtureReport.TryReadResult("PASS\r\n", out _, out _));
            T("unknown verdict is incomplete", !NavalFixtureReport.TryReadResult("DONE\r\nx", out _, out _));
            T("PASS result", NavalFixtureReport.TryReadResult("PASS\r\nDromon/Dhow/Cog: ok", out string v, out string d) && v == "PASS" && d == "Dromon/Dhow/Cog: ok");
            T("FAIL result keeps multi-line details", NavalFixtureReport.TryReadResult("FAIL\nSystem.InvalidOperationException: x\n   at y", out v, out d) && v == "FAIL" && d.Contains("at y"));

            string trace = string.Join("\r\n", new[] {
                "START batch-mode native integration test (complete native input cycle) under the self-test harness",
                "SPEECH-ROUTE route=APIShared UnitVoiceEvents (APIShared 0.85.0.0) bound=True available=True diagnostic=Ready posts=0",
                "BROKER-ROUTE bound=true observer=AllQueries rva=0x195F4B (APIShared 0.85.0.0; callee flag present)",
                "SPEECH-CONTROL unit=archer type=22 accepted=1 refused=0 other=0 all=accepted=1 refused=0 other=0 hist=22:Move=1 available=True",
                "SPEECH-CONTROL unit=catapult type=39 accepted=0 refused=0 other=0 all=accepted=0 refused=0 other=0 hist= available=True",
                "SPEECH-OBSERVABLE yes entries=1 archer=1 catapult=0 route=APIShared UnitVoiceEvents (APIShared 0.85.0.0)",
                "Issued real managed group mouse-order to 435,412; current tribe=3",
                "SPEECH-SHIP-ORDER type=39 accepted=2 refused=0 other=0 all=accepted=2 refused=0 other=0 hist=39:Move=2 verdict=PASS",
                "BROKER-195F4B bound=true calls=1 ones=1 zeros=0 others=0 last=0/1 callee=1 verdict=PASS",
                "SPEECH-LAND-ORDER type=39 accepted=0 refused=1 other=0 all=accepted=0 refused=1 other=0",
                "PASS Dromon/Dhow/Cog: ..." });
            List<string> lines = NavalFixtureReport.MachineLines(trace);
            T("only SPEECH-/BROKER- lines are machine lines", lines.Count == 8 && lines.TrueForAll(l => l.StartsWith("SPEECH-") || l.StartsWith("BROKER-")));
            T("field reader", NavalFixtureReport.Field(lines[5], "verdict") == "PASS" && NavalFixtureReport.Field(lines[5], "accepted") == "2" &&
                NavalFixtureReport.Field(lines[5], "missing") == null && NavalFixtureReport.Field(null, "verdict") == null);
            T("last line by prefix does not match a longer prefix", NavalFixtureReport.Last(lines, "BROKER-195F4B") == lines[6] &&
                NavalFixtureReport.Last(lines, "BROKER") == null);
            Expect("observable controls PASS", NavalFixtureReport.SpeechObservable(lines), "PASS", true);
            Expect("ship speech PASS", NavalFixtureReport.ShipSpeech(lines), "PASS", true);
            Expect("move stager PASS", NavalFixtureReport.MoveStager(lines), "PASS", true);
            Expect("fixture PASS", NavalFixtureReport.Fixture("PASS", "ok"), "PASS", true);
            Expect("fixture FAIL", NavalFixtureReport.Fixture("FAIL", "x"), "FAIL", true);

            // The A/B negative control (broker without the callee scope): refusal speech and a native 0 at 0x195F4B.
            var negative = NavalFixtureReport.MachineLines(string.Join("\n", new[] {
                "SPEECH-OBSERVABLE yes entries=3 archer=1 catapult=1 route=x",
                "SPEECH-SHIP-ORDER type=39 accepted=0 refused=3 other=0 all=accepted=0 refused=3 other=0 hist=39:MoveUnreachable=3 verdict=FAIL",
                "BROKER-195F4B bound=true calls=1 ones=0 zeros=1 others=0 last=0/0 callee=n/a verdict=FAIL" }));
            Expect("negative control: ship speech FAIL", NavalFixtureReport.ShipSpeech(negative), "FAIL", true);
            Expect("negative control: move stager FAIL", NavalFixtureReport.MoveStager(negative), "FAIL", true);

            // Unobservable speech and unreached or unbound sites are SKIP, never PASS.
            var silent = NavalFixtureReport.MachineLines(string.Join("\n", new[] {
                "SPEECH-OBSERVABLE no entries=0 archer=0 catapult=0 route=APIShared UnitVoiceEvents (APIShared 0.85.0.0)",
                "SPEECH-SHIP-ORDER type=39 accepted=0 refused=0 other=0 all=accepted=0 refused=0 other=0 hist= verdict=UNOBSERVED",
                "BROKER-195F4B bound=true calls=0 ones=0 zeros=0 others=0 last=-2147483648/-2147483648 callee=0 verdict=NOT-REACHED" }));
            Expect("unobservable controls SKIP required", NavalFixtureReport.SpeechObservable(silent), "SKIP", true);
            Expect("unobserved ship speech SKIP required", NavalFixtureReport.ShipSpeech(silent), "SKIP", true);
            Expect("unreached 0x195F4B SKIP required", NavalFixtureReport.MoveStager(silent), "SKIP", true);
            var legacy = NavalFixtureReport.MachineLines("BROKER-195F4B bound=false reason=legacy 0xE2610 route verdict=UNBOUND");
            Expect("legacy route: move stager SKIP not required", NavalFixtureReport.MoveStager(legacy), "SKIP", false);
            var none = new List<string>();
            Expect("no lines: controls SKIP", NavalFixtureReport.SpeechObservable(none), "SKIP", true);
            Expect("no lines: ship speech SKIP", NavalFixtureReport.ShipSpeech(none), "SKIP", true);
            Expect("no lines: move stager SKIP", NavalFixtureReport.MoveStager(none), "SKIP", true);
            Expect("unknown verdict: SKIP", NavalFixtureReport.ShipSpeech(NavalFixtureReport.MachineLines("SPEECH-SHIP-ORDER verdict=MAYBE")), "SKIP", true);
            T("details are clipped", NavalFixtureReport.Clip(new string('x', 1000)).Length == 903);

            Console.WriteLine($"NavalFixtureReport: {_passed} PASS, {_failed} FAIL");
            return (_passed, _failed);
        }

        private static void Expect(string name, NavalFixtureReport.Mapped mapped, string status, bool required) =>
            T(name, mapped.Status == status && mapped.Required == required, mapped.Status + (mapped.Required ? "" : " (not required)") + ": " + mapped.Detail);

        private static void T(string name, bool ok, string detail = "")
        {
            if (ok) _passed++; else _failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} {name}{(ok || detail.Length == 0 ? "" : ": " + detail)}");
        }
    }
}
