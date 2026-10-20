// runtime/selftest/src/LogCapture.cs
//
// PURPOSE: Every BepInEx log event of the run, as the self-test sees it:
//   - an ILogListener installed in the plugin's Awake counts Info/Warning/Error/... per source for EVERY
//     source and keeps every line of a Byzantine/companion source (with UTC, a Stopwatch stamp and the
//     placement window it fell in) for the S1 window analysis and captured-log.txt;
//   - lines logged before the listener existed (the preloader and the plugins that sort before this one:
//     UU-ImGUI, the Script Extender, byzantine.abiguard, byzantine.sdk) are read from BepInEx\LogOutput.log on
//     disk (shared read), which is complete since the launch (AppendLog=false); Unity Log lines of that early
//     phase are not on disk (WriteUnityLog=false) and are covered by the runner's unity.log scan.
//   The Script Extender routes Console.WriteLine into the source "Console": the Units plugin's
//   "startup-art|stage=..." notices arrive there, so "Console" counts as a companion source.
//   Cross-source lines (review 2026-10-12): BepInEx itself ("Error loading [Byzantine units ...]"), the Unity
//   log ("Unity Log": an exception thrown in a Byzantine Awake/Update/hook, with its stack; BepInEx.cfg has
//   WriteUnityLog=false, so these are NEVER in LogOutput.log and only a listener sees them) and the Script
//   Extender ("SHCDE-SE": a subscriber exception) are kept too when they are a Warning/Error/Fatal whose text
//   names a Byzantine assembly, namespace, plugin or folder (ByzantineText). They are marked Cross.
//
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using BepInEx;
using BepInEx.Logging;

namespace ByzantineSelfTest
{
    internal sealed class CapturedLine
    {
        public long Seq;
        public string Utc;
        public long StopwatchTicks;
        public int Window;
        public string Source;
        public string Level;
        public string Text;
        public bool Cross;    // a BepInEx / Unity Log / SHCDE-SE line that names a Byzantine plugin
    }

    /// <summary>A startup milestone (GitHub #60): a BepInEx "Loading [..]" line, "Chainloader startup complete" or the SE
    /// frontend link, timed by the capture's own clock.</summary>
    internal sealed class StartupMark
    {
        public string Utc;
        public long StopwatchTicks;
        public string Text;
    }

    internal sealed class LogCapture : ILogListener
    {
        private static readonly Regex CompanionName = new Regex(
            "Byzantin|Border Rider|Mounted melee|Vanguard|Hoplite|Icon Bearer|Static building preview|Hospitaller|Landscape|^Console$",
            RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

        /// <summary>Text naming a Byzantine/companion assembly, namespace, plugin name or folder.</summary>
        internal static readonly Regex ByzantineText = new Regex(
            "Byzantin|StrongholdStaticPreview|Static building preview|HospitallerTest|Hospitaller editor|Landscape|Border Rider|BorderRider|Mounted melee|MountedHybrid|Icon Bearer|IconBearer|Vanguard|Hoplite",
            RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

        /// <summary>Sources whose Byzantine-naming warnings and errors are kept (they are not companion sources).</summary>
        internal static readonly string[] CrossSources = { "BepInEx", "Unity Log", "SHCDE-SE" };

        internal static bool IsCrossSource(string source) => Array.IndexOf(CrossSources, source) >= 0;

        /// <summary>
        /// The Script Extender's asset-mod scanner reports every plugin folder without an info.json as an Error
        /// ("[GameAssetModManager] [TryReadCandidate] Mod has no info.json. Expected one in: [...]"; SHCDESE 2.14.1).
        /// It does not refuse or affect the BepInEx plugin in that folder (the plugin still logs "Loading [..]"),
        /// so the census reports it as a packaging NOTE, never as a plugin error.
        /// </summary>
        internal static bool IsSeAssetModNote(string source, string text) =>
            source == "SHCDE-SE" && text != null && text.IndexOf("[GameAssetModManager] [TryReadCandidate] Mod has no info.json", StringComparison.Ordinal) >= 0;

        private static readonly Regex DiskLine = new Regex(@"^\[(?<lvl>[A-Za-z]+)\s*:\s*(?<src>[^\]]*?)\s*\]\s?(?<msg>.*)$", RegexOptions.CultureInvariant);

        internal static LogCapture Instance;
        internal static readonly Stopwatch Clock = Stopwatch.StartNew();

        /// <summary>The S1 placement window (index) in progress, -1 outside the placements.</summary>
        internal static volatile int Window = -1;

        private readonly object _sync = new object();
        private readonly string _ownSource;
        internal readonly GraphicsStartupProgress GraphicsStartup;
        internal readonly RolloverFieldWitness RolloverWitness;
        private readonly HashSet<string> _companions = new HashSet<string>(StringComparer.Ordinal);
        private readonly Dictionary<string, int[]> _counts = new Dictionary<string, int[]>(StringComparer.Ordinal);
        private readonly List<CapturedLine> _lines = new List<CapturedLine>(8192);
        private readonly List<StartupMark> _startup = new List<StartupMark>();
        private bool _menuLinked;
        internal const int MaxStartupMarks = 256;
        internal const string MenuLinkText = "ViewModel Linked [SEMainMenuContainer]";
        private long _seq;
        private bool _capped;
        internal const int MaxLines = 200000;

        private LogCapture(string ownSource, bool graphicsStartup)
        {
            _ownSource = ownSource;
            if (graphicsStartup) GraphicsStartup = new GraphicsStartupProgress(Clock.Elapsed.TotalSeconds);
            if (graphicsStartup) RolloverWitness = new RolloverFieldWitness();
        }

        internal static LogCapture Install(string ownSource, bool graphicsStartup = false)
        {
            if (Instance != null) return Instance;
            Instance = new LogCapture(ownSource, graphicsStartup);
            Logger.Listeners.Add(Instance);
            Instance.RolloverWitness?.SubscribeG0();
            return Instance;
        }

        /// <summary>Adds plugin names known to be Byzantine or companions (from the census) to the source set.</summary>
        internal void AddCompanionSource(string name)
        {
            if (string.IsNullOrEmpty(name)) return;
            lock (_sync) _companions.Add(name);
        }

        internal bool IsCompanion(string source)
        {
            if (string.IsNullOrEmpty(source)) return false;
            if (string.Equals(source, _ownSource, StringComparison.Ordinal)) return false;
            lock (_sync)
                if (_companions.Contains(source)) return true;
            return CompanionName.IsMatch(source);
        }

        public void LogEvent(object sender, LogEventArgs eventArgs)
        {
            try
            {
                string source = eventArgs?.Source?.SourceName ?? "?";
                string level = LevelName(eventArgs?.Level ?? LogLevel.None);
                if (GraphicsStartup != null && source == "UU-ImGUI API")
                    GraphicsStartup.ObserveLog(source, level, Convert.ToString(eventArgs.Data) ?? "",
                        SelfTestDriver.FrameNumber, Clock.Elapsed.TotalSeconds);
                lock (_sync)
                {
                    if (!_counts.TryGetValue(source, out int[] c)) _counts[source] = c = new int[6];
                    c[LevelIndex(level)]++;
                }
                if (source == "BepInEx" || source == "SHCDE-SE") Milestone(source, eventArgs);
                bool cross = false;
                string text = null;
                if (!IsCompanion(source))
                {
                    if (!IsCrossSource(source) || (level != "Warning" && level != "Error" && level != "Fatal")) return;
                    text = Convert.ToString(eventArgs.Data) ?? "";
                    RolloverWitness?.ObserveBepInExLog(source, level, text, SelfTestDriver.FrameNumber,
                        DateTime.UtcNow.Ticks, Clock.ElapsedTicks, System.Threading.Thread.CurrentThread.ManagedThreadId);
                    if (!ByzantineText.IsMatch(text) || IsSeAssetModNote(source, text)) return;
                    cross = true;
                }
                var line = new CapturedLine
                {
                    Utc = Evidence.Utc(),
                    StopwatchTicks = Clock.ElapsedTicks,
                    Window = Window,
                    Source = source,
                    Level = level,
                    Text = text ?? Convert.ToString(eventArgs.Data) ?? "",
                    Cross = cross,
                };
                lock (_sync)
                {
                    line.Seq = ++_seq;
                    if (_lines.Count < MaxLines) _lines.Add(line);
                    else _capped = true;
                }
            }
            catch
            {
                // A listener must never throw into BepInEx's logger.
            }
        }

        /// <summary>Keeps the plugin-load and frontend-link lines (not companion lines, so no verdict sees them).</summary>
        private void Milestone(string source, LogEventArgs eventArgs)
        {
            string text = Convert.ToString(eventArgs.Data) ?? "";
            bool keep = source == "BepInEx"
                ? text.StartsWith("Loading [", StringComparison.Ordinal) || text.StartsWith("Chainloader startup complete", StringComparison.Ordinal)
                : text.IndexOf(MenuLinkText, StringComparison.Ordinal) >= 0;
            if (!keep) return;
            lock (_sync)
            {
                if (source != "BepInEx")
                {
                    if (_menuLinked) return;
                    _menuLinked = true;
                    text = MenuLinkText;
                }
                if (_startup.Count < MaxStartupMarks)
                    _startup.Add(new StartupMark { Utc = Evidence.Utc(), StopwatchTicks = Clock.ElapsedTicks, Text = text });
            }
        }

        internal List<StartupMark> StartupMarks()
        {
            lock (_sync) return new List<StartupMark>(_startup);
        }

        public void Dispose() { RolloverWitness?.StopG0(); }

        internal static string LevelName(LogLevel level)
        {
            if ((level & LogLevel.Fatal) != 0) return "Fatal";
            if ((level & LogLevel.Error) != 0) return "Error";
            if ((level & LogLevel.Warning) != 0) return "Warning";
            if ((level & LogLevel.Message) != 0) return "Message";
            if ((level & LogLevel.Info) != 0) return "Info";
            if ((level & LogLevel.Debug) != 0) return "Debug";
            return "None";
        }

        internal static int LevelIndex(string level)
        {
            switch (level)
            {
                case "Fatal": return 0;
                case "Error": return 1;
                case "Warning": return 2;
                case "Message": return 3;
                case "Info": return 4;
                default: return 5;   // Debug / other
            }
        }

        internal Dictionary<string, int[]> CountsSnapshot()
        {
            lock (_sync)
            {
                var copy = new Dictionary<string, int[]>(_counts.Count, StringComparer.Ordinal);
                foreach (var kv in _counts) copy[kv.Key] = (int[])kv.Value.Clone();
                return copy;
            }
        }

        internal List<CapturedLine> Lines(long afterSeq = 0)
        {
            lock (_sync)
            {
                var copy = new List<CapturedLine>();
                foreach (var l in _lines) if (l.Seq > afterSeq) copy.Add(l);
                return copy;
            }
        }

        internal long LastSeq { get { lock (_sync) return _seq; } }
        internal bool MenuLinked { get { lock (_sync) return _menuLinked; } }
        internal bool Capped { get { lock (_sync) return _capped; } }

        internal void WriteCaptured(string path)
        {
            try
            {
                var sb = new StringBuilder();
                foreach (var l in Lines())
                    sb.Append(l.Utc).Append(" w=").Append(l.Window).Append(l.Cross ? " cross" : "").Append(" [").Append(l.Level).Append(':').Append(l.Source).Append("] ").Append(l.Text.Replace("\r", "").Replace("\n", "\n    ")).Append('\n');
                if (Capped) sb.Append("CAPPED: more than ").Append(MaxLines).Append(" companion lines; later lines were counted but not kept\n");
                File.WriteAllText(path, sb.ToString(), new UTF8Encoding(false));
            }
            catch { }
        }

        // ------------------------------------------------------------------ BepInEx\LogOutput.log on disk

        internal sealed class DiskEntry
        {
            public int LineNumber;
            public string Level;
            public string Source;
            public string Text;
        }

        /// <summary>Every entry of LogOutput.log so far (continuation lines appended to their entry).</summary>
        internal static List<DiskEntry> ReadDiskLog(out string error)
        {
            error = null;
            var entries = new List<DiskEntry>(8192);
            try
            {
                string path = Path.Combine(Paths.BepInExRootPath, "LogOutput.log");
                using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                using (var reader = new StreamReader(stream))
                {
                    string raw;
                    int n = 0;
                    DiskEntry last = null;
                    while ((raw = reader.ReadLine()) != null)
                    {
                        n++;
                        Match m = DiskLine.Match(raw);
                        if (m.Success)
                        {
                            last = new DiskEntry { LineNumber = n, Level = m.Groups["lvl"].Value, Source = m.Groups["src"].Value, Text = m.Groups["msg"].Value };
                            entries.Add(last);
                        }
                        else if (last != null && last.Text.Length < 16384)
                        {
                            last.Text += "\n" + raw;
                        }
                    }
                }
            }
            catch (Exception ex) { error = ex.GetType().Name + ": " + ex.Message; }
            return entries;
        }
    }
}
