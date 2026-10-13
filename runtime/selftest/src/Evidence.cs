// runtime/selftest/src/Evidence.cs
//
// PURPOSE: Every output of a self-test run, written into the run folder the runner created:
//   bzstat.log    every BZSTAT evidence line (CONVENTIONS.md section 9 grammar), also logged through the
//                 plugin's ManualLogSource at Info (Warning for a mismatch);
//   result.jsonl  schema byz-selftest/1: one JSON object per header field, census row, placement, frame,
//                 unit readback, check and the end record;
//   result.txt    first line PASS, FAIL or INCOMPLETE (FAIL while the run is unfinished), the header (harness
//                 DLL SHA-256 and every Byzantine DLL SHA-256), PASS/FAIL/SKIP/NOTE/MEASURE lines, last line
//                 "END PASS|FAIL|INCOMPLETE (...)" which the runner waits for.
//
// VERDICT (review 2026-10-12: "0 FAIL" alone let a run that placed no Byzantine unit read PASS):
//   FAIL        any FAIL check;
//   INCOMPLETE  no FAIL, but a REQUIRED check is SKIP, or an expected check was never reported (Expect);
//   PASS        no FAIL and every required check PASSed. Checks are required unless declared optional
//               (a scenario's by-design SKIP such as S1 "speed outcome (travel)").
//
// GRAMMAR: BZSTAT schema=1 kind=<profile|registry|sight|move|travel|counter|fault|summary> plugin=... ver=...
//          sha256=... tick=... utc=... k=v ...; a value with a space, quote or '=' is written in double quotes
//          with \" and \\ escapes (tools/selftest/summarize.py parses exactly this).
//
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using BepInEx.Logging;

namespace ByzantineSelfTest
{
    internal sealed class Evidence
    {
        public const string Schema = "byz-selftest/1";
        public const string PluginGuid = "byzantine.selftest";

        private readonly object _sync = new object();
        private readonly ManualLogSource _log;
        private readonly string _dir;
        private readonly StringBuilder _header = new StringBuilder();
        private readonly StringBuilder _lines = new StringBuilder();
        private StreamWriter _bz, _json;
        private int _pass, _fail, _skip, _bzCount;
        private readonly List<string> _requiredSkips = new List<string>();
        private readonly List<string> _expected = new List<string>();
        private readonly HashSet<string> _reported = new HashSet<string>(StringComparer.Ordinal);
        private bool _ended;

        public readonly string RunId, Scenario, Version, Sha256;
        public volatile int SimTick;

        public int Failures { get { lock (_sync) return _fail; } }

        public Evidence(ManualLogSource log, string dir, string runId, string scenario, string version, string sha256)
        {
            _log = log;
            _dir = dir;
            RunId = runId;
            Scenario = scenario;
            Version = version;
            Sha256 = sha256;
            _bz = Open("bzstat.log");
            _json = Open("result.jsonl");
        }

        private StreamWriter Open(string name)
        {
            var stream = new FileStream(Path.Combine(_dir, name), FileMode.Create, FileAccess.Write, FileShare.Read);
            return new StreamWriter(stream, new UTF8Encoding(false)) { AutoFlush = true, NewLine = "\n" };
        }

        public string PathOf(string name) => Path.Combine(_dir, name);

        public static string Utc() => DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ss.fffZ", CultureInfo.InvariantCulture);

        // ------------------------------------------------------------------ BZSTAT

        /// <summary>One BZSTAT line. <paramref name="warn"/> logs it at Warning (a mismatch or a fault).</summary>
        public void Bz(string kind, bool warn, params object[] keyValues)
        {
            var sb = new StringBuilder(256);
            sb.Append("BZSTAT schema=1 kind=").Append(kind)
              .Append(" plugin=").Append(PluginGuid)
              .Append(" ver=").Append(Quote(Version))
              .Append(" sha256=").Append(Sha256)
              .Append(" tick=").Append(SimTick.ToString(CultureInfo.InvariantCulture))
              .Append(" utc=").Append(Utc());
            var json = new List<object> { "type", "bzstat", "kind", kind, "tick", SimTick, "utc", Utc() };
            for (int i = 0; i + 1 < keyValues.Length; i += 2)
            {
                string key = Convert.ToString(keyValues[i], CultureInfo.InvariantCulture);
                object value = keyValues[i + 1];
                if (key == "WARN")
                {
                    // Bare token of section 9 ("WARN mismatch=...", "WARN conflict=true"): written only when true.
                    if (value is bool w && w) { sb.Append(" WARN"); json.Add("warn"); json.Add(true); }
                    continue;
                }
                sb.Append(' ').Append(key).Append('=').Append(Quote(Format(value)));
                json.Add(key);
                json.Add(value);
            }
            string line = sb.ToString();
            lock (_sync)
            {
                _bzCount++;
                try { _bz?.WriteLine(line); } catch { }
            }
            if (warn) _log.LogWarning(line); else _log.LogInfo(line);
            Json(json.ToArray());
        }

        /// <summary>A BZSTAT line that goes to bzstat.log and result.jsonl only (high-volume streams beyond their log cap).</summary>
        public void BzQuiet(string kind, params object[] keyValues)
        {
            var sb = new StringBuilder(256);
            sb.Append("BZSTAT schema=1 kind=").Append(kind).Append(" plugin=").Append(PluginGuid)
              .Append(" ver=").Append(Quote(Version)).Append(" sha256=").Append(Sha256)
              .Append(" tick=").Append(SimTick.ToString(CultureInfo.InvariantCulture)).Append(" utc=").Append(Utc());
            var json = new List<object> { "type", "bzstat", "kind", kind, "tick", SimTick, "utc", Utc() };
            for (int i = 0; i + 1 < keyValues.Length; i += 2)
            {
                string key = Convert.ToString(keyValues[i], CultureInfo.InvariantCulture);
                sb.Append(' ').Append(key).Append('=').Append(Quote(Format(keyValues[i + 1])));
                json.Add(key);
                json.Add(keyValues[i + 1]);
            }
            lock (_sync)
            {
                _bzCount++;
                try { _bz?.WriteLine(sb.ToString()); } catch { }
            }
            Json(json.ToArray());
        }

        public static string Format(object value)
        {
            switch (value)
            {
                case null: return "-";
                case bool b: return b ? "1" : "0";
                case double d: return d.ToString("0.###", CultureInfo.InvariantCulture);
                case float f: return f.ToString("0.###", CultureInfo.InvariantCulture);
                case IFormattable fmt: return fmt.ToString(null, CultureInfo.InvariantCulture);
                default: return value.ToString();
            }
        }

        public static string Quote(string v)
        {
            if (string.IsNullOrEmpty(v)) return "\"\"";
            bool plain = true;
            foreach (char c in v)
                if (char.IsWhiteSpace(c) || c == '"' || c == '=' || c == '\\' || char.IsControl(c)) { plain = false; break; }
            if (plain) return v;
            var sb = new StringBuilder(v.Length + 8).Append('"');
            foreach (char c in v)
            {
                if (c == '"' || c == '\\') sb.Append('\\').Append(c);
                else if (c == '\n') sb.Append("\\n");
                else if (c == '\r') sb.Append("\\r");
                else if (c == '\t') sb.Append("\\t");
                else sb.Append(c);
            }
            return sb.Append('"').ToString();
        }

        // ------------------------------------------------------------------ JSON lines

        public void Json(params object[] keyValues)
        {
            var sb = new StringBuilder(256).Append("{\"schema\":\"").Append(Schema).Append("\",\"run\":").Append(JsonValue(RunId));
            for (int i = 0; i + 1 < keyValues.Length; i += 2)
                sb.Append(',').Append(JsonValue(Convert.ToString(keyValues[i], CultureInfo.InvariantCulture))).Append(':').Append(JsonValue(keyValues[i + 1]));
            sb.Append('}');
            lock (_sync)
            {
                try { _json?.WriteLine(sb.ToString()); } catch { }
            }
        }

        public static string JsonValue(object value)
        {
            switch (value)
            {
                case null: return "null";
                case bool b: return b ? "true" : "false";
                case int _:
                case long _:
                case uint _:
                case ulong _:
                case short _:
                case ushort _:
                case byte _:
                    return Convert.ToString(value, CultureInfo.InvariantCulture);
                case double d: return double.IsNaN(d) || double.IsInfinity(d) ? "null" : d.ToString("R", CultureInfo.InvariantCulture);
                case float f: return float.IsNaN(f) || float.IsInfinity(f) ? "null" : ((double)f).ToString("R", CultureInfo.InvariantCulture);
                case string s: return JsonString(s);
                default: return JsonString(Format(value));
            }
        }

        public static string JsonString(string s)
        {
            var sb = new StringBuilder(s.Length + 2).Append('"');
            foreach (char c in s)
            {
                switch (c)
                {
                    case '"': sb.Append("\\\""); break;
                    case '\\': sb.Append("\\\\"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\r': sb.Append("\\r"); break;
                    case '\t': sb.Append("\\t"); break;
                    default:
                        if (c < 0x20) sb.Append("\\u").Append(((int)c).ToString("x4", CultureInfo.InvariantCulture));
                        else sb.Append(c);
                        break;
                }
            }
            return sb.Append('"').ToString();
        }

        // ------------------------------------------------------------------ result.txt

        public void Header(string line)
        {
            lock (_sync) _header.AppendLine(line);
            _log.LogInfo("[ByzSelfTest] " + line);
            Json("type", "header", "text", line);
        }

        public void Note(string text)
        {
            lock (_sync) _lines.AppendLine("NOTE " + text);
            _log.LogInfo("[ByzSelfTest] " + text);
            Json("type", "note", "text", text);
        }

        /// <summary>A check. <paramref name="required"/>: a SKIP of it makes the verdict INCOMPLETE (never PASS).</summary>
        public void Check(string name, string status, string detail, bool required = true)
        {
            lock (_sync)
            {
                if (status == "PASS") _pass++;
                else if (status == "SKIP") { _skip++; if (required) _requiredSkips.Add(name); }
                else { status = "FAIL"; _fail++; }
                _reported.Add(name);
                _lines.AppendLine($"{status}{(status == "SKIP" && !required ? " (optional)" : "")} {name}: {detail}");
            }
            string text = $"[ByzSelfTest] {status} {name}: {detail}";
            if (status == "FAIL") _log.LogWarning(text); else _log.LogInfo(text);
            Json("type", "check", "status", status, "required", required, "name", name, "detail", detail);
        }

        /// <summary>A measurement (result.txt "MEASURE name: detail"): reported numbers, never a check, never changes the verdict.</summary>
        public void Measure(string name, string detail)
        {
            lock (_sync) _lines.AppendLine("MEASURE " + name + ": " + detail);
            _log.LogInfo("[ByzSelfTest] MEASURE " + name + ": " + detail);
            Json("type", "measure", "name", name, "detail", detail);
        }

        public void Pass(string name, string detail) => Check(name, "PASS", detail);
        public void Fail(string name, string detail) => Check(name, "FAIL", detail);
        public void Skip(string name, string reason, bool required = true) => Check(name, "SKIP", reason, required);

        /// <summary>Declares checks the scenario must report; one never reported counts as a required SKIP.</summary>
        public void Expect(params string[] names)
        {
            lock (_sync) foreach (string n in names) if (!_expected.Contains(n)) _expected.Add(n);
        }

        /// <summary>FAIL, INCOMPLETE or PASS (see VERDICT above); <paramref name="incomplete"/> lists the reasons.</summary>
        private string Verdict(out List<string> incomplete)
        {
            lock (_sync)
            {
                incomplete = new List<string>(_requiredSkips);
                foreach (string n in _expected) if (!_reported.Contains(n)) incomplete.Add(n + " (never reported)");
                return _fail > 0 ? "FAIL" : incomplete.Count > 0 ? "INCOMPLETE" : "PASS";
            }
        }

        public void WriteResult(bool provisional)
        {
            string text;
            int pass, fail, skip, bz;
            lock (_sync)
            {
                pass = _pass; fail = _fail; skip = _skip; bz = _bzCount;
                text = _header.ToString() + _lines.ToString();
            }
            string verdict = Verdict(out List<string> incomplete);
            string head = provisional ? "FAIL" : verdict;
            var sb = new StringBuilder().AppendLine(head).Append(text);
            if (provisional) sb.AppendLine("FAIL the run did not finish (the game stopped, hung, was stopped by the runner or crashed before the end)");
            else
            {
                if (incomplete.Count > 0) sb.AppendLine($"INCOMPLETE {incomplete.Count} required check(s) not measured: {string.Join("; ", incomplete)}");
                sb.AppendLine($"END {head} ({pass} PASS, {fail} FAIL, {skip} SKIP of which {incomplete.Count} required; {bz} BZSTAT lines in bzstat.log)");
            }
            try
            {
                string path = PathOf("result.txt");
                File.WriteAllText(path + ".tmp", sb.ToString(), new UTF8Encoding(false));
                if (File.Exists(path)) File.Replace(path + ".tmp", path, null);   // atomic rename over the previous version
                else File.Move(path + ".tmp", path);
            }
            catch (Exception ex) { _log.LogError("[ByzSelfTest] could not write result.txt: " + ex.Message); }
        }

        public void End()
        {
            lock (_sync)
            {
                if (_ended) return;
                _ended = true;
            }
            int pass, fail, skip;
            lock (_sync) { pass = _pass; fail = _fail; skip = _skip; }
            string verdict = Verdict(out List<string> incomplete);
            Json("type", "end", "status", verdict, "pass", pass, "fail", fail, "skip", skip, "required_skip", incomplete.Count,
                "incomplete", string.Join("; ", incomplete), "utc", Utc());
            WriteResult(provisional: false);
            lock (_sync)
            {
                try { _bz?.Flush(); _json?.Flush(); } catch { }
            }
        }

        // ------------------------------------------------------------------ helpers

        public static string Sha256File(string path)
        {
            try
            {
                using (var sha = SHA256.Create())
                using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                    return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
            }
            catch (Exception ex) { return "unreadable(" + ex.GetType().Name + ")"; }
        }
    }
}
