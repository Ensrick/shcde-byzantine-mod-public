using RedBird.Abstractions.Hooks;
using RedBird.Abstractions.Hooks.Transaction;
using RedBird.Backends.NativeX64;
using RedBird.Core.Memory;
using RedBird.X64.Assembly;
using RedBird.X64.Hooks;
using RedBird.X64.Hooks.Context;
using RedBird.X64.Hooks.Transaction;
using System;

namespace ByzantineSdk;

/// <summary>
/// The two native barracks candidate hooks the fork registered inside the Script Extender's
/// BulkBuildingDetours transaction, ported 1:1 into a transaction of our own (the same public RedBird
/// API ByzantineUnits' FireDamageHook uses). The patterns, RVAs and callbacks are the fork's.
/// </summary>
internal sealed unsafe class NativeHooks : IDisposable
{
    // C0942: native is about to check the training ground's parent is a stone barracks.
    // RAX holds that parent ID; R8W holds training-ground type 0x38..0x3A.
    // A rejected candidate matches none of the native three type comparisons.
    internal const int FormationCandidateRva = 0xC0942;
    internal const string FormationCandidatePattern = "66 42 83 BC 29 DE CC 4C 06 09 75 21 66 41 83 F8 38 75 05 41 8B FB EB 15 66 41 83 F8 39";

    private readonly HookTransaction transaction;
    private static readonly ContextHookDelegate formationCallback = static ctx =>
    {
        if (!GameBarracksVariantAPI.ShouldUseTrainingGround((int)ctx.Pointer->RAX)) ctx.Pointer->R8 = 0;
    };

    internal NativeHooks(IntPtr module)
    {
        ulong imageBase = unchecked((ulong)module.ToInt64());
        var region = ScanRegion.FromModule(module, "CrusaderDE.dll (ByzantineSdk barracks candidates)");
        transaction = new HookTransaction(region, null, new HookTransactionOptions
        {
            FailureMode = TransactionFailureMode.RollbackAndThrow,
            Backend = new NativeDetourBackend(new NativeDetourOptions { SuspendThreadsDuringPatch = false }),
            OwnsHooks = true,
        });
        try
        {
            NativeBarracksFinderHook.RegisterHook(transaction, SeCompat.FinderHook, imageBase + NativeBarracksFinderHook.EntryRva,
                GameBarracksVariantAPI.IsVariant, ex => LogHelper.Error(ex, "Native barracks candidate lookup failed"));
            transaction.AddContextHook(SeCompat.FormationHook, FormationCandidatePattern, formationCallback,
                new ContextHookOptions { Registers = X64SmartCPUContextRegs.Volatile });
            CommitResult result = transaction.Commit();
            if (!result.IsCompleteSuccess || !SeCompat.FinderHook.IsInstalled || !SeCompat.FormationHook.IsInstalled ||
                SeCompat.FinderHook.ResolvedAddress != imageBase + NativeBarracksFinderHook.EntryRva ||
                SeCompat.FormationHook.ResolvedAddress != imageBase + FormationCandidateRva)
                throw new InvalidOperationException("Barracks candidate hooks did not install at their audited addresses: " + result);
        }
        catch
        {
            Dispose();
            throw;
        }
    }

    public void Dispose() => transaction.Dispose();
}
