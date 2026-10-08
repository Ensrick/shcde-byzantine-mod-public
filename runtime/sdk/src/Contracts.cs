using SHCDESE.API;
using SHCDESE.Detours;
using SHCDESE.EventAPI;
using SHCDESE.GameGlobals;
using System;
using System.Reflection;

namespace ByzantineSdk;

/// <summary>
/// Everything this SDK needs from the Script Extender that a compile-time reference cannot guarantee.
/// Checked once at plugin load with one log line, so a future Script Extender that renames or drops
/// one of them is reported by name at startup instead of failing silently at first use. The same list
/// is asserted offline against a candidate SHCDESE.dll by tools/abi (AbiTests sdk-contracts).
/// </summary>
internal static class Contracts
{
    internal static readonly (string Name, Func<bool> Present)[] All =
    {
        ("R3EventHook`1.Raise(T) [internal, reflection]", () => typeof(R3EventHook<MapperStartedEventArgs>).GetMethod("Raise",
            BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public, null, new[] { typeof(MapperStartedEventArgs) }, null) != null),
        ("BulkUnitDetours.c_game_unit_transition_hook2_c_game_player_buy_eu_mercenary", () =>
            typeof(BulkUnitDetours).GetField("c_game_unit_transition_hook2_c_game_player_buy_eu_mercenary", BindingFlags.Public | BindingFlags.Static) != null),
        ("GameGlobalsManager.UnitEUGoldCostTableRVA", () => typeof(GameGlobalsManager).GetField("UnitEUGoldCostTableRVA") != null),
        ("GameGlobalsManager.UnitEUGoodTypeCostsTableRVA", () => typeof(GameGlobalsManager).GetField("UnitEUGoodTypeCostsTableRVA") != null),
        ("EngineInterface.threadLock [private, reflection]", () => typeof(global::EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic) != null),
        ("MainViewModel.instance [private, reflection]", () => typeof(CrusaderDE.MainViewModel).GetField("instance", BindingFlags.NonPublic | BindingFlags.Static) != null),
    };

    internal static void Verify()
    {
        int missing = 0;
        foreach (var (name, present) in All)
        {
            bool ok;
            try { ok = present(); } catch { ok = false; }
            if (!ok) { missing++; LogHelper.Error("Script Extender contract missing: " + name); }
        }
        if (missing == 0) LogHelper.Information($"All {All.Length} Script Extender contracts present.");
    }
}
