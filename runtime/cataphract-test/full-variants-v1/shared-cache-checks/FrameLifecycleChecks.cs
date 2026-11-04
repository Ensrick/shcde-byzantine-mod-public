using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading;
using ByzantineCataphractTest;
using Cache=ByzantineCataphractVariants.NativeLayerCache;

internal static class FrameLifecycleChecks
{
    static Cache Layers(FrameCache cache)
    {var field=typeof(FrameCache).GetField("sharedLayers",BindingFlags.Instance|BindingFlags.NonPublic);Check.Need(field!=null&&field.FieldType==typeof(Cache),"Named owned FrameCache shared-layer field contract");return (Cache)field.GetValue(cache);}
    static object Partial(string root,int failAt,bool startThenThrow,bool returnWithoutStarting)
    {
        var captured=new List<Thread>();int calls=0;
        Exception failure=Check.Throws(()=>new FrameCache(root,thread=>
        {
            captured.Add(thread);int call=calls++;
            if(call==failAt)
            {if(returnWithoutStarting)return;if(startThenThrow)thread.Start();throw new InvalidOperationException("Controlled starter failure");}
            thread.Start();
        }),"Partial startup is refused");
        foreach(var thread in captured)if((thread.ThreadState&ThreadState.Unstarted)==0)Check.Join(thread,15000);
        Check.Need(captured.All(thread=>!thread.IsAlive),"All actually-started partial workers close");
        return new{failAt,startThenThrow,returnWithoutStarting,capturedThreads=captured.Count,errorType=failure.GetType().FullName,allStartedThreadsClosed=true};
    }
    static object PendingStop(string root)
    {
        var threads=new List<Thread>();FrameCache cache=null;Thread creator=null;using var entered=new ManualResetEventSlim();using var release=new ManualResetEventSlim();var errors=new ConcurrentQueue<Exception>();
        try
        {
            cache=new FrameCache(root,thread=>{threads.Add(thread);thread.Start();});var layers=Layers(cache);
            layers.Bind(root,File.ReadAllText(Path.Combine(root,"catalog.sha256")).Trim());
            byte[] valid=Check.Tiny(root);
            creator=Check.Start(()=>{using var lease=layers.Acquire("mace_walk/core_scale_steel/0",()=>{entered.Set();Check.Wait(release,"Deliberate synthetic creator released after stop observation");return (byte[])valid.Clone();});
                // The legitimate last-worker disposal can race this external
                // test creator after publication; it consumes no Layer data.
            },errors);
            Check.Wait(entered,"External valid synthetic creator entered");
            cache.Get(new FrameCache.Request("mace_walk",0,ByzantineCataphractVariants.Appearance.FirstTest(ByzantineCataphractVariants.Weapon.Mace),0),out _);
            var wait=System.Diagnostics.Stopwatch.StartNew();while(layers.Snapshot().Waits==0){Check.Need(wait.ElapsedMilliseconds<15000,"Actual frame worker waits for same valid key");Thread.Sleep(1);}
            cache.StopWorkers();
            Check.Need(threads.Any(thread=>thread.IsAlive)&&!layers.Snapshot().Disposed&&layers.Snapshot().PendingLoads==1,"Stop requests do not falsely certify blocked worker/cache closure");
            var pending=Check.Stats(layers);release.Set();Check.Join(creator,15000);foreach(var thread in threads)Check.Join(thread,15000);Check.Errors(errors);
            Check.Need(layers.Snapshot().Disposed,"Actual last worker disposes shared cache after producer returns");Check.Closed(layers);
            return new{pendingBeforeRelease=pending,closedAfterRelease=Check.Stats(layers),
                scope="Actual FrameCache worker/stop with a controlled exact-valid synthetic shared-cache creator; no intercepted IO or graphics"};
        }
        finally{release.Set();Check.Join(creator,15000);cache?.Dispose();foreach(var thread in threads)if(thread.IsAlive)Check.Join(thread,15000);}
    }
    internal static object Run(string root)
    {
        var partials=new List<object>();
        foreach(int at in new[]{0,1})
        {partials.Add(Partial(root,at,false,false));partials.Add(Partial(root,at,true,false));partials.Add(Partial(root,at,false,true));}
        FrameCache cache=null;var captured=new List<Thread>();
        try
        {
            cache=new FrameCache(root,thread=>{captured.Add(thread);thread.Start();});
            var layers=Layers(cache);
            for(int face=0;face<8;face++)
                cache.Get(new FrameCache.Request("mace_walk",face,ByzantineCataphractVariants.Appearance.FirstTest(ByzantineCataphractVariants.Weapon.Mace),0),out _);
            var wait=System.Diagnostics.Stopwatch.StartNew();while(layers.Snapshot().Loads==0)
            {Check.Need(wait.ElapsedMilliseconds<15000,"Actual worker performed managed decode/compose");Thread.Sleep(1);}
            cache.StopWorkers();foreach(var thread in captured)Check.Join(thread,15000);
            Check.Need(layers.Snapshot().Disposed,"Last actual worker disposes shared managed cache");Check.Closed(layers);
            cache.Dispose();cache.Dispose();
            Check.Need(UnityEngine.Boundary.GraphicsCalls==0,"Lifecycle does not upload/pretend to verify graphics");
            return new{partials,pendingStop=PendingStop(root),normalWorkers=captured.Count,allNormalWorkersClosed=true,lastWorkerDisposedSharedCache=true,
                scope="Actual FrameCache startup/work/stop logic; Unity boundary stubs throw if graphics are requested, no GPU or game certification"};
        }
        finally{cache?.Dispose();foreach(var thread in captured)if(thread.IsAlive)Check.Join(thread,15000);}
    }
}
