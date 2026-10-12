using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Text;
using ByzantineStartupHash;

public static class HashFixture
{
    private static int checks;
    private static readonly List<string> nativeStatuses = new List<string>();
    public static int Main(string[] args) { return 0; }
    public static string Run()
    {
        VectorChecks();
        LifecycleChecks();
        FailureChecks();
        StateCompatibilityChecks();
        string directory=Path.GetDirectoryName(typeof(HashFixture).Assembly.Location);
        string file=File.ReadAllText(Path.Combine(directory,"probe-input.txt")).Trim();
        if(new FileInfo(file).Length>16*1024*1024)throw new Exception("Real-file fixture exceeds 16MiB bound.");
        string expectedFile;
        using(var sha=SHA256.Create())using(var input=File.OpenRead(file))expectedFile=Hex(sha.ComputeHash(input));
        using(var sha=FastHash.Create())using(var input=File.OpenRead(file))Check(Hex(sha.ComputeHash(input))==expectedFile,"actual file stream digest matches original");
        using(var sha=new WindowsSha256())using(var input=File.OpenRead(file))Check(Hex(sha.ComputeHash(input))==expectedFile,"direct CNG actual file stream digest matches original");
        byte[] payload=Payload(16*1024*1024);
        string expected=Hex(Digest(payload));
        Check(expected=="287507f403176f1f5b22b9a4d9cb49f7d7f88ac19e406b5ae87ce109564846bd","deterministic payload matches independent Python digest");
        var result=new StringBuilder();
        result.Append("{\"passed\":true,\"checks\":").Append(checks).Append(",\"scope\":").Append(Json("pure managed fixture in frozen Unity Mono; real Windows BCrypt; no Unity/game/plugin entrypoints"));
        result.Append(",\"corelib\":").Append(Json(typeof(object).Assembly.FullName));
        result.Append(",\"corelib_location\":").Append(Json(typeof(object).Assembly.Location));
        result.Append(",\"runtime_version\":").Append(Json(Environment.Version.ToString()));
        result.Append(",\"windows\":").Append(Json(Environment.OSVersion.ToString()));
        using(var sha=SHA256.Create())result.Append(",\"default_provider\":").Append(Json(sha.GetType().FullName));
        using(var sha=FastHash.Create())result.Append(",\"fast_provider\":").Append(Json(sha.GetType().FullName));
        result.Append(",\"native_statuses\":[");for(int i=0;i<nativeStatuses.Count;i++){if(i>0)result.Append(',');result.Append(Json(nativeStatuses[i]));}result.Append(']');
        result.Append(",\"actual_file\":").Append(Json(file)).Append(",\"actual_file_bytes\":").Append(new FileInfo(file).Length).Append(",\"actual_file_sha256\":").Append(Json(expectedFile));
        result.Append(",\"input_bytes\":").Append(payload.Length).Append(",\"input_sha256\":").Append(Json(expected));
        result.Append(",\"real_mono\":true,\"real_bcrypt\":true,\"baseline_candidate_digests_equal\":true,\"native_success_statuses_zero\":true,\"fallback_before_input_passed\":true,\"terminal_after_input_passed\":true,\"disposal_checks_passed\":true,\"stream_mode_verified\":true,\"declared_failure_tests_passed\":true");
        result.Append(",\"loaded_assemblies\":[");
        bool loadedComma=false;foreach(var assembly in AppDomain.CurrentDomain.GetAssemblies())
        {if(loadedComma)result.Append(',');loadedComma=true;result.Append(Json(assembly.GetName().Name));}
        result.Append(']');
        result.Append(",\"benchmark\":[");
        string[] names={"SHA256.Create","SHA256CryptoServiceProvider","SHA256Cng","WindowsSha256","FastHash.Create"};
        Func<SHA256>[] factories={()=>SHA256.Create(),()=>new SHA256CryptoServiceProvider(),()=>new SHA256Cng(),()=>new WindowsSha256(),()=>FastHash.Create()};
        bool comma=false;
        for(int mode=0;mode<3;mode++)for(int provider=0;provider<factories.Length;provider++)
        {
            if(comma)result.Append(',');comma=true;
            Benchmark(result,names[provider],factories[provider],payload,expected,mode);
        }
        result.Append("],\"limits\":").Append(Json("Synthetic bounded CPU/stream timings include per-instance provider open/reset/dispose. They are not live startup attribution, file IO latency, Unity JIT configuration equivalence, GPU memory or author acceptance."));
        result.Append('}');return result.ToString();
    }

    private static void VectorChecks()
    {
        using(var sha=new WindowsSha256())
        {
            Check(Hex(sha.ComputeHash(new byte[0]))=="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","known empty vector");
            Check(Hex(sha.ComputeHash(Encoding.ASCII.GetBytes("abc")))=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","known abc vector and base ComputeHash resets");
            Check(Hex(sha.Hash)=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","Hash property preserved after ComputeHash");
            Check(Hex(sha.ComputeHash(Encoding.ASCII.GetBytes("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq")))=="248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1","known long vector");
            byte[] million=new byte[1000000];for(int i=0;i<million.Length;i++)million[i]=97;
            Check(Hex(sha.ComputeHash(million))=="cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0","known million a vector");
            int[] sizes={0,1,55,56,63,64,65,127,128,129,255,256,257,4095,4096,4097,65535,65536,65537};
            foreach(int size in sizes)
            {
                byte[] payload=Payload(size),wrapped=new byte[size+31];Buffer.BlockCopy(payload,0,wrapped,13,size);
                string expected=Hex(Digest(payload));byte[] original=(byte[])wrapped.Clone();
                Check(Hex(sha.ComputeHash(wrapped,13,size))==expected,"offset/count exact at "+size);
                Check(Equal(original,wrapped),"input unchanged at "+size);
                using(var stream=new MemoryStream(payload))Check(Hex(sha.ComputeHash(stream))==expected,"captured 4096-byte stream path at "+size);
                int first=size/2;
                byte[] output=new byte[first+7];
                sha.TransformBlock(wrapped,13,first,output,7);
                for(int i=0;i<first;i++)if(output[i+7]!=payload[i])throw new Exception("TransformBlock output mismatch");
                byte[] last=sha.TransformFinalBlock(wrapped,13+first,size-first);
                Check(last.Length==size-first&&Hex(sha.Hash)==expected,"incremental chunks and TransformFinalBlock/Hash at "+size);
                Check(Hex(sha.ComputeHash(payload))==expected,"reuse after TransformFinalBlock at "+size);
                sha.TransformBlock(wrapped,13,first,null,0);sha.Initialize();
                Check(Hex(sha.ComputeHash(payload))==expected,"explicit reset drops partial input at "+size);
            }
        }
    }

    private static void LifecycleChecks()
    {
        var api=new ObservedApi();var sha=new WindowsSha256(api);
        byte[] abc=Encoding.ASCII.GetBytes("abc");
        sha.ComputeHash(abc);sha.ComputeHash(abc);
        Check(api.Creates==3&&api.Destroys==2,"captured Mono calls Initialize after each ComputeHash");
        sha.Dispose();sha.Dispose();
        Check(api.Opens==1&&api.Closes==1&&api.Creates==api.Destroys,"all real handles released and double dispose idempotent");
        Check(api.Order[api.Order.Count-2]=="destroy"&&api.Order[api.Order.Count-1]=="close","destroy hash before close provider");
        Check(Error(()=>sha.ComputeHash(abc)) is ObjectDisposedException,"ComputeHash after disposal refused");
        Check(Error(()=>sha.Initialize()) is ObjectDisposedException,"Initialize after disposal refused");
        nativeStatuses.AddRange(api.Statuses);
        foreach(string status in api.Statuses)Check(status.EndsWith("=0x00000000",StringComparison.Ordinal),"real CNG successful call returns zero status");
        var abandonedApi=new ObservedApi();WeakReference weak=Abandon(abandonedApi);
        GC.Collect();GC.WaitForPendingFinalizers();GC.Collect();GC.WaitForPendingFinalizers();
        Check(!weak.IsAlive&&abandonedApi.Closes==1&&abandonedApi.Creates==abandonedApi.Destroys,"finalizer releases abandoned native handles");
    }
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static WeakReference Abandon(ObservedApi api)
    { var sha=new WindowsSha256(api);sha.ComputeHash(new byte[]{1,2,3});return new WeakReference(sha); }

    private static void FailureChecks()
    {
        string reason;
        using(var fallback=FastHash.Open(()=>new WindowsSha256(new WindowsCng("BYZANTINE_INVALID_ALGORITHM_FOR_PROBE")),out reason))
        {
            Check(reason!=null&&reason.Contains("NTSTATUS 0x"),"real Windows invalid-algorithm status checked at initialization");
            Check(fallback.GetType().FullName==typeof(SHA256Managed).FullName,"initialization failure falls back to exact original provider");
            Check(Hex(fallback.ComputeHash(new byte[0]))==Hex(Digest(new byte[0])),"initialization fallback correct digest");
            nativeStatuses.Add("real-invalid-algorithm="+reason);
        }
        using(var fallback=FastHash.Open(()=>new WindowsSha256(new WindowsCng("SHA1")),out reason))
            Check(reason!=null&&fallback is SHA256Managed,"wrong native digest length refused before any input");
        string[] initFailures={"open","property","create","missing-dll","missing-entry"};
        foreach(string operation in initFailures)
        {
            var api=new ObservedApi {Fault=operation};
            using(var fallback=FastHash.Open(()=>new WindowsSha256(api),out reason))
            {
                Check(reason!=null&&Hex(fallback.ComputeHash(new byte[]{97,98,99}))==Hex(Digest(new byte[]{97,98,99})),"DECLARED injected "+operation+" initialization fallback correct");
                Check(api.Updates==0&&api.Finishes==0,"DECLARED injected "+operation+" fallback before native input");
                Check(api.Opens==api.Closes&&api.Creates==api.Destroys,"DECLARED injected "+operation+" partial handles cleaned");
            }
        }
        foreach(string operation in new[]{"update","finish"})
        {
            var api=new ObservedApi();var sha=new WindowsSha256(api);
            sha.TransformBlock(new byte[]{1,2,3},0,3,null,0);api.Fault=operation;
            Exception first=Error(()=>sha.ComputeHash(new byte[]{4,5,6}));
            int calls=api.Updates+api.Finishes;
            Check(first is CryptographicException&&first.Message.Contains("NTSTATUS 0x"),"DECLARED injected "+operation+" error preserves checked status");
            Check(ReferenceEquals(first,Error(()=>sha.ComputeHash(new byte[]{7,8,9}))),"DECLARED injected "+operation+" terminal error memoized");
            Check(ReferenceEquals(first,Error(()=>sha.Initialize())),"DECLARED injected "+operation+" no reinitialization/replay after input");
            Check(api.Updates+api.Finishes==calls,"DECLARED injected "+operation+" no further hashing or fallback");
            sha.Dispose();Check(api.Opens==api.Closes&&api.Creates==api.Destroys,"DECLARED injected "+operation+" terminal handles cleaned");
        }
        foreach(string operation in new[]{"destroy","close"})
        {
            var api=new ObservedApi();var sha=new WindowsSha256(api);api.Fault=operation;
            Check(Error(()=>sha.Dispose()) is CryptographicException,"DECLARED injected "+operation+" disposal checks status");
            Check(api.Closes==0,"DECLARED injected "+operation+" native ownership retained for retry");
            Check(Error(()=>sha.ComputeHash(new byte[]{1})) is ObjectDisposedException,"DECLARED injected "+operation+" use refused after failed disposal");
            api.Fault=null;sha.Dispose();sha.Dispose();
            Check(api.Opens==api.Closes&&api.Creates==api.Destroys,"DECLARED injected "+operation+" second disposal releases retained handles");
        }
        foreach(string operation in new[]{"destroy","create"})foreach(bool automatic in new[]{true,false})
        {
            var api=new ObservedApi();var sha=new WindowsSha256(api);
            string mode=automatic?"automatic post-digest":"explicit partial-input";
            if(!automatic)sha.TransformBlock(new byte[]{1,2,3},0,3,null,0);
            api.Fault=operation;bool returnedDigest=false;
            Exception first=automatic?
                Error(()=>{sha.ComputeHash(new byte[]{4,5,6});returnedDigest=true;}):Error(()=>sha.Initialize());
            Check(first is CryptographicException&&first.Message.Contains("NTSTATUS 0x"),"DECLARED injected "+mode+" "+operation+" reset failure checks native status");
            Check(!returnedDigest,"DECLARED injected "+mode+" "+operation+" reset failure cannot return digest");
            Check(api.Updates==1&&api.Finishes==(automatic?1:0),"DECLARED injected "+mode+" "+operation+" reset fails at intended stage");
            int calls=api.Statuses.Count;
            Check(ReferenceEquals(first,Error(()=>sha.ComputeHash(new byte[]{7,8,9}))),"DECLARED injected "+mode+" "+operation+" reset failure remains terminal");
            Check(ReferenceEquals(first,Error(()=>sha.Initialize())),"DECLARED injected "+mode+" "+operation+" reset failure refuses reinitialization");
            Check(api.Statuses.Count==calls,"DECLARED injected "+mode+" "+operation+" reset failure makes no native retry/replay or silent fallback");
            api.Fault=null;sha.Dispose();sha.Dispose();
            Check(api.Opens==api.Closes&&api.Creates==api.Destroys,"DECLARED injected "+mode+" "+operation+" reset failure retained handles cleaned");
        }
        string unexpectedReason=null;
        Check(Error(()=>FastHash.Open(()=>{throw new OutOfMemoryException("DECLARED unexpected initialization failure");},out unexpectedReason)) is OutOfMemoryException,
            "unexpected initialization errors propagate and never silently fallback");
    }

    private static void StateCompatibilityChecks()
    {
        using(var original=SHA256.Create())using(var fast=new WindowsSha256())
        {
            original.ComputeHash(new byte[]{0});fast.ComputeHash(new byte[]{0});
            original.TransformBlock(new byte[]{1,2,3},0,3,null,0);fast.TransformBlock(new byte[]{1,2,3},0,3,null,0);
            original.Initialize();fast.Initialize();
            Check(Error(()=>original.Hash.GetHashCode()).GetType()==Error(()=>fast.Hash.GetHashCode()).GetType(),"mixed TransformBlock/Initialize Hash state matches original");
            byte[] tail={4,5};Check(Equal(original.ComputeHash(tail),fast.ComputeHash(tail)),"ComputeHash after partial/reset matches original");
            Check(Error(()=>original.Hash.GetHashCode()).GetType()==Error(()=>fast.Hash.GetHashCode()).GetType(),"mixed ComputeHash Hash state matches original");
        }
    }

    private static void Benchmark(StringBuilder result,string name,Func<SHA256> create,byte[] payload,string expected,int mode)
    {
        string[] modes={"byte-array-16MiB","ComputeHash-Stream-4096-16MiB","200-new-providers-8KiB"};
        int repeats=mode==2?200:1;byte[] input=mode==2?Payload(8192):payload;string digest=mode==2?Hex(Digest(input)):expected;
        string provider;
        using(var sha=create())provider=sha.GetType().FullName;
        result.Append("{\"factory\":").Append(Json(name)).Append(",\"provider\":").Append(Json(provider)).Append(",\"mode\":").Append(Json(modes[mode]));
        result.Append(",\"bytes_per_sample\":").Append((long)input.Length*repeats).Append(",\"samples\":[");
        for(int sample=0;sample<4;sample++)
        {
            var timer=Stopwatch.StartNew();
            for(int i=0;i<repeats;i++)using(var sha=create())
            {
                byte[] actual;
                if(mode==1)using(var stream=new MemoryStream(input))actual=sha.ComputeHash(stream);
                else actual=sha.ComputeHash(input);
                if(Hex(actual)!=digest)throw new Exception("Benchmark digest mismatch: "+name+"/"+mode);
            }
            timer.Stop();
            if(sample==0)continue;
            if(sample>1)result.Append(',');
            double seconds=timer.Elapsed.TotalSeconds;
            result.Append("{\"elapsed_ms\":").Append((seconds*1000).ToString("F6",CultureInfo.InvariantCulture));
            result.Append(",\"mb_per_second\":").Append(((long)input.Length*repeats/seconds/1000000).ToString("F6",CultureInfo.InvariantCulture)).Append('}');
        }
        result.Append("]}");
    }

    private sealed class ObservedApi : ICngApi
    {
        private readonly WindowsCng native=new WindowsCng();
        internal string Fault;
        internal int Opens,Closes,Creates,Destroys,Updates,Finishes;
        internal readonly List<string> Order=new List<string>(),Statuses=new List<string>();
        private const int Injected=unchecked((int)0xc000000d);
        private int Record(string name,int status) { Statuses.Add(name+"=0x"+((uint)status).ToString("x8"));return status; }
        public int Open(out IntPtr provider)
        {
            provider=IntPtr.Zero;
            if(Fault=="missing-dll")throw new DllNotFoundException("DECLARED injected unavailable DLL");
            if(Fault=="missing-entry")throw new EntryPointNotFoundException("DECLARED injected unavailable entrypoint");
            if(Fault=="open")return Record("open",Injected);
            int status=native.Open(out provider);if(status>=0)Opens++;Order.Add("open");return Record("open",status);
        }
        public int GetHashLength(IntPtr provider,out uint length,out uint returned)
        { if(Fault=="property"){length=returned=0;return Record("property",Injected);}return Record("property",native.GetHashLength(provider,out length,out returned)); }
        public int Create(IntPtr provider,out IntPtr hash)
        { hash=IntPtr.Zero;if(Fault=="create")return Record("create",Injected);int status=native.Create(provider,out hash);if(status>=0)Creates++;Order.Add("create");return Record("create",status); }
        public int Update(IntPtr hash,IntPtr input,uint count)
        { Updates++;if(Fault=="update")return Record("update",Injected);return Record("update",native.Update(hash,input,count)); }
        public int Finish(IntPtr hash,byte[] digest)
        { Finishes++;if(Fault=="finish")return Record("finish",Injected);return Record("finish",native.Finish(hash,digest)); }
        public int Destroy(IntPtr hash)
        { if(Fault=="destroy")return Record("destroy",Injected);int status=native.Destroy(hash);if(status>=0)Destroys++;Order.Add("destroy");return Record("destroy",status); }
        public int Close(IntPtr provider)
        { if(Fault=="close")return Record("close",Injected);int status=native.Close(provider);if(status>=0)Closes++;Order.Add("close");return Record("close",status); }
    }
    private static byte[] Payload(int count) { var bytes=new byte[count];for(int i=0;i<count;i++)bytes[i]=(byte)(i%251);return bytes; }
    private static byte[] Digest(byte[] input) { using(var sha=SHA256.Create())return sha.ComputeHash(input); }
    private static bool Equal(byte[] a,byte[] b) { if(a.Length!=b.Length)return false;for(int i=0;i<a.Length;i++)if(a[i]!=b[i])return false;return true; }
    private static string Hex(byte[] bytes) { return BitConverter.ToString(bytes).Replace("-", "").ToLowerInvariant(); }
    private static Exception Error(Action action) { try{action();}catch(Exception e){return e;}throw new Exception("Expected error missing"); }
    private static void Check(bool ok,string why) { if(!ok)throw new Exception("CHECK FAILED: "+why);checks++; }
    private static string Json(string s) { return "\""+s.Replace("\\","\\\\").Replace("\"","\\\"").Replace("\r","\\r").Replace("\n","\\n")+"\""; }
}
