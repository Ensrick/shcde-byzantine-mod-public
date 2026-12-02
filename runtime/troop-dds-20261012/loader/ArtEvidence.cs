using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using BepInEx;
using BepInEx.Bootstrap;
using BepInEx.Configuration;
using BepInEx.Logging;
using ByzantineStartupHash;

namespace ByzantineTroopDds
{
    internal sealed class ArtEvidenceStatistics
    {
        public long Started, Completed, Failed, Slow, Emitted, Suppressed, SampleStops;
        public long Unbound, IdentityFailures, TickUnknown, SinkFailures, RecursiveDrops, ClockFailures, ConfigFailures, RecordDrops, TextTruncations, DetailFailures;
        public long PendingBindings, IdentityReads, PreinitTicks, PreinitOperations;
        public bool Bound, IdentityKnown, TickContextReady, Library;
    }

    internal interface IArtClock
    {
        long Timestamp { get; }
        long Frequency { get; }
        DateTime Utc { get; }
    }

    internal sealed class RuntimeArtClock : IArtClock
    {
        public long Timestamp { get { return Stopwatch.GetTimestamp(); } }
        public long Frequency { get { return Stopwatch.Frequency; } }
        public DateTime Utc { get { return DateTime.UtcNow; } }
    }

    // This helper owns scalar diagnostics only. It never owns an atlas buffer,
    // texture/page/frame, Unity callback, worker, native hook or simulated tick.
    internal static class ArtEvidence
    {
        private static readonly object bindingGate = new object();
        private static readonly IArtClock runtimeClock = new RuntimeArtClock();
        private static ArtEvidenceSession session;
        private static ArtOwnerIdentity ownerIdentity;
        private static long started, completed, failed, slow, emitted, suppressed, sampleStops;
        private static long unbound, identityFailures, tickUnknown, sinkFailures, recursiveDrops, clockFailures, configFailures, recordDrops, textTruncations, detailFailures;
        private static long pendingBindings, identityReads, preinitTicks, preinitOperations;
        [ThreadStatic] private static ArtOperation current;
        [ThreadStatic] private static bool emitting;
        [ThreadStatic] private static bool capturing;

        // True means an allocated original art context was observed. It never
        // claims initialization/subscriber success. False binds only identity.
        public static bool Bootstrap(bool originalArtContextReady)
        { return BootstrapCore(null, originalArtContextReady); }

        // BaseUnityPlugin.Info/Config already exist before derived Awake, while
        // Chainloader may not assign Info.Instance until AddComponent returns.
        // The existing art caller supplies its public owner context explicitly.
        public static bool BootstrapOwner(BaseUnityPlugin owner, bool provenReadyContext)
        {
            if (ReferenceEquals(owner, null)) { Interlocked.Increment(ref identityFailures); return false; }
            return BootstrapCore(owner, provenReadyContext);
        }

        private static bool BootstrapCore(BaseUnityPlugin explicitOwner, bool provenReadyContext)
        {
            lock (bindingGate)
            {
                if (ownerIdentity == null) ownerIdentity = ReadOwnerIdentity();
                if (session != null)
                {
                    if (!ReferenceEquals(explicitOwner, null))
                    {
                        try { ValidateOwner(explicitOwner, ownerIdentity); }
                        catch (Exception) { Interlocked.Increment(ref identityFailures); return false; }
                    }
                    bool wasReady = session.TickContextReady;
                    if (provenReadyContext && session.IdentityKnown && session.Sink != null && !wasReady)
                        BindTick(session, true);
                    if (!wasReady && session.TickContextReady)
                        Emit(session, "summary", false, "event", "art-tick-ready", "tick_context_ready", true,
                            "frame_observed", false, "pixels_observed", false);
                    return session.IdentityKnown && session.Sink != null && session.TickContextReady;
                }
                var identity = ownerIdentity;
                ManualLogSource log = null;
                string plugin = identity.Name;
                ConfigEntry<string> mode = null;
                bool identityKnown = false;
                try
                {
                    if (!identity.Known) return false;
                    if (!identity.Library)
                    {
                        BaseUnityPlugin instance = explicitOwner;
                        if (ReferenceEquals(instance, null))
                        {
                            foreach (PluginInfo info in Chainloader.PluginInfos.Values)
                                if (!ReferenceEquals(info.Instance, null) && info.Instance.GetType().Assembly == identity.Assembly)
                                {
                                    if (!ReferenceEquals(instance, null)) throw new InvalidDataException("Art owner plugin registry is ambiguous.");
                                    instance = info.Instance;
                                }
                            // Expected AddComponent/Awake ordering is pending,
                            // not a permanently memoized identity failure.
                            if (ReferenceEquals(instance, null)) { Interlocked.Increment(ref pendingBindings); return false; }
                        }
                        PluginInfo found = ValidateOwner(instance, identity);
                        plugin = found.Metadata.GUID;
                        log = FindOwnSource(found.Metadata.Name);
                        mode = BindMode(instance.Config);
                    }
                    else
                    {
                        if (!ReferenceEquals(explicitOwner, null)) throw new InvalidDataException("Library art cannot acquire a consumer plugin identity.");
                        // An explicitly approved library channel, not another
                        // plugin's logger or a fallback duplicate source.
                        foreach (ILogSource source in Logger.Sources)
                            if (source.SourceName == identity.Name)
                                throw new InvalidDataException("Library art source name is already owned.");
                        log = Logger.CreateLogSource(identity.Name);
                    }
                    identityKnown = true;
                }
                catch (Exception)
                {
                    Interlocked.Increment(ref identityFailures);
                    // A partly found own source may report the incomplete identity.
                    // Failure never creates a replacement plugin log source.
                }
                session = new ArtEvidenceSession(plugin, identity.Version, identity.Digest, identity.Library, identityKnown,
                    log == null ? (Action<string, bool>)null : (line, warning) => {
                        if (warning) log.LogWarning(line); else log.LogInfo(line);
                    }, runtimeClock, mode == null ? (Func<string>)(() => "PerUnit") : (() => mode.Value));
                BindTick(session, provenReadyContext && identityKnown && log != null);
                Emit(session, "summary", !identityKnown, "event", "art-bootstrap", "tick_context_ready", session.TickContextReady,
                    "identity_phase", "art-bootstrap", "frame_observed", false, "pixels_observed", false);
                return identityKnown && session.Sink != null && session.TickContextReady;
            }
        }

        private static ArtOwnerIdentity ReadOwnerIdentity()
        {
            Interlocked.Increment(ref identityReads);
            Assembly assembly = typeof(DdsTexture).Assembly;
            string name = assembly.GetName().Name, version = "unknown", digest = "unknown";
            bool known = false;
            try
            {
                object[] attributes = assembly.GetCustomAttributes(typeof(AssemblyInformationalVersionAttribute), false);
                if (attributes.Length != 1) throw new InvalidDataException("Art owner InformationalVersion must be unique.");
                version = ((AssemblyInformationalVersionAttribute)attributes[0]).InformationalVersion;
                if (string.IsNullOrEmpty(version)) throw new InvalidDataException("Art owner InformationalVersion is empty.");
                using (SHA256 sha = FastHash.Create())
                using (var stream = new FileStream(assembly.Location, FileMode.Open, FileAccess.Read, FileShare.Read))
                    digest = BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
                known = true;
            }
            catch (Exception) { Interlocked.Increment(ref identityFailures); }
            return new ArtOwnerIdentity(assembly, name, version, digest, known);
        }

        private static PluginInfo ValidateOwner(BaseUnityPlugin owner, ArtOwnerIdentity identity)
        {
            if (identity.Library || owner.GetType().Assembly != identity.Assembly)
                throw new InvalidDataException("Art owner runtime assembly differs.");
            PluginInfo info = owner.Info, registered;
            if (info == null || info.Metadata == null || string.IsNullOrEmpty(info.Metadata.GUID) || string.IsNullOrEmpty(info.Metadata.Name) ||
                !Chainloader.PluginInfos.TryGetValue(info.Metadata.GUID, out registered) || !ReferenceEquals(info, registered))
                throw new InvalidDataException("Art owner public Info is not the unique registered record.");
            if (string.IsNullOrEmpty(info.Location) || !string.Equals(Path.GetFullPath(info.Location), Path.GetFullPath(identity.Assembly.Location), StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Art owner registered location differs from runtime assembly.");
            if (!ReferenceEquals(info.Instance, null) && !ReferenceEquals(info.Instance, owner))
                throw new InvalidDataException("Art owner registered instance differs.");
            foreach (PluginInfo candidate in Chainloader.PluginInfos.Values)
                if (!ReferenceEquals(candidate, info) && !string.IsNullOrEmpty(candidate.Location) &&
                    string.Equals(Path.GetFullPath(candidate.Location), Path.GetFullPath(identity.Assembly.Location), StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("Art owner registered location is ambiguous.");
            return info;
        }

        private static ManualLogSource FindOwnSource(string friendlyName)
        {
            ManualLogSource found = null;
            foreach (ILogSource source in Logger.Sources)
                if (source.SourceName == friendlyName)
                {
                    var candidate = source as ManualLogSource;
                    if (candidate == null || found != null)
                        throw new InvalidDataException("Art owner ManualLogSource is ambiguous.");
                    found = candidate;
                }
            if (found == null) throw new InvalidDataException("Art owner ManualLogSource is missing.");
            return found;
        }

        private static ConfigEntry<string> BindMode(ConfigFile config)
        {
            if (config == null) throw new InvalidDataException("Art owner Config is missing.");
            var definition = new ConfigDefinition("Diagnostics", "StatEvidence");
            ConfigEntryBase existing;
            var entries = (IDictionary<ConfigDefinition, ConfigEntryBase>)config;
            if (entries.TryGetValue(definition, out existing) && existing.SettingType != typeof(string))
            {
                Interlocked.Increment(ref configFailures);
                throw new InvalidDataException("StatEvidence has a different declared type; owner integration required.");
            }
            return config.Bind("Diagnostics", "StatEvidence", "PerUnit",
                "Art evidence: Summary, PerUnit or Trace. Slow operations and faults are always retained.");
        }

        private static void BindTick(ArtEvidenceSession target, bool originalArtContextReady)
        {
            if (!originalArtContextReady) return;
            try
            {
                Func<int> tick; string reason;
                bool known = ArtTimeCapability.TryBind(out tick, out reason);
                target.Tick = known ? tick : null;
                target.TickContextReady = known && tick != null;
                target.TickContextReason = TickReason(reason);
            }
            catch (Exception error) { target.Tick = null; target.TickContextReady = false; target.TickContextReason = TickReason("time-capability-error:" + error.GetType().Name); }
        }

        // Only the reviewed explicit original-art wrappers and DDS factories
        // call this. Generic Begin and metadata/hash/fault scopes never do.
        internal static void ObserveOriginalArtContext()
        {
            if (current != null || capturing || emitting) return;
            lock (bindingGate)
            {
                var owner = session;
                if (owner == null || !owner.IdentityKnown || owner.Sink == null || owner.TickContextReady) return;
                BindTick(owner, true);
                if (owner.TickContextReady)
                    Emit(owner, "summary", false, "event", "art-tick-ready", "tick_context_ready", true,
                        "frame_observed", false, "pixels_observed", false);
            }
        }

        private static string TickReason(string value)
        {
            if (string.IsNullOrEmpty(value)) return "time-contract-unknown";
            return value.Length <= 128 ? value : value.Substring(0, 128);
        }

        public static ArtOperation Begin(string stage, string asset)
        {
            Interlocked.Increment(ref started);
            var operation = new ArtOperation(session, stage, asset, current);
            current = operation;
            return operation;
        }

        internal static void End(ArtOperation operation, bool success, string reason, long bytes, long payloadBytes)
        {
            // Always restore scalar nesting, including a failed child operation.
            if (ReferenceEquals(current, operation))
            {
                current = operation.Parent;
                while (current != null && current.Ended) current = current.Parent;
            }
            else Interlocked.Increment(ref clockFailures);
            Interlocked.Increment(ref completed);
            if (!success) Interlocked.Increment(ref failed);
            double elapsed;
            long endTimestamp;
            int endThreadId;
            bool validClock = operation.Elapsed(out elapsed, out endTimestamp, out endThreadId);
            bool isSlow = validClock && elapsed > 100.0;
            if (isSlow) Interlocked.Increment(ref slow);
            var target = operation.Session;
            if (target == null) { Interlocked.Increment(ref unbound); return; }
            var record = new ArtRecordedOperation(operation.Stage, operation.Asset, operation.Id,
                operation.Parent == null ? 0 : operation.Parent.Id, success, reason, bytes, payloadBytes, elapsed, validClock, isSlow, operation.Stamp,
                operation.ClockDomain, operation.StartTimestamp, endTimestamp, operation.Frequency, operation.StartThreadId, endThreadId);
            // Deferred scalar records ensure a enclosing realization timer does
            // not include phase log writes. No art resources enter this list.
            if (operation.Parent != null && !operation.Parent.Ended && ReferenceEquals(operation.Parent.Session, target))
            {
                foreach (ArtRecordedOperation child in operation.Pending) operation.Parent.Add(child);
                operation.Parent.Add(record);
                operation.Pending.Clear();
                return;
            }
            foreach (ArtRecordedOperation child in operation.Pending) Dispatch(target, child);
            operation.Pending.Clear();
            Dispatch(target, record);
        }

        private static void Dispatch(ArtEvidenceSession target, ArtRecordedOperation record)
        {
            string mode;
            try { mode = target.Mode(); }
            catch (Exception) { mode = "unknown"; }
            if (mode != "Summary" && mode != "PerUnit" && mode != "Trace")
            {
                Interlocked.Increment(ref configFailures);
                Emit(target, "fault", true, "event", "art-config", "state", "faulted", "mode", mode);
            }
            else if (record.Success && record.ValidClock && !record.Slow && record.Stage != "realization" && mode == "Summary" && record.Stamp.Phase == "ready" &&
                     record.Stamp.Tick != "unknown" && record.Stamp.Utc != "unknown")
            {
                Interlocked.Increment(ref suppressed);
                if (Interlocked.Exchange(ref target.SampleStop, 1) == 0)
                {
                    Interlocked.Increment(ref sampleStops);
                    Emit(target, "summary", false, "event", "art-sample-stop", "sample_limit", 0,
                        "suppressed", Interlocked.Read(ref suppressed), "slow_retained", true, "faults_retained", true,
                        "frame_observed", false, "pixels_observed", false);
                }
                return;
            }
            EmitAt(target, record.Stamp, record.Success && record.ValidClock ? "counter" : "fault", !record.Success || !record.ValidClock || record.Slow,
                "event", record.Stage == "realization" ? "art-realization" : "art-phase",
                "stage", record.Stage, "asset", record.Asset, "operation_id", record.Id,
                "parent_id", record.ParentId,
                "result", record.Success ? (record.Stage == "realization" ? "ready" : "ok") : "failed",
                "elapsed_ms", record.ValidClock ? record.Elapsed.ToString("R", CultureInfo.InvariantCulture) : "unknown",
                "clock_valid", record.ValidClock, "slow", record.Slow, "bytes", record.Bytes, "payload_bytes", record.PayloadBytes,
                "clock_domain", record.ClockDomain, "clock_frequency", record.Frequency,
                "start_timestamp", record.StartTimestamp, "end_timestamp", record.EndTimestamp,
                "start_thread_id", record.StartThreadId, "end_thread_id", record.EndThreadId,
                "reason", record.Reason, "frame_observed", false, "pixels_observed", false);
        }

        internal static void ClockFault() { Interlocked.Increment(ref clockFailures); }
        internal static void DropRecord() { Interlocked.Increment(ref recordDrops); }
        internal static void DetailFault() { Interlocked.Increment(ref detailFailures); }
        internal static string Bound(string value,int limit)
        {
            if(value==null || value.Length<=limit)return value;
            Interlocked.Increment(ref textTruncations);
            return value.Substring(0,limit)+"[truncated]";
        }
        internal static IArtClock Clock(ArtEvidenceSession owner) { return owner == null ? runtimeClock : owner.Clock; }

        internal static ArtStamp Capture(ArtEvidenceSession owner, bool operation)
        {
            string phase = owner == null ? "unbound" : (owner.TickContextReady ? "ready" : "preinit");
            if (capturing)
            {
                Interlocked.Increment(ref recursiveDrops);
                Interlocked.Increment(ref tickUnknown);
                return new ArtStamp(phase, "unknown", "unknown", "time-capture-recursion");
            }
            capturing = true;
            try
            {
                string tick = "unknown", utc, reason = owner == null ? "time-owner-unbound" : owner.TickContextReason;
                if (owner != null)
                {
                    if (phase == "ready" && owner.Tick != null)
                    {
                        try { tick = owner.Tick().ToString(CultureInfo.InvariantCulture); }
                        catch (Exception error) { Interlocked.Increment(ref tickUnknown); reason = TickReason("tick-capture-error:" + error.GetType().Name); }
                    }
                    else
                    {
                        Interlocked.Increment(ref tickUnknown);
                        if (phase == "preinit") Interlocked.Increment(ref preinitTicks);
                    }
                    if (operation && phase == "preinit") Interlocked.Increment(ref preinitOperations);
                }
                try { utc = Clock(owner).Utc.ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ss.fffffffZ", CultureInfo.InvariantCulture); }
                catch (Exception) { utc = "unknown"; Interlocked.Increment(ref clockFailures); }
                return new ArtStamp(phase, tick, utc, TickReason(reason));
            }
            finally { capturing = false; }
        }

        private static void Emit(ArtEvidenceSession owner, string kind, bool warning, params object[] fields)
        {
            if (owner.Sink == null) { Interlocked.Increment(ref unbound); return; }
            if (emitting || capturing) { Interlocked.Increment(ref recursiveDrops); return; }
            EmitAt(owner, Capture(owner, false), kind, warning, fields);
        }

        private static void EmitAt(ArtEvidenceSession owner, ArtStamp stamp, string kind, bool warning, params object[] fields)
        {
            if (owner.Sink == null) { Interlocked.Increment(ref unbound); return; }
            if (emitting) { Interlocked.Increment(ref recursiveDrops); return; }
            emitting = true;
            try
            {
                var line = new StringBuilder(512).Append("BZSTAT schema=1 kind=").Append(kind)
                    .Append(" plugin=").Append(Quote(owner.Plugin)).Append(" ver=").Append(Quote(owner.Version))
                    .Append(" sha256=").Append(owner.Digest).Append(" tick=").Append(stamp.Tick).Append(" utc=").Append(stamp.Utc)
                    .Append(" phase=").Append(stamp.Phase)
                    .Append(" tick_capability=").Append(Quote(stamp.Phase == "ready" ? ArtTimeCapability.Capability : "unknown"))
                    .Append(" subscriber_completion_verified=0")
                    .Append(" tick_context_reason=").Append(Quote(stamp.TickReason))
                    .Append(" owner_kind=").Append(owner.Library ? "library" : "plugin")
                    .Append(" identity_known=").Append(owner.IdentityKnown ? "1" : "0");
                for (int index = 0; index < fields.Length; index += 2)
                    line.Append(' ').Append(fields[index]).Append('=').Append(Quote(Format(fields[index + 1])));
                owner.Sink(line.ToString(), warning || !owner.IdentityKnown || stamp.Tick == "unknown" || stamp.Utc == "unknown");
                Interlocked.Increment(ref emitted);
            }
            catch (Exception) { Interlocked.Increment(ref sinkFailures); }
            finally { emitting = false; }
        }

        public static void Summary(string context)
        {
            var owner = session;
            if (owner == null) { Interlocked.Increment(ref unbound); return; }
            if (owner.Sink == null) { Interlocked.Increment(ref unbound); return; }
            if (emitting || capturing) { Interlocked.Increment(ref recursiveDrops); return; }
            // This summary's capture can be the first unavailable tick. Count
            // it before computing fault/full coverage, and never recapture it.
            ArtStamp stamp = Capture(owner, false);
            var value = GetStatistics();
            bool fault = value.IdentityFailures != 0 || value.TickUnknown != value.PreinitTicks || value.SinkFailures != 0 ||
                value.RecursiveDrops != 0 || value.ClockFailures != 0 || value.ConfigFailures != 0 || value.Unbound != 0 ||
                value.RecordDrops != 0 || value.TextTruncations != 0 || value.DetailFailures != 0;
            EmitAt(owner, stamp, "summary", fault, "event", "art-summary", "context", context,
                "state", fault ? "faulted" : (value.PreinitTicks != 0 ? "partial-preinit" : "observed"), "started", value.Started, "completed", value.Completed,
                "failed", value.Failed, "slow", value.Slow, "emitted", value.Emitted,
                "suppressed", value.Suppressed, "sample_stops", value.SampleStops,
                "unbound", value.Unbound, "identity_failures", value.IdentityFailures,
                "tick_unknown", value.TickUnknown, "sink_failures", value.SinkFailures,
                "recursive_drops", value.RecursiveDrops, "clock_failures", value.ClockFailures,
                "config_failures", value.ConfigFailures, "record_drops", value.RecordDrops,
                "text_truncations", value.TextTruncations, "detail_failures", value.DetailFailures,
                "pending_bindings", value.PendingBindings, "identity_reads", value.IdentityReads,
                "preinit_ticks", value.PreinitTicks, "preinit_operations", value.PreinitOperations,
                "full_art_tick_coverage", !fault && value.PreinitTicks == 0,
                "frame_observed", false, "pixels_observed", false);
        }

        public static ArtEvidenceStatistics GetStatistics()
        {
            var owner = session;
            return new ArtEvidenceStatistics {
                Started=Interlocked.Read(ref started), Completed=Interlocked.Read(ref completed),
                Failed=Interlocked.Read(ref failed), Slow=Interlocked.Read(ref slow), Emitted=Interlocked.Read(ref emitted),
                Suppressed=Interlocked.Read(ref suppressed), SampleStops=Interlocked.Read(ref sampleStops),
                Unbound=Interlocked.Read(ref unbound), IdentityFailures=Interlocked.Read(ref identityFailures),
                TickUnknown=Interlocked.Read(ref tickUnknown), SinkFailures=Interlocked.Read(ref sinkFailures),
                RecursiveDrops=Interlocked.Read(ref recursiveDrops), ClockFailures=Interlocked.Read(ref clockFailures),
                ConfigFailures=Interlocked.Read(ref configFailures), RecordDrops=Interlocked.Read(ref recordDrops),
                TextTruncations=Interlocked.Read(ref textTruncations), DetailFailures=Interlocked.Read(ref detailFailures), Bound=owner != null && owner.Sink != null,
                PendingBindings=Interlocked.Read(ref pendingBindings), IdentityReads=Interlocked.Read(ref identityReads),
                PreinitTicks=Interlocked.Read(ref preinitTicks), PreinitOperations=Interlocked.Read(ref preinitOperations),
                IdentityKnown=owner != null && owner.IdentityKnown, TickContextReady=owner != null && owner.TickContextReady,
                Library=owner != null && owner.Library
            };
        }

        internal static string Format(object value)
        {
            if (value == null) return "-";
            if (value is bool) return (bool)value ? "1" : "0";
            var formattable = value as IFormattable;
            return formattable == null ? value.ToString() : formattable.ToString(null, CultureInfo.InvariantCulture);
        }

        internal static string Quote(string value)
        {
            if (string.IsNullOrEmpty(value)) return "\"\"";
            bool plain = true;
            foreach (char c in value)
                if (char.IsWhiteSpace(c) || c == '"' || c == '=' || c == '\\' || char.IsControl(c)) { plain = false; break; }
            if (plain) return value;
            var text = new StringBuilder(value.Length + 8).Append('"');
            foreach (char c in value)
            {
                if (c == '"' || c == '\\') text.Append('\\').Append(c);
                else if (c == '\n') text.Append("\\n");
                else if (c == '\r') text.Append("\\r");
                else if (c == '\t') text.Append("\\t");
                else if (char.IsControl(c)) text.Append("\\u").Append(((int)c).ToString("x4", CultureInfo.InvariantCulture));
                else text.Append(c);
            }
            return text.Append('"').ToString();
        }

#if ART_EVIDENCE_CHECKS
        internal static void SetChecksSession(ArtEvidenceSession value)
        {
            session=value; ownerIdentity=null; current=null; emitting=capturing=false;
            started=completed=failed=slow=emitted=suppressed=sampleStops=0;
            unbound=identityFailures=tickUnknown=sinkFailures=recursiveDrops=clockFailures=configFailures=recordDrops=textTruncations=detailFailures=0;
            pendingBindings=identityReads=preinitTicks=preinitOperations=0;
        }
#endif
    }

    internal sealed class ArtOwnerIdentity
    {
        internal readonly Assembly Assembly;
        internal readonly string Name, Version, Digest;
        internal readonly bool Library, Known;
        internal ArtOwnerIdentity(Assembly assembly,string name,string version,string digest,bool known)
        { Assembly=assembly;Name=name;Version=version;Digest=digest;Known=known;Library=name=="ByzantineTeamHeraldry"; }
    }

    internal sealed class ArtStamp
    {
        internal readonly string Phase, Tick, Utc, TickReason;
        internal ArtStamp(string phase,string tick,string utc,string reason) { Phase=phase;Tick=tick;Utc=utc;TickReason=reason; }
    }

    internal sealed class ArtEvidenceSession
    {
        internal readonly string Plugin, Version, Digest;
        internal readonly bool Library, IdentityKnown;
        internal readonly Action<string, bool> Sink;
        internal readonly IArtClock Clock;
        internal readonly Func<string> Mode;
        internal Func<int> Tick;
        internal bool TickContextReady;
        internal string TickContextReason = "original-art-context-unobserved";
        internal int SampleStop;
        internal ArtEvidenceSession(string plugin, string version, string digest, bool library, bool identityKnown,
            Action<string, bool> sink, IArtClock clock, Func<string> mode)
        { Plugin=plugin;Version=version;Digest=digest;Library=library;IdentityKnown=identityKnown;Sink=sink;Clock=clock;Mode=mode; }
    }

    internal sealed class ArtRecordedOperation
    {
        internal readonly string Stage,Asset,Reason;
        internal readonly long Id,ParentId,Bytes,PayloadBytes;
        internal readonly double Elapsed;
        internal readonly bool Success,ValidClock,Slow;
        internal readonly ArtStamp Stamp;
        internal readonly string ClockDomain;
        internal readonly long StartTimestamp,EndTimestamp,Frequency;
        internal readonly int StartThreadId,EndThreadId;
        internal ArtRecordedOperation(string stage,string asset,long id,long parentId,bool success,string reason,
            long bytes,long payload,double elapsed,bool valid,bool slow,ArtStamp stamp,
            string clockDomain,long startTimestamp,long endTimestamp,long frequency,int startThreadId,int endThreadId)
        { Stage=stage;Asset=asset;Id=id;ParentId=parentId;Success=success;Reason=reason;Bytes=bytes;PayloadBytes=payload;Elapsed=elapsed;ValidClock=valid;Slow=slow;Stamp=stamp;
          ClockDomain=clockDomain;StartTimestamp=startTimestamp;EndTimestamp=endTimestamp;Frequency=frequency;StartThreadId=startThreadId;EndThreadId=endThreadId; }
    }

    internal sealed class ArtOperation : IDisposable
    {
        private static long serial;
        internal readonly ArtEvidenceSession Session;
        internal readonly ArtOperation Parent;
        internal readonly string Stage, Asset;
        internal readonly long Id;
        internal readonly ArtStamp Stamp;
        internal readonly List<ArtRecordedOperation> Pending=new List<ArtRecordedOperation>();
        private readonly IArtClock clock;
        private readonly long start, frequency;
        private readonly bool clockStarted;
        internal readonly string ClockDomain;
        internal readonly int StartThreadId;
        internal long StartTimestamp { get { return start; } }
        internal long Frequency { get { return frequency; } }
        private bool ended;
        internal bool Ended {get{return ended;}}
        private bool stopped,stoppedValid;
        private double stoppedElapsed;
        private long stoppedEndTimestamp;
        private int stoppedEndThreadId;
        internal ArtOperation(ArtEvidenceSession owner, string stage, string asset, ArtOperation parent)
        {
            Session=owner;Stage=ArtEvidence.Bound(stage,64);Asset=ArtEvidence.Bound(asset,4096);Parent=parent;Id=Interlocked.Increment(ref serial);
            clock=ArtEvidence.Clock(owner);
            ClockDomain=clock is RuntimeArtClock ? "stopwatch-gettimestamp" : "custom-IArtClock";
            Stamp=ArtEvidence.Capture(owner,true);
            try { frequency=clock.Frequency;start=clock.Timestamp;StartThreadId=Thread.CurrentThread.ManagedThreadId;clockStarted=frequency>0; }
            catch (Exception) { ArtEvidence.ClockFault(); }
        }
        internal bool Elapsed(out double milliseconds)
        {
            long endTimestamp;
            int endThreadId;
            return Elapsed(out milliseconds, out endTimestamp, out endThreadId);
        }
        // Live reads remain live. Only Stop freezes the first measurement; the
        // same sampled endpoint also describes the elapsed value dispatched later.
        internal bool Elapsed(out double milliseconds, out long endTimestamp, out int endThreadId)
        {
            if(stopped) { milliseconds=stoppedElapsed;endTimestamp=stoppedEndTimestamp;endThreadId=stoppedEndThreadId;return stoppedValid; }
            milliseconds=0;endTimestamp=0;endThreadId=0;
            try
            {
                long end=clock.Timestamp;
                endTimestamp=end;endThreadId=Thread.CurrentThread.ManagedThreadId;
                if (!clockStarted || end<start) { ArtEvidence.ClockFault();return false; }
                milliseconds=(end-start)*1000.0/frequency;
                return !double.IsInfinity(milliseconds) && !double.IsNaN(milliseconds);
            }
            catch (Exception) { ArtEvidence.ClockFault();return false; }
        }
        internal void Add(ArtRecordedOperation record)
        { if(Pending.Count<4096)Pending.Add(record);else ArtEvidence.DropRecord(); }
        // End the measured CPU call before validation/configuration and before
        // any log dispatch, while preserving normal scope disposal.
        public void Stop()
        { if(!stopped) { stoppedValid=Elapsed(out stoppedElapsed, out stoppedEndTimestamp, out stoppedEndThreadId);stopped=true; } }
        public void Complete(long bytes=0, long payloadBytes=0)
        { Finish(true,"-",bytes,payloadBytes); }
        public void Fail(Exception error)
        {
            string reason="unknown";
            try { if(error!=null)reason=error.GetType().Name+": "+error.Message; }
            catch(Exception){ArtEvidence.DetailFault();reason="exception detail unavailable";}
            Finish(false,ArtEvidence.Bound(reason,1024),0,0);
        }
        private void Finish(bool success,string reason,long bytes,long payloadBytes)
        {
            if (ended) return;
            ended=true;
            try { ArtEvidence.End(this,success,reason,bytes,payloadBytes); }
            catch (Exception) { ArtEvidence.ClockFault(); }
        }
        public void Dispose()
        { if(!ended) Finish(false,"operation disposed without completion",0,0); }
    }
}
