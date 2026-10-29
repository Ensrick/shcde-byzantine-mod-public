#nullable enable
using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Collections.Generic;
using System.Diagnostics;
using System.Reflection;
using System.Security.Cryptography;
using ByzantineCataphractVariants;

// File-only quality comparison. No Unity, Blender, game, asset mutation or image export.
internal static class Program
{
    internal const string ProductionSource = "b3b3269eddacc85091784d0eda7616125e156d7b";
    private const long DecodedLimit = 512L * 1024 * 1024;
    private static readonly Dictionary<string,string> ExpectedSources = new()
    {
        ["NativeLayer.cs"]="9b6c8352512b09078f789847b6c603517484b13027b65e9223c0e415bb17463b",
        ["NativeAssets.cs"]="3c9083e78e8c5259beb858c13566295a59df05c1ba156574d5852677b2db45a0",
        ["AppearanceState.cs"]="1a049db7494c380338d42ecc06a121c9ea761df4d9a3c80c4c40b705552fc2c7"
    };
    private static readonly string[] Coats={"Bay","Black","IronGrey","Chestnut","Palomino","White"};
    private static readonly HashSet<int> Yellow=new(){1,3,4,5,6,9,12,13,14,17,19,20,21,22};
    private static readonly string[] Styles={"lamellar","scale"}, Finishes={"steel","fire_gilded"};
    private static readonly string[] Parts=MakeParts();
    private static void Need(bool value,string reason){if(!value)throw new InvalidDataException(reason);}
    private static string Digest(byte[] bytes)=>Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
    private static string Key(string action,int phase,int face,string part)=>$"{action}|{phase}|{face}|{part}";
    private static bool Name(string value)=>value.Length>0&&value.Length<100&&value.All(c=>char.IsAsciiLetterOrDigit(c)||c=='_');
    private static string[] MakeParts()
    {
        var parts=new List<string>();
        foreach(string style in Styles)foreach(string finish in Finishes)foreach(string suffix in new[]{"","_black"})parts.Add($"core_{style}_{finish}{suffix}");
        parts.AddRange(Coats.Select(coat=>"horse_"+coat));
        for(int shield=0;shield<23;shield++){string key="shield_"+shield.ToString("D2");parts.Add(key);parts.Add(key+"_black");if(Yellow.Contains(shield))parts.Add(key+"_yellow");}
        foreach(string style in Styles)foreach(string shape in new[]{"almond_kite","sentinel_round","long_kite"})parts.Add($"shadow_{style}_{shape}");
        Need(parts.Count==80&&parts.Distinct().Count()==80,"Internal complete part domain");return parts.ToArray();
    }
    private sealed record Scenario(string Action,int[] Phases,int Width,int Height,int GroundY)
    {internal string Identity=>Action+"/"+string.Join(",",Phases)+$"/{Width}/{Height}/{GroundY}";}
    private sealed record Packet(string Action,int Phase,int Face,string Part,string File,int Bytes,string Sha256)
    {internal string Identity=>Key(Action,Phase,Face,Part);}
    private sealed class Manifest
    {
        internal readonly string File,Root,Hash;internal readonly bool Synthetic;
        internal readonly Scenario[] Scenarios;internal readonly Dictionary<string,Packet> Packets=new();
        internal Manifest(string path)
        {
            File=Path.GetFullPath(path);var info=new FileInfo(File);Need(info.Length>0&&info.Length<=8*1024*1024,"Manifest extent");
            byte[] bytes=System.IO.File.ReadAllBytes(File);Hash=Digest(bytes);
            using var doc=JsonDocument.Parse(bytes,new JsonDocumentOptions{MaxDepth=24});Unique(doc.RootElement);
            var value=doc.RootElement;Need(value.GetProperty("schema").GetString()=="cat-low-memory-packets/1","Manifest schema");
            string? directory=value.GetProperty("directory").GetString();Need(directory!=null&&Path.IsPathFullyQualified(directory),"Absolute packet directory required");
            Root=Path.GetFullPath(directory!);Need(Directory.Exists(Root),"Packet directory missing");
            Synthetic=value.TryGetProperty("synthetic",out var synthetic)&&synthetic.GetBoolean();
            Scenarios=value.GetProperty("scenarios").EnumerateArray().Select(v=>new Scenario(v.GetProperty("action").GetString()!,v.GetProperty("phases").EnumerateArray().Select(p=>p.GetInt32()).ToArray(),v.GetProperty("width").GetInt32(),v.GetProperty("height").GetInt32(),v.GetProperty("groundY").GetInt32())).ToArray();
            Need(Scenarios.Length>0&&Scenarios.Length<=8&&Scenarios.Select(s=>s.Action).Distinct().Count()==Scenarios.Length,"Unique bounded scenario actions required");
            Need(Scenarios.Sum(s=>s.Phases.Length)<=32,"At most32 phase groups in one comparison");
            foreach(var scenario in Scenarios)Need(Name(scenario.Action)&&scenario.Phases.Length>0&&scenario.Phases.Distinct().Count()==scenario.Phases.Length&&scenario.Phases.All(p=>p>=0&&p<4096)&&scenario.Width>=8&&scenario.Height>=8&&scenario.Width<=2048&&scenario.Height<=2048&&scenario.GroundY>0&&scenario.GroundY<scenario.Height,"Invalid scenario dimensions/phases");
            foreach(var row in value.GetProperty("packets").EnumerateArray())
            {
                var packet=new Packet(row.GetProperty("action").GetString()!,row.GetProperty("phase").GetInt32(),row.GetProperty("face").GetInt32(),row.GetProperty("part").GetString()!,row.GetProperty("file").GetString()!,row.GetProperty("bytes").GetInt32(),row.GetProperty("sha256").GetString()!);
                Need(packet.Face>=0&&packet.Face<8&&packet.Bytes>=8&&packet.Bytes<=64*1024*1024&&packet.Sha256.Length==64&&packet.Sha256.All(c=>char.IsAsciiHexDigit(c)),"Invalid packet identity/extent/hash");
                Need(Packets.TryAdd(packet.Identity,packet),"Duplicate packet identity");Resolve(packet);
            }
            var expected=new HashSet<string>(Scenarios.SelectMany(s=>s.Phases.SelectMany(p=>Enumerable.Range(0,8).SelectMany(f=>Parts.Select(k=>Key(s.Action,p,f,k))))));
            Need(Packets.Count==expected.Count&&expected.SetEquals(Packets.Keys),"Exact all-eight-facing / all80-part packet domain required");
            Need(Packets.Values.Select(Resolve).Distinct(StringComparer.OrdinalIgnoreCase).Count()==Packets.Count,"Packet file aliases are not distinct identities");
        }
        private static void Unique(JsonElement value)
        {
            if(value.ValueKind==JsonValueKind.Object){var seen=new HashSet<string>();foreach(var property in value.EnumerateObject()){Need(seen.Add(property.Name),"Duplicate JSON property: "+property.Name);Unique(property.Value);}}
            if(value.ValueKind==JsonValueKind.Array)foreach(var item in value.EnumerateArray())Unique(item);
        }
        internal string Resolve(Packet packet)
        {
            Need(!string.IsNullOrWhiteSpace(packet.File)&&!Path.IsPathFullyQualified(packet.File),"Relative packet file required");
            string file=Path.GetFullPath(Path.Combine(Root,packet.File));Need(file.StartsWith(Path.TrimEndingDirectorySeparator(Root)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase),"Packet path escapes its root");return file;
        }
        internal byte[] Read(Packet packet)
        {
            string path=Resolve(packet);Need(new FileInfo(path).Length==packet.Bytes,"Packet length changed: "+packet.Identity);
            byte[] bytes=System.IO.File.ReadAllBytes(path);Need(bytes.Length==packet.Bytes&&Digest(bytes)==packet.Sha256.ToLowerInvariant(),"Packet checksum changed: "+packet.Identity);return bytes;
        }
    }
    private sealed class Metrics
    {
        internal long PacketPairs,IdenticalPackets,RawExtentChanges,RawAlphaChanges,RawTeamChanges,CoveredDepthChanges,RawOpaquePixels,Compositions,ExactCompositions,ExtentChanges,ColourChanges,ColourAlphaChanges,MaskChanges,ShadowChanges,DecodedPeak;
        internal int MaximumColourDifference,MaximumMaskDifference;internal double RawRgbSum,RawTeamSum,MaximumDepthDifferenceMetres;
        internal readonly List<object> Examples=new();
        internal bool Passed=>RawExtentChanges==0&&RawAlphaChanges==0&&ExtentChanges==0&&ColourAlphaChanges==0&&MaskChanges==0&&ShadowChanges==0&&MaximumColourDifference<=1;
    }
    private static NativeLayer Layer(byte[] bytes){using var stream=new MemoryStream(bytes,false);return NativeLayer.Read(stream,bytes.Length);}
    private static void Raw(NativeLayer a,NativeLayer b,Metrics metrics)
    {
        if((a.X,a.Y,a.Width,a.Height)!=(b.X,b.Y,b.Width,b.Height)){metrics.RawExtentChanges++;return;}
        for(int i=0;i<a.Values.Length;i+=6)
        {
            if(a.Values[i+3]!=b.Values[i+3])metrics.RawAlphaChanges++;
            if(a.Values[i+4]!=b.Values[i+4])metrics.RawTeamChanges++;
            if(a.Values[i+3]>.99f&&b.Values[i+3]>.99f){metrics.RawOpaquePixels++;for(int k=0;k<3;k++)metrics.RawRgbSum+=Math.Abs((double)a.Values[i+k]-b.Values[i+k]);metrics.RawTeamSum+=Math.Abs((double)a.Values[i+4]-b.Values[i+4]);}
            if(a.Values[i+3]>0&&b.Values[i+3]>0&&a.Values[i+5]!=b.Values[i+5]){metrics.CoveredDepthChanges++;metrics.MaximumDepthDifferenceMetres=Math.Max(metrics.MaximumDepthDifferenceMetres,Math.Abs((double)a.Values[i+5]-b.Values[i+5]));}
        }
    }
    private static Dictionary<string,string> Sources()
    {
        var hashes=new Dictionary<string,string>();foreach(var row in ExpectedSources)
        {
            using var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream(row.Key)??throw new InvalidDataException("Embedded production source absent");using var reader=new StreamReader(stream,Encoding.UTF8);
            string hash=Digest(Encoding.UTF8.GetBytes(reader.ReadToEnd().Replace("\r\n","\n")));Need(hash==row.Value,"Linked production source differs from frozen reference: "+row.Key);hashes.Add(row.Key,hash);
        }return hashes;
    }
    private static void CompareFace(Manifest left,Manifest right,Scenario scenario,int phase,int face,Metrics metrics)
    {
        var layers=new Dictionary<string,(NativeLayer Left,NativeLayer Right)>();var shadows=new Dictionary<string,(byte[] Left,byte[] Right)>();long decoded=0;
        foreach(string part in Parts)
        {
            string key=Key(scenario.Action,phase,face,part);byte[] a=left.Read(left.Packets[key]),b=right.Read(right.Packets[key]);metrics.PacketPairs++;if(a.SequenceEqual(b))metrics.IdenticalPackets++;
            if(part.StartsWith("shadow_",StringComparison.Ordinal))
            {
                byte[] one=NativeShadow.Read(a,scenario.Width,scenario.Height),two=NativeShadow.Read(b,scenario.Width,scenario.Height);for(int i=0;i<one.Length;i++)if(one[i]!=two[i])metrics.ShadowChanges++;
                shadows.Add(part,(one,two));decoded+=one.Length+two.Length;
            }
            else
            {
                Need(a.Length>=16&&b.Length>=16,"Truncated layer header");long predicted=((long)BitConverter.ToUInt16(a,4)*BitConverter.ToUInt16(a,6)+(long)BitConverter.ToUInt16(b,4)*BitConverter.ToUInt16(b,6))*24;
                Need(predicted<=DecodedLimit-decoded,"Per-facing decoded comparison budget exceeds512MiB");var one=Layer(a);var two=Layer(b);decoded+=one.Bytes+two.Bytes;Raw(one,two,metrics);layers.Add(part,(one,two));
            }
            Need(decoded<=DecodedLimit,"Decoded comparison budget exceeds512MiB");metrics.DecodedPeak=Math.Max(metrics.DecodedPeak,decoded);
        }
        foreach(string style in Styles)foreach(string finish in Finishes)foreach(string coat in Coats)for(int shield=0;shield<23;shield++)foreach(int palette in new[]{0,4,6})
        {
            string core=$"core_{style}_{finish}"+(palette==6?"_black":""),horse="horse_"+coat,s="shield_"+shield.ToString("D2");if(palette==6)s+="_black";else if(palette==4&&Yellow.Contains(shield))s+="_yellow";
            string shape=shield<9?"almond_kite":shield<16?"sentinel_round":"long_kite";var shadow=shadows[$"shadow_{style}_{shape}"];
            var a=NativeComposer.Compose(new[]{layers[core].Left,layers[horse].Left,layers[s].Left},shadow.Left,scenario.Width,scenario.Height,scenario.GroundY);
            var b=NativeComposer.Compose(new[]{layers[core].Right,layers[horse].Right,layers[s].Right},shadow.Right,scenario.Width,scenario.Height,scenario.GroundY);metrics.Compositions++;
            if((a.Left,a.Top,a.Width,a.Height)!=(b.Left,b.Top,b.Width,b.Height)){metrics.ExtentChanges++;if(metrics.Examples.Count<12)metrics.Examples.Add(new{scenario.Action,phase,face,style,finish,coat,shield,palette,extentChanged=true});continue;}
            long colours=0,masks=0;for(int i=0;i<a.Colour.Length;i++)
            {
                int delta=Math.Abs(a.Colour[i]-b.Colour[i]);if(delta!=0){colours++;metrics.MaximumColourDifference=Math.Max(metrics.MaximumColourDifference,delta);if(i%4==3)metrics.ColourAlphaChanges++;}
                delta=Math.Abs(a.Mask[i]-b.Mask[i]);if(delta!=0){masks++;metrics.MaximumMaskDifference=Math.Max(metrics.MaximumMaskDifference,delta);}
            }
            metrics.ColourChanges+=colours;metrics.MaskChanges+=masks;if(colours==0&&masks==0)metrics.ExactCompositions++;else if(metrics.Examples.Count<12)metrics.Examples.Add(new{scenario.Action,phase,face,style,finish,coat,shield,palette,changedColourBytes=colours,changedMaskBytes=masks});
        }
    }
    private static object Run(string leftPath,string rightPath)
    {
        var sources=Sources();var left=new Manifest(leftPath);var right=new Manifest(rightPath);
        Need(left.Synthetic==right.Synthetic&&left.Scenarios.Select(s=>s.Identity).SequenceEqual(right.Scenarios.Select(s=>s.Identity)),"Scenario identity or synthetic classification differs");
        Need(!string.Equals(left.File,right.File,StringComparison.OrdinalIgnoreCase)&&!string.Equals(left.Root,right.Root,StringComparison.OrdinalIgnoreCase),"Separate manifest files and packet roots required");
        var leftPaths=new HashSet<string>(left.Packets.Values.Select(left.Resolve),StringComparer.OrdinalIgnoreCase);
        Need(!right.Packets.Values.Select(right.Resolve).Any(leftPaths.Contains),"Comparison arms cannot reuse the same packet paths");
        var metrics=new Metrics();var watch=Stopwatch.StartNew();
        foreach(var scenario in left.Scenarios)foreach(int phase in scenario.Phases)foreach(int face in Enumerable.Range(0,8))CompareFace(left,right,scenario,phase,face,metrics);
        Need(metrics.PacketPairs==left.Packets.Count&&metrics.Compositions==(long)left.Scenarios.Sum(s=>s.Phases.Length)*8*1656,"Incomplete comparison coverage");
        using var process=Process.GetCurrentProcess();process.Refresh();
        return new{schema="cat-low-memory-comparison/1",passed=metrics.Passed,synthetic=left.Synthetic,actualProductionDecoderCompositorAndShadow=true,productionSourceCommit=ProductionSource,productionSourceHashes=sources,
            manifests=new{left=new{path=left.File,sha256=left.Hash},right=new{path=right.File,sha256=right.Hash}},scenarios=left.Scenarios.Select(s=>new{action=s.Action,phases=s.Phases,width=s.Width,height=s.Height,groundY=s.GroundY}),
            packetPairs=metrics.PacketPairs,identicalPacketHashes=metrics.IdenticalPackets,rawOriginExtentChanges=metrics.RawExtentChanges,rawAlphaChanges=metrics.RawAlphaChanges,rawTeamChanges=metrics.RawTeamChanges,coveredDepthChanges=metrics.CoveredDepthChanges,
            opaqueRgbMeanLinear=metrics.RawOpaquePixels>0?metrics.RawRgbSum/(metrics.RawOpaquePixels*3):0,opaqueTeamMean=metrics.RawOpaquePixels>0?metrics.RawTeamSum/metrics.RawOpaquePixels:0,maximumCoveredDepthDifferenceMetres=metrics.MaximumDepthDifferenceMetres,
            compositions=metrics.Compositions,exactCompositions=metrics.ExactCompositions,extentChanges=metrics.ExtentChanges,changedColourBytes=metrics.ColourChanges,changedColourAlphaBytes=metrics.ColourAlphaChanges,changedMaskBytes=metrics.MaskChanges,changedShadowBytes=metrics.ShadowChanges,maximumColourByteDifference=metrics.MaximumColourDifference,maximumMaskByteDifference=metrics.MaximumMaskDifference,
            maximumRetainedDecodedBytesPerFacing=metrics.DecodedPeak,processPeakWorkingSetBytes=process.PeakWorkingSet64,processPeakPrivateCommitBytes=process.PeakPagedMemorySize64,elapsedSeconds=watch.Elapsed.TotalSeconds,examples=metrics.Examples,
            gates="Exact raw alpha and origins/extents; exact final mask/alpha/extents and decoded projected shadows; final RGB difference at most1 byte. Native half RGB/team/depth differences reported, no universal native-field tolerance inferred.",
            limits="Finite supplied pilot only; no full-action/source/render/game or author approval. Decoded buffer estimate excludes transient encoded/decompression arrays and compositor/CLR allocations. No composed images persisted."};
    }
    internal static int Main(string[] args)
    {
        try
        {
            Need(args.Length==6&&args[0]=="--left"&&args[2]=="--right"&&args[4]=="--out","Usage: --left MANIFEST --right MANIFEST --out NEW_REPORT");string output=Path.GetFullPath(args[5]);Need(!File.Exists(output)&&Directory.Exists(Path.GetDirectoryName(output)),"New report path with existing parent required");
            object report=Run(args[1],args[3]);string text=JsonSerializer.Serialize(report,new JsonSerializerOptions{WriteIndented=true});using(var file=new FileStream(output,FileMode.CreateNew,FileAccess.Write))using(var writer=new StreamWriter(file))writer.Write(text+Environment.NewLine);
            bool passed=JsonSerializer.SerializeToElement(report).GetProperty("passed").GetBoolean();Console.WriteLine($"{(passed?"PASS":"FAIL")} finite production composition comparison; report {output}");return passed?0:1;
        }
        catch(Exception error){Console.Error.WriteLine("REFUSED "+error.Message);return 2;}
    }
}
