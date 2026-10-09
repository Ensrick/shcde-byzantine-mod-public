using BepInEx.Logging;
using PolyHook2.Managed;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Threading;

namespace ByzantineUnits
{
    /// <summary>Exact Sentinel walking and forward alternate playback; fatal native SFX replacement.</summary>
    internal sealed unsafe class SentinelGameplay : IDisposable
    {
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void UpdateDelegate();
        private const int UpdateRva = 0x13F540, UpdateLength = 0x2854;
        private readonly UnitPlacement placement;
        private readonly ManualLogSource log;
        private readonly IntPtr currentUnit, returnQueue;
        private readonly bool sweepReady;
        private readonly ThreadLocal<Stack<Contact>> contacts = new ThreadLocal<Stack<Contact>>(() => new Stack<Contact>());
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private static readonly List<SentinelGameplay> FailedReleaseRoots = new List<SentinelGameplay>();
        private X64ManagedFunctionDetour<UpdateDelegate> update;
        private UpdateDelegate callback;
        private bool disposed, warned;
        private int kills;

        internal SentinelGameplay(ManualLogSource log, UnitPlacement placement, IntPtr module,
            ReadOnlySpan<byte> image, bool sweepReady)
        {
            this.log = log; this.placement = placement; this.sweepReady = sweepReady;
            NativeGuard.RequirePinnedDll(module);
            NativeGuard.RequireImageBytes(image, UpdateRva, UpdateLength,
                "a30b704c5877fc39b0a230b50f88e9a9e489ecb693f8d15641c99b361708d1e0", "Archer update");
            NativeGuard.RequireImageBytes(image, 0x2960, 48,
                "704036f91d6edd6661276b74215efe831f90a8c822473f4894340d3adeb5cf81", "positional SFX records");
            if (Marshal.SizeOf(typeof(GameUnit)) != 0x490 ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_AnimationFrame)).ToInt32() != 0 ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_TicksSinceRestPulse)).ToInt32() != 0x37C ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.N000000D4)).ToInt32() != 0x408 ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_AnimationTimer)).ToInt32() != 0x2AC ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_Direction)).ToInt32() != 0x50 ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_CurrentSpeed)).ToInt32() != 0x348 ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_CurrentSpeed2)).ToInt32() != 0x346)
                throw new InvalidOperationException("Sentinel native unit layout differs.");
            byte[] live = new byte[16]; Marshal.Copy(IntPtr.Add(module, UpdateRva), live, 0, live.Length);
            for (int i = 0; i < live.Length; i++) if (live[i] != image[UpdateRva + i])
                throw new InvalidOperationException("Archer update already patched.");
            currentUnit = IntPtr.Add(module, 0x9302C4); returnQueue = IntPtr.Add(module, 0xA98820);
            try
            {
                callback = OnUpdate;
                update = new X64ManagedFunctionDetour<UpdateDelegate>(unchecked((ulong)module.ToInt64()) + UpdateRva, callback, true);
                if (!update.IsHooked() || update.Trampoline == null) throw new InvalidOperationException("Sentinel update hook failed.");
                subscriptions.Add(UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Subscribe(OnMelee));
            }
            catch { Dispose(); throw; }
            log.LogInfo("Sentinel gameplay ready: WALK at live Crossbowman base; six forward horizontal-cut entries=" + sweepReady +
                "; native spear kill banks replaced by axe kill banks. Exact identities only; HP/combat remain roster-owned.");
        }
        private bool Exact(int id, out GameUnit* unit, out int global)
        {
            unit = null; global = 0;
            return !disposed && placement.IsReady && !GameNetworkAPI.IsMultiplayerGame() &&
                placement.TryReadTag(id, out global, out UnitVariant variant, out _, out _) && variant.Key == "byzantine:sentinel" &&
                GameUnitManagerAPI.Instance.TryGetUnitById(id, out unit) && unit != null &&
                unit->r_GlobalId == (uint)global && unit->r_AliveState == AliveState.IsAlive;
        }
        private void OnUpdate()
        {
            GameUnit* unit = null; int global = 0, id = 0, sweep = -1;
            byte originalWalk = 0; bool changedWalk = false;
            try
            {
                id = Marshal.ReadInt32(currentUnit);
                if (Exact(id, out unit, out global))
                {
                    if (SentinelGameplayRule.TravelState(unit->r_AIState))
                    {
                        int speed = GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_XBOWMAN);
                        if (speed >= 0 && speed <= 6)
                        {
                            // +408 is the native Archer's walk-only condition. It is
                            // temporary, restored after this synchronous update.
                            originalWalk = *((byte*)unit + 0x408);
                            *((byte*)unit + 0x408) = 1; changedWalk = true;
                            // Only base pace: native pending waits, formation maximum,
                            // terrain and CurrentSpeed2 recomputation remain native.
                            unit->r_CurrentSpeed = (ushort)speed;
                        }
                    }
                    if (sweepReady && unit->r_AIState == 106)
                        sweep = SentinelGameplayRule.SweepSlot(*(short*)((byte*)unit + 0x37C),
                            checked((int)unit->r_AnimationTimer), (int)unit->r_Direction & 7);
                }
            }
            catch (Exception ex) { Warn(ex); }
            try { update.Trampoline(); }
            finally
            {
                // Never restore a field into a deleted/reused unit slot.
                if (unit != null && unit->r_GlobalId == (uint)global)
                {
                    if (changedWalk) *((byte*)unit + 0x408) = originalWalk;
                    if (sweep >= 0 && unit->r_AIState == 106 && unit->r_AliveState == AliveState.IsAlive &&
                        *(int*)unit >= 793 && *(int*)unit <= 888)
                        *(int*)unit = sweep + 1; // Native body image; still within Archer carrier bounds.
                }
            }
        }
        private void OnMelee(UnitTakeDamageByMeleeEventArgs args)
        {
            if (disposed || args == null) return;
            var stack = contacts.Value;
            if (args.Phase == EventHookPhase.Pre)
            {
                if (stack.Count >= 16) stack.Clear();
                var c = new Contact { Attacker = args.AttackingUnitId, Victim = args.DamagedUnitId };
                try
                {
                    if (!args.SkipOriginalFunction && Exact(c.Attacker, out GameUnit* a, out int g) &&
                        a->r_AIState == 106 && a->r_AttackingUnitId == c.Victim &&
                        GameUnitManagerAPI.Instance.TryGetUnitById(c.Victim, out GameUnit* v) && v != null &&
                        v->r_GlobalId != 0 && v->r_CurrentHealth > 0)
                    { c.Global = g; c.VictimGlobal = v->r_GlobalId; c.Before = Snapshot(); }
                }
                catch (Exception ex) { Warn(ex); }
                stack.Push(c); return; // Ordinary nested damage masks an outer Sentinel.
            }
            if (args.Phase != EventHookPhase.Post || stack.Count == 0) return;
            Contact observed = stack.Pop();
            if (observed.Attacker != args.AttackingUnitId || observed.Victim != args.DamagedUnitId) { stack.Clear(); return; }
            try
            {
                if (observed.Global <= 0 || !Exact(observed.Attacker, out GameUnit* a, out int global) ||
                    global != observed.Global || !GameUnitManagerAPI.Instance.TryGetUnitById(observed.Victim, out GameUnit* v) ||
                    v == null || v->r_GlobalId != observed.VictimGlobal || v->r_CurrentHealth != 0) return;
                var after = Snapshot(); var before = observed.Before;
                if (before.Buffer == IntPtr.Zero || after.Buffer != before.Buffer || after.Count < before.Count ||
                    after.Count - before.Count > 64) return;
                IntPtr match = IntPtr.Zero; byte[] replacement = null;
                for (int i = before.Count; i < after.Count; i++)
                {
                    IntPtr address = IntPtr.Add(after.Buffer, i * 42); var row = new byte[42]; Marshal.Copy(address, row, 0, 42);
                    if (!SentinelGameplayRule.RouteKillRecord(row, v->r_CurrentTilePositionX, v->r_CurrentTilePositionY,
                        a->r_CurrentTilePositionX, a->r_CurrentTilePositionY)) continue;
                    if (match != IntPtr.Zero) return; // Ambiguous: retain native audio.
                    match = address; replacement = row;
                }
                var current = Snapshot();
                if (match != IntPtr.Zero && current.Buffer == after.Buffer && current.Count >= after.Count)
                {
                    Marshal.WriteInt16(match, 6, (short)(replacement[6] | replacement[7] << 8));
                    if (++kills <= 4 || kills % 32 == 0) log.LogInfo("Sentinel axe kill cues routed: " + kills);
                }
            }
            catch (Exception ex) { Warn(ex); }
        }
        private QueueState Snapshot()
        {
            int count = Marshal.ReadInt32(returnQueue, 8);
            return count >= 0 && count <= 1000000 ? new QueueState(Marshal.ReadIntPtr(returnQueue), count) : default;
        }
        private void Warn(Exception ex) { if (!warned) { warned = true; log.LogWarning("Sentinel route check failed; native fallback: " + ex.Message); } }
        public void Dispose()
        {
            if (disposed) return; disposed = true;
            foreach (var subscription in subscriptions) subscription.Dispose(); subscriptions.Clear();
            try { update?.Dispose(); update = null; callback = null; }
            catch { lock (FailedReleaseRoots) FailedReleaseRoots.Add(this); }
        }
        private readonly struct QueueState
        { internal readonly IntPtr Buffer; internal readonly int Count; internal QueueState(IntPtr b, int c) { Buffer = b; Count = c; } }
        private sealed class Contact
        { internal int Attacker, Victim, Global; internal uint VictimGlobal; internal QueueState Before; }
    }
}
