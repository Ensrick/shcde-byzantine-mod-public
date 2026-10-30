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

    private static Dictionary<string,string> Sources()
    {
        var hashes=new Dictionary<string,string>();foreach(var row in ExpectedSources)
        {
            using var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream(row.Key)??throw new InvalidDataException("Embedded production source absent");using var reader=new StreamReader(stream,Encoding.UTF8);
            string hash=Digest(Encoding.UTF8.GetBytes(reader.ReadToEnd().Replace("\r\n","\n")));Need(hash==row.Value,"Linked production source differs from frozen reference: "+row.Key);hashes.Add(row.Key,hash);
        }return hashes;
    }
    private sealed class Metrics
    {
        internal long PacketPairs,IdenticalPackets,RawExtent,RawAlpha,RgbViolations,TeamViolations,ConstantTeam,DepthViolations,RawRgbChanges,RawTeamChanges,RawDepthChanges;
        internal int MaxRgbUlp,MaxTeamUlp,MaxDepthMm,MaxCrossingGap,MaxColour,MaxMask,NormalMaxColour,NormalMaxMask;
        internal long PairCrossings,IllegalCrossings,AmbiguousCompositions,Compositions,ExactCompositions,ExtentChanges,ColourChanges,ColourAlphaChanges,MaskChanges,ShadowChanges,NormalExtentChanges,NormalColourChanges,NormalMaskChanges,DecodedPeak,ValidatedTeamPropagations;
        internal readonly List<object> Examples=new();
        internal bool Passed=>RawExtent==0&&RawAlpha==0&&RgbViolations==0&&TeamViolations==0&&ConstantTeam==0&&DepthViolations==0&&IllegalCrossings==0&&ExtentChanges==0&&ColourAlphaChanges==0&&MaskChanges==0&&ShadowChanges==0&&MaxColour<=1;
        internal object Report()=>new{passed=Passed,packetPairs=PacketPairs,identicalPacketHashes=IdenticalPackets,rawOriginExtentChanges=RawExtent,rawAlphaChanges=RawAlpha,rawRgbChanges=RawRgbChanges,rawTeamChanges=RawTeamChanges,coveredDepthChanges=RawDepthChanges,rawRgbUlpViolations=RgbViolations,rawTeamUlpViolations=TeamViolations,constantTeamChanges=ConstantTeam,coveredDepthViolations=DepthViolations,maximumRgbUlpDistance=MaxRgbUlp,maximumTeamUlpDistance=MaxTeamUlp,maximumDepthDifferenceMm=MaxDepthMm,validatedTeamPropagations=ValidatedTeamPropagations,pairCrossings=PairCrossings,illegalCrossings=IllegalCrossings,maximumCrossingOriginalGapMm=MaxCrossingGap,ambiguousCompositions=AmbiguousCompositions,compositions=Compositions,exactLegalCompositions=ExactCompositions,extentChanges=ExtentChanges,changedColourBytes=ColourChanges,changedColourAlphaBytes=ColourAlphaChanges,changedMaskBytes=MaskChanges,changedShadowBytes=ShadowChanges,maximumColourByteDifference=MaxColour,maximumMaskByteDifference=MaxMask,normalExtentChanges=NormalExtentChanges,normalChangedColourBytes=NormalColourChanges,normalChangedMaskBytes=NormalMaskChanges,normalMaximumColourByteDifference=NormalMaxColour,normalMaximumMaskByteDifference=NormalMaxMask,maximumRetainedDecodedBytesPerFacing=DecodedPeak,examples=Examples};
    }
    private sealed record Pair(NativeLayer Original,NativeLayer Compared,NativeLayer Legal,int[] ChangedDepth,int TeamPropagations);
    private sealed record Order(int Crossings,int Illegal,int MaximumGap,object? Example);
    private static NativeLayer Layer(byte[] bytes){using var stream=new MemoryStream(bytes,false);return NativeLayer.Read(stream,bytes.Length);}
    private static int HalfBits(float value)=>value==0?0:BitConverter.HalfToUInt16Bits((Half)value);
    private static int Mm(float value)=>float.IsPositiveInfinity(value)?int.MaxValue:(int)Math.Round(value*1000.0);
    private static Pair Raw(NativeLayer a,NativeLayer b,NativeLayer legal,Metrics m)
    {
        var changed=new List<int>();int propagated=0;
        if((a.X,a.Y,a.Width,a.Height)!=(b.X,b.Y,b.Width,b.Height)){m.RawExtent++;return new(a,b,legal,changed.ToArray(),0);}
        for(int i=0;i<a.Values.Length;i+=6)
        {
            if(a.Values[i+3]!=b.Values[i+3])m.RawAlpha++;
            for(int k=0;k<3;k++){int d=Math.Abs(HalfBits(a.Values[i+k])-HalfBits(b.Values[i+k]));if(d>0)m.RawRgbChanges++;m.MaxRgbUlp=Math.Max(m.MaxRgbUlp,d);if(d>1)m.RgbViolations++;}
            float at=a.Values[i+4],bt=b.Values[i+4];int t=Math.Abs(HalfBits(at)-HalfBits(bt));if(t>0)m.RawTeamChanges++;m.MaxTeamUlp=Math.Max(m.MaxTeamUlp,t);if(t>1)m.TeamViolations++;
            bool endpointChanged=at!=bt&&(at==0||at==1||bt==0||bt==1);
            if(endpointChanged)m.ConstantTeam++;
            // Model2 permits the observed adjacent-half team quantizer input,
            // never a final mask-byte exception. Original RGB/alpha stay intact.
            if(t>0&&t<=1&&!endpointChanged&&a.Values[i+3]==b.Values[i+3])
            {legal.Values[i+4]=bt;propagated++;m.ValidatedTeamPropagations++;}
            if(a.Values[i+3]>0&&b.Values[i+3]>0)
            {
                int d=Math.Abs(Mm(a.Values[i+5])-Mm(b.Values[i+5]));m.MaxDepthMm=Math.Max(m.MaxDepthMm,d);if(d>1)m.DepthViolations++;
                if(d>0){m.RawDepthChanges++;int pixel=i/6;changed.Add((a.Y+pixel/a.Width)*4096+a.X+pixel%a.Width);}
                // Only validated depth values replace original decoded fields.
                if(d<=1)legal.Values[i+5]=b.Values[i+5];
            }
        }
        return new(a,b,legal,changed.ToArray(),propagated);
    }
    private static Order Crossing(Pair a,Pair b)
    {
        var points=new HashSet<int>(a.ChangedDepth);points.UnionWith(b.ChangedDepth);int count=0,bad=0,max=0;object? example=null;
        foreach(int point in points)
        {
            int x=point%4096,y=point/4096,ap=a.Original.Pixel(x,y),bp=b.Original.Pixel(x,y),aq=a.Compared.Pixel(x,y),bq=b.Compared.Pixel(x,y);
            if(ap<0||bp<0||aq<0||bq<0||a.Original.Values[ap+3]<=0||b.Original.Values[bp+3]<=0||a.Compared.Values[aq+3]<=0||b.Compared.Values[bq+3]<=0)continue;
            int az=Mm(a.Original.Values[ap+5]),bz=Mm(b.Original.Values[bp+5]),cz=Mm(a.Compared.Values[aq+5]),dz=Mm(b.Compared.Values[bq+5]);
            // Earlier input component precedes equal depth in the actual strict,
            // stable three-element sorting network. All callers use core/horse/shield order.
            if((az>=bz)==(cz>=dz))continue;
            int gap=Math.Abs(az-bz);count++;max=Math.Max(max,gap);if(gap>1){bad++;example??=new{x,y,originalDepthMm=new[]{az,bz},comparedDepthMm=new[]{cz,dz}};}
        }
        return new(count,bad,max,example);
    }
    private static void Frames(ComposedFrame a,ComposedFrame b,Metrics m,bool normal,object context)
    {
        if((a.Left,a.Top,a.Width,a.Height)!=(b.Left,b.Top,b.Width,b.Height)){if(normal)m.NormalExtentChanges++;else{m.ExtentChanges++;if(m.Examples.Count<12)m.Examples.Add(new{context,extentChanged=true});}return;}
        long colour=0,mask=0;int maxColour=0,maxMask=0;
        for(int i=0;i<a.Colour.Length;i++)
        {
            int d=Math.Abs(a.Colour[i]-b.Colour[i]);if(d>0){colour++;maxColour=Math.Max(maxColour,d);if(!normal&&i%4==3)m.ColourAlphaChanges++;}
            d=Math.Abs(a.Mask[i]-b.Mask[i]);if(d>0){mask++;maxMask=Math.Max(maxMask,d);}
        }
        if(normal){m.NormalColourChanges+=colour;m.NormalMaskChanges+=mask;m.NormalMaxColour=Math.Max(m.NormalMaxColour,maxColour);m.NormalMaxMask=Math.Max(m.NormalMaxMask,maxMask);return;}
        m.ColourChanges+=colour;m.MaskChanges+=mask;m.MaxColour=Math.Max(m.MaxColour,maxColour);m.MaxMask=Math.Max(m.MaxMask,maxMask);if(colour==0&&mask==0)m.ExactCompositions++;
        if((mask>0||maxColour>1)&&m.Examples.Count<12)m.Examples.Add(new{context,changedColourBytes=colour,changedMaskBytes=mask,maximumColourByteDifference=maxColour,maximumMaskByteDifference=maxMask});
    }
    private static int FrameGuardControls()
    {
        Sources();
        var legal=new ComposedFrame(1,1,2,3,new byte[]{10,20,30,255},new byte[]{128,170,0,255});
        var identical=new ComposedFrame(1,1,2,3,(byte[])legal.Colour.Clone(),(byte[])legal.Mask.Clone());
        var tampered=new ComposedFrame(1,1,2,3,(byte[])legal.Colour.Clone(),(byte[])legal.Mask.Clone());tampered.Mask[0]++;
        var same=new Metrics();var altered=new Metrics();Frames(legal,identical,same,false,"synthetic identity");Frames(legal,tampered,altered,false,"synthetic final-mask tamper");
        Need(same.Passed&&!altered.Passed&&altered.MaskChanges==1&&altered.MaxMask==1,"Actual final-frame mask guard control failed");
        Console.WriteLine(JsonSerializer.Serialize(new{schema="cat-native-frame-guard-controls/1",passed=true,nativeQualification=false,identicalAccepted=same.Passed,tamperedMaskRejected=!altered.Passed,changedMaskBytes=altered.MaskChanges,maximumMaskByteDifference=altered.MaxMask}));return 0;
    }
    private static void CompareFace(Manifest original,Manifest repeat,Manifest candidate,Scenario s,int phase,int face,Metrics control,Metrics test)
    {
        var pairs=new[]{new Dictionary<string,Pair>(),new Dictionary<string,Pair>()};var shadows=new Dictionary<string,byte[][]>();long decoded=0;
        foreach(string part in Parts)
        {
            string identity=Key(s.Action,phase,face,part);byte[] a=original.Read(original.Packets[identity]),b=repeat.Read(repeat.Packets[identity]),c=candidate.Read(candidate.Packets[identity]);control.PacketPairs++;test.PacketPairs++;if(a.SequenceEqual(b))control.IdenticalPackets++;if(a.SequenceEqual(c))test.IdenticalPackets++;
            if(part.StartsWith("shadow_",StringComparison.Ordinal))
            {
                Need(3L*s.Width*s.Height<=DecodedLimit-decoded,"Per-facing shadow budget exceeds512MiB");
                byte[][] values={NativeShadow.Read(a,s.Width,s.Height),NativeShadow.Read(b,s.Width,s.Height),NativeShadow.Read(c,s.Width,s.Height)};decoded+=values.Sum(v=>(long)v.Length);
                for(int i=0;i<values[0].Length;i++){if(values[0][i]!=values[1][i])control.ShadowChanges++;if(values[0][i]!=values[2][i])test.ShadowChanges++;}shadows.Add(part,values);
            }
            else
            {
                Need(a.Length>=16&&b.Length>=16&&c.Length>=16,"Truncated layer header");
                long pixels=3L*BitConverter.ToUInt16(a,4)*BitConverter.ToUInt16(a,6)+(long)BitConverter.ToUInt16(b,4)*BitConverter.ToUInt16(b,6)+(long)BitConverter.ToUInt16(c,4)*BitConverter.ToUInt16(c,6);
                Need(pixels*24<=DecodedLimit-decoded,"Per-facing five-layer-set budget exceeds512MiB");
                var one=Layer(a);var two=Layer(b);var three=Layer(c);var legalRepeat=Layer(a);var legalCandidate=Layer(a);decoded+=one.Bytes+two.Bytes+three.Bytes+legalRepeat.Bytes+legalCandidate.Bytes;
                pairs[0].Add(part,Raw(one,two,legalRepeat,control));pairs[1].Add(part,Raw(one,three,legalCandidate,test));
            }
            Need(decoded<=DecodedLimit,"Decoded comparison budget exceeds512MiB");control.DecodedPeak=test.DecodedPeak=Math.Max(control.DecodedPeak,decoded);
        }
        var cache=new[]{new Dictionary<string,Order>(),new Dictionary<string,Order>()};
        foreach(string style in Styles)foreach(string finish in Finishes)foreach(string coat in Coats)for(int shield=0;shield<23;shield++)foreach(int palette in new[]{0,4,6})
        {
            string core=$"core_{style}_{finish}"+(palette==6?"_black":""),horse="horse_"+coat,sh="shield_"+shield.ToString("D2");if(palette==6)sh+="_black";else if(palette==4&&Yellow.Contains(shield))sh+="_yellow";
            string[] keys={core,horse,sh};string shape=shield<9?"almond_kite":shield<16?"sentinel_round":"long_kite";byte[][] shadow=shadows[$"shadow_{style}_{shape}"];
            var originalFrame=NativeComposer.Compose(keys.Select(k=>pairs[0][k].Original).ToArray(),shadow[0],s.Width,s.Height,s.GroundY);
            for(int arm=0;arm<2;arm++)
            {
                Metrics m=arm==0?control:test;int crossings=0;
                foreach((int left,int right) in new[]{(0,1),(0,2),(1,2)})
                {
                    string k=keys[left]+"|"+keys[right];if(!cache[arm].TryGetValue(k,out var order)){order=Crossing(pairs[arm][keys[left]],pairs[arm][keys[right]]);cache[arm].Add(k,order);}
                    crossings+=order.Crossings;m.PairCrossings+=order.Crossings;m.IllegalCrossings+=order.Illegal;m.MaxCrossingGap=Math.Max(m.MaxCrossingGap,order.MaximumGap);
                    if(order.Illegal>0&&m.Examples.Count<12)m.Examples.Add(new{action=s.Action,phase,face,style,finish,coat,shield,palette,pair=new[]{keys[left],keys[right]},illegalCrossing=order.Example});
                }
                if(crossings>0)m.AmbiguousCompositions++;
                var compared=NativeComposer.Compose(keys.Select(k=>pairs[arm][k].Compared).ToArray(),shadow[arm+1],s.Width,s.Height,s.GroundY);
                // Reuse only when neither covered ordering nor any selected
                // component's validated team input can affect the exact frame.
                var legal=crossings==0&&keys.All(k=>pairs[arm][k].TeamPropagations==0)?originalFrame:NativeComposer.Compose(keys.Select(k=>pairs[arm][k].Legal).ToArray(),shadow[0],s.Width,s.Height,s.GroundY);
                object context=new{action=s.Action,phase,face,style,finish,coat,shield,palette};m.Compositions++;Frames(originalFrame,compared,m,true,context);Frames(legal,compared,m,false,context);
            }
        }
    }
    private static void ActualDomain(Manifest value)
    {
        if(value.Synthetic)return;
        string[] original={"lance_walk/74,75/384/384/240","mace_walk/127/384/384/240"},speed={"lance_walk/96,97/384/384/240"};
        bool originalDomain=value.Scenarios.Select(s=>s.Identity).SequenceEqual(original)&&value.Packets.Count==1920;
        bool speedDomain=value.Scenarios.Select(s=>s.Identity).SequenceEqual(speed)&&value.Packets.Count==1280;
        Need(originalDomain||speedDomain,"Actual qualification requires exact original1920packet or speed96/971280packet domain");
    }
    private static object Run(string originalPath,string repeatPath,string candidatePath)
    {
        var sources=Sources();var original=new Manifest(originalPath);var repeat=new Manifest(repeatPath);var candidate=new Manifest(candidatePath);var manifests=new[]{original,repeat,candidate};
        foreach(var value in manifests){ActualDomain(value);Need(value.Synthetic==original.Synthetic&&value.Scenarios.Select(s=>s.Identity).SequenceEqual(original.Scenarios.Select(s=>s.Identity)),"Scenario identity or synthetic classification differs");}
        Need(manifests.Select(m=>m.File).Distinct(StringComparer.OrdinalIgnoreCase).Count()==3&&manifests.Select(m=>m.Root).Distinct(StringComparer.OrdinalIgnoreCase).Count()==3,"Three separate manifest files and packet roots required");
        var paths=new HashSet<string>(StringComparer.OrdinalIgnoreCase);foreach(var value in manifests)foreach(var packet in value.Packets.Values)Need(paths.Add(value.Resolve(packet)),"Comparison arms cannot reuse packet paths");
        var control=new Metrics();var test=new Metrics();var watch=Stopwatch.StartNew();foreach(var s in original.Scenarios)foreach(int phase in s.Phases)foreach(int face in Enumerable.Range(0,8))CompareFace(original,repeat,candidate,s,phase,face,control,test);
        long count=(long)original.Scenarios.Sum(s=>s.Phases.Length)*8*1656;Need(control.PacketPairs==original.Packets.Count&&test.PacketPairs==original.Packets.Count&&control.Compositions==count&&test.Compositions==count,"Incomplete comparison coverage");
        using var process=Process.GetCurrentProcess();process.Refresh();return new{schema="cat-native-variation-comparison/2",passed=control.Passed&&test.Passed,synthetic=original.Synthetic,actualProductionDecoderCompositorAndShadow=true,productionSourceCommit=ProductionSource,productionSourceHashes=sources,
            manifests=new{original=new{path=original.File,sha256=original.Hash},repeat=new{path=repeat.File,sha256=repeat.Hash},candidate=new{path=candidate.File,sha256=candidate.Hash}},scenarios=original.Scenarios.Select(s=>new{action=s.Action,phases=s.Phases,width=s.Width,height=s.Height,groundY=s.GroundY}),originalRepeat=control.Report(),originalCandidate=test.Report(),
            processPeakWorkingSetBytes=process.PeakWorkingSet64,processPeakPrivateCommitBytes=process.PeakPagedMemorySize64,elapsedSeconds=watch.Elapsed.TotalSeconds,
            model="Model2: exact raw origins/extents/alpha and decoded shadows; native RGB/team at most one adjacent positive binary16 step, team0/1 endpoints exact; covered depth at most one integer millimetre. Every changed covered pair order requires ORIGINAL gap at most1mm. Legal original fields retain original RGB/alpha and receive only validated compared depths and changed nonendpoint adjacent-half team inputs. Production composition must match target mask/alpha/extents exactly and RGB within1byte. Original repeat must pass before candidate may qualify.",
            limits="Finite supplied control/candidate evidence; no source/render/game/author acceptance. Parent must bind source guards, texture reload proof, process closure and resources separately. Decoded512MiB cap excludes encoded/decompression/compositor/CLR allocations. No output image corpus."};
    }
    internal static int Main(string[] args)
    {
        try
        {
            if(args.Length==1&&args[0]=="--self-test-frame-guard")return FrameGuardControls();
            Need(args.Length==8&&args[0]=="--original"&&args[2]=="--repeat"&&args[4]=="--candidate"&&args[6]=="--out","Usage: --original MANIFEST --repeat MANIFEST --candidate MANIFEST --out NEW_REPORT");string output=Path.GetFullPath(args[7]);Need(!File.Exists(output)&&Directory.Exists(Path.GetDirectoryName(output)),"New report path with existing parent required");
            object report=Run(args[1],args[3],args[5]);string text=JsonSerializer.Serialize(report,new JsonSerializerOptions{WriteIndented=true});using(var file=new FileStream(output,FileMode.CreateNew,FileAccess.Write))using(var writer=new StreamWriter(file))writer.Write(text+Environment.NewLine);
            bool passed=JsonSerializer.SerializeToElement(report).GetProperty("passed").GetBoolean();Console.WriteLine($"{(passed?"PASS":"FAIL")} finite native variation comparison; report {output}");return passed?0:1;
        }
        catch(Exception error){Console.Error.WriteLine("REFUSED "+error.Message);return 2;}
    }
}
