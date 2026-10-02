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
        private readonly Dictionary<uint, HopliteStepSchedule> schedules = new Dictionary<uint, HopliteStepSchedule>();
        private bool disposed, faulted;
        internal long ShortenedSteps { get; private set; }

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

        private void Reset() { lock (engineLock) schedules.Clear(); }

        private void OnTick(int tick)
        {
            if (disposed || faulted) return;
            try
            {
                if (GameNetworkAPI.IsMultiplayerGame()) { Reset(); return; }
                lock (engineLock)
                {
                    Span<GameUnit> units = GameUnitManagerAPI.Instance.GetUnitsAsSpan();
                    HashSet<uint> seen = new HashSet<uint>();
                    for (int index = 0; index < units.Length; index++)
                    {
                        ref GameUnit unit = ref units[index];
                        if (unit.r_AliveState != AliveState.IsAlive || unit.r_GlobalId == 0 ||
                            unit.r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN || resolve(index + 1) != "byzantine:hoplite") continue;
                        seen.Add(unit.r_GlobalId);
                        if (!schedules.TryGetValue(unit.r_GlobalId, out HopliteStepSchedule schedule))
                        { schedule = new HopliteStepSchedule(); schedules.Add(unit.r_GlobalId, schedule); }
                        bool walking = unit.r_AIState == 101;
                        bool eligible = walking && (unit.r_PathPlanStateBitFlags == 2 || unit.r_PathPlanStateBitFlags == 4) &&
                            unit.r_CurrentPathPlanIndex < unit.r_PathPlanLength &&
                            unchecked((short)unit.r_SpeedBonus) == 0 &&
                            unit.r_CurrentSpeed == GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_PIKEMAN);
                        int active = unit.r_CurrentSpeed2;
                        int next = schedule.Apply(unit.r_AliveTicks1, active, eligible, walking);
                        if (next != active)
                        {
                            unit.r_CurrentSpeed2 = (ushort)next;
                            if (next < active) ShortenedSteps++;
                        }
                    }
                    foreach (uint global in schedules.Keys.Where(g => !seen.Contains(g)).ToArray()) schedules.Remove(global);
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
