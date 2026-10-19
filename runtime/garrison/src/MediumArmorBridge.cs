using System;
using System.Reflection;

namespace StrongholdStaticPreview
{
    // Optional economy dependency: absent/disabled/unready Medium blocks only
    // the two Medium-equipped units. Never borrow native Leather or Heavy stock.
    internal static class MediumArmorBridge
    {
        private static Func<int, int> stock;
        private static Func<int, string, uint, bool> consume;
        private static bool Resolve()
        {
            if (stock != null && consume != null) return true;
            foreach (var assembly in AppDomain.CurrentDomain.GetAssemblies())
            {
                if (assembly.GetName().Name != "ByzantineArmorerUI") continue;
                Type api = assembly.GetType("ByzantineArmorerUI.MediumRecruitmentApi");
                if (api?.GetField("CapabilityVersion")?.GetRawConstantValue() is int version && version == 1)
                {
                    stock = (Func<int, int>)Delegate.CreateDelegate(typeof(Func<int, int>), api.GetMethod("Stock"));
                    consume = (Func<int, string, uint, bool>)Delegate.CreateDelegate(typeof(Func<int, string, uint, bool>), api.GetMethod("ConsumeReserved"));
                    return true;
                }
            }
            return false;
        }
        internal static int Stock(int owner) => Resolve() ? stock(owner) : -1;
        internal static bool Consume(int owner, string key, uint global) => Resolve() && consume(owner, key, global);
    }
}
