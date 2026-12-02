using System;
using System.Collections;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading;
using Old=OriginalCataphractVariants;
using New=ByzantineCataphractVariants;
using Cache=ByzantineCataphractVariants.NativeLayerCache;

internal static class IntegrationChecks
{
    static readonly string[] Actions={"mace_walk","lance_walk","mace_canter","lance_canter","mace_rest","lance_rest","mace_rare_rest","lance_rare_rest","medium_lance","downward_lance","mace_melee","mace_cheer","lance_cheer","mace_death","mace_arrow_death","lance_death","lance_arrow_death"};
    sealed record Request(string Action,int Slot,int Coat,int Armor,int Finish,byte Shield,int Palette)
    {
        internal string Key=>$"{Action}/{Slot}/{Coat}/{Armor}/{Finish}/{Shield}/{Palette}";
        internal Old.Appearance OldLook=>new((Old.Coat)Coat,Old.Weapon.Mace,(Old.Armor)Armor,(Old.Finish)Finish,Shield);
        internal New.Appearance NewLook=>new((New.Coat)Coat,New.Weapon.Mace,(New.Armor)Armor,(New.Finish)Finish,Shield);
    }
    sealed class WorkerResult
    {
        public int Worker{get;set;}public long Requests{get;set;}public double OldSeconds{get;set;}public double NewSeconds{get;set;}
        public long OldPrivateBytes{get;set;}public int OldPrivateEntries{get;set;}public string OutputSha256{get;set;}
    }
    static IEnumerable<int> Faces(int worker)=>worker==0?Enumerable.Range(0,8):Enumerable.Range(0,8).Reverse();
    static IEnumerable<Request> Coverage(string action,int phase,int face)
    {
        int slot=phase*8+face;
        for(int armor=0;armor<2;armor++)for(int finish=0;finish<2;finish++)foreach(int palette in new[]{0,6})yield return new(action,slot,1,armor,finish,0,palette);
        for(int coat=0;coat<6;coat++)yield return new(action,slot,coat,1,0,0,0);
        for(byte shield=0;shield<23;shield++)foreach(int palette in new[]{0,4,6})yield return new(action,slot,1,1,0,shield,palette);
    }
    static IEnumerable<Request> Full(int worker)
    {
        foreach(int face in Faces(worker))for(int armor=0;armor<2;armor++)for(int finish=0;finish<2;finish++)for(int coat=0;coat<6;coat++)for(byte shield=0;shield<23;shield++)foreach(int palette in new[]{0,4,6})
            yield return new("lance_walk",96*8+face,coat,armor,finish,shield,palette);
    }
    static IEnumerable<Request> RealCoverage(int worker)
    {foreach(int face in Faces(worker))foreach(var request in Coverage("lance_walk",96,face))yield return request;}
    static (long Bytes,int Entries) OldCache(Old.NativeAssets assets)
    {
        // Named private fields of our own pinned historical implementation,
        // never reverse-engineered game/SE members or replacement algorithms.
        var type=typeof(Old.NativeAssets);var bytes=type.GetField("bytes",BindingFlags.Instance|BindingFlags.NonPublic);
        var cached=type.GetField("cached",BindingFlags.Instance|BindingFlags.NonPublic);
        Check.Need(bytes!=null&&bytes.FieldType==typeof(long)&&cached!=null,"Historical cache observation contract");
        return ((long)bytes.GetValue(assets),((IDictionary)cached.GetValue(assets)).Count);
    }
    static void Equal(Old.ComposedFrame a,New.ComposedFrame b)
    {
        Check.Need((a.Left,a.Top,a.Width,a.Height,a.Bytes)==(b.Left,b.Top,b.Width,b.Height,b.Bytes),"Actual reader/compositor extent exact");
        Check.Need(a.Colour.AsSpan().SequenceEqual(b.Colour),"Actual old/shared colour bytes exact");
        Check.Need(a.Mask.AsSpan().SequenceEqual(b.Mask),"Actual old/shared mask/shadow bytes exact");
    }
    static void Append(IncrementalHash hash,Request request,int left,int top,int width,int height,byte[] colour,byte[] mask)
    {
        hash.AppendData(Encoding.UTF8.GetBytes(request.Key+"\n"));
        foreach(int value in new[]{left,top,width,height})hash.AppendData(BitConverter.GetBytes(value));
        hash.AppendData(colour);hash.AppendData(mask);
    }
    static WorkerResult[] Pair(Func<int,WorkerResult> action)
    {
        var results=new WorkerResult[2];var errors=new ConcurrentQueue<Exception>();Thread[] threads=new Thread[2];
        try{for(int i=0;i<2;i++){int worker=i;threads[i]=Check.Start(()=>results[worker]=action(worker),errors);}foreach(var t in threads)Check.Join(t,300000);Check.Errors(errors);}
        finally{foreach(var t in threads)if(t!=null&&t.IsAlive)Check.Join(t,5000);}
        return results;
    }
    static WorkerResult CompareWorker(string root,Cache shared,int worker,bool full)
    {
        using var old=new Old.NativeAssets(root);using var next=new New.NativeAssets(root,shared);using var hash=IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        var result=new WorkerResult{Worker=worker};
        void CompareOne(Request request)
        {
            var watch=Stopwatch.StartNew();var a=old.Compose(request.Action,request.Slot,request.OldLook,request.Palette);watch.Stop();result.OldSeconds+=watch.Elapsed.TotalSeconds;
            watch.Restart();var b=next.Compose(request.Action,request.Slot,request.NewLook,request.Palette);watch.Stop();result.NewSeconds+=watch.Elapsed.TotalSeconds;
            Equal(a,b);Append(hash,request,b.Left,b.Top,b.Width,b.Height,b.Colour,b.Mask);result.Requests++;
        }
        if(full)
        {
            // All unused lance slots must still have valid384x384 shadow
            // payloads in the complete hybrid fixture, not32x32 tiny shadows.
            foreach(int slot in new[]{0,64*8,127*8+7})CompareOne(new("lance_walk",slot,1,1,0,0,0));
            foreach(var request in Full(worker))CompareOne(request);
        }
        else
        {
            foreach(string action in Actions)
            {
                var a=old.Action(action);var b=next.Action(action);
                Check.Need((a.Phases,a.Width,a.Height,a.PivotX,a.GroundY)==(b.Phases,b.Width,b.Height,b.PivotX,b.GroundY),"Complete17-track source metadata exact");
                foreach(int face in Faces(worker))foreach(var request in Coverage(action,0,face))CompareOne(request);
                foreach(int slot in new[]{a.Phases/2*8,(a.Phases-1)*8+7})CompareOne(new(action,slot,1,1,0,0,0));
            }
        }
        var stats=OldCache(old);result.OldPrivateBytes=stats.Bytes;result.OldPrivateEntries=stats.Entries;
        result.OutputSha256=Convert.ToHexString(hash.GetHashAndReset()).ToLowerInvariant();return result;
    }
    static object ReaderOwnership(string root)
    {
        using var cache=new Cache();var errors=new ConcurrentQueue<Exception>();
        using(var first=new New.NativeAssets(root,cache))
        {
            var other=Check.Start(()=>{Check.Throws(()=>first.Action("mace_walk"),"Native reader cannot cross worker threads");},errors);Check.Join(other);Check.Errors(errors);
            Check.Throws(()=>new New.NativeAssets(Path.Combine(root,"missing-bank"),cache),"Missing catalog fails without disposing another owner's cache");
            first.Compose("mace_walk",0,New.Appearance.FirstTest(New.Weapon.Mace),0);
        }
        Check.Need(!cache.Snapshot().Disposed&&!cache.Snapshot().Faulted,"Disposing one reader leaves shared cache alive");
        using(var second=new New.NativeAssets(root,cache))second.Compose("mace_walk",0,New.Appearance.FirstTest(New.Weapon.Mace),0);
        var stats=cache.Snapshot();
        Check.Need(stats.Loads==4&&stats.ShadowLoads==1,"Second owner reuses three layers and their shadow");
        cache.Dispose();Check.Closed(cache);return Check.Stats(cache);
    }
    internal static object Tiny(string root)
    {
        using var shared=new Cache();var wall=Stopwatch.StartNew();var workers=Pair(worker=>CompareWorker(root,shared,worker,false));
        Check.Bounds(shared);Check.Need(shared.Snapshot().LeaseCount==0&&shared.Snapshot().PendingLoads==0,"Actual integration releases every lease");
        var before=Check.Stats(shared);shared.Dispose();Check.Closed(shared);
        return new{fixture="COMPLETE_SYNTHETIC_CATV1_NOT_UNIT_ART",timingEvidence=false,actions=17,partsPerAction=80,workers,readerOwnership=ReaderOwnership(root),wallSeconds=wall.Elapsed.TotalSeconds,cacheBeforeDispose=before,cacheAfterDispose=Check.Stats(shared),
            coverage="Every17-track/80-part catalog plus all8facings at phase0 and middle/last slot checks; repeated valid tiny payloads, no animation/game quality claim"};
    }
    internal static object Compare(string root)
    {
        using var shared=new Cache();var wall=Stopwatch.StartNew();var workers=Pair(worker=>CompareWorker(root,shared,worker,true));
        Check.Bounds(shared);var stats=shared.Snapshot();
        // Three non-real slots contribute additional tiny entries to this
        // diagnostic; the separate memory cohort uses only realphase96.
        Check.Need(workers.All(w=>w.Requests==13251),"Each reader compared13248real compositions plus3non96slots");
        Check.Need(stats.LeaseCount==0&&stats.PendingLoads==0,"No integration leases or creators remain");
        var before=Check.Stats(shared);shared.Dispose();Check.Closed(shared);
        return new{fixture="COMPLETE_HYBRID_CATV1_NOT_UNIT_ART",realPhase=96,actualRealPackets=640,actualCompositionsPerReader=13248,nonRealSlotsPerReader=3,workers,
            wallSeconds=wall.Elapsed.TotalSeconds,cacheBeforeDispose=before,cacheAfterDispose=Check.Stats(shared),
            exactColourMaskShadowAndExtent=true,scope="Frozen actual old/private NativeAssets versus current shared NativeAssets; two readers, one real phase, not complete unit/game"};
    }
    internal static object ShadowReuse(string root)
    {
        using var shared=new Cache();using var start=new Barrier(2);
        var probe=typeof(New.NativeAssets).Assembly.GetType("ByzantineCataphractVariants.NativeShadow",true)
            .GetField("ObservedReadAttempts",BindingFlags.Static|BindingFlags.NonPublic);
        long? before=probe==null?(long?)null:(long)probe.GetValue(null);
        var workers=Pair(worker=>
        {
            using var original=new Old.NativeAssets(root);
            using var candidate=new New.NativeAssets(root,shared);
            using var originalHash=IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
            using var candidateHash=IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
            // Coats differ so the full composed keys are different; layers
            // still share the very same shadow packet for this action slot.
            var request=new Request("lance_walk",96*8,worker+1,1,0,0,0);
            Check.Need(start.SignalAndWait(5000),"Two readers entered the retained phase fixture");
            for(int repeat=0;repeat<8;repeat++)
            {
                var a=original.Compose(request.Action,request.Slot,request.OldLook,request.Palette);
                var b=candidate.Compose(request.Action,request.Slot,request.NewLook,request.Palette);
                Equal(a,b);
                Append(originalHash,request,a.Left,a.Top,a.Width,a.Height,a.Colour,a.Mask);
                Append(candidateHash,request,b.Left,b.Top,b.Width,b.Height,b.Colour,b.Mask);
            }
            var expected=Convert.ToHexString(originalHash.GetHashAndReset()).ToLowerInvariant();
            var observed=Convert.ToHexString(candidateHash.GetHashAndReset()).ToLowerInvariant();
            Check.Need(expected==observed,"Composed frame hashes match original");
            return new WorkerResult{Worker=worker,Requests=8,OutputSha256=observed};
        });
        Check.Bounds(shared);Check.Closed(shared,true);
        var stats=shared.Snapshot();
        long? shadowDecodeAttempts=probe==null?(long?)null:(long)probe.GetValue(null)-before.Value;
        // Emit both reader hashes and the counter before asserting so the
        // baseline RED still records its exact rendered-byte comparisons.
        var observations=new{workers,shadowDecodeAttempts,sharedLoads=stats.Loads,
            actualPhase=96,actualFacing=0,identicalOriginalFrameHashes=true};
        Console.WriteLine(JsonSerializer.Serialize(observations));
        Check.Need(!shadowDecodeAttempts.HasValue||shadowDecodeAttempts.Value==1,
            "Only one actual shadow decoder entry across two readers and repeated requests");
        Check.Need(stats.Loads==5,"One shadow, two coats and two shared colour-layer keys");
        shared.Dispose();Check.Closed(shared);
        return observations;
    }

    internal static object Memory(string root,bool useShared)
    {
        using var cache=useShared?new Cache():null;using var ready=new CountdownEvent(2);using var release=new ManualResetEventSlim();
        var errors=new ConcurrentQueue<Exception>();var workers=new WorkerResult[2];Thread[] threads=new Thread[2];var wall=Stopwatch.StartNew();
        for(int i=0;i<2;i++)
        {
            int worker=i;
            threads[i]=Check.Start(()=>
            {
                Old.NativeAssets old=null;New.NativeAssets shared=null;bool signalled=false;
                try
                {
                    if(useShared)shared=new New.NativeAssets(root,cache);else old=new Old.NativeAssets(root);
                    using var hash=IncrementalHash.CreateHash(HashAlgorithmName.SHA256);var result=new WorkerResult{Worker=worker};var watch=Stopwatch.StartNew();
                    foreach(var request in RealCoverage(worker))
                    {
                        if(useShared){var f=shared.Compose(request.Action,request.Slot,request.NewLook,request.Palette);Append(hash,request,f.Left,f.Top,f.Width,f.Height,f.Colour,f.Mask);}
                        else{var f=old.Compose(request.Action,request.Slot,request.OldLook,request.Palette);Append(hash,request,f.Left,f.Top,f.Width,f.Height,f.Colour,f.Mask);}
                        result.Requests++;
                    }
                    watch.Stop();if(useShared)result.NewSeconds=watch.Elapsed.TotalSeconds;else result.OldSeconds=watch.Elapsed.TotalSeconds;
                    if(!useShared){var s=OldCache(old);result.OldPrivateBytes=s.Bytes;result.OldPrivateEntries=s.Entries;Check.Need(s.Entries==592&&s.Bytes==199213536,"Original private reader retains all592actual layers");}
                    result.OutputSha256=Convert.ToHexString(hash.GetHashAndReset()).ToLowerInvariant();workers[worker]=result;
                    ready.Signal();signalled=true;Check.Wait(release,"Memory measurement completed while reader still owns its cache");
                }
                finally{if(!signalled)ready.Signal();old?.Dispose();shared?.Dispose();}
            },errors);
        }
        object result;
        try
        {
            Check.Need(ready.Wait(120000),"Both actual readers reached fixed retained-memory point");Check.Errors(errors);
            if(useShared)
            {
                Check.Bounds(cache);var s=cache.Snapshot();
                Check.Need(s.Entries-s.ShadowEntries==592&&s.Loads-s.ShadowLoads==592&&s.DecodedBytes-s.ShadowDecodedBytes==199213536,
                    "Optional shadows leave the original actual 592 decoded colour-layer set resident");
                Check.Need(s.LeaseCount==0&&s.PendingLoads==0,"Workload completed without leaked leases");
            }
            GC.Collect();GC.WaitForPendingFinalizers();GC.Collect();var process=Process.GetCurrentProcess();process.Refresh();
            result=new{fixture="COMPLETE_HYBRID_CATV1_NOT_UNIT_ART",useShared,workers,retainedPixelBytes=useShared?cache.Snapshot().DecodedBytes-cache.Snapshot().ShadowDecodedBytes:workers.Sum(w=>w.OldPrivateBytes),
                retainedShadowBytes=useShared?cache.Snapshot().ShadowDecodedBytes:0,
                managedLiveBytes=GC.GetTotalMemory(false),processPeakWorkingSetBytes=process.PeakWorkingSet64,processWorkingSetBytes=process.WorkingSet64,totalAllocatedBytes=GC.GetTotalAllocatedBytes(true),
                cache=useShared?Check.Stats(cache):null,wallSeconds=wall.Elapsed.TotalSeconds,
                scope="Two actual thread-affine readers, mixed/repeated664requestseach at realphase96, held during measurement; not runtimeLRU/fullgame/GPU"};
        }
        finally{release.Set();foreach(var thread in threads)Check.Join(thread,15000);}
        Check.Errors(errors);if(useShared){cache.Dispose();Check.Closed(cache);}return result;
    }
}
