using RedBird.Abstractions.Hooks;
using RedBird.Abstractions.Hooks.Transaction;
using RedBird.Backends.NativeX64;
using RedBird.Core.Memory;
using RedBird.X64.Hooks;
using RedBird.X64.Hooks.Transaction;
using System;
using System.Collections.Generic;
using ByzantineMountedHybrid;

// Other owners' native patches, installed with the same RedBird transaction API the Script
// Extender and other mods use. Stubs execute the displaced instructions and jump back, so
// native behavior is unchanged; installation, displaced lengths and restoration are real.
internal sealed class InlineOwners : IDisposable
{
    private readonly HookTransaction transaction;
    internal readonly List<HookHandle<X64InlineHook>> Handles = new List<HookHandle<X64InlineHook>>();
    private bool disposed;
    internal InlineOwners(IntPtr module, string name, params int[] rvas)
    {
        transaction = new HookTransaction(ScanRegion.FromModule(module, name), null,
            new HookTransactionOptions {OwnsHooks=true, FailureMode=TransactionFailureMode.RollbackAndThrow,
                Backend=new NativeDetourBackend(new NativeDetourOptions {SuspendThreadsDuringPatch=false})});
        try
        {
            foreach (int rva in rvas)
            {
                var handle = new HookHandle<X64InlineHook>();
                transaction.AddInline(handle, HookTarget.FromRva((ulong)rva), (asm, displaced, _) => { foreach (var i in displaced) asm.AddInstruction(i); },
                    name: name + "-" + rva.ToString("X"));
                Handles.Add(handle);
            }
            if (!transaction.Commit().IsCompleteSuccess || Handles.Exists(h => !h.IsInstalled))
                throw new InvalidOperationException(name + " fixture did not attach.");
        }
        catch { transaction.Dispose(); throw; }
    }
    public void Dispose() { if (disposed) return; disposed = true; transaction.Dispose(); }
}

// A pathing fix's entry detour on the region graph query (0xE2610) and a wildlife fix's
// 18-byte inline hook on the eligibility entry (0x1867A0): the two call-only functions.
internal sealed class CallOnlyOwners : IDisposable
{
    private readonly DetourHandle<NativeWorld.Graph> graph = new DetourHandle<NativeWorld.Graph>();
    private readonly NativeWorld.Graph callback;
    private readonly HookTransaction transaction;
    private readonly InlineOwners eligible;
    internal int GraphCalls;
    private bool disposed;
    internal CallOnlyOwners(IntPtr module)
    {
        callback = (path, player, from, to, mode) => { GraphCalls++; return graph.Original(path, player, from, to, mode); };
        transaction = new HookTransaction(ScanRegion.FromModule(module, "foreign graph detour fixture"), null,
            new HookTransactionOptions {OwnsHooks=true, FailureMode=TransactionFailureMode.RollbackAndThrow,
                Backend=new NativeDetourBackend(new NativeDetourOptions {SuspendThreadsDuringPatch=false})});
        try
        {
            transaction.AddDetour(graph, HookTarget.FromRva(0x0E2610), callback);
            if (!transaction.Commit().IsCompleteSuccess || !graph.IsInstalled)
                throw new InvalidOperationException("Foreign graph detour fixture did not attach.");
            eligible = new InlineOwners(module, "foreign eligibility inline fixture", 0x1867A0);
        }
        catch { transaction.Dispose(); throw; }
    }
    internal int EligibleDisplaced => eligible.Handles[0].Hook.DisplacedByteCount;
    public void Dispose() { if (disposed) return; disposed = true; eligible?.Dispose(); transaction.Dispose(); GC.KeepAlive(callback); }
}
