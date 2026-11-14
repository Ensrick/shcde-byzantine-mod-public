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
    static (object Evidence,long Allocated) MeasureTrim(Action<HashSet<string>,long> trim,HashSet<string> pinned,long target,string scenario)
    {
        const int warmupRounds=512,measuredRounds=4096;
        for(int i=0;i<warmupRounds;i++)trim(pinned,target);
        GC.GetAllocatedBytesForCurrentThread();long allocationStart=GC.GetAllocatedBytesForCurrentThread();
        for(int i=0;i<measuredRounds;i++)trim(pinned,target);
        long allocated=GC.GetAllocatedBytesForCurrentThread()-allocationStart;
        // The timing repetition is separate; reflection, fixture setup and
        // evidence serialization are all outside both measured intervals.
        long timingStart=System.Diagnostics.Stopwatch.GetTimestamp();
        for(int i=0;i<measuredRounds;i++)trim(pinned,target);
        long elapsedTicks=System.Diagnostics.Stopwatch.GetTimestamp()-timingStart;
        return (new{scenario,warmupRounds,measuredRounds,invocationsPerInterval=measuredRounds,target,
            allocatedBytes=allocated,allocationPassed=allocated==0,timingElapsedTicks=elapsedTicks,
            timingFrequency=System.Diagnostics.Stopwatch.Frequency,intervalsAreSeparate=true,currentThreadAllocationsOnly=true},allocated);
    }
    static object TrimEntry(FrameCache cache)
    {
        // Reuse this existing fixture's normally constructed, stopped cache.
        // Private reflection seeds only owned accounting and binds the actual
        // compiled Trim once. It is not a required private-name API contract.
        // Null Unity fields let the established boundary reject any accidental
        // graphics use; this cannot certify uploaded-resource destruction.
        var framesField=typeof(FrameCache).GetField("frames",BindingFlags.Instance|BindingFlags.NonPublic);
        var bytesField=typeof(FrameCache).GetField("gpuBytes",BindingFlags.Instance|BindingFlags.NonPublic);
        var method=typeof(FrameCache).GetMethod("Trim",BindingFlags.Instance|BindingFlags.NonPublic,null,new[]{typeof(HashSet<string>),typeof(long)},null);
        Check.Need(framesField!=null&&framesField.FieldType==typeof(Dictionary<string,FrameCache.Frame>)&&bytesField!=null&&bytesField.FieldType==typeof(long)&&method!=null,
            "Owned FrameCache accounting/trim reflection seam remains available");
        var frames=(Dictionary<string,FrameCache.Frame>)framesField.GetValue(cache);
        var trim=(Action<HashSet<string>,long>)method.CreateDelegate(typeof(Action<HashSet<string>,long>),cache);
        var pinned=new HashSet<string>{"pinned"};var none=new HashSet<string>();
        Check.Need(frames.Count==0&&(long)bytesField.GetValue(cache)==0,"No uploads exist before trim-only accounting checks");
        trim(null,0);trim(null,-1);
        Check.Need(frames.Count==0&&(long)bytesField.GetValue(cache)==0,"Empty trim retains null-set behavior at and below zero target");
        frames.Add("pinned",new FrameCache.Frame{Bytes=9,Used=0});
        frames.Add("older",new FrameCache.Frame{Bytes=6,Used=1});
        frames.Add("tie-first",new FrameCache.Frame{Bytes=2,Used=2});
        frames.Add("tie-second",new FrameCache.Frame{Bytes=2,Used=2});bytesField.SetValue(cache,19L);
        var ties=frames.Where(pair=>pair.Value.Used==2).Select(pair=>pair.Key).ToArray();
        trim(null,20);trim(null,19);
        Check.Need(frames.Count==4&&(long)bytesField.GetValue(cache)==19,"Under/exact-budget trim does not evaluate a null pinned set");
        Exception nullSet=Check.Throws(()=>trim(null,18),"Over-budget null pinned set retains its refusal");
        Check.Need(nullSet is NullReferenceException&&frames.Count==4&&(long)bytesField.GetValue(cache)==19,
            "Cold selection fails before drops when its pinned set is null");
        trim(pinned,13);
        Check.Need(!frames.ContainsKey("older")&&frames.Count==3&&frames.ContainsKey("pinned")&&(long)bytesField.GetValue(cache)==13,
            "Cold trim removes the oldest unpinned frame and stops exactly at target");
        trim(pinned,11);
        Check.Need(!frames.ContainsKey(ties[0])&&frames.ContainsKey(ties[1])&&frames.ContainsKey("pinned")&&(long)bytesField.GetValue(cache)==11,
            "Cold trim retains stable source order among equal-use frames");
        trim(pinned,0);
        Check.Need(frames.Count==1&&frames.ContainsKey("pinned")&&(long)bytesField.GetValue(cache)==9,
            "Pinned residency may remain above target after every eligible frame drops");
        trim(none,0);
        Check.Need(frames.Count==0&&(long)bytesField.GetValue(cache)==0,"Unpinned final frame drops with exact accounting");
        var empty=MeasureTrim(trim,null,0,"empty");
        frames.Add("resident",new FrameCache.Frame{Bytes=9,Used=3});bytesField.SetValue(cache,9L);
        var under=MeasureTrim(trim,none,10,"resident-under-budget");
        var exact=MeasureTrim(trim,null,9,"resident-exact-budget");
        Check.Need(frames.Count==1&&frames.ContainsKey("resident")&&(long)bytesField.GetValue(cache)==9,
            "Warm intervals retain resident metadata without drops");
        trim(none,0);
        var evidence=new{empty=empty.Evidence,underBudget=under.Evidence,exactBudget=exact.Evidence,
            assemblySha256=Check.Hash(File.ReadAllBytes(typeof(FrameCache).Assembly.Location)),runtimeVersion=Environment.Version.ToString(),
            scope="Actual compiled private FrameCache.Trim invoked through a prebound delegate on the existing stopped lifecycle fixture; metadata-only frames and existing throwing Unity boundary. Pump, upload/destruction, game, GPU and FPS are not measured."};
        // Emit before asserting so an unchanged baseline records its allocation
        // regression instead of losing the measured red evidence on refusal.
        Console.WriteLine("FRAME_TRIM_ENTRY "+System.Text.Json.JsonSerializer.Serialize(evidence));
        Check.Need(empty.Allocated==0&&under.Allocated==0&&exact.Allocated==0,"FrameCache.Trim warm budget returns allocate no managed memory");
        return evidence;
    }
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
            var trimEntry=TrimEntry(cache);
            cache.Dispose();cache.Dispose();
            Check.Need(UnityEngine.Boundary.GraphicsCalls==0,"Lifecycle does not upload/pretend to verify graphics");
            return new{partials,pendingStop=PendingStop(root),trimEntry,normalWorkers=captured.Count,allNormalWorkersClosed=true,lastWorkerDisposedSharedCache=true,
                scope="Actual FrameCache startup/work/stop logic; Unity boundary stubs throw if graphics are requested, no GPU or game certification"};
        }
        finally{cache?.Dispose();foreach(var thread in captured)if(thread.IsAlive)Check.Join(thread,15000);}
    }
}
