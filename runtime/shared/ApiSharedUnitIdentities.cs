using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Reflection;
using System.Threading;

namespace ByzantineSharedIdentity
{
    /// <summary>
    /// U-06 / APIShared #86: publishes this plugin's exact troop tags as APIShared unit identities
    /// (ModApiClient.UnitIdentities, first in APIShared develop d2c9e9f, 0.76.0) so other mods can read them.
    /// Bound by reflection only: the plugin has no compile-time APIShared reference, so with APIShared absent or
    /// without UnitIdentities (0.73.4) <see cref="TryBind"/> returns null and the caller runs its private path
    /// exactly as before. Marks are additive: the plugin's own tags and save data stay authoritative for its art,
    /// stats, voices and saves; a refused or conflicting mark changes nothing in the plugin.
    /// Pure .NET on purpose: tests bind this class against the real APIShared.dll without Unity or the game.
    /// Preview and Units compile independent copies.
    /// </summary>
    internal sealed class ApiSharedUnitIdentities
    {
        internal const string AssemblyName = "APIShared";
        private const BindingFlags PublicStatic = BindingFlags.Public | BindingFlags.Static;
        private const BindingFlags PublicInstance = BindingFlags.Public | BindingFlags.Instance;
        internal const int RefusalDetailLimit = 4;

        private readonly string owner;
        private readonly Action<string> info;
        private readonly KeyValuePair<string, int>[] wanted;
        private readonly Dictionary<string, object> registrations = new Dictionary<string, object>(StringComparer.Ordinal);
        private readonly object gate = new object();
        private MethodInfo forMod, whenReady, tryRegister, tryMark;
        private PropertyInfo identitiesProperty, worldReady;
        private Type readyCallbackType;
        private object identities;
        private long marked, refused, faults;
        private int refusalDetails, started;
        private volatile bool registered;

        internal string Version { get; private set; }
        internal string Diagnostic { get; private set; }
        internal bool Registered => registered;
        internal long Marked => Interlocked.Read(ref marked);
        internal long Refused => Interlocked.Read(ref refused);
        internal long Faults => Interlocked.Read(ref faults);
        internal int VariantCount { get { lock (gate) return registrations.Count; } }

        // APIShared accepts variant registrations only on the initialized Unity startup thread, and WhenReady may call
        // back on whichever thread finished APIShared's initialization. The plugin's Awake (Unity main thread) captures
        // Unity's SynchronizationContext here; the ready callback posts the registration to it.
        private static SynchronizationContext unityThread;

        /// <summary>Call from the plugin's Awake (Unity main thread). Stores Unity's synchronization context only.</summary>
        internal static void CaptureUnityThread() => unityThread = SynchronizationContext.Current;

        private ApiSharedUnitIdentities(string owner, KeyValuePair<string, int>[] wanted, Action<string> info)
        {
            this.owner = owner; this.wanted = wanted; this.info = info;
        }

        /// <summary>The loaded APIShared assembly, or null. Never loads anything itself.</summary>
        internal static Assembly FindLoaded()
        {
            foreach (Assembly assembly in AppDomain.CurrentDomain.GetAssemblies())
                if (string.Equals(assembly.GetName().Name, AssemblyName, StringComparison.Ordinal)) return assembly;
            return null;
        }

        /// <summary>
        /// Resolves every member this route uses; registers nothing. Null (with the reason) when APIShared is not
        /// loaded or has no exact unit identities: the caller then keeps its private tags only.
        /// </summary>
        internal static ApiSharedUnitIdentities TryBind(Assembly apiShared, string ownerGuid,
            IEnumerable<KeyValuePair<string, int>> variants, Action<string> info, out string reason)
        {
            if (string.IsNullOrEmpty(ownerGuid) || variants == null) throw new ArgumentNullException(variants == null ? nameof(variants) : nameof(ownerGuid));
            if (apiShared == null) { reason = "APIShared is not loaded"; return null; }
            var list = new List<KeyValuePair<string, int>>();
            var seen = new HashSet<string>(StringComparer.Ordinal);
            foreach (KeyValuePair<string, int> v in variants)
            {
                if (string.IsNullOrEmpty(v.Key) || !seen.Add(v.Key)) throw new ArgumentException("Variant IDs must be unique and nonempty.", nameof(variants));
                list.Add(v);
            }
            var route = new ApiSharedUnitIdentities(ownerGuid, list.ToArray(), info) { Version = apiShared.GetName().Version?.ToString() };
            try
            {
                if (!route.Bind(apiShared, out reason)) return null;
                return route;
            }
            catch (Exception ex) { reason = "APIShared unit identity binding failed: " + Inner(ex).Message; return null; }
        }

        private bool Bind(Assembly apiShared, out string reason)
        {
            Type api = apiShared.GetType("APIShared.ApiShared", false);
            Type client = apiShared.GetType("APIShared.ModApiClient", false);
            Type identityClient = apiShared.GetType("APIShared.Units.UnitIdentityClient", false);
            Type registration = apiShared.GetType("APIShared.Units.UnitVariantRegistration", false);
            Type readyApi = apiShared.GetType("APIShared.IApiShared", false);
            if (api == null || client == null) { reason = "APIShared " + Version + " has no ApiShared/ModApiClient"; return false; }
            identitiesProperty = client.GetProperty("UnitIdentities", PublicInstance);
            if (identityClient == null || registration == null || identitiesProperty == null)
            { reason = "APIShared " + Version + " has no ModApiClient.UnitIdentities (exact troop identities need APIShared develop d2c9e9f / 0.76.0 or newer)"; return false; }
            var missing = new List<string>();
            forMod = api.GetMethod("ForMod", PublicStatic, null, new[] { typeof(string) }, null);
            if (forMod == null || forMod.ReturnType != client) missing.Add("ApiShared.ForMod(string)");
            if (readyApi != null)
            {
                readyCallbackType = typeof(Action<>).MakeGenericType(readyApi);
                whenReady = api.GetMethod("WhenReady", PublicStatic, null, new[] { readyCallbackType }, null);
            }
            if (whenReady == null) missing.Add("ApiShared.WhenReady(Action<IApiShared>)");
            if (identitiesProperty.PropertyType != identityClient || !identitiesProperty.CanRead) missing.Add("ModApiClient.UnitIdentities");
            tryRegister = identityClient.GetMethod("TryRegisterVariant", PublicInstance, null,
                new[] { typeof(string), typeof(int), registration.MakeByRefType(), typeof(string).MakeByRefType() }, null);
            if (tryRegister == null || tryRegister.ReturnType != typeof(bool)) missing.Add("UnitIdentityClient.TryRegisterVariant(string,int,out UnitVariantRegistration,out string)");
            worldReady = identityClient.GetProperty("IsCurrentWorldReady", PublicInstance);
            if (worldReady == null || worldReady.PropertyType != typeof(bool) || !worldReady.CanRead) missing.Add("UnitIdentityClient.IsCurrentWorldReady");
            tryMark = registration.GetMethod("TryMark", PublicInstance, null,
                new[] { typeof(int), typeof(uint), typeof(string).MakeByRefType() }, null);
            if (tryMark == null || tryMark.ReturnType != typeof(bool)) missing.Add("UnitVariantRegistration.TryMark(int,uint,out string)");
            reason = missing.Count == 0 ? null : "APIShared " + Version + " unit identity contract differs: " + string.Join(", ", missing);
            return missing.Count == 0;
        }

        /// <summary>
        /// Registers every variant once APIShared is ready (ApiShared.WhenReady; immediately when it already is).
        /// Call once during plugin startup, before the first world loads. Every peer registers the same set.
        /// </summary>
        internal void Start()
        {
            if (Interlocked.Exchange(ref started, 1) != 0) return;
            Delegate callback = Delegate.CreateDelegate(readyCallbackType, this,
                typeof(ApiSharedUnitIdentities).GetMethod(nameof(OnReady), BindingFlags.NonPublic | BindingFlags.Instance));
            try { whenReady.Invoke(null, new object[] { callback }); }
            catch (Exception ex) { Fault("APIShared WhenReady failed: " + Inner(ex).Message); }
        }

        private void OnReady(object ignored)
        {
            SynchronizationContext unity = unityThread;
            if (unity != null && !ReferenceEquals(SynchronizationContext.Current, unity))
            {
                try { unity.Post(_ => RegisterAll(), null); }
                catch (Exception ex) { Fault("posting the APIShared registration to the Unity thread failed: " + Inner(ex).Message); }
                return;
            }
            RegisterAll();
        }

        private void RegisterAll()
        {
            try
            {
                object client = forMod.Invoke(null, new object[] { owner });
                object identityClient = client == null ? null : identitiesProperty.GetValue(client, null);
                if (identityClient == null) { Fault("APIShared returned no unit identity client"); return; }
                var failures = new List<string>();
                lock (gate)
                {
                    foreach (KeyValuePair<string, int> v in wanted)
                    {
                        if (registrations.ContainsKey(v.Key)) continue;
                        object[] args = { v.Key, v.Value, null, null };
                        if ((bool)tryRegister.Invoke(identityClient, args) && args[2] != null) registrations.Add(v.Key, args[2]);
                        else failures.Add(v.Key + ": " + (args[3] as string ?? "refused"));
                    }
                    identities = identityClient;
                }
                registered = VariantCount > 0;
                Diagnostic = failures.Count == 0 ? null : string.Join("; ", failures);
                info?.Invoke($"APIShared {Version} exact unit identities registered for {VariantCount} of {wanted.Length} {owner} variants" +
                    (failures.Count == 0 ? "; marks follow this plugin's own exact tags, which stay authoritative." : "; refused " + Diagnostic + "."));
            }
            catch (Exception ex) { Fault("APIShared unit identity registration failed: " + Inner(ex).Message); }
        }

        /// <summary>APIShared's lock-free readiness for the current world (false before restoration applies).</summary>
        internal bool IsWorldReady
        {
            get
            {
                object client = Volatile.Read(ref identities);
                if (!registered || client == null) return false;
                try { return (bool)worldReady.GetValue(client, null); }
                catch (Exception ex) { Fault("APIShared IsCurrentWorldReady failed: " + Inner(ex).Message); return false; }
            }
        }

        /// <summary>
        /// Marks one exact unit the plugin has just tagged (or restored). Call with the engine monitor held, from
        /// the native/editor operation that proved the identity; never in real multiplayer (the caller checks).
        /// False with the reason when unregistered, refused or conflicting; nothing else changes.
        /// </summary>
        internal bool TryMark(string variantId, int unitId, uint globalId, out string reason)
        {
            object registration;
            lock (gate) registrations.TryGetValue(variantId ?? "", out registration);
            if (registration == null) { reason = "variant " + variantId + " is not registered"; return false; }
            try
            {
                object[] args = { unitId, globalId, null };
                if ((bool)tryMark.Invoke(registration, args)) { Interlocked.Increment(ref marked); reason = null; return true; }
                reason = args[2] as string ?? "refused";
            }
            catch (Exception ex) { Interlocked.Increment(ref faults); reason = "TryMark failed: " + Inner(ex).Message; }
            Interlocked.Increment(ref refused);
            if (Interlocked.Increment(ref refusalDetails) <= RefusalDetailLimit)
                info?.Invoke($"APIShared identity not marked for {owner} {variantId} unit {unitId}/{globalId}: {reason} (the plugin's own tag is unchanged).");
            return false;
        }

        internal string Summary() =>
            $"APIShared {Version} identities for {owner}: {VariantCount} variants, {Marked} marks accepted, {Refused} refused, {Faults} faults";

        private void Fault(string message)
        {
            Interlocked.Increment(ref faults);
            Diagnostic = message;
            info?.Invoke(message + "; private tags only.");
        }

        private static Exception Inner(Exception ex) => ex is TargetInvocationException t && t.InnerException != null ? t.InnerException : ex;
    }

    /// <summary>Under the engine monitor: whether unit slot <paramref name="unitId"/> carries one of the plugin's own
    /// exact tags (alive, carrier or pending carrier), and as which shared variant.</summary>
    internal delegate bool IdentityCandidate(int unitId, out string variantId, out uint globalId);

    /// <summary>
    /// Drives one plugin's marks: new tags as they are made, and its restored (legacy) tags after each successful private
    /// load, at the next native ticks once APIShared reports the world ready. Every APIShared mark republishes its
    /// snapshot (O(marks)), so a restored set is spread over ticks (<see cref="MarksPerTick"/>) instead of one long
    /// stall. Real multiplayer never marks: Units and Preview make no new tags there, and publishing restored tags
    /// on some peers but not others would split a simulation-relevant record. Pure .NET; SE access is the caller's.
    /// </summary>
    internal sealed class SharedIdentityPublisher
    {
        internal const int MarksPerTick = 16;
        /// <summary>Per-tick time budget: APIShared's mark republishes every row (measured 0.35 to 0.4 us per existing mark on .NET Framework), so
        /// a large restored set spends at most about this much of a native tick, at least one mark per tick.</summary>
        internal static readonly long BudgetTimestampTicks = Stopwatch.Frequency / 2000; // 0.5 ms
        private readonly string label;
        private readonly object engineLock;
        private readonly IdentityCandidate candidate;
        private readonly Func<int> slotLimit;
        private readonly Func<bool> multiplayer, ready;
        private readonly Func<string, int, uint, bool> mark;
        private readonly Action<string> info;
        private int[] pending = Array.Empty<int>();
        private int next, armedGeneration = -1, generation, multiplayerNoted;
        private volatile bool requested;

        internal int Accepted { get; private set; }
        internal int RefusedCount { get; private set; }
        internal int Queued => pending.Length;
        internal bool Active => next < pending.Length;
        internal bool Requested => requested;

        internal SharedIdentityPublisher(string label, object engineLock, IdentityCandidate candidate, Func<int> slotLimit,
            Func<bool> multiplayer, Func<bool> ready, Func<string, int, uint, bool> mark, Action<string> info)
        {
            this.label = label; this.engineLock = engineLock ?? throw new ArgumentNullException(nameof(engineLock));
            this.candidate = candidate; this.slotLimit = slotLimit; this.multiplayer = multiplayer; this.ready = ready;
            this.mark = mark; this.info = info;
        }

        internal static SharedIdentityPublisher For(ApiSharedUnitIdentities route, string label, object engineLock,
            IdentityCandidate candidate, Func<int> slotLimit, Func<bool> multiplayer, Action<string> info) =>
            new SharedIdentityPublisher(label, engineLock, candidate, slotLimit, multiplayer,
                () => route.Registered && route.IsWorldReady,
                (variant, unit, global) => route.TryMark(variant, unit, global, out _), info);

        /// <summary>Engine monitor held: the plugin has just added this exact tag.</summary>
        internal void MarkNew(string variantId, int unitId, uint globalId)
        {
            if (multiplayer()) return;
            mark(variantId, unitId, globalId);
        }

        /// <summary>After the plugin's own data for a world loaded successfully (any thread).</summary>
        internal void RequestMigration() { Interlocked.Increment(ref generation); requested = true; }

        /// <summary>After unload or a rejected load (any thread): drop any unfinished queue.</summary>
        internal void CancelMigration() { Interlocked.Increment(ref generation); requested = false; }

        /// <summary>Native tick: a volatile read and a compare unless a migration is requested or running.</summary>
        internal void Tick()
        {
            if (!requested && !Active) return;
            int current = Volatile.Read(ref generation);
            if (Active && armedGeneration != current) { pending = Array.Empty<int>(); next = 0; }
            if (multiplayer())
            {
                requested = false; pending = Array.Empty<int>(); next = 0;
                if (Interlocked.Exchange(ref multiplayerNoted, 1) == 0)
                    info?.Invoke(label + ": real multiplayer, restored exact tags are not published to APIShared identities (every peer keeps its own private tags).");
                return;
            }
            if (requested)
            {
                if (!ready()) return; // APIShared restores its own record first; retry next tick
                requested = false;
                var ids = new List<int>();
                lock (engineLock)
                {
                    int limit = slotLimit();
                    for (int id = 1; id <= limit; id++)
                        if (candidate(id, out _, out _)) ids.Add(id);
                }
                pending = ids.ToArray(); next = 0; Accepted = 0; RefusedCount = 0; armedGeneration = current;
                info?.Invoke($"{label}: {pending.Length} restored exact tags queued for APIShared identities (up to {MarksPerTick} or 0.5 ms per tick).");
                if (pending.Length == 0) return;
            }
            lock (engineLock)
            {
                int end = Math.Min(pending.Length, next + MarksPerTick);
                long deadline = Stopwatch.GetTimestamp() + BudgetTimestampTicks;
                for (bool first = true; next < end && (first || Stopwatch.GetTimestamp() < deadline); next++, first = false)
                {
                    int id = pending[next];
                    if (candidate(id, out string variant, out uint global) && mark(variant, id, global)) Accepted++;
                    else RefusedCount++;
                }
            }
            if (!Active) info?.Invoke($"{label}: restored exact tags published to APIShared: {Accepted} marked, {RefusedCount} refused.");
        }
    }
}
