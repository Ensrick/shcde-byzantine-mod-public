// tools/selftest/GuardTests/KnownIssuesTests.cs
//
// PURPOSE: Offline proof of the known-issue matcher (runtime/selftest/src/KnownIssues.cs, compiled here from the same
//          file) and of the shipped tools/selftest/known_issues.json against the verbatim R0 line
//          (run-20261013-011246 LogOutput :980). Called from Program.Main.
//
using System;
using System.Collections.Generic;
using System.IO;

namespace ByzantineSelfTest.GuardTests
{
    internal static class KnownIssuesTests
    {
        private static int _passed, _failed;

        private const string BrSource = "Border Rider approved action bank";
        private const string BrText = "[BR_R138] startup refused; existing Border Rider kept: System.IO.InvalidDataException: Installed Preview changed; Border Rider bridge requires a new contract check.";

        internal static (int Passed, int Failed) Run()
        {
            Shipped();
            Matching();
            Malformed();
            Occurrence();
            OccurrenceMerge();
            Console.WriteLine($"KnownIssuesTests: {_passed} PASS, {_failed} FAIL");
            return (_passed, _failed);
        }

        private static void T(string name, bool ok, string detail = "")
        {
            if (ok) _passed++; else _failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} KNOWN {name}{(detail.Length > 0 ? ": " + detail : "")}");
        }

        private static string Entry(string row = "FWP-D2-05", string source = BrSource, string level = "Error", string contains = "[BR_R138] startup refused", string extra = "") =>
            "{\"row\":" + Q(row) + ",\"source\":" + Q(source) + ",\"level\":" + Q(level) + ",\"contains\":" + Q(contains) + extra + "}";

        private static string Q(string s) => s == null ? "null" : "\"" + s.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\"";

        private static KnownIssues List(params string[] entries) => KnownIssues.Parse("{\"schema\":\"byz-known-issues/1\",\"issues\":[" + string.Join(",", entries) + "]}");

        private static void Shipped()
        {
            string path = null;
            for (var dir = new DirectoryInfo(AppContext.BaseDirectory); dir != null && path == null; dir = dir.Parent)
                if (File.Exists(Path.Combine(dir.FullName, "tools", "selftest", "known_issues.json"))) path = Path.Combine(dir.FullName, "tools", "selftest", "known_issues.json");
            T("shipped list found", path != null, path ?? "tools/selftest/known_issues.json not found above " + AppContext.BaseDirectory);
            if (path == null) return;
            var k = KnownIssues.Parse(File.ReadAllText(path));
            T("shipped list parses with no error", k.Errors.Count == 0 && k.Schema == KnownIssues.SchemaId, string.Join(" | ", k.Errors));
            // An empty list is valid: every tracked startup error has been fixed (2026-11-26: FWP-D2-05 retired with
            // the Border Rider action bank, runtime/game_install/retirements/20261126-161234-retire.json).
            T("shipped list: every entry has a row id", k.Issues.TrueForAll(i => !string.IsNullOrWhiteSpace(i.Row)), k.Describe());
            var used = new Dictionary<KnownIssue, int>();
            T("shipped list: the retired R0 BR_R138 line is no longer known, so its return FAILs a run", k.Match(BrSource, "Error", BrText, used) == null);
            // review 2026-10-13: the same catch logs every Border Rider startup failure with the same prefix
            string prefix = "[BR_R138] startup refused; existing Border Rider kept: ";
            foreach (string other in new[] {
                "System.TypeLoadException: Could not load type 'ByzantinePreview.BorderRiderPlacement' from assembly 'ByzantinePreview'.",
                "System.MissingFieldException: Field not found: 'EngineInterface.threadLock'.",
                "System.InvalidOperationException: Sequence contains no matching element",
                "System.IO.InvalidDataException: Installed Preview missing; Border Rider bridge requires a new contract check." })
                T("shipped list: another Border Rider startup failure is NOT known: " + other.Substring(0, other.IndexOf(':')), k.Match(BrSource, "Error", prefix + other, new Dictionary<KnownIssue, int>()) == null);
        }

        private static void Matching()
        {
            var k = List(Entry());
            T("one entry loaded", k.Issues.Count == 1 && k.Errors.Count == 0, string.Join(" | ", k.Errors));
            T("other source is not known", k.Match("Border Rider", "Error", BrText, new Dictionary<KnownIssue, int>()) == null);
            T("source match is case-sensitive", k.Match(BrSource.ToLowerInvariant(), "Error", BrText, new Dictionary<KnownIssue, int>()) == null);
            T("other level is not known (Fatal vs Error)", k.Match(BrSource, "Fatal", BrText, new Dictionary<KnownIssue, int>()) == null);
            T("text without the marker is not known", k.Match(BrSource, "Error", "startup refused; existing Border Rider kept", new Dictionary<KnownIssue, int>()) == null);
            T("text match is case-sensitive", k.Match(BrSource, "Error", BrText.ToLowerInvariant(), new Dictionary<KnownIssue, int>()) == null);
            T("null inputs are not known", k.Match(null, "Error", BrText, new Dictionary<KnownIssue, int>()) == null && k.Match(BrSource, "Error", null, new Dictionary<KnownIssue, int>()) == null);
            var used = new Dictionary<KnownIssue, int>();
            T("first line known", k.Match(BrSource, "Error", BrText, used) != null);
            T("second line over max_lines 1 is not known", k.Match(BrSource, "Error", BrText, used) == null);
            T("a fresh budget (a new run) knows it again", k.Match(BrSource, "Error", BrText, new Dictionary<KnownIssue, int>()) != null);
            var k3 = List(Entry(extra: ",\"max_lines\":3"));
            var u3 = new Dictionary<KnownIssue, int>();
            int n = 0;
            for (int i = 0; i < 5; i++) if (k3.Match(BrSource, "Error", BrText, u3) != null) n++;
            T("max_lines 3 covers exactly 3 of 5 lines", n == 3, n.ToString());
            var two = List(Entry(row: "A-1", contains: "[BR_R138]"), Entry(row: "B-2", source: "Other plugin", contains: "something failed"));
            var u2 = new Dictionary<KnownIssue, int>();
            T("two entries: each matches its own line", two.Match(BrSource, "Error", BrText, u2)?.Row == "A-1" && two.Match("Other plugin", "Error", "x something failed y", u2)?.Row == "B-2");
            T("Describe names the row and the source", k.Describe().Contains("FWP-D2-05") && k.Describe().Contains(BrSource));
        }

        private static void Malformed()
        {
            T("wrong schema: no entries, an error", KnownIssues.Parse("{\"schema\":\"x/1\",\"issues\":[" + Entry() + "]}") is KnownIssues a && a.Issues.Count == 0 && a.Errors.Count == 1);
            T("not JSON: no entries, an error", KnownIssues.Parse("{not json") is KnownIssues b && b.Issues.Count == 0 && b.Errors.Count == 1);
            T("root not an object: an error", KnownIssues.Parse("[]") is KnownIssues c && c.Issues.Count == 0 && c.Errors.Count == 1);
            T("no issues array: an error", KnownIssues.Parse("{\"schema\":\"byz-known-issues/1\"}") is KnownIssues d && d.Issues.Count == 0 && d.Errors.Count == 1);
            T("entry without a row is dropped", List(Entry(row: null)) is KnownIssues e && e.Issues.Count == 0 && e.Errors.Count == 1 && e.Errors[0].Contains("row"));
            T("entry with a blank row is dropped", List(Entry(row: "  ")) is KnownIssues e2 && e2.Issues.Count == 0 && e2.Errors.Count == 1);
            T("entry without a source is dropped", List(Entry(source: null)) is KnownIssues f && f.Issues.Count == 0 && f.Errors[0].Contains("source"));
            T("entry at level Warning is dropped (only Error/Fatal can be known)", List(Entry(level: "Warning")) is KnownIssues g && g.Issues.Count == 0 && g.Errors[0].Contains("level"));
            T("entry with a short 'contains' is dropped (would match too much)", List(Entry(contains: "refused")) is KnownIssues h && h.Issues.Count == 0 && h.Errors[0].Contains("contains"));
            T("entry with max_lines 0 is dropped", List(Entry(extra: ",\"max_lines\":0")) is KnownIssues m0 && m0.Issues.Count == 0 && m0.Errors[0].Contains("max_lines"));
            T("entry with max_lines 1.5 is dropped", List(Entry(extra: ",\"max_lines\":1.5")) is KnownIssues m1 && m1.Issues.Count == 0);
            T("entry with max_lines as a string is dropped", List(Entry(extra: ",\"max_lines\":\"2\"")) is KnownIssues m2 && m2.Issues.Count == 0);
            T("a bad entry does not drop the good one", List(Entry(row: null), Entry()) is KnownIssues mix && mix.Issues.Count == 1 && mix.Errors.Count == 1);
            T("empty list: nothing known", List() is KnownIssues z && z.Issues.Count == 0 && z.Errors.Count == 0 && z.Match(BrSource, "Error", BrText, new Dictionary<KnownIssue, int>()) == null);
        }

        // S0 run-20261014-025309 (LogOutput :1217 disk copy, :1249 listener copy): one BR_R138 line with its stack, the
        // listener's copy with CRLF inside, the LogOutput.log reader's copy joined with LF.
        private static void Occurrence()
        {
            string stack = "  at ByzantineBorderRiderActions.PreviewBridge..ctor (System.String expectedHash) [0x0007d] in <b7bf99340bbf4b74aef2312a2374f9b1>:0 ";
            string disk = BrText + "\n" + stack;
            string listener = BrText + "\r\n" + stack;
            T("CRLF and LF produce the same comparison key, not an occurrence identity",
                KnownIssues.OccurrenceKey(BrSource, "Error", listener) == KnownIssues.OccurrenceKey(BrSource, "Error", disk));
            T("a lone CR is a line break too", KnownIssues.OccurrenceKey(BrSource, "Error", BrText + "\r" + stack) == KnownIssues.OccurrenceKey(BrSource, "Error", disk));
            T("a different stack produces a different comparison key", KnownIssues.OccurrenceKey(BrSource, "Error", BrText + "\n  at Other.Method ()") != KnownIssues.OccurrenceKey(BrSource, "Error", disk));
            T("a different level produces a different comparison key", KnownIssues.OccurrenceKey(BrSource, "Fatal", disk) != KnownIssues.OccurrenceKey(BrSource, "Error", disk));
            T("a different source produces a different comparison key", KnownIssues.OccurrenceKey("Border Rider", "Error", disk) != KnownIssues.OccurrenceKey(BrSource, "Error", disk));
            T("null text does not throw", KnownIssues.OccurrenceKey(BrSource, "Error", null) == BrSource + "|Error|");
        }

        // The same literal observations exercise both the old caller extraction
        // and the candidate seam. Equal content does not prove shared emission
        // identity, and a definite error must survive any uncertain overlap.
        private static void OccurrenceMerge()
        {
            foreach (var phase in new[] { KnownLogPhase.CompanionCensus, KnownLogPhase.CrossCensus })
            {
                var merge = new KnownLogMerge(List(Entry()), 100);
                var disk = merge.Disk(980, BrSource, "Error", BrText);
                var retained = merge.Listener(10, BrSource, "Error", BrText, phase);
                T("merge " + phase + ": disk entry is the approved Border Rider occurrence",
                    disk.Kind == KnownLogKind.Known && disk.Row == "FWP-D2-05");
                T("merge " + phase + ": matching pre-census listener content is ambiguous, never another known line",
                    retained.Kind == KnownLogKind.Ambiguous);
            }

            // The read-end sequence cannot establish when the underlying write
            // happened: both an in-read callback and a delayed callback may
            // overlap the census entry without sharing an occurrence identity.
            foreach (long seq in new[] { 100L, 101L })
            {
                var merge = new KnownLogMerge(List(Entry()), 100);
                T("merge late " + seq + ": disk approval exists",
                    merge.Disk(980, BrSource, "Error", BrText).Kind == KnownLogKind.Known);
                T("merge late " + seq + ": overlap is ambiguous on either side of read-end",
                    merge.Listener(seq, BrSource, "Error", BrText, KnownLogPhase.Late).Kind == KnownLogKind.Ambiguous);
            }

            {
                var merge = new KnownLogMerge(List(Entry()), 0);
                var first = merge.Disk(7, BrSource, "Error", BrText);
                var second = merge.Disk(8, BrSource, "Error", BrText);
                T("merge pre-listener disk-only entries enforce max_lines despite identical text",
                    first.Kind == KnownLogKind.Known && second.Kind == KnownLogKind.Error);
            }

            {
                var merge = new KnownLogMerge(List(Entry()), 100);
                var first = merge.Disk(980, BrSource, "Error", BrText);
                var repeated = merge.Disk(980, BrSource, "Error", BrText);
                var distinct = merge.Disk(981, BrSource, "Error", BrText);
                T("merge reprocessing one positive disk entry ID does not spend another occurrence",
                    first.Kind == KnownLogKind.Known && repeated.Kind == KnownLogKind.Known);
                T("merge a distinct disk entry ID still exceeds the one-line budget",
                    distinct.Kind == KnownLogKind.Error);
            }

            foreach (var phase in new[] { KnownLogPhase.CompanionCensus, KnownLogPhase.CrossCensus })
            {
                var merge = new KnownLogMerge(List(Entry()), 100);
                var disk = merge.Disk(980, BrSource, "Error", BrText);
                var first = merge.Listener(10, BrSource, "Error", BrText, phase);
                var repeated = merge.Listener(10, BrSource, "Error", BrText, phase);
                var second = merge.Listener(11, BrSource, "Error", BrText, phase);
                T("merge " + phase + ": repeated positive listener Seq keeps its original ambiguity",
                    disk.Kind == KnownLogKind.Known && first.Kind == KnownLogKind.Ambiguous && repeated.Kind == KnownLogKind.Ambiguous);
                T("merge " + phase + ": second distinct listener Seq is Error despite matching approved disk content",
                    second.Kind == KnownLogKind.Error);
            }

            {
                var merge = new KnownLogMerge(List(Entry()), 0);
                var first = merge.Listener(20, BrSource, "Error", BrText, KnownLogPhase.Late);
                var repeated = merge.Listener(20, BrSource, "Error", BrText, KnownLogPhase.Late);
                var second = merge.Listener(21, BrSource, "Error", BrText, KnownLogPhase.Late);
                T("merge unflushed listener-only content can spend the known budget once",
                    first.Kind == KnownLogKind.Known && first.Row == "FWP-D2-05");
                T("merge repeated unflushed listener Seq does not spend budget twice",
                    repeated.Kind == KnownLogKind.Known);
                T("merge second unflushed listener Seq exceeds the known budget",
                    second.Kind == KnownLogKind.Error);
            }

            foreach (var phase in new[] { KnownLogPhase.CompanionCensus, KnownLogPhase.CrossCensus })
            {
                string unknownText = BrText.Replace("Installed Preview changed", "Installed Preview missing");
                var merge = new KnownLogMerge(List(Entry(contains: BrText)), 100);
                var disk = merge.Disk(990, BrSource, "Error", unknownText);
                var listener = merge.Listener(30, BrSource, "Error", unknownText, phase);
                T("merge " + phase + ": definitely unknown disk error remains Error",
                    disk.Kind == KnownLogKind.Error);
                T("merge " + phase + ": equal listener text cannot suppress that unknown error",
                    listener.Kind == KnownLogKind.Error);
            }

            {
                var merge = new KnownLogMerge(List(Entry(contains: BrText)), 100);
                T("merge approved disk entry exists before an unrelated error",
                    merge.Disk(980, BrSource, "Error", BrText).Kind == KnownLogKind.Known);
                T("merge an unknown error remains Error beside approved overlapping content",
                    merge.Listener(40, BrSource, "Error", "Unapproved native initialization failure", KnownLogPhase.CompanionCensus).Kind == KnownLogKind.Error);
            }

            // Different stack content still matches this known row, but is not
            // a possible disk/listener duplicate and must share the run budget.
            {
                var merge = new KnownLogMerge(List(Entry()), 100);
                var disk = merge.Disk(980, BrSource, "Error", BrText + "\n  at First.Site ()");
                var listener = merge.Listener(50, BrSource, "Error", BrText + "\n  at Second.Site ()", KnownLogPhase.CrossCensus);
                T("merge disjoint known content across disk then listener cannot get two budgets",
                    disk.Kind == KnownLogKind.Known && listener.Kind == KnownLogKind.Error);
            }

            {
                var merge = new KnownLogMerge(List(Entry()), 100);
                var listener = merge.Listener(50, BrSource, "Error", BrText + "\n  at First.Site ()", KnownLogPhase.CompanionCensus);
                var disk = merge.Disk(980, BrSource, "Error", BrText + "\n  at Second.Site ()");
                T("merge disjoint known content across listener then disk shares the run budget",
                    listener.Kind == KnownLogKind.Known && disk.Kind == KnownLogKind.Error);
            }

            {
                const string stack = "  at ByzantineBorderRiderActions.PreviewBridge..ctor ()";
                var merge = new KnownLogMerge(List(Entry()), 100);
                var disk = merge.Disk(980, BrSource, "Error", BrText + "\n" + stack);
                var listener = merge.Listener(60, BrSource, "Error", BrText + "\r\n" + stack, KnownLogPhase.CompanionCensus);
                T("merge CRLF listener and LF disk content have the same possible-overlap key, not occurrence proof",
                    disk.Kind == KnownLogKind.Known && listener.Kind == KnownLogKind.Ambiguous);
            }

            T("merge verdict: definite Error beats overlap ambiguity",
                KnownLogMerge.Verdict(1, 1) == KnownLogCheckVerdict.Fail);
            T("merge verdict: ambiguity alone is Incomplete",
                KnownLogMerge.Verdict(0, 1) == KnownLogCheckVerdict.Incomplete);
            T("merge verdict: no error or ambiguous evidence is Pass",
                KnownLogMerge.Verdict(0, 0) == KnownLogCheckVerdict.Pass);
        }
    }
}
