// Frozen original method text in a controlled SDK/tag/class context, not the full Unity plugin.
using System;
using System.Collections.Generic;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
namespace VanguardSourceBaseline
{
    internal sealed class UnitVariant { internal string Key; internal int Chimp; }
    internal sealed class ExactTags
    {
        private readonly Dictionary<int,UnitVariant> tags=new Dictionary<int,UnitVariant>();
        internal void Add(int global,string key,int chimp)=>tags.Add(global,new UnitVariant{Key=key,Chimp=chimp});
        internal bool TryGet(int global,out UnitVariant variant)=>tags.TryGetValue(global,out variant);
    }
    internal sealed class OriginalPlacementMethods
    {
        private readonly object engineLock=new object();
        private readonly ExactTags identities=new ExactTags();
        internal OriginalPlacementMethods(int global,string key,int chimp)=>identities.Add(global,key,chimp);
        internal unsafe bool TryReadVanguardMotion(int unitId, int global, out int delay, out int standardDelay)
        {
            delay = -1; standardDelay = -1;
            if (unitId <= 0 || global <= 0) return false;
            lock (engineLock)
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != (uint)global || unit->r_AliveState != AliveState.IsAlive ||
                    !identities.TryGet(global, out UnitVariant variant) || variant.Key != "byzantine:vanguard" ||
                    (int)unit->r_UnitChimp != variant.Chimp) return false;
                delay = unit->r_CurrentSpeed;
                standardDelay = GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_XBOWMAN);
                return delay >= 0 && delay <= 32767 && standardDelay >= 0 && standardDelay <= 32767;
            }
        }
    }
    internal static class OriginalGaitMethods
    {
        public static bool IsMovement(int owner) => owner == 2 || owner == 101 ||
            owner == 105 || owner == 122 || owner == 123 || owner == 124 || owner == 125;
        public static int Select(int nativeSlot, int mappedSlot, int owner, int facing,
            int currentDelay, int crossbowDelay, bool exactMotion, Func<int, bool> hasFrame)
        {
            if (hasFrame == null) throw new ArgumentNullException(nameof(hasFrame));
            if (!exactMotion || !IsMovement(owner) || nativeSlot < 0 || nativeSlot > 511 ||
                facing < 0 || facing > 7 || currentDelay < 0 || currentDelay > 32767 ||
                crossbowDelay < 0 || crossbowDelay > 32767) return mappedSlot;
            int kit = (nativeSlot / 128) & 1;
            int phase = (nativeSlot % 128) / 8;
            bool fasterThanStandard = currentDelay < crossbowDelay;
            int chosen = (fasterThanStandard ? 256 : 0) + kit * 128 + phase * 8 + facing;
            return hasFrame(chosen) ? chosen : mappedSlot;
        }
    }
}
