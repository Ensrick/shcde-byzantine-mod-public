// Existing repository manifest parser, copied from runtime/units/src/AtlasManifest.cs.
// Only namespace/class visibility/name changed; no serializer package dependency.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
namespace ByzantineIconBearer
{
    internal static class AtlasJson
    {
        public static object Parse(string text)
        {
            if (text == null) throw new ArgumentNullException(nameof(text));
            int at = 0;
            object value = Value(text, ref at, 0);
            Skip(text, ref at);
            if (at != text.Length) throw Error(at, "trailing text");
            return value;
        }

        private static object Value(string s, ref int at, int depth)
        {
            if (depth > 64) throw Error(at, "nesting too deep");
            Skip(s, ref at);
            if (at >= s.Length) throw Error(at, "unexpected end");
            char c = s[at];
            if (c == '{')
            {
                at++;
                var obj = new Dictionary<string, object>(StringComparer.Ordinal);
                Skip(s, ref at);
                if (at < s.Length && s[at] == '}') { at++; return obj; }
                while (true)
                {
                    Skip(s, ref at);
                    if (at >= s.Length || s[at] != '"') throw Error(at, "expected a property name");
                    string name = String(s, ref at);
                    Skip(s, ref at);
                    if (at >= s.Length || s[at] != ':') throw Error(at, "expected ':'");
                    at++;
                    if (obj.ContainsKey(name)) throw Error(at, "duplicate property '" + name + "'");
                    obj.Add(name, Value(s, ref at, depth + 1));
                    Skip(s, ref at);
                    if (at < s.Length && s[at] == ',') { at++; continue; }
                    if (at < s.Length && s[at] == '}') { at++; return obj; }
                    throw Error(at, "expected ',' or '}'");
                }
            }
            if (c == '[')
            {
                at++;
                var list = new List<object>();
                Skip(s, ref at);
                if (at < s.Length && s[at] == ']') { at++; return list; }
                while (true)
                {
                    list.Add(Value(s, ref at, depth + 1));
                    Skip(s, ref at);
                    if (at < s.Length && s[at] == ',') { at++; continue; }
                    if (at < s.Length && s[at] == ']') { at++; return list; }
                    throw Error(at, "expected ',' or ']'");
                }
            }
            if (c == '"') return String(s, ref at);
            if (Literal(s, ref at, "true")) return true;
            if (Literal(s, ref at, "false")) return false;
            if (Literal(s, ref at, "null")) return null;
            int start = at;
            while (at < s.Length && "+-0123456789.eE".IndexOf(s[at]) >= 0) at++;
            if (at == start ||
                !double.TryParse(s.Substring(start, at - start), NumberStyles.Float, CultureInfo.InvariantCulture, out double number))
                throw Error(start, "invalid value");
            return number;
        }

        private static string String(string s, ref int at)
        {
            at++; // opening quote
            var text = new StringBuilder();
            while (at < s.Length)
            {
                char c = s[at++];
                if (c == '"') return text.ToString();
                if (c < ' ') throw Error(at, "control character in a string");
                if (c != '\\') { text.Append(c); continue; }
                if (at >= s.Length) break;
                char e = s[at++];
                switch (e)
                {
                    case '"': text.Append('"'); break;
                    case '\\': text.Append('\\'); break;
                    case '/': text.Append('/'); break;
                    case 'b': text.Append('\b'); break;
                    case 'f': text.Append('\f'); break;
                    case 'n': text.Append('\n'); break;
                    case 'r': text.Append('\r'); break;
                    case 't': text.Append('\t'); break;
                    case 'u':
                        if (at + 4 > s.Length || !int.TryParse(s.Substring(at, 4), NumberStyles.HexNumber,
                                CultureInfo.InvariantCulture, out int code)) throw Error(at, "invalid \\u escape");
                        text.Append((char)code);
                        at += 4;
                        break;
                    default: throw Error(at, "invalid escape");
                }
            }
            throw Error(at, "unterminated string");
        }

        private static bool Literal(string s, ref int at, string word)
        {
            if (string.CompareOrdinal(s, at, word, 0, word.Length) != 0) return false;
            at += word.Length;
            return true;
        }

        private static void Skip(string s, ref int at)
        {
            while (at < s.Length && (s[at] == ' ' || s[at] == '\t' || s[at] == '\r' || s[at] == '\n' || s[at] == '﻿')) at++;
        }

        private static InvalidDataException Error(int at, string message) =>
            new InvalidDataException($"manifest.json: {message} at character {at}.");
    }
}
