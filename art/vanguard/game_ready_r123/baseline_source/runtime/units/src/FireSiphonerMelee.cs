using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;

namespace ByzantineUnits
{
    /// <summary>Exact-identity animation cadence only. No attack audio or damage-rate edits.</summary>
    internal sealed unsafe class FireSiphonerMelee : IDisposable
    {
        private readonly UnitPlacement placement;
        private readonly ManualLogSource log;
        private readonly Action<int> tick;
        private bool disposed, warned;

        internal static bool HasArt(IEnumerable<VariantArt> arts)
        {
            foreach (VariantArt art in arts) if (art.Variant.Key == FireSiphonerFlames.Key) return true;
            return false;
        }

        internal FireSiphonerMelee(ManualLogSource log, UnitPlacement placement, IntPtr module, ReadOnlySpan<byte> image)
        {
            this.log = log; this.placement = placement;
            NativeGuard.RequirePinnedDll(module);
            tick = OnTick;
            try { GameTimeManagerAPI.Instance.OnTick += tick; }
            catch { Dispose(); throw; }
            log.LogInfo("Fire Siphoner melee animation ready: two updates per phase; no custom attack sounds. Animation cadence does not change melee DPS.");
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
                        unit.N0000005B = 1; // Visual phase duration only, not a damage interval.
                }
            }
            catch (Exception ex)
            {
                if (!warned) { warned = true; log.LogWarning("Fire Siphoner melee animation adjustment failed: " + ex.Message); }
            }
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            GameTimeManagerAPI.Instance.OnTick -= tick;
        }
    }
}
