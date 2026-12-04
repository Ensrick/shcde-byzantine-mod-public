// runtime/selftest/src/NavalFixtureReport.cs
//
// PURPOSE: N1's reading of ByzantineNaval's movement fixture output (0.2.9.4+, FWP-COINST-01 / APIShared #200):
//   <run>\naval-result.txt   first line PASS or FAIL, second line the details (written once, at the end)
//   <run>\naval-result.txt.trace   one line per fixture note; the machine-readable ones start with SPEECH- or BROKER-
// and the mapping of its verdict lines onto harness checks. No Unity types: GuardTests link this file.
//
// IMPORTANT FOR AI AGENTS:
// - Unobservable speech or an unreached site is SKIP with the reason, never PASS.
// - The fixture owns its map, units, clicks and save; this file only reads what it wrote.
//
using System;
using System.Collections.Generic;
using System.Linq;

namespace ByzantineSelfTest
{
    internal static class NavalFixtureReport
    {
        internal const string ResultFile = "naval-result.txt";
        internal const string TraceSuffix = ".trace";

        internal readonly struct Mapped
        {
            internal Mapped(string status, string detail, bool required = true) { Status = status; Detail = detail; Required = required; }
            internal string Status { get; }
            internal string Detail { get; }
            internal bool Required { get; }
        }

        // A complete result: PASS|FAIL on the first line and nonblank details on the second.
        internal static bool TryReadResult(string text, out string verdict, out string details)
        {
            verdict = details = null;
            if (string.IsNullOrEmpty(text)) return false;
            string[] lines = text.Replace("\r\n", "\n").Split('\n');
            if (lines.Length < 2 || (lines[0] != "PASS" && lines[0] != "FAIL") || string.IsNullOrWhiteSpace(lines[1])) return false;
            verdict = lines[0];
            details = string.Join(" ", lines.Skip(1)).Trim();
            return true;
        }

        internal static List<string> MachineLines(string trace) =>
            string.IsNullOrEmpty(trace) ? new List<string>() :
            trace.Replace("\r\n", "\n").Split('\n').Where(l => l.StartsWith("SPEECH-", StringComparison.Ordinal) || l.StartsWith("BROKER-", StringComparison.Ordinal)).ToList();

        // The last line starting with prefix followed by a space, or null.
        internal static string Last(List<string> lines, string prefix) =>
            lines.LastOrDefault(l => l.StartsWith(prefix + " ", StringComparison.Ordinal));

        // The value of a "key=value" token (value ends at the next space), or null.
        internal static string Field(string line, string key)
        {
            if (line == null) return null;
            foreach (string token in line.Split(' '))
                if (token.StartsWith(key + "=", StringComparison.Ordinal)) return token.Substring(key.Length + 1);
            return null;
        }

        internal static Mapped Fixture(string verdict, string details) =>
            new Mapped(verdict == "PASS" ? "PASS" : "FAIL", Clip(details));

        internal static Mapped SpeechObservable(List<string> lines)
        {
            string line = Last(lines, "SPEECH-OBSERVABLE");
            if (line == null) return new Mapped("SKIP", "the fixture ended before its stock Archer/Catapult speech controls");
            string controls = string.Join(" | ", lines.Where(l => l.StartsWith("SPEECH-CONTROL ", StringComparison.Ordinal)));
            return line.StartsWith("SPEECH-OBSERVABLE yes", StringComparison.Ordinal)
                ? new Mapped("PASS", Clip(line + " | " + controls))
                : new Mapped("SKIP", Clip("no unit speech reached the observer in this launch mode: " + line + " | " + controls));
        }

        internal static Mapped ShipSpeech(List<string> lines)
        {
            string line = Last(lines, "SPEECH-SHIP-ORDER");
            switch (Field(line, "verdict"))
            {
                case "PASS": return new Mapped("PASS", Clip(line));
                case "FAIL": return new Mapped("FAIL", Clip(line));
                case "UNOBSERVED": return new Mapped("SKIP", Clip("speech unobservable, acknowledgment not proven: " + line));
                default: return new Mapped("SKIP", line == null ? "the fixture ended before its first valid ship order was judged" : Clip("unrecognized verdict: " + line));
            }
        }

        // UNBOUND (legacy 0xE2610 route or no broker) is not required: that stack has no broker site to read.
        internal static Mapped MoveStager(List<string> lines)
        {
            string line = Last(lines, "BROKER-195F4B");
            switch (Field(line, "verdict"))
            {
                case "PASS": return new Mapped("PASS", Clip(line));
                case "FAIL": return new Mapped("FAIL", Clip(line));
                case "NOT-REACHED": return new Mapped("SKIP", Clip("no query returned to 0x195F4B in the ship-order window: " + line));
                case "UNBOUND": return new Mapped("SKIP", Clip("no broker observer on this stack: " + line), required: false);
                default: return new Mapped("SKIP", line == null ? "the fixture ended before its first valid ship order was judged" : Clip("unrecognized verdict: " + line));
            }
        }

        internal static string Clip(string text, int max = 900) =>
            text == null ? "" : text.Length <= max ? text : text.Substring(0, max) + "...";
    }
}
