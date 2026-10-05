using System;
using System.Collections.Concurrent;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Text;
using System.Threading;

namespace ByzantineCombatAudio
{
    // The producer never waits for disk or queue capacity. Loss and write failures are explicit.
    internal sealed class CombatTraceSink : IDisposable
    {
        private readonly BlockingCollection<string> pending;
        private readonly Thread worker;
        private readonly Stopwatch clock = Stopwatch.StartNew();
        private readonly int limit;
        private long sequence, written, dropped;
        private volatile bool stopping;
        private volatile string error;
        internal readonly string Path;
        internal long Written => Interlocked.Read(ref written);
        internal long Dropped => Interlocked.Read(ref dropped);
        internal string Error => error;
        internal double Milliseconds => clock.Elapsed.TotalMilliseconds;
        internal CombatTraceSink(string path, int capacity = 32768, int eventLimit = 500000)
        {
            Path = path; limit = eventLimit;
            Directory.CreateDirectory(System.IO.Path.GetDirectoryName(path));
            // Fail before starting the observer if the destination cannot be opened.
            using (File.Open(path, FileMode.CreateNew, FileAccess.Write, FileShare.Read)) { }
            pending = new BlockingCollection<string>(capacity);
            worker = new Thread(Write) { IsBackground = true, Name = "Combat audio diagnostic writer" };
            worker.Start();
        }
        internal long Record(string kind, params object[] fields)
        {
            long id = Interlocked.Increment(ref sequence);
            if (stopping || error != null || id > limit) { Interlocked.Increment(ref dropped); return id; }
            string line = Json(id, Milliseconds, kind, fields);
            if (!pending.TryAdd(line)) Interlocked.Increment(ref dropped);
            return id;
        }
        internal static string Json(long sequence, double milliseconds, string kind, params object[] fields)
        {
            if (fields.Length % 2 != 0) throw new ArgumentException("Trace fields must be key/value pairs.");
            var b = new StringBuilder("{\"seq\":").Append(sequence).Append(",\"ms\":");
            Value(b, milliseconds); b.Append(",\"kind\":"); Value(b, kind);
            for (int i = 0; i < fields.Length; i += 2)
            { b.Append(','); Value(b, (string)fields[i]); b.Append(':'); Value(b, fields[i + 1]); }
            return b.Append('}').ToString();
        }
        private static void Value(StringBuilder b, object value)
        {
            if (value == null) { b.Append("null"); return; }
            if (value is bool flag) { b.Append(flag ? "true" : "false"); return; }
            if (value is string text)
            {
                b.Append('"');
                foreach (char c in text)
                {
                    if (c == '"' || c == '\\') b.Append('\\').Append(c);
                    else if (c < 32) b.Append("\\u").Append(((int)c).ToString("x4", CultureInfo.InvariantCulture));
                    else b.Append(c);
                }
                b.Append('"'); return;
            }
            if (value is double d && (double.IsNaN(d) || double.IsInfinity(d)) ||
                value is float f && (float.IsNaN(f) || float.IsInfinity(f))) { b.Append("null"); return; }
            b.Append(Convert.ToString(value, CultureInfo.InvariantCulture));
        }
        private void Write()
        {
            try
            {
                using (var stream = new FileStream(Path, FileMode.Append, FileAccess.Write, FileShare.Read, 65536))
                using (var writer = new StreamWriter(stream, new UTF8Encoding(false), 65536))
                {
                    var flush = Stopwatch.StartNew();
                    while (!stopping || pending.Count > 0)
                    {
                        if (pending.TryTake(out string line, 250)) { writer.WriteLine(line); Interlocked.Increment(ref written); }
                        if (flush.ElapsedMilliseconds >= 1000) { writer.Flush(); flush.Restart(); }
                    }
                    writer.WriteLine(Json(Interlocked.Read(ref sequence) + 1, Milliseconds, "trace_end",
                        "written", Written, "dropped", Dropped, "eventLimit", limit));
                }
            }
            catch (Exception ex) { error = ex.GetType().Name + ": " + ex.Message; }
        }
        public void Dispose() { stopping = true; worker.Join(2000); }
    }
}
