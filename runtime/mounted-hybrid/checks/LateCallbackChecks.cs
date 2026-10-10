using System;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using ByzantineMountedHybrid;

internal static unsafe class LateCallbackChecks
{
    internal static void Run(HybridController controller,IntPtr module,IntPtr record,byte[] initial,
        ExistingQueryOwner queryOwner,Action<bool,string> need,Func<int> shots)
    {
        const BindingFlags flags=BindingFlags.Instance|BindingFlags.NonPublic;
        var gate=typeof(HybridController).GetField("engineLock",flags).GetValue(controller);
        var callback=(HybridController.UpdateFn)typeof(HybridController).GetField("updateCallback",flags).GetValue(controller);
        var query=(HybridController.QueryFn)typeof(HybridController).GetField("queryCallback",flags).GetValue(controller);
        var shoot=(HybridController.ShootFn)typeof(HybridController).GetField("shootCallback",flags).GetValue(controller);
        void Prepare()
        {
            initial.CopyTo(new Span<byte>((void*)record,0x490));Marshal.WriteInt32(record+0x3C,122);
            Marshal.WriteInt32(module+0x9302C4,3);Marshal.WriteInt32(module+0x9302CC,0);
        }
        Prepare();Exception thrown=null;using var started=new ManualResetEventSlim();
        var worker=new Thread(()=>{started.Set();try{callback();}catch(Exception ex){thrown=ex;}}){IsBackground=true};
        int before=queryOwner?.Calls??0;
        lock(gate)
        {
            worker.Start();need(started.Wait(2000),"late callback worker started");
            need(SpinWait.SpinUntil(()=> (worker.ThreadState & ThreadState.WaitSleepJoin)!=0,2000),
                "actual callback is queued on the engine lock before detach");
            controller.Dispose();
        }
        need(worker.Join(2000)&&thrown==null&&!(bool)typeof(HybridController).GetField("faulted",flags).GetValue(controller),
            "queued callback survives teardown without null/freed trampoline or swallowed fault");
        var late=new ReadOnlySpan<byte>((void*)record,0x490).ToArray();int lateQueries=(queryOwner?.Calls??0)-before;
        Prepare();before=queryOwner?.Calls??0;
        Marshal.GetDelegateForFunctionPointer<HybridController.UpdateFn>(module+HybridController.UpdateRva)();
        need(new ReadOnlySpan<byte>((void*)record,0x490).SequenceEqual(late),
            "late detached callback produces byte-identical original native carrier output");
        if(queryOwner!=null)need(queryOwner.Calls-before==lateQueries&&lateQueries>0,
            "late callback forwards native query the same number of times as one original update");
        before=queryOwner?.Calls??0;query(module+0x67E8400,3);
        if(queryOwner!=null)need(queryOwner.Calls==before+1,"already-entered query callback retains exactly-once forwarder after detach");
        before=shots();shoot(3);need(shots()==before+1,"already-entered shot callback retains exactly-once forwarder after detach");
        controller.Dispose(); // Idempotent: never detach a later owner's entry.
    }
}
