// Ported from the Script Extender 2.12 fork's Garrison SDK extension (shcde-script-extender branch
// preserve/garrison-sdk-extension-2.12-fork, a725fe8). Logic is unchanged; only the namespace, the
// logger and three SE-internal touch points moved to SeCompat (runtime/sdk/PORTING.md).
using SHCDESE.Interop;
using System;
using SHCDESE.API;

namespace ByzantineSdk;

// A synchronous native scratch bill, not a persistent ManagedNativeArray override.
// The caller holds the engine lock. Managed cost dictionaries and override registries
// retain their ordinary values throughout queries and purchases.
internal static unsafe class NativeRecruitmentCosts
{
    internal static int Run(int* nativeGold, UnitGoodCosts* nativeGoods, eChimps paymentCarrier,
        int gold, UnitGoodCosts goods, Func<int> action)
    {
        int row = (int)paymentCarrier - (int)eChimps.CHIMP_TYPE_ARCHER;
        if ((uint)row >= 7) throw new ArgumentOutOfRangeException(nameof(paymentCarrier));
        if (nativeGold == null || nativeGoods == null) throw new InvalidOperationException("Native recruitment tables are unavailable.");
        int previousGold = nativeGold[(int)paymentCarrier];
        UnitGoodCosts previousGoods = nativeGoods[row];
        try
        {
            nativeGold[(int)paymentCarrier] = gold; nativeGoods[row] = goods;
            return action();
        }
        finally
        {
            nativeGoods[row] = previousGoods; nativeGold[(int)paymentCarrier] = previousGold;
        }
    }
}
