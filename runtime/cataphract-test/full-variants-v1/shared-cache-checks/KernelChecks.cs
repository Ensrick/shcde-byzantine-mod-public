using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Threading;
using Cache=ByzantineCataphractVariants.NativeLayerCache;

internal static class KernelChecks
{
    static byte[] Copy(byte[] packet)=>(byte[])packet.Clone();
    static void Until(Func<bool> predicate,string message)
    {var limit=System.Diagnostics.Stopwatch.StartNew();while(!predicate()){Check.Need(limit.ElapsedMilliseconds<5000,message);Thread.Sleep(1);}}
    static object SingleFlight(string root,byte[] packet)
    {
        using var cache=Check.NewCache(root);using var entered=new ManualResetEventSlim();using var allow=new ManualResetEventSlim();using var hold=new ManualResetEventSlim();using var ready=new CountdownEvent(2);
        var errors=new ConcurrentQueue<Exception>();int firstReads=0,secondReads=0;object one=null,two=null;Thread a=null,b=null;
        try
        {
            a=Check.Start(()=>{int reader=Environment.CurrentManagedThreadId;using var lease=cache.Acquire("same",()=>{Check.Need(Environment.CurrentManagedThreadId==reader,"Creator uses its own reader thread");Interlocked.Increment(ref firstReads);entered.Set();Check.Wait(allow,"Reader released");return Copy(packet);});one=lease.Layer;ready.Signal();Check.Wait(hold,"Lease release permitted");},errors);
            Check.Wait(entered,"First creator entered callback outside cache lock");
            b=Check.Start(()=>{using var lease=cache.Acquire("same",()=>{Interlocked.Increment(ref secondReads);return Copy(packet);});two=lease.Layer;ready.Signal();Check.Wait(hold,"Second lease release permitted");},errors);
            Until(()=>Check.Within(()=>cache.Snapshot()).Waits>=1,"Same-key waiter admitted");Check.Bounds(cache);allow.Set();Check.Need(ready.Wait(5000),"Both same-key acquisitions completed");
            Check.Need(ReferenceEquals(one,two)&&firstReads==1&&secondReads==0,"Exactly one creator; waiter never invokes another reader callback");
            one=two=null; // Retain no pixel object beyond its live lease.
        }
        finally{allow.Set();hold.Set();Check.Join(a);Check.Join(b);}
        Check.Errors(errors);Check.Closed(cache,true);Check.Need(cache.Snapshot().Loads==1,"Single decode published");cache.Clear();Check.Closed(cache);return Check.Stats(cache);
    }
    static object Distinct(string root,byte[] packet)
    {
        using var cache=Check.NewCache(root);using var entered=new CountdownEvent(2);using var release=new ManualResetEventSlim();var errors=new ConcurrentQueue<Exception>();int reads=0;Thread a=null,b=null;
        Action<string> action=key=>{int reader=Environment.CurrentManagedThreadId;using var lease=cache.Acquire(key,()=>{Check.Need(Environment.CurrentManagedThreadId==reader,"Distinct callback stays on its caller thread");Interlocked.Increment(ref reads);entered.Signal();Check.Wait(release,"Concurrent creators released");return Copy(packet);});lease.AssertCurrent();};
        try{a=Check.Start(()=>action("a"),errors);b=Check.Start(()=>action("b"),errors);Check.Need(entered.Wait(5000),"Different creators execute concurrently outside gate");var s=Check.Within(()=>cache.Snapshot());Check.Need(s.PendingLoads==2&&s.ReadingReservedBytes==128*Check.MiB,"Exactly two bounded producer reservations");Check.Bounds(cache);}
        finally{release.Set();Check.Join(a);Check.Join(b);}
        Check.Errors(errors);Check.Need(reads==2&&cache.Snapshot().Loads==2,"Two distinct native decodes");cache.Clear();Check.Closed(cache);return Check.Stats(cache);
    }
    static object LimitsAndRetirement(string root,byte[] packet)
    {
        using var cache=Check.NewCache(root);using var ready=new CountdownEvent(2);using var swap=new ManualResetEventSlim();using var swapped=new ManualResetEventSlim();using var release=new ManualResetEventSlim();
        var errors=new ConcurrentQueue<Exception>();int forbiddenCalls=0;Thread a=null,b=null;
        a=Check.Start(()=>
        {
            var leases=new List<Cache.Lease>();
            try
            {
                for(int i=0;i<3;i++)leases.Add(cache.Acquire("a"+i,()=>Copy(packet)));
                Check.Throws(()=>{using var ignored=cache.Acquire("fourth",()=>{Interlocked.Increment(ref forbiddenCalls);return Copy(packet);});},"Fourth outstanding acquisition refused before reader callback");
                ready.Signal();Check.Wait(swap,"Pinned swap permitted");leases[0].Dispose();leases.Add(cache.Acquire("replacement",()=>Copy(packet)));swapped.Set();Check.Wait(release,"Retired leases may release");
                Check.Throws(()=>leases[1].AssertCurrent(),"Cleared pinned lease is stale");
            }
            finally{foreach(var lease in leases){lease.Dispose();lease.Dispose();}}
        },errors);
        b=Check.Start(()=>
        {
            var leases=new List<Cache.Lease>();
            try{for(int i=0;i<3;i++)leases.Add(cache.Acquire("b"+i,()=>Copy(packet)));ready.Signal();Check.Wait(release,"Pinned reader released");Check.Throws(()=>leases[0].AssertCurrent(),"Second cleared reader is stale");}
            finally{foreach(var lease in leases)lease.Dispose();}
        },errors);
        try
        {
            Check.Need(ready.Wait(5000),"Six pinned leases admitted");Check.Bounds(cache);var s=cache.Snapshot();Check.Need(s.DecodedBytes==144&&s.LeaseCount==6,"Exact pinned budget occupied");
            Check.Throws(()=>{using var ignored=cache.Acquire("third-reader",()=>{Interlocked.Increment(ref forbiddenCalls);return Copy(packet);});},"Third active reader refused");
            swap.Set();Check.Wait(swapped,"Unpinned oldest entry evicted for replacement");s=cache.Snapshot();Check.Need(s.DecodedBytes==144&&s.LeaseCount==6&&s.Evictions>=1,"Eviction preserves pinned layers and memory bound");
            cache.Clear();s=cache.Snapshot();Check.Need(s.Entries==0&&s.DecodedBytes==144&&s.RetiredDecodedBytes==144,"Cleared leased data remains accounted until release");Check.Bounds(cache);
        }
        finally{swap.Set();release.Set();Check.Join(a);Check.Join(b);}
        Check.Errors(errors);Check.Need(forbiddenCalls==0,"Limits never invoke forbidden callback");Check.Closed(cache);return Check.Stats(cache);
    }
    static object Invalidation(string root,byte[] packet,bool dispose)
    {
        using var cache=Check.NewCache(root);using var entered=new ManualResetEventSlim();using var allow=new ManualResetEventSlim();using var waiterDone=new ManualResetEventSlim();var errors=new ConcurrentQueue<Exception>();Thread a=null,b=null;int forbidden=0,stale=0;Cache.Lease current=null;
        try
        {
            a=Check.Start(()=>{Check.Throws(()=>{using var ignored=cache.Acquire("epoch",()=>{entered.Set();Check.Wait(allow,"Old creator released");return Copy(packet);});},"Old creator cannot publish across invalidation");Interlocked.Increment(ref stale);
                if(!dispose){using var recovered=cache.Acquire("old-reader-recovered",()=>Copy(packet));recovered.AssertCurrent();}
            },errors);
            Check.Wait(entered,"Old pending creator entered");
            b=Check.Start(()=>{try{Check.Throws(()=>{using var ignored=cache.Acquire("epoch",()=>{Interlocked.Increment(ref forbidden);return Copy(packet);});},"Old waiter wakes and refuses stale epoch");Interlocked.Increment(ref stale);}finally{waiterDone.Set();}},errors);
            Until(()=>Check.Within(()=>cache.Snapshot()).Waits>=1,"Waiter entered old epoch");long epoch=cache.Snapshot().Epoch;
            if(dispose)cache.Dispose();else cache.Clear();Check.Wait(waiterDone,"Waiter wakes before creator returns");Check.Need(cache.Snapshot().Epoch>epoch,"Epoch advanced");
            if(dispose)
            {Check.Throws(()=>cache.Bind(root,new string('a',64)),"Disposed bind refused");Check.Throws(()=>{using var ignored=cache.Acquire("new",()=>Copy(packet));},"Disposed acquisition refused");}
            else{current=cache.Acquire("epoch",()=>Copy(packet));current.AssertCurrent();Check.Need(cache.Snapshot().Loads==1,"New epoch published while old creator is pending");}
        }
        finally{allow.Set();Check.Join(a);Check.Join(b);}
        try
        {
            Check.Errors(errors);Check.Need(stale==2&&forbidden==0,"Both stale paths closed without waiter callback");
            if(current!=null){current.AssertCurrent();Check.Need(!cache.Snapshot().Faulted,"Old publisher did not poison new epoch");}
        }
        finally{current?.Dispose();if(!dispose)cache.Clear();}
        Check.Closed(cache);return Check.Stats(cache);
    }
    static object FailureAndReentrancy(string root,byte[] packet)
    {
        var results=new List<object>();
        foreach(string nested in new[]{"outer","other","warm"})
        {
            using var cache=Check.NewCache(root);if(nested=="warm"){using var warm=cache.Acquire("warm",()=>Copy(packet));}
            int nestedCalls=0;Exception refused=null;
            using(var outer=cache.Acquire("outer",()=>{refused=Check.Throws(()=>{using var ignored=cache.Acquire(nested,()=>{nestedCalls++;return Copy(packet);});},"Creator cannot reenter for same/different/ready key");return Copy(packet);}))outer.AssertCurrent();
            Check.Need(refused is InvalidOperationException&&nestedCalls==0&&!cache.Snapshot().Faulted,"Reentrant acquisition rejected before callbacks without poisoning caught outer load");cache.Clear();Check.Closed(cache);results.Add(Check.Stats(cache));
        }
        foreach(string type in new[]{"callback","header","configured-bound","decode","encoded-extent"})
        {
            using var cache=Check.NewCache(root);int retryCalls=0;
            byte[] Reader()
            {
                if(type=="callback")throw new IOException("controlled reader failure");
                if(type=="header")return new byte[15];
                if(type=="encoded-extent")return new byte[checked((int)(64*Check.MiB+1))];
                byte[] bad=Copy(packet);
                if(type=="configured-bound"){bad[4]=2;bad[5]=0;return bad;}
                return bad[..16];
            }
            Check.Throws(()=>{using var ignored=cache.Acquire("failure",Reader);},"Reader/header/decode failure closes creator");
            Check.Need(cache.Snapshot().Faulted,"Read/decode error is terminal in this epoch");Check.Closed(cache);
            Check.Throws(()=>{using var ignored=cache.Acquire("retry",()=>{retryCalls++;return Copy(packet);});},"Fault blocks new callbacks until clear");
            Check.Need(retryCalls==0,"Fault refused before IO");cache.Clear();Check.Need(!cache.Snapshot().Faulted,"Explicit new epoch clears fault");
            using(var lease=cache.Acquire("retry",()=>Copy(packet)))lease.AssertCurrent();cache.Clear();Check.Closed(cache);results.Add(Check.Stats(cache));
        }
        return results;
    }
    static object NamespaceAndMetadata(string root,byte[] packet)
    {
        Check.Throws(()=>new Cache(143,24,2),"Budget must fit three layers per reader");Check.Throws(()=>new Cache(144,24,3),"Unbounded readers refused");
        using var cache=Check.NewCache(root,24,192*Check.MiB);
        cache.Bind(root+Path.DirectorySeparatorChar,new string('a',64));
        Check.Throws(()=>cache.Bind(root+"-other",new string('a',64)),"Different root refused");Check.Throws(()=>cache.Bind(root,new string('b',64)),"Different catalog refused");
        cache.Clear();Check.Throws(()=>cache.Bind(root,new string('b',64)),"Clear does not permit bank rebinding");
        for(int i=0;i<4200;i++){using var lease=cache.Acquire("entry"+i,()=>Copy(packet));lease.AssertCurrent();}
        var s=cache.Snapshot();Check.Need(s.Entries==4096&&s.Evictions==104,"Metadata remains bounded independently of pixel bytes");Check.Bounds(cache);
        Cache.Lease pinned=cache.Acquire("entry4199",()=>throw new Exception("Cached entry unexpectedly reread"));cache.Dispose();Check.Need(cache.Snapshot().RetiredDecodedBytes==24,"Disposed pinned layer remains accounted");
        Check.Throws(()=>pinned.AssertCurrent(),"Disposed lease is stale");pinned.Dispose();pinned.Dispose();cache.Dispose();Check.Closed(cache);return Check.Stats(cache);
    }
    private static byte[] ShadowPacket()
    {
        using var bytes=new MemoryStream();
        using(var writer=new BinaryWriter(bytes,System.Text.Encoding.UTF8,true))
        {writer.Write(0x31485343);writer.Write((ushort)1);writer.Write((ushort)1);}
        using(var zip=new DeflateStream(bytes,CompressionLevel.Fastest,true))zip.WriteByte(61);
        return bytes.ToArray();
    }

    private static object ShadowAdmission(string root,byte[] layer)
    {
        using var cache=Check.NewCache(root);
        byte[] packet=ShadowPacket();
        var failure=new IOException("Original controlled shadow read refusal");
        var observed=Check.Throws(()=>cache.TryAcquireShadow("shadow",()=>throw failure,1,1),"Shadow read refusal is preserved");
        Check.Need(ReferenceEquals(observed,failure)&&!cache.Snapshot().Faulted,"Shadow failure remains local to its composition");
        Check.Closed(cache);
        Check.Need(Check.Throws(()=>cache.TryAcquireShadow("shadow",()=>new byte[8],1,1),"Invalid shadow header refuses")
            is InvalidDataException&&!cache.Snapshot().Faulted,"Decoder refusal does not poison unrelated layers");
        int admittedReads=0;
        using(var entry=cache.TryAcquireShadow("shadow",()=>{admittedReads++;return packet;},1,1))
        {
            Check.Need(entry.Shadow[0]==61&&admittedReads==1,"One verified decoded alpha byte");
            Check.Throws(()=>cache.TryAcquireShadow("shadow",()=>packet,1,1),"Same reader has only one shadow lease");
        }
        using(var cached=cache.TryAcquireShadow("shadow",()=>{admittedReads++;return packet;},1,1))
            Check.Need(cached.Shadow[0]==61&&admittedReads==1,"Warm shadow avoids a repeated packet read");
        Check.Throws(()=>cache.TryAcquireShadow("shadow",()=>packet,2,1),"Shared key cannot change dimensions");

        for(int i=0;i<6;i++){using var lease=cache.Acquire("layer"+i,()=>Copy(layer));lease.AssertCurrent();}
        int fallbackReads=0;
        var bypassed=cache.TryAcquireShadow("new-shadow",()=>{fallbackReads++;return packet;},1,1);
        Check.Need(bypassed==null&&fallbackReads==0,"Optional cache at capacity returns control without a packet read");
        var stats=cache.Snapshot();
        Check.Need(stats.DecodedBytes==144&&stats.ShadowDecodedBytes==0&&stats.Entries==6,
            "Colour loads reclaimed the shadow before evicting or reducing six resident layers");
        cache.Clear();Check.Closed(cache);return Check.Stats(cache);
    }

    internal static object Run(string root)
    {
        byte[] packet=Check.Tiny(root);var output=new Dictionary<string,object>();
        output["same_key_single_flight"]=SingleFlight(root,packet);output["distinct_key_reader_ownership"]=Distinct(root,packet);
        output["pinned_eviction_retirement_limits"]=LimitsAndRetirement(root,packet);
        output["clear_pending_race"]=Invalidation(root,packet,false);output["dispose_pending_race"]=Invalidation(root,packet,true);
        output["terminal_failures_and_creator_reentrancy"]=FailureAndReentrancy(root,packet);output["namespace_and_metadata"]=NamespaceAndMetadata(root,packet);
        output["shadow_admission_and_failure_identity"]=ShadowAdmission(root,packet);
        return output;
    }
}
