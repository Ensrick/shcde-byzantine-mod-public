using System.Diagnostics;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using OwnedBc7;

internal static class Program
{
    private static readonly JsonSerializerOptions Json=new(){PropertyNamingPolicy=JsonNamingPolicy.CamelCase};
    private const long InputCap=64L*1024*1024;
    private static string Hash(string path){using var f=File.OpenRead(path);return Convert.ToHexString(SHA256.HashData(f)).ToLowerInvariant();}
    private static void PathGuard(string path)
    {
        Codec.Require(Path.IsPathFullyQualified(path)&&!path.Replace('\\','/').Split('/').Contains(".."),"Explicit absolute nonescaping path required");
        for(string? current=path;current!=null;current=Path.GetDirectoryName(current)){
            try{Codec.Require((File.GetAttributes(current)&FileAttributes.ReparsePoint)==0,"Raw reparse/symlink ancestry refused");}
            catch(FileNotFoundException){}catch(DirectoryNotFoundException){}
        }
    }
    private static JsonDocument Document(string line,string[] required,string[] optional)
    {
        Codec.Require(Encoding.UTF8.GetByteCount(line)<=65536,"Input line cap exceeded");
        var doc=JsonDocument.Parse(line,new JsonDocumentOptions{MaxDepth=12,AllowTrailingCommas=false,CommentHandling=JsonCommentHandling.Disallow});
        Codec.Require(doc.RootElement.ValueKind==JsonValueKind.Object,"JSON object required");
        var names=new HashSet<string>(StringComparer.Ordinal);
        foreach(var property in doc.RootElement.EnumerateObject())Codec.Require(names.Add(property.Name)&&(required.Contains(property.Name)||optional.Contains(property.Name)),"Duplicate/unknown JSON field");
        Codec.Require(required.All(names.Contains),"Missing JSON field");return doc;
    }
    private static string Text(JsonElement e,string key){var v=e.GetProperty(key);Codec.Require(v.ValueKind==JsonValueKind.String,"String required");return v.GetString()!;}
    private static byte[] Bytes(JsonElement e,string key,int count)
    {
        string value=Text(e,key);Codec.Require(value.Length==count*2&&value.All(c=>c is >= '0' and <= '9' or >= 'a' and <= 'f'),"Exact lowercase hex bytes required");return Convert.FromHexString(value);
    }
    private static int[] Integers(JsonElement e,int count){Codec.Require(e.ValueKind==JsonValueKind.Array&&e.GetArrayLength()==count,"Integer array shape");return e.EnumerateArray().Select(v=>v.GetInt32()).ToArray();}
    private static int[][] Configurations(JsonElement e)
    {
        Codec.Require(e.ValueKind==JsonValueKind.Array,"Configurations array required");int[][] result=e.EnumerateArray().Select(v=>Integers(v,3)).ToArray();
        int[][] expected=result.Length==3?Codec.Three:Codec.Twelve;
        Codec.Require(result.Length==expected.Length&&result.Select((r,i)=>r.SequenceEqual(expected[i])).All(v=>v),"Canonical three or twelve configurations required");return result;
    }
    private static void Write(StreamWriter output,object value){string line=JsonSerializer.Serialize(value,Json);Codec.Require(Encoding.UTF8.GetByteCount(line)<=262144,"Output record cap exceeded");output.WriteLine(line);}
    private static string PixelHash(byte[] value)=>Codec.Hex(SHA256.HashData(value));
    private static int Main(string[] args)
    {
        try{
            Codec.Require(args.Length==5&&(args[0]=="fit"||args[0]=="decode"||args[0]=="pack")&&args[1]=="--input"&&args[3]=="--output","Usage: fit|decode|pack --input absolute --output fresh-absolute");
            string mode=args[0],input=args[2],output=args[4];PathGuard(input);PathGuard(output);
            Codec.Require(File.Exists(input)&&!File.Exists(output)&&!Directory.Exists(output)&&Path.GetFullPath(input)!=Path.GetFullPath(output),"Fresh distinct input/output contract");
            Codec.Require(new FileInfo(input).Length<=InputCap,"Input byte cap exceeded");string binary=Assembly.GetExecutingAssembly().Location,inputHash=Hash(input),binaryHash=Hash(binary);
            string schema="troop_dds_fast_bc7_"+mode+"_batch/1";
            using var reader=new StreamReader(input,new UTF8Encoding(false,true),false,65536);
            string? first=reader.ReadLine();Codec.Require(first!=null,"Header required");
            string[] headerFields=mode=="fit"?["schema","pixelOrder","records","configurations","starts","iterations"]:["schema","records"];
            using var header=Document(first!,headerFields,[]);JsonElement h=header.RootElement;
            Codec.Require(Text(h,"schema")==schema,"Unexpected batch schema");int count=h.GetProperty("records").GetInt32();Codec.Require(count>=1&&count<=8192,"Record count cap");
            int[][] configurations=[];int starts=0,iterations=0;
            if(mode=="fit"){
                Codec.Require(Environment.GetEnvironmentVariable("DOTNET_TieredCompilation")=="0","Explicit optimized-first JIT policy required for fitting");
                Codec.Require(Text(h,"pixelOrder")=="native-bottom-up-x+4*y","Exact native row order required");configurations=Configurations(h.GetProperty("configurations"));starts=h.GetProperty("starts").GetInt32();iterations=h.GetProperty("iterations").GetInt32();
                Codec.Require((starts==1&&iterations==1)||((starts==6||starts==12)&&iterations==8),"Budget outside reviewed pairs");
            }
            Directory.CreateDirectory(Path.GetDirectoryName(output)!);
            using var file=new FileStream(output,FileMode.CreateNew,FileAccess.Write,FileShare.None);
            using var writer=new StreamWriter(file,new UTF8Encoding(false),65536){NewLine="\n"};
            Write(writer,new{schema="troop_dds_fast_bc7_"+mode+"_results/1",inputSHA256=inputHash,binarySHA256=binaryHash,runtimeVersion=Environment.Version.ToString(),jitPolicy=Environment.GetEnvironmentVariable("DOTNET_TieredCompilation"),records=count,pixelOrder="native-bottom-up-x+4*y",configurations,starts,iterations});
            var ids=new HashSet<string>(StringComparer.Ordinal);double fitSeconds=0;int candidateCount=0;var batch=Stopwatch.StartNew();
            for(int i=0;i<count;i++){
                string? line=reader.ReadLine();Codec.Require(line!=null&&line.Length>0,"Missing/blank record");
                string[] required=mode switch{"fit"=>["id","role","rgbaHex"],"decode"=>["id","payloadHex"],_=>["id","mode","rotation","indexSelector","vectorEndpoints","scalarEndpoints","vectorIndices","scalarIndices"]};
                using var record=Document(line!,required,mode=="fit"?["pairedAlphaHex"]:[]);var r=record.RootElement;string id=Text(r,"id");
                Codec.Require(id.Length>=1&&id.Length<=240&&id.All(c=>c>=33&&c<=126)&&ids.Add(id),"Unique bounded visible ASCII id required");
                if(mode=="fit"){
                    string role=Text(r,"role");byte[] rgba=Bytes(r,"rgbaHex",64);bool hasPaired=r.TryGetProperty("pairedAlphaHex",out _);Codec.Require(role=="mask"?hasPaired:role=="colour"&&!hasPaired,"Role/paired-original-alpha contract");
                    byte[]? alpha=hasPaired?Bytes(r,"pairedAlphaHex",16):null;
                    var timer=Stopwatch.StartNew();List<Candidate> candidates=Codec.Encode(rgba,role,alpha,configurations,starts,iterations);timer.Stop();fitSeconds+=timer.Elapsed.TotalSeconds;candidateCount+=candidates.Count;
                    Codec.Require(candidates.Count>0&&candidates.Count<=108,"Candidate count cap");
                    Write(writer,new{id,sourceRGBA_SHA256=PixelHash(rgba),pairedAlpha_SHA256=alpha==null?null:PixelHash(alpha),candidates});
                }else if(mode=="decode"){
                    byte[] payload=Bytes(r,"payloadHex",16);byte[] decoded=Codec.Decode(payload);Write(writer,new{id,payloadHex=Codec.Hex(payload),decodedNativeRGBAHex=Codec.Hex(decoded)});
                }else{
                    var ve=r.GetProperty("vectorEndpoints");Codec.Require(ve.ValueKind==JsonValueKind.Array&&ve.GetArrayLength()==2,"Vector endpoint shape");int[] vectors=ve.EnumerateArray().SelectMany(v=>Integers(v,3)).ToArray();
                    byte[] payload=Codec.Pack(r.GetProperty("mode").GetInt32(),r.GetProperty("rotation").GetInt32(),r.GetProperty("indexSelector").GetInt32(),vectors,Integers(r.GetProperty("scalarEndpoints"),2),Integers(r.GetProperty("vectorIndices"),16),Integers(r.GetProperty("scalarIndices"),16));
                    Write(writer,new{id,payloadHex=Codec.Hex(payload),decodedNativeRGBAHex=Codec.Hex(Codec.Decode(payload))});
                }
            }
            Codec.Require(reader.ReadLine()==null,"Unexpected trailing record");Codec.Require(Hash(input)==inputHash&&Hash(binary)==binaryHash,"Input/binary changed during batch");
            Write(writer,new{schema="troop_dds_fast_bc7_batch_complete/1",inputSHA256=inputHash,binarySHA256=binaryHash,completed=count,candidates=candidateCount,fitSeconds,batchSeconds=batch.Elapsed.TotalSeconds});writer.Flush();writer.Dispose();
            Console.WriteLine(JsonSerializer.Serialize(new{completed=count,candidates=candidateCount,fitSeconds,outputSHA256=Hash(output)},Json));return 0;
        }catch(Exception e){Console.Error.WriteLine(e.GetType().Name+": "+e.Message);return 2;}
    }
}
