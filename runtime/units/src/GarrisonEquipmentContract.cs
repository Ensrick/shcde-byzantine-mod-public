using System.Collections.Generic;
using System.Linq;
using SHCDESE.Interop;

namespace ByzantineUnits
{
    internal static class GarrisonEquipmentContract
    {
        internal static bool Matches(string key, IDictionary<eGoods, int> paid, int medium, bool horse)
        {
            if (paid == null || medium != ((key == "byzantine:cataphract" || key == "byzantine:icon_bearer") ? 1 : 0) ||
                horse != (key == "byzantine:cataphract")) return false;
            var expected = new Dictionary<eGoods, int>();
            switch (key)
            {
                case "byzantine:sentinel": expected[eGoods.STORED_BOWS] = 1; expected[eGoods.STORED_LEATHER_ARMOUR] = 1; break;
                case "byzantine:vanguard": expected[eGoods.STORED_SWORDS] = 1; break;
                case "byzantine:cataphract": expected[eGoods.STORED_MACES] = 1; break;
                case "byzantine:icon_bearer": expected[eGoods.STORED_SWORDS] = 1; break;
                case "byzantine:fire_siphoner": expected[eGoods.STORED_PITCH_REFINED] = 1; break;
                case "byzantine:varangian": break;
                default: return false;
            }
            return paid.Count == expected.Count && expected.All(pair =>
                paid.TryGetValue(pair.Key, out int amount) && amount == pair.Value);
        }
    }
}
