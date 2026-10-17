using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;
using ByzantineTroopDds;
namespace ByzantineBorderRiderActions
{
 internal sealed class Row
 {
  internal int Slot,Page,X,Y,W,H;internal float PX,PY,PPU;
 }
 internal static class AssetContract
 {
  internal static void VerifyHashes(string root)
  {
   var seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
   foreach(string line in File.ReadAllLines(Path.Combine(root,"sha256.tsv")))
   {
    string[] p=line.Split('\t');if(p.Length!=2 || p[0].Length!=64 || p[1].Contains("..") || Path.IsPathRooted(p[1]) || !seen.Add(p[1]))throw new InvalidDataException("Invalid asset checksum entry.");
    using(var hash=SHA256.Create())using(var stream=File.OpenRead(Path.Combine(root,p[1])))
     if(BitConverter.ToString(ComputeHash(hash,stream,root)).Replace("-","").ToLowerInvariant()!=p[0])throw new InvalidDataException("Changed Border Rider asset: "+p[1]);
   }
   if(seen.Count<100)throw new InvalidDataException("Incomplete asset hash manifest.");
  }
  private static byte[] ComputeHash(SHA256 hash,Stream stream,string root)
  {
   ArtOperation operation=ArtScopeGuard.Begin("hash",root);
   long bytes=ArtScopeGuard.StreamBytes(stream);
   try{byte[] result=hash.ComputeHash(stream);ArtScopeGuard.Complete(operation,bytes,0);return result;}
   catch(Exception error){ArtScopeGuard.Fail(operation,error);throw;}
   finally{ArtScopeGuard.Dispose(operation);}
  }
  internal static List<Row> Table(string text,int phases,List<(int W,int H)> sizes)
  {
   string[] lines=text.Replace("\r","").Split('\n');
   if(lines[0]!="slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu")throw new InvalidDataException("Invalid frame table header.");
   var rows=new List<Row>();var seen=new HashSet<int>();
   foreach(string line in lines){if(line==lines[0] || line.Length==0)continue;string[] p=line.Split('\t');if(p.Length!=10)throw new InvalidDataException("Invalid frame row.");
    var r=new Row{Slot=Int(p[0]),Page=Int(p[2]),X=Int(p[3]),Y=Int(p[4]),W=Int(p[5]),H=Int(p[6]),PX=Float(p[7]),PY=Float(p[8]),PPU=Float(p[9])};
    if(p[1]!="0" || r.Slot<0 || r.Slot>=phases*8 || !seen.Add(r.Slot) || r.Page<0 || r.Page>=sizes.Count ||
      r.W<1 || r.H<1 || r.X<0 || r.Y<0 || r.X+r.W>sizes[r.Page].W || r.Y+r.H>sizes[r.Page].H || r.PPU!=64)
     throw new InvalidDataException("Incomplete/invalid Border Rider table.");rows.Add(r);
   }
   if(rows.Count!=phases*8)throw new InvalidDataException("Missing Border Rider facing/phase.");rows.Sort((a,b)=>a.Slot.CompareTo(b.Slot));return rows;
  }
  internal static int Int(string value)=>int.Parse(value,CultureInfo.InvariantCulture);
  internal static float Float(string value){float f=float.Parse(value,CultureInfo.InvariantCulture);if(float.IsNaN(f)||float.IsInfinity(f))throw new InvalidDataException("Nonfinite asset coordinate.");return f;}
  internal static (int W,int H) Size(string path)
  {
   return DdsHeader.Size(ArtScopeGuard.ReadPrefix(path),path);
  }
 }
}
