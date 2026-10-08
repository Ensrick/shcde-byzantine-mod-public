using RedBird.Abstractions.Hooks;
using RedBird.Abstractions.Hooks.Transaction;
using RedBird.X64.Hooks;
using SHCDESE.EventAPI;
using SHCDESE.GameGlobals;
using SHCDESE.Interop;
using System;
using System.Reflection;

namespace ByzantineSdk;

/// <summary>
/// The only places where the ported Garrison SDK touches what used to be Script Extender internals.
/// Each is either public in the official SE 2.14 or one named reflection contract that
/// tools/abi/AbiTests and the startup log check (runtime/sdk/PORTING.md, "Contracts").
/// </summary>
internal static unsafe class SeCompat
{
    /// <summary>Was BulkBuildingDetours.c_game_barracks_variant_find_candidate_hook in the fork.</summary>
    internal static readonly HookHandle<X64FunctionCloneHook> FinderHook = new();
    /// <summary>Was BulkBuildingDetours.c_game_barracks_variant_formation_candidate_hook in the fork.</summary>
    internal static readonly HookHandle<X64InlineHook> FormationHook = new();

    private static IntPtr module;

    /// <summary>Set from the Script Extender's library-loaded context before any API initializes.</summary>
    internal static void SetModule(IntPtr handle) => module = handle;

    /// <summary>
    /// Was GameUnitManagerAPI.WithNativeRecruitmentCosts in the fork. The Script Extender builds its own
    /// cost-table views from these same public globals: module base + UnitEUGoldCostTableRVA (30 Int32,
    /// indexed by chimp type) and module base + UnitEUGoodTypeCostsTableRVA (7 UnitGoodCosts rows).
    /// </summary>
    internal static int WithNativeRecruitmentCosts(eChimps paymentCarrier, int gold, UnitGoodCosts goods, Func<int> action)
    {
        var globals = GameGlobalsManager.Instance;
        if (module == IntPtr.Zero || globals.UnitEUGoldCostTableRVA == 0 || globals.UnitEUGoodTypeCostsTableRVA == 0)
            throw new InvalidOperationException("Native recruitment cost tables are unavailable.");
        ulong baseAddress = unchecked((ulong)module.ToInt64());
        return NativeRecruitmentCosts.Run((int*)(baseAddress + globals.UnitEUGoldCostTableRVA),
            (UnitGoodCosts*)(baseAddress + globals.UnitEUGoodTypeCostsTableRVA), paymentCarrier, gold, goods, action);
    }

    /// <summary>
    /// R3EventHook&lt;T&gt;.Raise is internal to the Script Extender; the fork raised these events from
    /// inside it. Bound once per event type by name and exact signature; a missing method fails at
    /// startup (Contracts.Verify) instead of at the first event.
    /// </summary>
    internal static void Raise<T>(R3EventHook<T> hook, T args) where T : EventHookBase => Raiser<T>.Invoke(hook, args);

    private static class Raiser<T> where T : EventHookBase
    {
        internal static readonly Action<R3EventHook<T>, T> Invoke = Bind();
        private static Action<R3EventHook<T>, T> Bind()
        {
            MethodInfo raise = typeof(R3EventHook<T>).GetMethod("Raise", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public,
                null, new[] { typeof(T) }, null) ?? throw new MissingMethodException(typeof(R3EventHook<T>).FullName, "Raise");
            return (Action<R3EventHook<T>, T>)Delegate.CreateDelegate(typeof(Action<R3EventHook<T>, T>), raise);
        }
    }
}
