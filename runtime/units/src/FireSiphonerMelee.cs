using BepInEx.Logging;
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
    /// <summary>Exact identity cadence and confirmed-contact mace audio. No shared type/table edits.</summary>
    internal sealed unsafe class FireSiphonerMelee : IDisposable
    {
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void SoundDelegate(IntPtr manager, int x, int y, int sound);
        private readonly UnitPlacement placement;
        private readonly ManualLogSource log;
        private readonly SoundDelegate sound;
        private readonly IntPtr soundManager;
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly ThreadLocal<Stack<Contact>> contacts = new ThreadLocal<Stack<Contact>>(() => new Stack<Contact>());
        private readonly Action<int> tick;
        private bool disposed, warned;
        private int impacts, kills;

        internal static bool HasArt(IEnumerable<VariantArt> arts)
        {
            foreach (VariantArt art in arts) if (art.Variant.Key == FireSiphonerFlames.Key) return true;
            return false;
        }

        internal FireSiphonerMelee(ManualLogSource log, UnitPlacement placement, IntPtr module, ReadOnlySpan<byte> image)
        {
            this.log = log; this.placement = placement;
            NativeGuard.RequirePinnedDll(module);
            NativeGuard.RequireImageBytes(image, 0x2960, 48,
                "704036f91d6edd6661276b74215efe831f90a8c822473f4894340d3adeb5cf81", "native positional mace sound");
            sound = Marshal.GetDelegateForFunctionPointer<SoundDelegate>(IntPtr.Add(module, 0x2960));
            soundManager = IntPtr.Add(module, 0x64C4490);
            tick = OnTick;
            try
            {
                subscriptions.Add(UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Subscribe(OnMelee));
                GameTimeManagerAPI.Instance.OnTick += tick;
            }
            catch { Dispose(); throw; }
            log.LogInfo("Fire Siphoner melee ready: two updates per phase instead of three; macebasic hit/kill accents on verified native HP loss. Exact identity only.");
        }

        private void OnTick(int ignored)
        {
            if (disposed || !placement.IsReady || GameNetworkAPI.IsMultiplayerGame()) return;
            try
            {
                Span<GameUnit> units = GameUnitManagerAPI.Instance.GetUnitsAsSpan();
                for (int i = 0; i < units.Length; i++)
                {
                    ref GameUnit unit = ref units[i];
                    if ((unit.r_AIState == 106 || unit.r_AIState == 107) && unit.r_AliveState == AliveState.IsAlive &&
                        unit.r_GlobalId > 0 && unit.r_GlobalId <= int.MaxValue &&
                        placement.IsLiveFireSiphoner(i + 1, (int)unit.r_GlobalId, out _))
                        unit.N0000005B = 1; // Native elapsed > duration: 1 means two ticks. Never skip a phase/contact.
                }
            }
            catch (Exception ex) { Warn(ex); }
        }

        private void OnMelee(UnitTakeDamageByMeleeEventArgs args)
        {
            if (disposed || args == null || GameNetworkAPI.IsMultiplayerGame()) return;
            try
            {
                var stack = contacts.Value;
                if (args.Phase == EventHookPhase.Pre)
                {
                    if (stack.Count >= 16) stack.Clear();
                    var item = new Contact { Attacker = args.AttackingUnitId, Victim = args.DamagedUnitId };
                    if (!args.SkipOriginalFunction && placement.TryReadTag(item.Attacker, out int global, out UnitVariant variant, out _, out _) &&
                        variant.Key == FireSiphonerFlames.Key && placement.IsLiveFireSiphoner(item.Attacker, global, out int state) && state == 106 &&
                        GameUnitManagerAPI.Instance.TryGetUnitById(item.Victim, out GameUnit* victim) && victim != null && victim->r_CurrentHealth > 0)
                    { item.Global = global; item.VictimGlobal = victim->r_GlobalId; item.Health = victim->r_CurrentHealth; }
                    stack.Push(item); return;
                }
                if (args.Phase != EventHookPhase.Post || stack.Count == 0) return;
                Contact observed = stack.Pop();
                if (observed.Attacker != args.AttackingUnitId || observed.Victim != args.DamagedUnitId) { stack.Clear(); return; }
                if (observed.Global <= 0 || !placement.IsLiveFireSiphoner(observed.Attacker, observed.Global, out _) ||
                    !GameUnitManagerAPI.Instance.TryGetUnitById(observed.Victim, out GameUnit* target) || target == null ||
                    target->r_GlobalId != observed.VictimGlobal || target->r_CurrentHealth >= observed.Health) return;
                // 185 is the game's macebasic_01..03 group. Native victim death voices remain.
                sound(soundManager, target->r_CurrentTilePositionX, target->r_CurrentTilePositionY, 185);
                if (target->r_CurrentHealth == 0) kills++; else impacts++;
                if (impacts + kills <= 4 || (impacts + kills) % 64 == 0)
                    log.LogInfo("Fire Siphoner mace accents: hits=" + impacts + ", kills=" + kills + ".");
            }
            catch (Exception ex) { Warn(ex); }
        }
        private void Warn(Exception ex)
        { if (!warned) { warned = true; log.LogWarning("Fire Siphoner melee adjustment failed: " + ex.Message); } }
        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            GameTimeManagerAPI.Instance.OnTick -= tick;
            foreach (IDisposable subscription in subscriptions) subscription.Dispose();
            subscriptions.Clear(); contacts.Dispose();
        }
        private sealed class Contact
        { internal int Attacker, Victim, Global; internal uint VictimGlobal, Health; }
    }
}
