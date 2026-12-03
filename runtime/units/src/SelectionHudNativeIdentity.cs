using APIShared;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Linq.Expressions;
using System.Reflection;

namespace ByzantineUnits
{
    internal readonly struct SelectionHudLiveUnit
    {
        internal SelectionHudLiveUnit(uint global, int carrier, int owner, bool alive, IntPtr address)
        { Global = global; Carrier = carrier; Owner = owner; Alive = alive; Address = address; }
        internal readonly uint Global;
        internal readonly int Carrier, Owner;
        internal readonly bool Alive;
        internal readonly IntPtr Address;
        internal bool Matches(UnitHudUnitSnapshot unit) => unit != null && unit.IsAlive && Alive &&
            unit.GameId > 0 && Global != 0 && Global <= int.MaxValue && Global == unit.GlobalId &&
            Carrier == unit.VanillaType && Owner >= 1 && Owner <= 8 && Owner == unit.OwnerPlayerId;
    }

    // These are the I/O boundaries of the actual classifier. Tests can supply
    // scalar readbacks without loading a native game or constructing Noesis.
    internal interface ISelectionHudNativeContext
    {
        object SyncRoot { get; }
        bool Multiplayer { get; }
        int PlacementRevision { get; }
        bool TryReadUnit(int id, out SelectionHudLiveUnit unit);
        bool TryReadTag(int id, out int global, out UnitVariant variant);
    }
    internal interface ISelectionHudPreviewIdentity
    {
        int Carrier { get; }
        int Kind { get; }
        object CurrentOwner { get; }
        int Revision(object owner);
        void Read(object owner, int id, out int global, out bool tagged);
    }

    /// <summary>
    /// Reads current simulation ownership, not the side selected by a GUI tab.
    /// Every match joins the shared snapshot to the exact live record, exact
    /// tag global ID, and a second record/Preview-owner read under the engine
    /// lock. No native pointer survives that scope. Ambiguous identity is stock.
    /// </summary>
    internal sealed class SelectionHudIdentitySource : ISelectionHudIdentitySource
    {
        private readonly ISelectionHudNativeContext native;
        private readonly ISelectionHudPreviewIdentity[] preview;
        private readonly object[] lastPreviewOwners;
        private readonly int[] lastPreviewRevisions;
        private int lastPlacementRevision = int.MinValue;

        internal SelectionHudIdentitySource(ISelectionHudNativeContext native,
            IReadOnlyList<ISelectionHudPreviewIdentity> preview)
        {
            this.native = native ?? throw new ArgumentNullException(nameof(native));
            if (preview == null) throw new ArgumentNullException(nameof(preview));
            this.preview = new ISelectionHudPreviewIdentity[preview.Count];
            for (int i = 0; i < preview.Count; i++) this.preview[i] = preview[i] ?? throw new ArgumentException("Null Preview identity reader.");
            lastPreviewOwners = new object[preview.Count];
            lastPreviewRevisions = new int[preview.Count];
        }

        public int Classify(UnitHudUnitSnapshot unit)
        {
            if (unit == null || !unit.IsAlive || unit.GameId <= 0 || unit.GlobalId == 0 ||
                unit.GlobalId > int.MaxValue || unit.OwnerPlayerId < 1 || unit.OwnerPlayerId > 8) return -1;
            lock (native.SyncRoot)
            {
                if (native.Multiplayer || !native.TryReadUnit(unit.GameId, out SelectionHudLiveUnit before) ||
                    !before.Matches(unit)) return -1;
                int match = -1;
                ISelectionHudPreviewIdentity matchedPreview = null;
                object matchedOwner = null;
                if (native.TryReadTag(unit.GameId, out int global, out UnitVariant variant))
                {
                    if (global <= 0 || (uint)global != unit.GlobalId || variant == null || variant.Chimp != unit.VanillaType)
                        return -1;
                    match = SelectionBarPolicy.KindOf(variant);
                    if (match < 0) return -1;
                }
                foreach (ISelectionHudPreviewIdentity reader in preview)
                {
                    if (reader.Carrier != unit.VanillaType) continue;
                    object current = reader.CurrentOwner;
                    if (current == null) continue;
                    reader.Read(current, unit.GameId, out int previewGlobal, out bool tagged);
                    if (!ReferenceEquals(current, reader.CurrentOwner)) return -1;
                    if (!tagged) continue;
                    if (previewGlobal <= 0 || (uint)previewGlobal != unit.GlobalId || match >= 0) return -1;
                    match = reader.Kind;
                    matchedPreview = reader; matchedOwner = current;
                }
                if (native.Multiplayer || !native.TryReadUnit(unit.GameId, out SelectionHudLiveUnit after) ||
                    !after.Matches(unit) || before.Address != after.Address) return -1;
                if (matchedPreview != null && !ReferenceEquals(matchedOwner, matchedPreview.CurrentOwner)) return -1;
                return match;
            }
        }

        // Called by the existing shared before-render publisher only while the
        // opt-in feature is active. Remembered owners are comparison tokens;
        // Classify always obtains the current field and never invokes these.
        internal bool PollRevisionChanged()
        {
            bool changed = false;
            int revision = native.PlacementRevision;
            if (revision != lastPlacementRevision) { lastPlacementRevision = revision; changed = true; }
            for (int i = 0; i < preview.Length; i++)
            {
                object current = preview[i].CurrentOwner;
                int value = current == null ? 0 : preview[i].Revision(current);
                if (!ReferenceEquals(current, lastPreviewOwners[i]) || value != lastPreviewRevisions[i])
                { lastPreviewOwners[i] = current; lastPreviewRevisions[i] = value; changed = true; }
            }
            return changed;
        }
    }

    internal sealed unsafe class SelectionHudNativeContext : ISelectionHudNativeContext
    {
        private readonly UnitPlacement placement;
        internal SelectionHudNativeContext(UnitPlacement placement)
        {
            this.placement = placement ?? throw new ArgumentNullException(nameof(placement));
            SyncRoot = ByzantineSdk.GameSimulationAPI.SyncRoot;
        }
        public object SyncRoot { get; }
        public bool Multiplayer => GameNetworkAPI.IsMultiplayerGame();
        public int PlacementRevision => placement.Revision;
        public bool TryReadTag(int id, out int global, out UnitVariant variant) =>
            placement.TryReadTag(id, out global, out variant, out _, out _);
        public bool TryReadUnit(int id, out SelectionHudLiveUnit unit)
        {
            unit = default;
            if (id <= 0 || !GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* value) || value == null) return false;
            unit = new SelectionHudLiveUnit(value->r_GlobalId, (int)value->r_UnitChimp,
                value->r_ControllableForPlayerId, value->r_AliveState == AliveState.IsAlive, (IntPtr)value);
            return true;
        }
    }

    /// <summary>
    /// Audited compatibility boundary for Preview's existing private contract.
    /// Reflection and delegate compilation happen once before registration.
    /// Frequent calls read the actual static owner field through a compiled
    /// getter and use open delegates; no old owner instance is cached for reads.
    /// Missing/incompatible Preview leaves its units unclaimed.
    /// </summary>
    internal sealed class SelectionHudPreviewIdentity : ISelectionHudPreviewIdentity
    {
        private delegate void OpenReader(object owner, int id, out int global, out bool tagged);
        private readonly Func<object> getOwner;
        private readonly Func<object, int> getRevision;
        private readonly OpenReader read;
        private SelectionHudPreviewIdentity(int carrier, int kind, Func<object> getOwner,
            Func<object, int> getRevision, OpenReader read)
        { Carrier = carrier; Kind = kind; this.getOwner = getOwner; this.getRevision = getRevision; this.read = read; }
        public int Carrier { get; }
        public int Kind { get; }
        public object CurrentOwner => getOwner();
        public int Revision(object owner) => getRevision(owner);
        public void Read(object owner, int id, out int global, out bool tagged) => read(owner, id, out global, out tagged);

        internal static ISelectionHudPreviewIdentity[] Bind(Action<string> report)
        {
            Type plugin = null;
            foreach (Assembly assembly in AppDomain.CurrentDomain.GetAssemblies())
                if (assembly.GetName().Name == "ByzantinePreview")
                { plugin = assembly.GetType("ByzantinePreview.PreviewPlugin", false); break; }
            return Bind(plugin, report);
        }

        // The explicit type is also the managed compatibility-fixture boundary;
        // production supplies only the exact loaded PreviewPlugin found above.
        internal static ISelectionHudPreviewIdentity[] Bind(Type plugin, Action<string> report)
        {
            var result = new List<ISelectionHudPreviewIdentity>();
            Add(plugin, "hoplites", SelectionBarPolicy.HopliteKey, result, report);
            Add(plugin, "borderRiders", SelectionBarPolicy.BorderRiderKey, result, report);
            return result.ToArray();
        }

        private static void Add(Type plugin, string fieldName, string key,
            List<ISelectionHudPreviewIdentity> result, Action<string> report)
        {
            try
            {
                const BindingFlags flags = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
                FieldInfo field = plugin?.GetField(fieldName, BindingFlags.Static | BindingFlags.NonPublic);
                if (field == null) throw new MissingFieldException("PreviewPlugin", fieldName);
                Type type = field.FieldType;
                MethodInfo method = type.GetMethod("ReadIdentity", flags, null,
                    new[] { typeof(int), typeof(int).MakeByRefType(), typeof(bool).MakeByRefType() }, null);
                MethodInfo revision = type.GetProperty("Revision", flags)?.GetGetMethod(true);
                if (method == null || method.ReturnType != typeof(void) || revision == null || revision.ReturnType != typeof(int))
                    throw new MissingMethodException(type.FullName, "ReadIdentity / Revision");
                var owner = Expression.Parameter(typeof(object), "owner");
                var id = Expression.Parameter(typeof(int), "id");
                var global = Expression.Parameter(typeof(int).MakeByRefType(), "global");
                var tagged = Expression.Parameter(typeof(bool).MakeByRefType(), "tagged");
                Func<object> getter = Expression.Lambda<Func<object>>(Expression.Convert(Expression.Field(null, field), typeof(object))).Compile();
                Func<object, int> revisionGetter = Expression.Lambda<Func<object, int>>(
                    Expression.Call(Expression.Convert(owner, type), revision), owner).Compile();
                OpenReader reader = Expression.Lambda<OpenReader>(Expression.Call(Expression.Convert(owner, type), method,
                    id, global, tagged), owner, id, global, tagged).Compile();
                int kind = SelectionBarPolicy.KindOf(key);
                if (kind < 0) throw new InvalidOperationException("Unsupported Preview category.");
                result.Add(new SelectionHudPreviewIdentity(SelectionBarPolicy.Kinds[kind].Carrier,
                    kind, getter, revisionGetter, reader));
            }
            catch (Exception error)
            { report?.Invoke("Selection HUD Preview identity unavailable for " + key + ": " + error.Message); }
        }
    }
}
