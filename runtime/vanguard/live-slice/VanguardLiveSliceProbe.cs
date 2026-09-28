using BepInEx;
using BepInEx.Configuration;
using BepInEx.Logging;
using R3;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Projectiles;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;

namespace ByzantineVanguardLiveSlice
{
    /// <summary>
    /// Opt-in, read-only native trace. This is deliberately not ammunition enforcement: it
    /// proves the exact identity and projectile/cooldown event sequence before a native hook
    /// can be authorized. No game pointer or event argument is ever written.
    /// </summary>
    [BepInPlugin(Guid, "Vanguard live slice probe", "0.1.0")]
    [BepInDependency("000shcdese")]
    [BepInDependency("ByzantineUnits")]
    public sealed class VanguardLiveSliceProbe : BaseUnityPlugin
    {
        public const string Guid = "ByzantineVanguardLiveSliceProbe";
        private static DiagnosticRuntime runtime;

        private void Awake()
        {
            ConfigEntry<bool> enabled = Config.Bind("Diagnostic", "Enabled", false,
                "Read-only Vanguard identity, cooldown and projectile trace. Requires a fresh game start.");
            if (!enabled.Value) return;
            ManualLogSource log = Logger;
            CrusaderLibrary.Instance.LibraryLoaded += context =>
            {
                if (runtime != null) return;
                try
                {
                    runtime = new DiagnosticRuntime(log, context.ModuleHandle, context.Memory);
                    runtime.Install();
                }
                catch (Exception ex)
                {
                    runtime?.Dispose();
                    runtime = null;
                    log.LogError("Vanguard diagnostic unavailable; no game state was changed. " + ex);
                }
            };
        }
    }

    internal sealed unsafe class DiagnosticRuntime : IDisposable
    {
        private const int SkirmisherRva = 0x178350;
        private const int SkirmisherSize = 0x2236;
        private const int VTableRva = 0x321CB0;
        private const int SkirmisherIndex = 82;
        private const string ExpectedFunctionSha =
            "444E03D05172FEE00BCEB2D5A6E857604B09AECE689EAA69E5DBEF33C4A32E33";
        private readonly ManualLogSource log;
        private readonly object engineLock;
        private readonly FieldInfo placementField;
        private readonly PropertyInfo readyProperty;
        private readonly MethodInfo readTag;
        private readonly PropertyInfo keyProperty;
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly Dictionary<int, SourceSnapshot> pre = new Dictionary<int, SourceSnapshot>();
        private bool disposed;

        internal DiagnosticRuntime(ManualLogSource log, IntPtr imageBase, ReadOnlySpan<byte> image)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            if (imageBase == IntPtr.Zero || image.Length < SkirmisherRva + SkirmisherSize)
                throw new InvalidOperationException("CrusaderDE image is missing the Skirmisher update range.");
            byte[] body = image.Slice(SkirmisherRva, SkirmisherSize).ToArray();
            using (SHA256 sha = SHA256.Create())
            {
                string actual = BitConverter.ToString(sha.ComputeHash(body)).Replace("-", "");
                if (!string.Equals(actual, ExpectedFunctionSha, StringComparison.Ordinal))
                    throw new InvalidOperationException("Skirmisher update body does not match the audited binary: " + actual);
            }
            IntPtr entry = Marshal.ReadIntPtr(IntPtr.Add(imageBase,
                VTableRva + SkirmisherIndex * IntPtr.Size));
            if (entry != IntPtr.Add(imageBase, SkirmisherRva))
                throw new InvalidOperationException("Skirmisher vtable entry does not point to the audited update function.");

            engineLock = typeof(global::EngineInterface)
                .GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)
                ?.GetValue(null) ?? throw new MissingFieldException("EngineInterface.threadLock");

            // The current Units plugin exposes no public exact-tag API. Resolve its private
            // method only with an exact signature check and refuse to run on any ABI change.
            Type plugin = Type.GetType("ByzantineUnits.UnitsPlugin, ByzantineUnits", false)
                ?? throw new TypeLoadException("ByzantineUnits.UnitsPlugin is absent.");
            Type placement = plugin.Assembly.GetType("ByzantineUnits.UnitPlacement", true);
            Type variant = plugin.Assembly.GetType("ByzantineUnits.UnitVariant", true);
            placementField = plugin.GetField("placement", BindingFlags.Static | BindingFlags.NonPublic);
            readyProperty = placement.GetProperty("IsReady", BindingFlags.Instance | BindingFlags.NonPublic);
            readTag = placement.GetMethod("TryReadTag", BindingFlags.Instance | BindingFlags.NonPublic,
                null, new[] { typeof(int), typeof(int).MakeByRefType(), variant.MakeByRefType(),
                    typeof(int).MakeByRefType(), typeof(int).MakeByRefType() }, null);
            keyProperty = variant.GetProperty("Key", BindingFlags.Instance | BindingFlags.Public);
            if (placementField == null || placementField.FieldType != placement ||
                readyProperty?.PropertyType != typeof(bool) ||
                readTag?.ReturnType != typeof(bool) || keyProperty?.PropertyType != typeof(string))
                throw new InvalidOperationException("ByzantineUnits exact-tag private ABI changed.");
        }

        internal void Install()
        {
            try
            {
                subscriptions.Add(UnitR3EventHooks.OnUnitCreate.Observable.Subscribe(args =>
                {
                    if (args.Phase == EventHookPhase.Post && args.ReturnValue > 0 &&
                        args.ReturnValue <= int.MaxValue &&
                        args.UnitType == eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER)
                        TraceUnit("create Post", (int)args.ReturnValue);
                }));
                subscriptions.Add(UnitR3EventHooks.OnUnitTransition.Observable.Subscribe(args =>
                {
                    if (args.Phase == EventHookPhase.Post &&
                        args.NextUnitType == eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER)
                        TraceUnit("transition Post", args.UnitId);
                }));
                subscriptions.Add(UnitR3EventHooks.OnUnitAIStateChange.Observable.Subscribe(OnState));
                subscriptions.Add(ProjectileR3EventHooks.OnProjectileSpawn.Observable.Subscribe(OnSpawn));
                subscriptions.Add(MapLoaderR3EventHooks.OnUnloadMap.Observable.Subscribe(args =>
                {
                    if (args.Phase == EventHookPhase.Pre) Reset();
                }));
                subscriptions.Add(MapLoaderR3EventHooks.OnLoadMap.Observable.Subscribe(args =>
                {
                    if (args.Phase == EventHookPhase.Pre) Reset();
                }));
                subscriptions.Add(MapLoaderR3EventHooks.OnLoadSave.Observable.Subscribe(args =>
                {
                    if (args.Phase == EventHookPhase.Pre) Reset();
                }));
            }
            catch { Dispose(); throw; }
            log.LogInfo("Vanguard read-only trace armed: exact saved tags only; audited Skirmisher body/vtable verified. " +
                "No cooldown, ammo count, AI state or projectile is modified.");
        }

        private void TraceUnit(string occasion, int slot)
        {
            try
            {
                string line = null;
                lock (engineLock)
                    if (TryReadExact(slot, out SourceSnapshot source))
                        line = $"Vanguard {occasion}: slot={source.Slot} global={source.Global} " +
                            $"owner={source.Owner} nativeState={source.State} cooldown={source.Cooldown}";
                if (line != null) log.LogInfo(line);
            }
            catch (Exception ex) { Fail(ex); }
        }

        private void OnState(UnitAIStateEventArgs args)
        {
            if (disposed || args.UnitId <= 0 || args.UnitType != eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER)
                return;
            try
            {
                string line = null;
                lock (engineLock)
                    if (TryReadExact(args.UnitId, out SourceSnapshot source))
                        line = $"Vanguard state {args.Phase}: slot={source.Slot} global={source.Global} " +
                            $"owner={source.Owner} nativeState={source.State} eventState={args.State} cooldown={source.Cooldown}";
                if (line != null) log.LogInfo(line);
            }
            catch (Exception ex) { Fail(ex); }
        }

        private void OnSpawn(ProjectileSpawnEventArgs args)
        {
            if (disposed || args.SourceUnitId <= 0) return;
            try
            {
                string line = null;
                lock (engineLock)
                {
                    if (args.Phase == EventHookPhase.Pre)
                    {
                        pre.Remove(args.SourceUnitId);
                        if (TryReadExact(args.SourceUnitId, out SourceSnapshot before))
                        {
                            pre[args.SourceUnitId] = before;
                            line = $"Vanguard spawn Pre: slot={before.Slot} global={before.Global} " +
                                $"owner={before.Owner} state={before.State} cooldown={before.Cooldown} " +
                                $"type={args.ProjectileType}; skip={args.SkipOriginalFunction}";
                        }
                    }
                    else if (args.Phase == EventHookPhase.Post &&
                        pre.TryGetValue(args.SourceUnitId, out SourceSnapshot captured))
                    {
                        pre.Remove(args.SourceUnitId);
                        bool sameSource = TryReadExact(args.SourceUnitId, out SourceSnapshot after) &&
                            captured.Global == after.Global && captured.Owner == after.Owner;
                        bool verified = false;
                        uint projectileGlobal = 0;
                        if (sameSource && args.ReturnValue > 0 && args.ReturnValue <= int.MaxValue)
                        {
                            int projectileSlot = (int)args.ReturnValue;
                            var projectiles = GameProjectileManagerAPI.Instance;
                            if (projectiles.IsValidId(projectileSlot) &&
                                projectiles.TryGetProjectileById(projectileSlot, out GameProjectile* projectile) &&
                                projectile != null)
                            {
                                projectileGlobal = projectile->r_GlobalId;
                                verified = projectileGlobal > 0 && projectile->r_SourceUnitId == captured.Slot &&
                                    projectile->r_PlayerSourceId == (uint)captured.Owner &&
                                    projectile->r_ProjectileType == args.ProjectileType &&
                                    projectile->r_ProjectileType == ProjectileType.BedouinLance;
                            }
                        }
                        line = $"Vanguard spawn Post: source={captured.Slot}/{captured.Global} " +
                            $"nativeResult={args.ReturnValue} projectileGlobal={projectileGlobal} " +
                            $"sameSource={sameSource} exactJavelin={verified} " +
                            $"state={(sameSource ? after.State : -1)} cooldown={(sameSource ? after.Cooldown : 0)}";
                    }
                }
                if (line != null) log.LogInfo(line);
            }
            catch (Exception ex) { Fail(ex); }
        }

        private bool TryReadExact(int slot, out SourceSnapshot snapshot)
        {
            snapshot = default(SourceSnapshot);
            object placement = placementField.GetValue(null);
            if (placement == null || !(bool)readyProperty.GetValue(placement, null) ||
                !GameUnitManagerAPI.Instance.IsValidId(slot) ||
                !GameUnitManagerAPI.Instance.TryGetUnitById(slot, out GameUnit* unit) || unit == null ||
                unit->r_AliveState != AliveState.IsAlive ||
                unit->r_UnitChimp != eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER ||
                unit->r_GlobalId == 0 || unit->r_GlobalId > int.MaxValue) return false;
            int owner = unit->r_ControllableForPlayerId | (unit->N00000569 << 8);
            if (owner < 1 || owner > 8) return false;
            object[] values = { slot, 0, null, 0, 0 };
            if (!(bool)readTag.Invoke(placement, values) || (int)values[1] != (int)unit->r_GlobalId ||
                !string.Equals((string)keyProperty.GetValue(values[2], null),
                    "byzantine:vanguard", StringComparison.Ordinal)) return false;
            snapshot = new SourceSnapshot(slot, unit->r_GlobalId, owner,
                (int)unit->r_AIState, unit->N00000206);
            return true;
        }

        private void Reset() { lock (engineLock) pre.Clear(); }

        private void Fail(Exception ex)
        {
            if (disposed) return;
            log.LogError("Vanguard diagnostic stopped after an ABI or native-read failure. " + ex);
            Dispose();
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            for (int i = subscriptions.Count - 1; i >= 0; i--) subscriptions[i].Dispose();
            subscriptions.Clear();
            Reset();
        }

        private readonly struct SourceSnapshot
        {
            internal readonly int Slot, Owner, State;
            internal readonly uint Global, Cooldown;
            internal SourceSnapshot(int slot, uint global, int owner, int state, uint cooldown)
            { Slot = slot; Global = global; Owner = owner; State = state; Cooldown = cooldown; }
        }
    }
}
