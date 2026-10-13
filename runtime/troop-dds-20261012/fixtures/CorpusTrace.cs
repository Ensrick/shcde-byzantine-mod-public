using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Text;

// Named fixture seams. Actual provider parser/load/hash bodies are retained;
// these delegates observe the bytes returned by ordinary host file APIs and
// invoke the original real HashAlgorithm instance. They do not simulate hashes.
public static class CorpusTrace
{
    public sealed class Visit
    {
        public string Path { get; init; }
        public string EntryPoint { get; init; }
        public long FileOpens, ReadCalls, ReturnedBytes, FullByteArrayReads, HashCalls, HashedBytes;
        public readonly SortedSet<string> Algorithms=new(StringComparer.Ordinal);
        public readonly SortedSet<string> Digests=new(StringComparer.Ordinal);
    }
    private sealed record Origin(string Path);
    private static readonly ConditionalWeakTable<byte[],Origin> origins=new();
    private static readonly Dictionary<(string,string),Visit> visits=new();
    private static string root;
    public static void Begin(string artRoot) { root=System.IO.Path.GetFullPath(artRoot); visits.Clear(); }
    private static string Relative(string path)
    {
        string relative=System.IO.Path.GetRelativePath(root,System.IO.Path.GetFullPath(path)).Replace('\\','/');
        if(relative==".."||relative.StartsWith("../",StringComparison.Ordinal))throw new InvalidOperationException("Corpus read escaped frozen art root.");
        return relative;
    }
    private static Visit At(string path,string entry)
    {
        string relative=path==null?"<unattributed-buffer>":Relative(path);
        if(!visits.TryGetValue((relative,entry),out Visit value))visits.Add((relative,entry),value=new Visit{Path=relative,EntryPoint=entry});
        return value;
    }
    private static void Remember(byte[] data,string path) { origins.Remove(data);origins.Add(data,new Origin(path)); }
    public static byte[] ReadAllBytes(string path,string entry)
    {
        byte[] data=File.ReadAllBytes(path);Visit visit=At(path,entry);
        visit.FileOpens++;visit.ReadCalls++;visit.ReturnedBytes+=data.LongLength;visit.FullByteArrayReads++;
        Remember(data,path);return data;
    }
    public static string ReadAllText(string path,string entry)=>ReadAllText(path,Encoding.UTF8,entry);
    public static string ReadAllText(string path,Encoding encoding,string entry)
    {
        using FileStream stream=NewFileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read,entry);
        using var reader=new StreamReader(stream,encoding,true);return reader.ReadToEnd();
    }
    public static string[] ReadAllLines(string path,string entry)
    {
        using FileStream stream=NewFileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read,entry);
        using var reader=new StreamReader(stream,Encoding.UTF8,true);
        var lines=new List<string>();string line;while((line=reader.ReadLine())!=null)lines.Add(line);return lines.ToArray();
    }
    public static FileStream OpenRead(string path,string entry)=>NewFileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read,entry);
    public static FileStream NewFileStream(string path,FileMode mode,string entry)=>new TracedFileStream(path,mode,FileAccess.ReadWrite,FileShare.None,entry);
    public static FileStream NewFileStream(string path,FileMode mode,FileAccess access,string entry)=>new TracedFileStream(path,mode,access,FileShare.None,entry);
    public static FileStream NewFileStream(string path,FileMode mode,FileAccess access,FileShare share,string entry)=>new TracedFileStream(path,mode,access,share,entry);
    private sealed class TracedFileStream:FileStream
    {
        private readonly string path,entry;
        public TracedFileStream(string path,FileMode mode,FileAccess access,FileShare share,string entry):base(path,mode,access,share)
        { this.path=path;this.entry=entry;At(path,entry).FileOpens++; }
        public override int Read(byte[] buffer,int offset,int count)
        { int actual=base.Read(buffer,offset,count);Visit visit=At(path,entry);visit.ReadCalls++;visit.ReturnedBytes+=actual;Remember(buffer,path);return actual; }
        public override int Read(Span<byte> buffer)
        { int actual=base.Read(buffer);Visit visit=At(path,entry);visit.ReadCalls++;visit.ReturnedBytes+=actual;return actual; }
    }
    public static byte[] ComputeHash(HashAlgorithm algorithm,byte[] data,string entry)
    {
        origins.TryGetValue(data,out Origin origin);Visit visit=At(origin?.Path,entry);
        visit.HashCalls++;visit.HashedBytes+=data.LongLength;visit.Algorithms.Add(algorithm.GetType().FullName);
        byte[] digest=algorithm.ComputeHash(data);visit.Digests.Add(Convert.ToHexString(digest));return digest;
    }
    public static byte[] ComputeHash(HashAlgorithm algorithm,Stream stream,string entry)
    {
        string path=stream is FileStream file?file.Name:null;Visit visit=At(path,entry);
        visit.HashCalls++;visit.Algorithms.Add(algorithm.GetType().FullName);
        using var counted=new HashStream(stream,visit);
        byte[] digest=algorithm.ComputeHash(counted);visit.Digests.Add(Convert.ToHexString(digest));return digest;
    }
    private sealed class HashStream:Stream
    {
        private readonly Stream source;private readonly Visit visit;
        public HashStream(Stream source,Visit visit){this.source=source;this.visit=visit;}
        public override int Read(byte[] buffer,int offset,int count){int actual=source.Read(buffer,offset,count);visit.HashedBytes+=actual;return actual;}
        public override int Read(Span<byte> buffer){int actual=source.Read(buffer);visit.HashedBytes+=actual;return actual;}
        public override bool CanRead=>source.CanRead;public override bool CanSeek=>source.CanSeek;public override bool CanWrite=>false;
        public override long Length=>source.Length;public override long Position{get=>source.Position;set=>source.Position=value;}
        public override long Seek(long offset,SeekOrigin origin)=>source.Seek(offset,origin);
        public override void Flush()=>source.Flush();public override void SetLength(long value)=>throw new NotSupportedException();
        public override void Write(byte[] buffer,int offset,int count)=>throw new NotSupportedException();
        // The original caller continues to own and dispose its stream.
    }
    public static object[] Snapshot()=>visits.Values.OrderBy(v=>v.Path,StringComparer.Ordinal).ThenBy(v=>v.EntryPoint,StringComparer.Ordinal)
        .Select(v=>(object)new{path=v.Path,entrypoint=v.EntryPoint,file_opens=v.FileOpens,read_calls=v.ReadCalls,returned_bytes=v.ReturnedBytes,
            full_byte_array_reads=v.FullByteArrayReads,hash_calls=v.HashCalls,hashed_bytes=v.HashedBytes,algorithms=v.Algorithms.ToArray(),digests=v.Digests.ToArray()}).ToArray();
    public static object Totals()=>new{file_opens=visits.Values.Sum(v=>v.FileOpens),read_calls=visits.Values.Sum(v=>v.ReadCalls),
        returned_bytes=visits.Values.Sum(v=>v.ReturnedBytes),full_byte_array_reads=visits.Values.Sum(v=>v.FullByteArrayReads),
        hash_calls=visits.Values.Sum(v=>v.HashCalls),hashed_bytes=visits.Values.Sum(v=>v.HashedBytes),
        unique_paths=visits.Values.Select(v=>v.Path).Distinct().Count(),algorithms=visits.Values.SelectMany(v=>v.Algorithms).Distinct().OrderBy(v=>v).ToArray()};
    internal static void AssertObservation(string output)
    {
        string directory=System.IO.Path.Combine(output,"trace-controls");Directory.CreateDirectory(directory);
        string path=System.IO.Path.Combine(directory,"utf8.txt");
        byte[] data=Encoding.UTF8.GetPreamble().Concat(Encoding.UTF8.GetBytes(string.Concat(Enumerable.Range(0,9).Select(index=>"control "+index+" λ\r\n")))).ToArray();
        File.WriteAllBytes(path,data);Begin(directory);
        byte[] returned=ReadAllBytes(path,"control/read-byte-array");
        if(!returned.SequenceEqual(data)||ReadAllText(path,"control/read-text")!=File.ReadAllText(path)||
            !ReadAllLines(path,"control/read-lines").SequenceEqual(File.ReadAllLines(path)))throw new InvalidOperationException("Trace changed file API output.");
        using HashAlgorithm algorithm=SHA256.Create();
        byte[] digest=ComputeHash(algorithm,returned,"control/hash-byte-array");
        using FileStream stream=OpenRead(path,"control/open-stream");
        var prefix=new byte[24];if(stream.Read(prefix,0,24)!=24)throw new InvalidOperationException("Short trace control read.");
        stream.Position=0;
        if(!ComputeHash(algorithm,stream,"control/hash-stream").SequenceEqual(digest)||!digest.SequenceEqual(SHA256.HashData(data)))throw new InvalidOperationException("Trace changed real hash API output.");
        if(visits.Values.Sum(value=>value.ReturnedBytes)!=data.LongLength*4+24||visits.Values.Sum(value=>value.HashedBytes)!=data.LongLength*2||
            visits.Values.Sum(value=>value.HashCalls)!=2||visits.Values.Sum(value=>value.FullByteArrayReads)!=1||
            visits.Values.Any(value=>value.Path.StartsWith('<')))throw new InvalidOperationException("Trace read/hash accounting is incorrect.");
    }
}
