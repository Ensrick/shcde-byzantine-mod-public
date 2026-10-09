using System;
using System.Reflection;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineOrdnance
{
    /// <summary>Pinned legacy exact-tag contract, never a carrier-wide match.
    /// The signature and result are rechecked against the native global/owner/carrier.</summary>
    internal sealed unsafe class SupplyIdentityBridge
    {
        private readonly FieldInfo placement;
        private readonly PropertyInfo ready, key;
        private readonly MethodInfo read;
        internal SupplyIdentityBridge()
        {
            Type plugin = Type.GetType("ByzantineUnits.UnitsPlugin, ByzantineUnits", true);
            Type route = plugin.Assembly.GetType("ByzantineUnits.UnitPlacement", true);
            Type variant = plugin.Assembly.GetType("ByzantineUnits.UnitVariant", true);
            placement = plugin.GetField("placement", BindingFlags.Static | BindingFlags.NonPublic);
            ready = route.GetProperty("IsReady", BindingFlags.Instance | BindingFlags.NonPublic);
            key = variant.GetProperty("Key", BindingFlags.Instance | BindingFlags.Public);
            read = route.GetMethod("TryReadTag", BindingFlags.Instance | BindingFlags.NonPublic, null,
                new[] { typeof(int), typeof(int).MakeByRefType(), variant.MakeByRefType(), typeof(int).MakeByRefType(), typeof(int).MakeByRefType() }, null);
            if (placement?.FieldType != route || ready?.PropertyType != typeof(bool) || key?.PropertyType != typeof(string) || read?.ReturnType != typeof(bool))
                throw new InvalidOperationException("Units exact-tag ABI mismatch; logistics disabled.");
        }
        internal bool Ready => placement.GetValue(null) is object p && (bool)ready.GetValue(p);
        internal bool Read(int slot, out Soldier soldier, out GameUnit* native)
        {
            soldier = default; native = null;
            if (!Ready || !GameUnitManagerAPI.Instance.TryGetUnitById(slot, out native) || native == null ||
                native->r_AliveState != AliveState.IsAlive || native->r_CurrentHealth == 0 || native->r_GlobalId == 0 || native->r_GlobalId > int.MaxValue) return false;
            int owner = native->r_ControllableForPlayerId;
            if (owner < 1 || owner > 8) return false;
            object[] args = { slot, 0, null, -1, 0 };
            if (!(bool)read.Invoke(placement.GetValue(null), args) || (int)args[1] != (int)native->r_GlobalId) return false;
            string stable = (string)key.GetValue(args[2]); SupplyKind kind;
            if (stable == "byzantine:vanguard" && native->r_UnitChimp == eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER) kind = SupplyKind.Javelins;
            else if (stable == "byzantine:fire_siphoner" && native->r_UnitChimp == eChimps.CHIMP_TYPE_ARAB_GRENADIER) kind = SupplyKind.Fuel;
            else return false;
            soldier = new Soldier(native->r_GlobalId, owner, kind, true); return true;
        }
    }
}
