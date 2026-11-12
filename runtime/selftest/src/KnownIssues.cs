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
//           at most max_lines observed records per origin/run (default 1). KnownLogMerge preserves definite
//           budget overruns and marks uncorrelated cross-transport overlap INCOMPLETE instead of guessing identity.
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
        /// Normalized content comparison key, NOT occurrence identity. The listener keeps CRLF inside messages
        /// and the disk reader joins continuations with LF. Equal keys may describe one emission or multiple
        /// identical emissions, including events before listener registration or awaiting the disk flush.
        /// </summary>
        public static string OccurrenceKey(string source, string level, string text) =>
            source + "|" + level + "|" + (text ?? "").Replace("\r\n", "\n").Replace('\r', '\n');
    }

    internal enum KnownLogKind { Known, Error, Ambiguous, LegacySuppressed }
    internal enum KnownLogPhase { CompanionCensus, CrossCensus, Late }
    internal enum KnownLogCheckVerdict { Pass, Fail, Incomplete }

    internal sealed class KnownLogDecision
    {
        internal readonly KnownLogKind Kind;
        internal readonly string Row;
        internal readonly string Reason;
        internal KnownLogDecision(KnownLogKind kind, string row = null, string reason = null)
        { Kind = kind; Row = row; Reason = reason; }
    }

    /// <summary>
    /// Run-local, driver-thread-only accounting of the census disk snapshot and retained listener records.
    /// A disk line number identifies one parsed entry in that ONE snapshot; a listener sequence identifies one
    /// retained record in this capture lifetime. Neither proves disk/listener identity. Text/newline equality is
    /// only a possible overlap: a covered overlap is INCOMPLETE, never another accepted known occurrence.
    /// Disk entries and listener sequences each enforce the real known budget, so two identical emissions seen
    /// by either origin still overrun max_lines. Non-overlapping listener content also spends the disk/run budget.
    /// No IO, logging, listener scheduling, timestamp ordering or flush assumptions are introduced here.
    /// </summary>
    internal sealed class KnownLogMerge
    {
        private sealed class Observation
        {
            internal string Key;
            internal KnownLogDecision Decision;
        }

        private readonly KnownIssues _known;
        private readonly Dictionary<KnownIssue, int> _used = new Dictionary<KnownIssue, int>();
        private readonly Dictionary<KnownIssue, int> _listenerUsed = new Dictionary<KnownIssue, int>();
        private readonly Dictionary<int, Observation> _disk = new Dictionary<int, Observation>();
        private readonly Dictionary<long, Observation> _listener = new Dictionary<long, Observation>();
        private readonly HashSet<string> _coveredDiskKeys = new HashSet<string>(StringComparer.Ordinal);

        // readEndSeq and phase preserve the actual old caller boundary for the RED extraction. They are NOT
        // occurrence proof: a listener callback can follow a disk write after an arbitrary scheduling delay.
        internal KnownLogMerge(KnownIssues known, long readEndSeq) { _known = known ?? throw new ArgumentNullException(nameof(known)); }

        internal KnownLogDecision Disk(int lineNumber, string source, string level, string text)
        {
            if (lineNumber <= 0) return Ambiguous("invalid disk entry identity");
            string key = KnownIssues.OccurrenceKey(source, level, text);
            if (_disk.TryGetValue(lineNumber, out Observation prior))
                return prior.Key == key ? prior.Decision : Ambiguous("disk entry identity reused with different content");
            KnownIssue k = _known.Match(source, level, text, _used);
            var decision = k == null ? new KnownLogDecision(KnownLogKind.Error) : new KnownLogDecision(KnownLogKind.Known, k.Row);
            _disk.Add(lineNumber, new Observation { Key = key, Decision = decision });
            if (k != null) _coveredDiskKeys.Add(key);
            return decision;
        }

        internal KnownLogDecision Listener(long seq, string source, string level, string text, KnownLogPhase phase)
        {
            if (seq <= 0) return Ambiguous("invalid listener record identity");
            string key = KnownIssues.OccurrenceKey(source, level, text);
            if (_listener.TryGetValue(seq, out Observation prior))
                return prior.Key == key ? prior.Decision : Ambiguous("listener record identity reused with different content");

            // Count unique listener records independently even when their text overlaps disk. In particular the
            // second listener record cannot hide behind the first disk entry's max_lines=1 verdict.
            KnownIssue local = _known.Match(source, level, text, _listenerUsed);
            KnownLogDecision decision;
            if (local == null) decision = new KnownLogDecision(KnownLogKind.Error);
            else if (_coveredDiskKeys.Contains(key))
                decision = Ambiguous("covered disk content overlaps listener; no shared occurrence identity");
            else
            {
                KnownIssue k = _known.Match(source, level, text, _used);
                decision = k == null ? new KnownLogDecision(KnownLogKind.Error) : new KnownLogDecision(KnownLogKind.Known, k.Row);
            }
            _listener.Add(seq, new Observation { Key = key, Decision = decision });
            return decision;
        }

        private static KnownLogDecision Ambiguous(string reason) => new KnownLogDecision(KnownLogKind.Ambiguous, reason: reason);

        // A definite unapproved or over-budget record is never downgraded by another record's ambiguity.
        internal static KnownLogCheckVerdict Verdict(int errors, int ambiguities)
        {
            if (errors < 0 || ambiguities < 0) throw new ArgumentOutOfRangeException();
            return errors > 0 ? KnownLogCheckVerdict.Fail : ambiguities > 0 ? KnownLogCheckVerdict.Incomplete : KnownLogCheckVerdict.Pass;
        }
    }
}
