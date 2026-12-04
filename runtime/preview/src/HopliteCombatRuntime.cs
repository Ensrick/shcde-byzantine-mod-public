using BepInEx.Logging;
using PolyHook2.Managed;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.MapLoader;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;

namespace ByzantinePreview
{
    /// <summary>
    /// Adds eight terminal recovery updates to long passes of exact Hoplites only.
    /// Native counter-3 hits and damage amounts remain native; the next pair starts 200 ms later.
    /// The visible overhead continues during that tail. Stock Pikemen and building attacks pass through.
    /// </summary>
    internal sealed unsafe class HopliteCombatRuntime : IDisposable
    {
        private const int UpdateRva = 0x145030, UpdateLength = 0x1A3A, ActiveUnitRva = 0x9302C4;
        private const string UpdateHash = "faaeb8b48cb776673d10327fb60363d296a53eaf3a0faebef60776d3b17fbef8";
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void UpdateDelegate();
        private static readonly List<HopliteCombatRuntime> FailedReleaseRoots = new List<HopliteCombatRuntime>();
        private readonly ManualLogSource log;
        private readonly HoplitePlacement hoplites;
        private readonly object engineLock;
        private readonly Dictionary<uint, Tail> tails = new Dictionary<uint, Tail>();
        private readonly Dictionary<uint, uint> lastOverhead = new Dictionary<uint, uint>();
        internal event Action<int, uint> VisualOverheadContact;
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private X64ManagedFunctionDetour<UpdateDelegate> hook;
        private UpdateDelegate callback;
        private IntPtr activeUnit;
        private bool enabled, warned, loggedTail;
        private struct Tail { internal uint Start; internal int Variant, Target; }

        internal HopliteCombatRuntime(ManualLogSource log, HoplitePlacement hoplites)
        {
            this.log = log; this.hoplites = hoplites;
            engineLock = typeof(global::EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)
                ?.GetValue(null) ?? throw new MissingFieldException("EngineInterface.threadLock");
        }

        internal void Install(IntPtr module, ReadOnlySpan<byte> image, bool completeCombatArt)
        {
            if (!completeCombatArt || GameNetworkAPI.IsMultiplayerGame()) return;
            if (Marshal.SizeOf<GameUnit>() != 0x490 ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_AnimationTimer)).ToInt32() != 0x2AC ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_AIState)).ToInt32() != 0x2BC)
                throw new InvalidOperationException("Combat unit layout differs from the audited build.");
            if (module == IntPtr.Zero || image.Length < ActiveUnitRva + 4 || image.Length < UpdateRva + UpdateLength)
                throw new InvalidOperationException("Combat native image unavailable.");
            byte[] expected = image.Slice(UpdateRva, UpdateLength).ToArray();
            using (var sha = SHA256.Create())
                if (BitConverter.ToString(sha.ComputeHash(expected)).Replace("-", "").ToLowerInvariant() != UpdateHash)
                    throw new InvalidOperationException("PikemanUpdate fingerprint differs from the audited build.");
            byte[] live = new byte[32]; Marshal.Copy(IntPtr.Add(module, UpdateRva), live, 0, live.Length);
            for (int i = 0; i < live.Length; i++) if (live[i] != expected[i])
                throw new InvalidOperationException("PikemanUpdate entry already patched by another mod.");
            activeUnit = IntPtr.Add(module, ActiveUnitRva);
            try
            {
                callback = OnUpdate;
                hook = new X64ManagedFunctionDetour<UpdateDelegate>(unchecked((ulong)module.ToInt64()) + UpdateRva, callback, true);
                if (!hook.IsHooked() || hook.Trampoline == null) throw new InvalidOperationException("Combat update trampoline unavailable.");
                subscriptions.Add(MapLoaderR3EventHooks.OnUnloadMap.Observable.Subscribe(_ => { using (ByzantineStartupArt.EngineScope.Enter(engineLock)) { tails.Clear(); lastOverhead.Clear(); } }));
                enabled = true;
                log.LogInfo("Hoplite combat R6 ready: double pokes / overhead; 400-ms recovery; 148-update cycle; exact tags only. Native hit amounts retained; building attacks unchanged.");
            }
            catch { Dispose(); throw; }
        }

        private bool Exact(int id, out GameUnit* unit)
        {
            unit = null;
            if (id <= 0 || !GameUnitManagerAPI.Instance.TryGetUnitById(id, out unit) || unit == null ||
                unit->r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN || unit->r_AliveState != AliveState.IsAlive) return false;
            hoplites.ReadIdentity(id, out int global, out bool tagged);
            return tagged && unit->r_GlobalId == (uint)global;
        }

        private void OnUpdate()
        {
            UpdateDelegate original = hook?.Trampoline;
            if (original == null) return;
            bool called = false;
            try
            {
                using (ByzantineStartupArt.EngineScope.Enter(engineLock))
                {
                    int id = Marshal.ReadInt32(activeUnit);
                    if (!enabled || GameNetworkAPI.IsMultiplayerGame() || !Exact(id, out GameUnit* unit))
                    { called = true; original(); return; }
                    int variant = *(ushort*)((byte*)unit + 0x37C), target = (int)unit->r_AttackingUnitId;
                    if (unit->r_AIState == 106 && (variant == 1 || variant == 3) && unit->r_AnimationTimer == 12 &&
                        *(int*)((byte*)unit + 0x40) == 2 &&
                        unchecked(*(uint*)((byte*)unit + 0x3C) - *(uint*)((byte*)unit + 0x38)) == 1 &&
                        GameUnitManagerAPI.Instance.TryGetUnitById(target, out GameUnit* victim) &&
                        victim != null && victim->r_AliveState == AliveState.IsAlive && victim->r_CurrentHealth > 0)
                    {
                        uint beat = *(uint*)((byte*)unit + 0x3C);
                        if (!lastOverhead.TryGetValue(unit->r_GlobalId, out uint previous) || previous != beat)
                        {
                            if (lastOverhead.Count > 100000) lastOverhead.Clear();
                            lastOverhead[unit->r_GlobalId] = beat;
                            try { VisualOverheadContact?.Invoke(id, unit->r_GlobalId); }
                            catch (Exception ex) { log.LogWarning("Optional overhead impact unavailable: " + ex.Message); }
                        }
                    }
                    if (unit->r_AIState != 106 || (variant != 1 && variant != 3) ||
                        *(int*)((byte*)unit + 0x40) != 2 || unit->r_AnimationTimer < 15 || unit->r_AnimationTimer > 16)
                    { tails.Remove(unit->r_GlobalId); called = true; original(); return; }
                    uint global = unit->r_GlobalId, current = *(uint*)((byte*)unit + 0x3C);
                    if (!tails.TryGetValue(global, out Tail tail))
                    { tail = new Tail { Start = current, Variant = variant, Target = target }; tails[global] = tail; }
                    if (tail.Variant != variant || tail.Target != target ||
                        !HopliteCombatSequence.TryTail(tail.Start, current, out _))
                    {
                        tails.Remove(global); unit->r_AnimationTimer = 15; called = true; original();
                        // Release can fall between native three-update entries. Rebase the
                        // new pass to this simulation update instead of skipping its first poses.
                        if (unit->r_GlobalId == global && unit->r_AIState == 106 && unit->r_AnimationTimer == 0 &&
                            *(ushort*)((byte*)unit + 0x37C) != variant)
                            *(uint*)((byte*)unit + 0x38) = *(uint*)((byte*)unit + 0x3C);
                        return;
                    }
                    // Table entry14 is valid, noncontact recovery. Terminal entry15 would end
                    // the pass. Forward native processing with entry14, then restore the terminal
                    // counter; never replay counter3 or move health/targets/state ourselves.
                    unit->r_AnimationTimer = 14;
                    try { called = true; original(); }
                    finally
                    {
                        if (unit->r_GlobalId == global && unit->r_AIState == 106 &&
                            *(ushort*)((byte*)unit + 0x37C) == variant && unit->r_AnimationTimer == 14)
                            unit->r_AnimationTimer = 15;
                        else tails.Remove(global); // Native cancellation/transition wins immediately.
                    }
                    if (!loggedTail)
                    { loggedTail = true; log.LogInfo("Hoplite combat R6 recovery tail active: eight simulation updates; private overhead continues; next native attack pair delayed 200 ms."); }
                }
            }
            catch (Exception ex)
            {
                enabled = false;
                if (!warned) { warned = true; log.LogWarning("Hoplite combat pacing disabled; native update retained: " + ex.Message); }
                if (!called) original();
            }
        }

        // 0.1.18.11: the Hoplite combat paint reads its playback slot through TryPlaybackCached, which takes the lock
        // without waiting and, while the engine holds it, uses this unit's last slot (at most EngineRead.MaxStaleFrames
        // frames old); without one it waits as before. TryPlayback is unchanged.
        private readonly ByzantineStartupArt.EngineReadCache<(bool Ok, int Slot)> playbackReads = new ByzantineStartupArt.EngineReadCache<(bool, int)>();

        internal bool TryPlaybackCached(int id, int expectedGlobal, out int slot)
        {
            long key = ByzantineStartupArt.EngineRead.Key(id, expectedGlobal);
            if (!ByzantineStartupArt.EngineRead.Enter(engineLock, playbackReads, key, out var cached, out long asked, out long got))
            { slot = cached.Slot; return cached.Ok; }
            try
            {
                bool read = TryPlayback(id, expectedGlobal, out slot);
                playbackReads.Put(key, (read, slot));
                return read;
            }
            finally { ByzantineStartupArt.EngineRead.Exit(engineLock, asked, got); }
        }

        internal bool TryPlayback(int id, int expectedGlobal, out int slot)
        {
            slot = -1;
            if (!enabled || GameNetworkAPI.IsMultiplayerGame()) return false;
            using (ByzantineStartupArt.EngineScope.Enter(engineLock))
            {
                if (!Exact(id, out GameUnit* unit) || unit->r_GlobalId != (uint)expectedGlobal || unit->r_AIState != 106)
                    return false;
                int variant = *(ushort*)((byte*)unit + 0x37C), counter = (int)unit->r_AnimationTimer;
                if (*(int*)((byte*)unit + 0x40) != 2) return false;
                uint current = *(uint*)((byte*)unit + 0x3C), last = *(uint*)((byte*)unit + 0x38);
                uint difference = unchecked(current - last); if (difference > 2) return false;
                int elapsedTail = -1;
                if (tails.TryGetValue(unit->r_GlobalId, out Tail tail) && tail.Variant == variant &&
                    tail.Target == (int)unit->r_AttackingUnitId && counter >= 15 &&
                    !HopliteCombatSequence.TryTail(tail.Start, current, out elapsedTail)) return false;
                return HopliteCombatSequence.TrySlot((int)unit->r_AnimationFrame - 1, 106, variant, counter,
                    (int)difference, elapsedTail, out slot);
            }
        }

        public void Dispose()
        {
            enabled = false;
            foreach (IDisposable subscription in subscriptions) subscription.Dispose(); subscriptions.Clear();
            using (ByzantineStartupArt.EngineScope.Enter(engineLock)) { tails.Clear(); lastOverhead.Clear(); }
            try { hook?.Dispose(); hook = null; callback = null; }
            catch (Exception ex)
            { log.LogWarning("Combat detour release failed: " + ex.Message); lock (FailedReleaseRoots) FailedReleaseRoots.Add(this); }
        }
    }
}
