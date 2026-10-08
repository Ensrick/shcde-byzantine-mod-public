using BepInEx.Logging;
using PolyHook2.Managed;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.InteropServices;

namespace ByzantineIconBearer
{
    internal sealed unsafe class IconBearerController : IDisposable
    {
        internal const int HealerUpdate = 0x174100, SwordUpdate = 0x1483F0, ActiveUnit = 0x9302C4;
        internal const int SelectionGate = 0x1969B0, ImageLength = SelectionGate + 51;
        private const string SelectionHash = "04b2b2dbf84f110966d43e1bc63ed84e86ff933311a3a4b845710ae4969d062d";
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] internal delegate long SelectionDelegate(IntPtr manager);
        private const string HealerHash = "214f5dc0d4bd8b1b2ddb31d34316fcd3814d3a85ff564b01777af05688212c6f";
        private const string SwordHash = "bb3a0176d284c3cd271444b9e5bd81d9f2947335f9c6f8512804d7e51121c6de";
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] internal delegate void UpdateDelegate();
        private static readonly List<IconBearerController> FailedRoots = new List<IconBearerController>();
        private readonly IdentityAdapter identity;
        private readonly ManualLogSource log;
        private readonly object engineLock;
        private readonly Dictionary<uint, Motion> motion = new Dictionary<uint, Motion>();
        private readonly Dictionary<uint, MeleeFlag> meleeFlags = new Dictionary<uint, MeleeFlag>();
        private X64ManagedFunctionDetour<UpdateDelegate> hook;
        private UpdateDelegate callback, fighter;
        private X64ManagedFunctionDetour<SelectionDelegate> selectionHook;
        private SelectionDelegate selectionCallback;
        private IntPtr nativeManager, localPlayer;
        private int selectionRecords;
        private IntPtr active;
        private bool disposed, warned;
        internal sealed class Motion
        {
            internal uint Global, Started, LastBeat;
            internal int State, Variant, Speed, Facing, Target, Delay;
            internal uint Counter;
        }
        private sealed class MeleeFlag { internal int Id; internal ushort Original; }
        private void EnableMelee(int id, GameUnit* u)
        {
            // Spawn initializer 19A240 copies table 32B960 into unit+2CC:
            // Healer=0, Swordsman=1. Common native targeting 195170 gates on this flag.
            // Change only the exact live unit, never that shared type table.
            var flag = (ushort*)((byte*)u + 0x2CC);
            if (!meleeFlags.ContainsKey(u->r_GlobalId))
                meleeFlags.Add(u->r_GlobalId, new MeleeFlag { Id = id, Original = *flag });
            *flag = 1;
        }
        private void RestoreMelee(int id)
        {
            if (!GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* u) || u == null ||
                !meleeFlags.TryGetValue(u->r_GlobalId, out MeleeFlag record) || record.Id != id) return;
            var flag = (ushort*)((byte*)u + 0x2CC);
            if (*flag == 1) *flag = record.Original;
            meleeFlags.Remove(u->r_GlobalId);
        }
        private static void EnsureSpeed(GameUnit* u)
        {
            int live = GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_BEDOUIN_HEALER);
            int crossbow = GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_XBOWMAN);
            int target = IconBearerRule.DefaultSpeed(live, crossbow);
            // Only correct the carrier baseline; preserve other live per-unit speed overrides.
            // Repeat after dispatch because path reinitialization can restore the native baseline.
            if (u->r_CurrentSpeed == live && target != live)
            {
                u->r_CurrentSpeed2 = (ushort)Math.Max(0, Math.Min(32767, (int)u->r_CurrentSpeed2 + target - live));
                u->r_CurrentSpeed = (ushort)target;
            }
        }
        internal IconBearerController(ManualLogSource log, IdentityAdapter identity)
        {
            this.log = log; this.identity = identity;
            engineLock = typeof(global::EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)
                ?.GetValue(null) ?? throw new MissingFieldException("EngineInterface.threadLock");
        }
        internal void Install(IntPtr module, ReadOnlySpan<byte> image)
        {
            ByzantineUnits.NativeGuard.RequirePinnedDll(module);
            ByzantineUnits.NativeGuard.RequireImageBytes(image, SelectionGate, 51, SelectionHash, "Healer-only attack-order gate");
            var gateBytes = new byte[32]; Marshal.Copy(module + SelectionGate, gateBytes, 0, gateBytes.Length);
            for (int i = 0; i < gateBytes.Length; i++) if (gateBytes[i] != image[SelectionGate + i])
                throw new InvalidOperationException("Attack-order gate already detoured; refusing to replace another mod.");
            ByzantineUnits.NativeGuard.RequireImageBytes(image, HealerUpdate, 0xE8B, HealerHash, "Healer controller");
            ByzantineUnits.NativeGuard.RequireImageBytes(image, SwordUpdate, 0xFEF, SwordHash, "Swordsman controller");
            if (Marshal.SizeOf<GameUnit>() != 0x490 || Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_UnitChimp)).ToInt32() != 0x8A ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_AnimationTimer)).ToInt32() != 0x2AC ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_AIState)).ToInt32() != 0x2BC ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_CurrentSpeed)).ToInt32() != 0x348 ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_CurrentSpeed2)).ToInt32() != 0x346 ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_GlobalId)).ToInt32() != 0x94 ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_Direction)).ToInt32() != 0x50 ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_AliveState)).ToInt32() != 0x88)
                throw new InvalidOperationException("Icon Bearer native layout changed.");
            var live = new byte[32]; Marshal.Copy(module + HealerUpdate, live, 0, live.Length);
            for (int i = 0; i < live.Length; i++) if (live[i] != image[HealerUpdate + i])
                throw new InvalidOperationException("Healer controller already detoured; refusing to replace another mod.");
            Marshal.Copy(module + SwordUpdate, live, 0, live.Length);
            for (int i = 0; i < live.Length; i++) if (live[i] != image[SwordUpdate + i])
                throw new InvalidOperationException("Swordsman controller already detoured; refusing an unknown fighter route.");
            active = module + ActiveUnit; nativeManager = module + 0x67E8400; localPlayer = module + 0x88E3D70;
            fighter = Marshal.GetDelegateForFunctionPointer<UpdateDelegate>(module + SwordUpdate);
            callback = OnUpdate;
            hook = new X64ManagedFunctionDetour<UpdateDelegate>(unchecked((ulong)module.ToInt64()) + HealerUpdate, callback, true);
            if (!hook.IsHooked() || hook.Trampoline == null) throw new InvalidOperationException("Icon Bearer controller hook did not attach.");
            selectionCallback = OnHealerOnlySelection;
            selectionHook = new X64ManagedFunctionDetour<SelectionDelegate>(unchecked((ulong)module.ToInt64()) + SelectionGate, selectionCallback, true);
            if (!selectionHook.IsHooked() || selectionHook.Trampoline == null) throw new InvalidOperationException("Attack-order gate hook did not attach.");
            log.LogInfo("Icon Bearer exact-ID fighter controller ready; stock Healers unchanged. Crossbowman walk by default; sprint reserved for faster edited speed.");
        }
        // Native 08C5F0 rejects enemy orders when 1969B0 reports a Healer-only selection.
        // Keep the real counters/carrier IDs intact; exempt only a selected live local exact Icon Bearer.
        private long OnHealerOnlySelection(IntPtr manager)
        {
            long result = selectionHook.Trampoline(manager);
            if (result == 0 || manager != nativeManager) return result;
            try
            {
                lock (engineLock)
                {
                    int count = Marshal.ReadInt32(manager), player = Marshal.ReadInt32(localPlayer);
                    if (count < 2 || count > 10000 || player < 1 || player > 8) return result;
                    for (int id = 1; id < count; id++)
                    {
                        if (!GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* candidate) || candidate == null ||
                            candidate->r_UnitChimp != (eChimps)IconBearerRule.Carrier || candidate->r_AliveState != AliveState.IsAlive ||
                            *(ushort*)((byte*)candidate + 0x30) == 0 || *(ushort*)((byte*)candidate + 0x29C) != 0 || *(short*)((byte*)candidate + 0x92) != player ||
                            (candidate->r_AIState >= 108 && candidate->r_AIState <= 116) || !Exact(id, out GameUnit* u)) continue;
                        if (selectionRecords < 16) { selectionRecords++; log.LogInfo("[IBDIAG] stage=attack-order-eligible unit=" + id + " global=" + u->r_GlobalId + " nativeHealerOnly=1 effectiveHealerOnly=0"); }
                        return 0;
                    }
                }
            }
            catch (Exception ex)
            { if (!warned) { warned = true; log.LogError("Icon Bearer attack-order gate failed closed: " + ex); } }
            return result;
        }
        private bool Exact(int id, out GameUnit* unit)
        {
            unit = null;
            return !disposed && !GameNetworkAPI.IsMultiplayerGame() && identity.Exact(id, out int global) &&
                GameUnitManagerAPI.Instance.TryGetUnitById(id, out unit) && unit != null &&
                IconBearerRule.Routes(identity.Ready, false, true, (int)unit->r_GlobalId, global,
                    (int)unit->r_UnitChimp, unit->r_AliveState == AliveState.IsAlive);
        }
        private void OnUpdate()
        {
            UpdateDelegate original = hook?.Trampoline;
            if (original == null) return;
            bool called = false;
            try
            {
                lock (engineLock)
                {
                    int id = Marshal.ReadInt32(active);
                    if (!Exact(id, out GameUnit* u) || (u->r_AIState >= 108 && u->r_AIState <= 116))
                    { if (u != null) motion.Remove(u->r_GlobalId); RestoreMelee(id); called = true; original(); return; }
                    EnableMelee(id, u);
                    // State 7 is healing, not an attack. Do not dispatch a healing action or scan patients.
                    if (u->r_AIState == 7 || u->r_AIState == 2)
                    { u->r_AIState = 0; u->r_AnimationTimer = 0; }
                    EnsureSpeed(u);
                    called = true;
                    fighter(); // Reuse the native whole fighter FSM; keep carrier ID and all shared tables intact.
                    EnsureSpeed(u);
                    int state = u->r_AIState, variant = *(ushort*)((byte*)u + 0x37C);
                    if (IconBearerRule.Fighting(state))
                        *(int*)((byte*)u + 0x40) = IconBearerRule.Delay(state, variant, u->r_AnimationTimer);
                    uint beat = *(uint*)((byte*)u + 0x3C);
                    if (!motion.TryGetValue(u->r_GlobalId, out Motion m) || m.State != state ||
                        (IconBearerRule.Fighting(state) && (m.Variant != variant || u->r_AnimationTimer < m.Counter)) || beat < m.LastBeat)
                    {
                        if (motion.Count > 100000) motion.Clear();
                        m = new Motion { Global = u->r_GlobalId, Started = beat }; motion[u->r_GlobalId] = m;
                    }
                    m.State = state; m.Variant = variant; m.Speed = u->r_CurrentSpeed;
                    m.Counter = u->r_AnimationTimer;
                    m.Target = *(ushort*)((byte*)u + 0x33A); m.Delay = *(int*)((byte*)u + 0x40);
                    m.Facing = (int)u->r_Direction & 7; m.LastBeat = beat;
                }
            }
            catch (Exception ex)
            {
                if (!warned) { warned = true; log.LogError("Icon Bearer controller failed: " + ex); }
                // Never call two native controllers for the same update after one has begun.
                if (!called) original();
            }
        }
        internal bool Snapshot(int id, int global, out Motion copy)
        {
            copy = null;
            lock (engineLock)
            {
                if (!Exact(id, out GameUnit* u) || (u->r_AIState >= 108 && u->r_AIState <= 116) ||
                    u->r_GlobalId != (uint)global || !motion.TryGetValue((uint)global, out Motion m)) return false;
                copy = new Motion { Global = m.Global, Started = m.Started, LastBeat = m.LastBeat,
                    State = m.State, Variant = m.Variant, Speed = m.Speed, Facing = m.Facing, Counter = m.Counter, Target = m.Target, Delay = m.Delay };
                return true;
            }
        }
        public void Dispose()
        {
            disposed = true;
            if (selectionHook != null)
            {
                try { selectionHook.Dispose(); selectionHook = null; selectionCallback = null; }
                catch (Exception ex) { log.LogError("Attack-order detach failed: " + ex.Message); FailedRoots.Add(this); return; }
            }
            if (hook != null)
            {
                bool removed = false;
                try { hook.Dispose(); removed = true; }
                catch (Exception ex) { log.LogError("Controller detach failed: " + ex.Message); }
                if (!removed) { FailedRoots.Add(this); return; }
            }
            lock (engineLock)
            {
                var ids = new List<int>(); foreach (var record in meleeFlags.Values) ids.Add(record.Id);
                foreach (int id in ids) RestoreMelee(id);
                meleeFlags.Clear();
            }
            hook = null; callback = null; fighter = null; motion.Clear();
        }
    }
}
