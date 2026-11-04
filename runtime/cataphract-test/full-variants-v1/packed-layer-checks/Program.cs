// File-only old/new production-code regression. No Unity, Blender or game API.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Text.Json;
using System.Threading;
using Old = OriginalCataphractVariants;
using New = ByzantineCataphractVariants;

internal static class Program
{
    const long MiB=1024*1024;
    static readonly string[] Coats={"Bay","Black","IronGrey","Chestnut","Palomino","White"};
    static readonly string[] Styles={"lamellar","scale"},Finishes={"steel","fire_gilded"};
    static readonly HashSet<int> Yellow=new(){1,3,4,5,6,9,12,13,14,17,19,20,21,22};
    static long checks;
    static void Need(bool value,string reason){checks++;if(!value)throw new InvalidDataException(reason);}
    static string Hash(byte[] bytes)=>Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
    static void Json(string path,object value)
    {File.WriteAllText(path,JsonSerializer.Serialize(value,new JsonSerializerOptions{WriteIndented=true})+"\n");}
    static string[] Parts()
    {
        var parts=new List<string>();
        foreach(string style in Styles)foreach(string finish in Finishes)foreach(string suffix in new[]{"","_black"})parts.Add($"core_{style}_{finish}{suffix}");
        parts.AddRange(Coats.Select(coat=>"horse_"+coat));
        for(int shield=0;shield<23;shield++){string key="shield_"+shield.ToString("D2");parts.Add(key);parts.Add(key+"_black");if(Yellow.Contains(shield))parts.Add(key+"_yellow");}
        foreach(string style in Styles)foreach(string shape in new[]{"almond_kite","sentinel_round","long_kite"})parts.Add($"shadow_{style}_{shape}");
        Need(parts.Count==80&&parts.Distinct().Count()==80,"Exact80-part domain");return parts.ToArray();
    }
    sealed record Packet(string Part,int Face,string File,int Bytes,string Sha256);
    sealed class Corpus
    {
        internal readonly string Root,Manifest,ManifestHash;
        internal readonly int Width,Height,GroundY;
        internal readonly List<Packet> Packets=new();
        internal Corpus(string path)
        {
            Manifest=Path.GetFullPath(path);byte[] raw=File.ReadAllBytes(Manifest);Need(raw.Length>0&&raw.Length<=8*MiB,"Bounded manifest");ManifestHash=Hash(raw);
            using var doc=JsonDocument.Parse(raw);var d=doc.RootElement;
            Need(d.GetProperty("schema").GetString()=="cat-low-memory-packets/1"&&!d.GetProperty("synthetic").GetBoolean(),"Actual retained packet corpus required");
            Root=Path.GetFullPath(d.GetProperty("directory").GetString());Need(Path.IsPathFullyQualified(Root)&&Directory.Exists(Root),"Absolute retained source root");
            var scenarios=d.GetProperty("scenarios");Need(scenarios.GetArrayLength()==1,"One bounded original phase");var s=scenarios[0];
            Need(s.GetProperty("action").GetString()=="lance_walk"&&s.GetProperty("phases").GetArrayLength()==1&&s.GetProperty("phases")[0].GetInt32()==96,"Original phase96 proof");
            Width=s.GetProperty("width").GetInt32();Height=s.GetProperty("height").GetInt32();GroundY=s.GetProperty("groundY").GetInt32();
            Need(Width==384&&Height==384&&GroundY==240,"Original canvas/pivot proof");
            var names=new HashSet<string>();
            foreach(var row in d.GetProperty("packets").EnumerateArray())
            {
                Need(row.GetProperty("action").GetString()=="lance_walk"&&row.GetProperty("phase").GetInt32()==96,"Packet action/phase");
                var p=new Packet(row.GetProperty("part").GetString(),row.GetProperty("face").GetInt32(),row.GetProperty("file").GetString(),row.GetProperty("bytes").GetInt32(),row.GetProperty("sha256").GetString());
                Need(p.Face>=0&&p.Face<8&&p.Bytes>=8&&p.Bytes<=64*MiB&&p.Sha256.Length==64,"Bounded packet");
                string resolved=Resolve(p);Need(names.Add(resolved),"No packet file aliases");Packets.Add(p);
            }
            var actual=Packets.Select(p=>p.Face+"/"+p.Part).ToHashSet();
            var expected=Enumerable.Range(0,8).SelectMany(f=>Parts().Select(p=>f+"/"+p)).ToHashSet();
            Need(Packets.Count==640&&actual.Count==640&&actual.SetEquals(expected),"Complete640 packet domain");
        }
        string Resolve(Packet p)
        {Need(!Path.IsPathFullyQualified(p.File),"Relative packet path");string full=Path.GetFullPath(Path.Combine(Root,p.File));Need(full.StartsWith(Path.TrimEndingDirectorySeparator(Root)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase),"Packet stays in retained source root");return full;}
        internal byte[] Read(Packet p)
        {string file=Resolve(p);Need(new FileInfo(file).Length==p.Bytes,"Packet extent unchanged");byte[] b=File.ReadAllBytes(file);Need(b.Length==p.Bytes&&Hash(b)==p.Sha256,"Packet SHA unchanged");return b;}
    }
    static Old.NativeLayer ReadOld(byte[] packet){using var s=new MemoryStream(packet,false);return Old.NativeLayer.Read(s,packet.Length);}
    static New.NativeLayer ReadNew(byte[] packet){using var s=new MemoryStream(packet,false);return New.NativeLayer.Read(s,packet.Length);}
    static void Raw(Old.NativeLayer a,New.NativeLayer b)
    {
        Need((a.X,a.Y,a.Width,a.Height,a.Values.Length)==(b.X,b.Y,b.Width,b.Height,b.Values.Length),"Layer metadata exact");
        Need(b.Bytes*2==a.Bytes,"Candidate retains exactly half the pixel-body bytes");
        for(int i=0;i<a.Values.Length;i++)Need(BitConverter.SingleToInt32Bits(a.Values[i])==BitConverter.SingleToInt32Bits(b.Values[i]),"Raw float bits exact");
    }
    static void Frames(Old.ComposedFrame a,New.ComposedFrame b)
    {
        Need((a.Left,a.Top,a.Width,a.Height,a.Bytes)==(b.Left,b.Top,b.Width,b.Height,b.Bytes),"Composed metadata exact");
        Need(a.Colour.AsSpan().SequenceEqual(b.Colour),"Composed colour byte exact");
        Need(a.Mask.AsSpan().SequenceEqual(b.Mask),"Composed mask byte exact");
    }
    static byte[] Encode(ushort[] pixels,int width=1,int height=1,int x=4,int y=4,int scale=2,int flags=0)
    {
        using var s=new MemoryStream();using var w=new BinaryWriter(s);
        w.Write(0x31594c43);w.Write((ushort)width);w.Write((ushort)height);w.Write((ushort)x);w.Write((ushort)y);w.Write((ushort)scale);w.Write((ushort)flags);w.Flush();
        using(var zip=new DeflateStream(s,CompressionLevel.Optimal,true))using(var data=new BinaryWriter(zip))foreach(ushort v in pixels)data.Write(v);
        return s.ToArray();
    }
    static Exception Failure(Func<object> action)
    {try{action();return null;}catch(Exception e){return e;}}
    static void SameFailure(byte[] bytes)
    {
        Exception a=Failure(()=>ReadOld(bytes)),b=Failure(()=>ReadNew(bytes));
        Need(a!=null&&b!=null&&a.GetType()==b.GetType()&&a.Message==b.Message,"Identical refusal contract");
    }
    static object Synthetic()
    {
        long accepted=0,refused=0;
        for(int half=0;half<65536;half++)
        {
            byte[] bytes=Encode(new[]{(ushort)half,(ushort)0,(ushort)0,(ushort)0x3c00,(ushort)0,(ushort)32000});
            Old.NativeLayer a=null;New.NativeLayer b=null;
            Exception ea=Failure(()=>a=ReadOld(bytes)),eb=Failure(()=>b=ReadNew(bytes));
            Need((ea==null)==(eb==null),"Halfword acceptance exact");
            if(ea==null){Raw(a,b);accepted++;}else{Need(ea.GetType()==eb.GetType()&&ea.Message==eb.Message,"Halfword refusal exact");refused++;}
        }
        ushort[] depths={0,1,29999,30000,30001,65534,65535};
        ushort[] alpha={0,1,0x3555,0x3800,0x3bff,0x3c00,0x3c01};
        foreach(ushort depth in depths)foreach(ushort opacity in alpha)
        {
            byte[] bytes=Encode(new ushort[]{0x3c00,0x3400,0x3555,opacity,0,depth});
            var a=Failure(()=>ReadOld(bytes));var b=Failure(()=>ReadNew(bytes));
            Need((a==null)==(b==null),"Alpha/depth acceptance exact");
            if(a==null)Raw(ReadOld(bytes),ReadNew(bytes));else SameFailure(bytes);
        }
        byte[] valid=Encode(new ushort[]{0x3c00,0,0,0x3800,0,30000});
        var array=ReadOld(valid);var view=ReadNew(valid);
        foreach(int index in new[]{-1,int.MinValue,array.Values.Length,int.MaxValue})
        {
            Exception a=Failure(()=>array.Values[index]),b=Failure(()=>view.Values[index]);
            Need(a is IndexOutOfRangeException&&b is IndexOutOfRangeException,"Read-only view preserves index bounds refusal");
        }
        SameFailure(valid.Take(16).ToArray()); // No compressed pixel data; unambiguous truncation.
        byte[] magic=(byte[])valid.Clone();magic[0]^=1;SameFailure(magic);
        foreach(int n in new[]{0,15})SameFailure(new byte[n]);
        foreach((int w,int h,int x,int y,int scale,int flags) in new[]{(0,1,4,4,2,0),(2049,1,4,4,2,0),(1,1,4096,4,2,0),(1,1,4,4,1,0),(1,1,4,4,2,1)})
            SameFailure(Encode(new ushort[]{0,0,0,0,0,65535},w,h,x,y,scale,flags));
        SameFailure(Encode(new ushort[]{0x3c00,0,0,0x3800,0x3c00,30000}));
        SameFailure(Encode(new ushort[]{0,0,0,0x3c00,0,30000,0}));
        var tuples=new[]{new ushort[]{0x3c00,0x3400,0x3555,0x3800,0x3400,30000},new ushort[]{0x3bff,0x3555,0x3800,0x3555,0,30000},new ushort[]{0x0001,0x03ff,0x5000,0x3c01,0,29999}};
        var old=tuples.Select(p=>ReadOld(Encode(p))).ToArray();var next=tuples.Select(p=>ReadNew(Encode(p))).ToArray();
        byte[] shadow=new byte[64];shadow[4*8+4]=149;
        foreach(int[] order in new[]{new[]{0,1,2},new[]{1,2,0},new[]{2,0,1},new[]{0,2,1},new[]{1,0,2},new[]{2,1,0}})
            Frames(Old.NativeComposer.Compose(order.Select(i=>old[i]).ToArray(),shadow,8,8,5),New.NativeComposer.Compose(order.Select(i=>next[i]).ToArray(),shadow,8,8,5));
        return new{halfwords=65536,accepted,refused,alphaDepthCases=depths.Length*alpha.Length,depthTieLayerOrders=6};
    }
    static object Regression(Corpus corpus)
    {
        long packets=0,compositions=0,rawValues=0,maxDecoded=0;double oldSeconds=0,newSeconds=0;
        var wall=Stopwatch.StartNew();
        for(int face=0;face<8;face++)
        {
            var old=new Dictionary<string,Old.NativeLayer>();var next=new Dictionary<string,New.NativeLayer>();
            var shadows=new Dictionary<string,(byte[] Old,byte[] New)>();long decoded=0;
            foreach(var packet in corpus.Packets.Where(p=>p.Face==face))
            {
                byte[] data=corpus.Read(packet);packets++;
                if(packet.Part.StartsWith("shadow_",StringComparison.Ordinal))
                {byte[] a=Old.NativeShadow.Read(data,corpus.Width,corpus.Height),b=New.NativeShadow.Read(data,corpus.Width,corpus.Height);Need(a.AsSpan().SequenceEqual(b),"Actual3D shadow byte exact");shadows.Add(packet.Part,(a,b));decoded+=a.Length+b.Length;}
                else{var a=ReadOld(data);var b=ReadNew(data);Raw(a,b);rawValues+=a.Values.Length;old.Add(packet.Part,a);next.Add(packet.Part,b);decoded+=a.Bytes+b.Bytes;}
                Need(decoded<=384*MiB,"Decoded regression face stays below384MiB");
            }
            maxDecoded=Math.Max(maxDecoded,decoded);
            foreach(string style in Styles)foreach(string finish in Finishes)foreach(string coat in Coats)for(int shield=0;shield<23;shield++)foreach(int palette in new[]{0,4,6})
            {
                string core=$"core_{style}_{finish}"+(palette==6?"_black":""),horse="horse_"+coat,s="shield_"+shield.ToString("D2");if(palette==6)s+="_black";else if(palette==4&&Yellow.Contains(shield))s+="_yellow";
                string shape=shield<9?"almond_kite":shield<16?"sentinel_round":"long_kite";var shadow=shadows[$"shadow_{style}_{shape}"];
                var watch=Stopwatch.StartNew();var a=Old.NativeComposer.Compose(new[]{old[core],old[horse],old[s]},shadow.Old,corpus.Width,corpus.Height,corpus.GroundY);watch.Stop();oldSeconds+=watch.Elapsed.TotalSeconds;
                watch.Restart();var b=New.NativeComposer.Compose(new[]{next[core],next[horse],next[s]},shadow.New,corpus.Width,corpus.Height,corpus.GroundY);watch.Stop();newSeconds+=watch.Elapsed.TotalSeconds;
                Frames(a,b);compositions++;
            }
            Console.WriteLine("face="+face+" compositions="+compositions);Console.Out.Flush();
        }
        Need(packets==640&&compositions==13248,"Complete original-phase/facing/palette/combinations coverage");
        return new{packets,compositions,rawFloatValuesCompared=rawValues,maximumDecodedFaceBytes=maxDecoded,
            oldComposeSeconds=oldSeconds,newComposeSeconds=newSeconds,wallSeconds=wall.Elapsed.TotalSeconds,
            exactColourMaskShadowAndExtent=true,scope="One real phase96; all552outfits/3ownerclasses/8facings, not all1504phases/game"};
    }
    static object Measure(Corpus corpus,bool baseline)
    {
        var watch=Stopwatch.StartNew();long declared=0,count=0;object retained;
        if(baseline)
        {var layers=new List<Old.NativeLayer>();foreach(var packet in corpus.Packets.Where(p=>!p.Part.StartsWith("shadow_",StringComparison.Ordinal))){var layer=ReadOld(corpus.Read(packet));declared+=layer.Bytes;layers.Add(layer);}retained=layers;count=layers.Count;}
        else
        {var layers=new List<New.NativeLayer>();foreach(var packet in corpus.Packets.Where(p=>!p.Part.StartsWith("shadow_",StringComparison.Ordinal))){var layer=ReadNew(corpus.Read(packet));declared+=layer.Bytes;layers.Add(layer);}retained=layers;count=layers.Count;}
        watch.Stop();GC.Collect();GC.WaitForPendingFinalizers();GC.Collect();long managed=GC.GetTotalMemory(false);var process=Process.GetCurrentProcess();process.Refresh();
        var result=new{baseline,layers=count,retainedPixelBytes=declared,loadAndDecodeSeconds=watch.Elapsed.TotalSeconds,
            managedLiveBytes=managed,processPeakWorkingSetBytes=process.PeakWorkingSet64,processWorkingSetBytes=process.WorkingSet64,
            totalAllocatedBytes=GC.GetTotalAllocatedBytes(true),scope="Fixed592-layer corpus held simultaneously; excludes runtimeLRU/fullgame and GPU"};
        Need(count==592,"Complete fixed592 layer corpus");GC.KeepAlive(retained);return result;
    }
    static int Main(string[] args)
    {
        string output=null;var started=Stopwatch.StartNew();
        try
        {
            Need(args.Length==8&&args[0]=="--mode"&&args[2]=="--manifest"&&args[4]=="--out"&&args[6]=="--start-token","Explicit finite command required");
            string mode=args[1];Need(new[]{"synthetic","regression","old-memory","new-memory"}.Contains(mode),"Known mode required");output=Path.GetFullPath(args[5]);Need(!File.Exists(output),"Preserve prior numeric result");
            string token=Path.GetFullPath(args[7]);var wait=Stopwatch.StartNew();while(!File.Exists(token)){if(wait.Elapsed.TotalSeconds>30)throw new TimeoutException("Supervisor START not released");Thread.Sleep(25);}
            using(var doc=JsonDocument.Parse(File.ReadAllBytes(token)))Need(doc.RootElement.GetProperty("pid").GetInt32()==Environment.ProcessId,"START identifies this owned process");
            var corpus=new Corpus(args[3]);object synthetic=null,native;
            if(mode=="synthetic"){synthetic=Synthetic();native=new{scope="Synthetic format/half/rounding/refusal controls only"};}
            else if(mode=="regression")native=Regression(corpus);else native=Measure(corpus,mode=="old-memory");
            Need(Hash(File.ReadAllBytes(corpus.Manifest))==corpus.ManifestHash,"Input manifest bookend exact");
            Json(output,new{schema="cat-packed-native-layer-checks/1",passed=true,mode,checks,synthetic,native,
                manifest=corpus.Manifest,manifestSha256=corpus.ManifestHash,seconds=started.Elapsed.TotalSeconds,
                installed=false,gameLaunched=false,nativeGpu=false});return 0;
        }
        catch(Exception error)
        {if(output!=null)Json(output,new{schema="cat-packed-native-layer-checks/1",passed=false,checks,error=error.ToString(),seconds=started.Elapsed.TotalSeconds});Console.Error.WriteLine(error);return 1;}
    }
}
