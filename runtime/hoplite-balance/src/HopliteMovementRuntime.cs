using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;

namespace ByzantineStats
{
    internal sealed unsafe class HopliteMovementRuntime : IDisposable
    {
        private readonly ManualLogSource log;
        private readonly Func<int, string> resolve;
        private readonly object engineLock;
        private bool disposed, faulted;
        internal long SpeedApplications { get; private set; }
        // Keep the previous diagnostic accessor callable by older source builds.
        internal long ShortenedSteps => SpeedApplications;

        internal HopliteMovementRuntime(ManualLogSource log, Func<int, string> resolve)
        {
            this.log = log; this.resolve = resolve;
            engineLock = typeof(global::EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)
                ?.GetValue(null) ?? throw new MissingFieldException("EngineInterface.threadLock");
            if (!ModSaveDataAPI.Instance.RegisterModDataHandler("ByzantineHopliteBalance.MovementReset",
                _ => new byte[0], (bytes, context) => Reset(), Reset))
                throw new InvalidOperationException("Hoplite movement reset key is already registered.");
            GameTimeManagerAPI.Instance.OnTick += OnTick;
        }

        // Retain the old empty save key for existing maps. No pending wait is
        // stored or edited: native movement owns all recalculation and modifiers.
        private void Reset() { }

        private void OnTick(int tick)
        {
            if (disposed || faulted) return;
            try
            {
                if (GameNetworkAPI.IsMultiplayerGame()) { Reset(); return; }
                lock (engineLock)
                {
                    Span<GameUnit> units = GameUnitManagerAPI.Instance.GetUnitsAsSpan();
                    for (int index = 0; index < units.Length; index++)
                    {
                        ref GameUnit unit = ref units[index];
                        if (unit.r_AliveState != AliveState.IsAlive || unit.r_GlobalId == 0 ||
                            unit.r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN || resolve(index + 1) != "byzantine:hoplite") continue;
                        int carrierBase = GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_PIKEMAN);
                        int targetBase = GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_SPEARMAN);
                        bool walking = unit.r_AIState == 101 || unit.r_AIState == 105 || unit.r_AIState == 122;
                        bool eligible = walking && targetBase >= 0 && targetBase <= 6 &&
                            (unit.r_PathPlanStateBitFlags == 2 || unit.r_PathPlanStateBitFlags == 4) &&
                            unit.r_CurrentPathPlanIndex < unit.r_PathPlanLength &&
                            (unit.r_CurrentSpeed == carrierBase || unit.r_CurrentSpeed == targetBase);
                        if (eligible && unit.r_CurrentSpeed != targetBase)
                        {
                            // r_CurrentSpeed2 can include a formation maximum,
                            // not just additive terrain. Leave it completely
                            // untouched; native 0x19B260 reads this base at the
                            // next attempt and computes the proper Spearman wait.
                            unit.r_CurrentSpeed = (ushort)targetBase;
                            SpeedApplications++;
                        }
                    }
                }
            }
            catch (Exception ex)
            {
                faulted = true;
                log.LogError("Hoplite movement adjustment stopped; combat stats remain active: " + ex);
            }
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            GameTimeManagerAPI.Instance.OnTick -= OnTick;
            ModSaveDataAPI.Instance.UnregisterModDataHandler("ByzantineHopliteBalance.MovementReset");
            Reset();
        }
    }
}
