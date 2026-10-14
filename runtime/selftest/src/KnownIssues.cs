// runtime/selftest/src/KnownIssues.cs
//
// PURPOSE: The committed known-issue list. tools/selftest/known_issues.json is copied by the runner into the run folder
//          as known-issues.json (run_headless.ps1, Copy-KnownIssues); the error checks of SelfTestRun.cs ask Match()
//          for every Error/Fatal line. A matching line is reported "KNOWN <row>" (a NOTE plus a BZSTAT fault line with
//          known=<row>) and does not fail its check; any other Error/Fatal line still FAILs. Each entry is keyed to a
//          tracked row (ISSUES.md, QUEUE.md or a framework-plan id), so a known line is never just silenced.
//          R0 (run-20261013-011246): the Border Rider "[BR_R138] startup refused" line (FWP-D2-05, queue item 12)
//          failed every run, whatever the run was meant to check.
//
// MATCHING: same source and level (ordinal), and the line text contains the entry's text (ordinal); the entry's text
//           is the whole line of the tracked cause, not a prefix that another failure would share (review 2026-10-13:
//           '[BR_R138] startup refused' alone also covered a TypeLoadException from the same catch). An entry covers
//           at most max_lines lines per run (default 1; the caller keeps one budget for the run, and a listener copy
//           of a LogOutput.log line is the same occurrence): more lines than that are a change, so the rest FAIL.
//           A malformed entry is dropped with an error (NOTE); a missing or unreadable file means no line is known.
//
// No Unity or game reference: tools/selftest/GuardTests compiles this file.
//
using System;
using System.Collections.Generic;
using System.Linq;

namespace ByzantineSelfTest
{
    internal sealed class KnownIssue
    {
        public string Row, Source, Level, Contains, Why;
        public int MaxLines = 1;
    }

    internal sealed class KnownIssues
    {
        public const string FileName = "known-issues.json";
        public const string SchemaId = "byz-known-issues/1";

        public readonly List<KnownIssue> Issues = new List<KnownIssue>();
        public readonly List<string> Errors = new List<string>();
        public string Schema;

        /// <summary>The entry that covers this line, or null. <paramref name="used"/> counts the lines each entry covered so far.</summary>
        public KnownIssue Match(string source, string level, string text, Dictionary<KnownIssue, int> used)
        {
            if (source == null || level == null || text == null) return null;
            foreach (var k in Issues)
            {
                if (!string.Equals(k.Source, source, StringComparison.Ordinal) || !string.Equals(k.Level, level, StringComparison.Ordinal)) continue;
                if (text.IndexOf(k.Contains, StringComparison.Ordinal) < 0) continue;
                used.TryGetValue(k, out int n);
                if (n >= k.MaxLines) continue;
                used[k] = n + 1;
                return k;
            }
            return null;
        }

        public static KnownIssues Parse(string json)
        {
            var r = new KnownIssues();
            try
            {
                if (!(S2Json.Parse(json) is Dictionary<string, object> root)) { r.Errors.Add("the root is not a JSON object"); return r; }
                r.Schema = Str(root, "schema");
                if (r.Schema != SchemaId) { r.Errors.Add("schema '" + (r.Schema ?? "") + "' is not " + SchemaId); return r; }
                if (!root.TryGetValue("issues", out object io) || !(io is List<object> list)) { r.Errors.Add("no 'issues' array"); return r; }
                int index = 0;
                foreach (object o in list)
                {
                    index++;
                    if (!(o is Dictionary<string, object> d)) { r.Errors.Add("entry " + index + " is not an object"); continue; }
                    var k = new KnownIssue
                    {
                        Row = Str(d, "row"),
                        Source = Str(d, "source"),
                        Level = Str(d, "level"),
                        Contains = Str(d, "contains"),
                        Why = Str(d, "why"),
                    };
                    if (d.TryGetValue("max_lines", out object m)) k.MaxLines = m is double x && x >= 1 && x <= 1000 && x == Math.Floor(x) ? (int)x : -1;
                    string bad = string.IsNullOrWhiteSpace(k.Row) ? "row" : string.IsNullOrWhiteSpace(k.Source) ? "source"
                        : k.Level != "Error" && k.Level != "Fatal" ? "level (Error or Fatal)" : string.IsNullOrWhiteSpace(k.Contains) || k.Contains.Trim().Length < 8 ? "contains (8 or more characters)"
                        : k.MaxLines < 1 ? "max_lines (a whole number 1-1000)" : null;
                    if (bad != null) { r.Errors.Add("entry " + index + (k.Row != null ? " (" + k.Row + ")" : "") + " dropped: missing or invalid " + bad); continue; }
                    r.Issues.Add(k);
                }
            }
            catch (FormatException ex) { r.Errors.Add("JSON: " + ex.Message); }
            return r;
        }

        /// <summary>One line for the report: which entries are loaded.</summary>
        public string Describe() =>
            Issues.Count == 0 ? "no known issues" : string.Join("; ", Issues.Select(k => $"{k.Row} [{k.Level}:{k.Source}] contains '{k.Contains}' (max {k.MaxLines})"));

        private static string Str(Dictionary<string, object> d, string k) => d.TryGetValue(k, out object v) && v is string s ? s : null;

        /// <summary>
        /// Identity of one log occurrence across its two copies: the listener keeps a multi-line message as logged
        /// (CRLF inside), the LogOutput.log reader joins its lines with LF. S0 run-20261014-025309 counted the one
        /// BR_R138 line twice, KNOWN from disk and FAIL from the listener, because the keys differed only there.
        /// </summary>
        public static string OccurrenceKey(string source, string level, string text) =>
            source + "|" + level + "|" + (text ?? "").Replace("\r\n", "\n").Replace('\r', '\n');
    }
}
