using RedBird.Abstractions.Hooks.Transaction;
using RedBird.Abstractions.Hooks;
using RedBird.Backends.NativeX64;
using RedBird.Core.Memory;
using RedBird.X64.Hooks.Transaction;
using System;
using ByzantineMountedHybrid;

// The installed Fire Siphoner uses this exact RedBird entry-detour mechanism.
// Its callback identity/gameplay is a forwarding stand-in; native entry and
// Original trampoline, installation backend and lifetime are real.
internal sealed class ExistingQueryOwner : IDisposable
{
    private readonly DetourHandle<HybridController.QueryFn> handle = new DetourHandle<HybridController.QueryFn>();
    private readonly HookTransaction transaction;
    private readonly HybridController.QueryFn callback;
    internal int Calls;
    internal ExistingQueryOwner(IntPtr module)
    {
        callback=(p,id)=>{Calls++;return handle.Original(p,id);};
        transaction=new HookTransaction(ScanRegion.FromModule(module,"real prior-query fixture"),null,
            new HookTransactionOptions {OwnsHooks=true,FailureMode=TransactionFailureMode.RollbackAndThrow,
                Backend=new NativeDetourBackend(new NativeDetourOptions {SuspendThreadsDuringPatch=false})});
        try
        {
            transaction.AddDetour(handle,HookTarget.FromRva(HybridController.QueryRva),callback);
            if(!transaction.Commit().IsCompleteSuccess || !handle.IsInstalled)
                throw new InvalidOperationException("Prior query fixture did not attach.");
        }
        catch {transaction.Dispose();throw;}
    }
    public void Dispose()=>transaction.Dispose();
}
