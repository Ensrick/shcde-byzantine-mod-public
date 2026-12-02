// Actual production cache/reader/decoder/compositor with named Unity-only stubs.
using System;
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
using System.Threading.Tasks;
using Cache=ByzantineCataphractVariants.NativeLayerCache;

internal static class Check
{
    internal const long MiB=1024*1024;
    static long count;
    internal static long Count=>Interlocked.Read(ref count);
    internal static void Need(bool value,string message){Interlocked.Increment(ref count);if(!value)throw new InvalidDataException(message);}
    internal static Exception Throws(Action action,string message)
    {try{action();}catch(Exception error){Need(true,message);return error;}Need(false,message);return null;}
    internal static T Within<T>(Func<T> action)
    {var task=Task.Run(action);Need(task.Wait(5000),"Bounded operation completed outside reader callback lock");return task.GetAwaiter().GetResult();}
    internal static void Wait(ManualResetEventSlim value,string message){Need(value.Wait(5000),message);}
    internal static void Join(Thread thread,int milliseconds=5000){if(thread!=null)Need(thread.Join(milliseconds),"Owned test thread closed");}
    internal static Thread Start(Action action,ConcurrentQueue<Exception> errors)
    {var thread=new Thread(()=>{try{action();}catch(Exception error){errors.Enqueue(error);}}){IsBackground=true};thread.Start();return thread;}
    internal static void Errors(ConcurrentQueue<Exception> errors)
    {Need(errors.IsEmpty,"No unexpected worker exception: "+string.Join(" | ",errors.Select(e=>e.ToString())));}
    internal static void Bounds(Cache cache)
    {
        var s=Within(()=>cache.Snapshot());
        Need(s.DecodedBytes>=0&&s.ReservedDecodedBytes>=0&&s.DecodedBytes+s.ReservedDecodedBytes<=s.CapacityBytes,"Decoded and reserved capacity never exceeded");
        Need(s.PeakDecodedAndReservedBytes<=s.CapacityBytes,"Peak decoded reservation bounded");
        Need(s.ActiveReaders<=2&&s.LeaseCount<=8&&s.PendingLoads<=2,"Two bounded readers and one optional shadow lease each");
        Need(s.ShadowDecodedBytes>=0&&s.ShadowReservedBytes>=0&&
            s.ShadowDecodedBytes+s.ShadowReservedBytes<=Cache.ShadowCapacityBytes,"Optional shadow bytes count against both limits");
        Need(s.ReadingReservedBytes>=0&&s.ReadingReservedBytes<=128*MiB,"At most two64MiB reader reserves");
        Need(s.EncodedInFlightBytes>=0&&s.EncodedInFlightBytes<=128*MiB,"At most two caller encoded buffers");
        Need(s.DecodeScratchReservedBytes>=0&&s.DecodeScratchReservedBytes<=152*MiB,"Both decoder encoded copies and12B raw bodies reserved");
    }
    internal static Dictionary<string,object> Stats(Cache cache)
    {var value=cache.Snapshot();return value.GetType().GetFields(BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic)
        .ToDictionary(field=>field.Name,field=>field.GetValue(value));}
    internal static string Hash(byte[] bytes)=>Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
    internal static byte[] Tiny(string root)
    {
        string file=Path.Combine(root,"mace_walk","core_scale_steel.bin");
        byte[] index=File.ReadAllBytes(file+".idx");int length=BitConverter.ToInt32(index,16);
        using var input=File.OpenRead(file);byte[] packet=new byte[length];input.ReadExactly(packet);return packet;
    }
    internal static Cache NewCache(string root,long maximum=24,long capacity=144)
    {var cache=new Cache(capacity,maximum,2);cache.Bind(root,new string('a',64));return cache;}
    internal static void Closed(Cache cache,bool decodedMayRemain=false)
    {
        Bounds(cache);var s=cache.Snapshot();
        Need(s.LeaseCount==0&&s.PendingLoads==0&&s.ActiveReaders==0&&s.ReservedDecodedBytes==0&&s.ReadingReservedBytes==0&&s.EncodedInFlightBytes==0&&s.DecodeScratchReservedBytes==0,"No leases/readers/reservations remain");
        if(!decodedMayRemain)Need(s.DecodedBytes==0&&s.RetiredDecodedBytes==0,"No decoded data retained");
    }
}

internal static class Program
{
    static void Write(string path,object value)=>File.WriteAllText(path,JsonSerializer.Serialize(value,new JsonSerializerOptions{WriteIndented=true})+"\n");
    static int Main(string[] args)
    {
        string output=null;var timer=Stopwatch.StartNew();
        try
        {
            Check.Need(args.Length==10&&args[0]=="--mode"&&args[2]=="--tiny"&&args[4]=="--hybrid"&&args[6]=="--out"&&args[8]=="--start-token","Explicit finite command required");
            string mode=args[1],tiny=Path.GetFullPath(args[3]),hybrid=Path.GetFullPath(args[5]);output=Path.GetFullPath(args[7]);
            Check.Need(!File.Exists(output),"Preserve previous result");
            string token=Path.GetFullPath(args[9]);var wait=Stopwatch.StartNew();while(!File.Exists(token)){if(wait.Elapsed.TotalSeconds>30)throw new TimeoutException("No owned START token");Thread.Sleep(25);}
            using(var start=JsonDocument.Parse(File.ReadAllBytes(token)))Check.Need(start.RootElement.GetProperty("pid").GetInt32()==Environment.ProcessId,"START identifies this owned process");
            object result=mode switch
            {
                "kernel"=>KernelChecks.Run(tiny),
                "tiny"=>IntegrationChecks.Tiny(tiny),
                "compare"=>IntegrationChecks.Compare(hybrid),
                "old-memory"=>IntegrationChecks.Memory(hybrid,false),
                "shared-memory"=>IntegrationChecks.Memory(hybrid,true),
                "shadow-reuse"=>IntegrationChecks.ShadowReuse(hybrid),
                "lifecycle"=>FrameLifecycleChecks.Run(tiny),
                _=>throw new ArgumentException("Unknown bounded mode")
            };
            Check.Need(UnityEngine.Boundary.GraphicsCalls==0,"No Unity graphics boundary was exercised");
            Write(output,new{schema="cat-shared-layer-checks/1",passed=true,mode,checks=Check.Count,result,seconds=timer.Elapsed.TotalSeconds,
                graphicsBoundaryCalls=UnityEngine.Boundary.GraphicsCalls,gameLaunched=false,nativeGpu=false,installed=false});return 0;
        }
        catch(Exception error)
        {if(output!=null)Write(output,new{schema="cat-shared-layer-checks/1",passed=false,checks=Check.Count,error=error.ToString(),seconds=timer.Elapsed.TotalSeconds});Console.Error.WriteLine(error);return 1;}
    }
}
