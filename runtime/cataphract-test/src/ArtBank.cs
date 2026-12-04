using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEngine;
namespace ByzantineCataphractTest
{
 internal sealed class ArtBank:IDisposable
 {
  internal sealed class Row{internal int Page,X,Y,W,H;internal float PX,PY;}
  internal sealed class Track
  {
   internal string Name;internal int Phases;internal Row[] Rows;internal Sprite[] Sprites;internal Material[][] Materials;internal Texture2D[] Colors;internal double Used;internal long Bytes;
   internal readonly List<UnityEngine.Object> Objects=new List<UnityEngine.Object>();
   internal void Drop(){foreach(var o in Objects)if(o!=null)UnityEngine.Object.Destroy(o);Objects.Clear();Sprites=null;Colors=null;Materials=null;Bytes=0;}
  }
  private readonly string root;private readonly Dictionary<string,Track> tracks=new Dictionary<string,Track>();
#if CAT_DDS
  private readonly CatDdsBank dds;
  internal sealed class RootSelection
  {
   internal readonly string Root;internal readonly bool IsDds;
   internal RootSelection(string root,bool isDds){Root=Path.GetFullPath(root);IsDds=isDds;}
  }
  internal static RootSelection ResolveRoot(string pluginFolder)
  {
   string ddsRoot=Path.Combine(pluginFolder,"art_dds");
   bool selected=File.Exists(Path.Combine(ddsRoot,CatDdsBank.Marker));
   return new RootSelection(selected?ddsRoot:Path.Combine(pluginFolder,"art"),selected);
  }
#endif
  internal ArtBank(string directory)
#if CAT_DDS
   :this(directory,null,null){}
  internal ArtBank(string directory,CatDdsBank.IPageIo pageIo)
   :this(directory,pageIo,null){}
  internal ArtBank(string directory,CatDdsBank.IPageIo pageIo,bool? expectedDds)
#endif
  {
   root=directory;var seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
#if CAT_DDS
   bool marker=File.Exists(Path.Combine(root,CatDdsBank.Marker));
   if(expectedDds.HasValue&&expectedDds.Value!=marker)throw new InvalidDataException("Selected Cataphract art bank format changed before opening.");
   if(marker)dds=pageIo==null?new CatDdsBank(root):new CatDdsBank(root,pageIo);
   else
   {
#endif
   foreach(string line in File.ReadAllLines(Path.Combine(root,"sha256.tsv")))
   {
    var p=line.Split('\t');if(p.Length!=2||p[0].Length!=64||p[1].Contains("..")||p[1].Contains(":")||Path.IsPathRooted(p[1])||!seen.Add(p[1]))throw new InvalidDataException("Invalid Cataphract asset inventory.");
    using(var sha=SHA256.Create())using(var s=File.OpenRead(Path.Combine(root,p[1])))if(BitConverter.ToString(sha.ComputeHash(s)).Replace("-","").ToLowerInvariant()!=p[0])throw new InvalidDataException("Changed Cataphract asset "+p[1]);
   }
   foreach(string path in Directory.GetFiles(root,"*",SearchOption.AllDirectories))if(path!=Path.Combine(root,"sha256.tsv")&&!seen.Contains(path.Substring(root.Length+1).Replace('\\','/')))throw new InvalidDataException("Unhashed Cataphract file.");
#if CAT_DDS
   }
#endif
   foreach(string line in File.ReadAllLines(Path.Combine(root,"catalog.tsv")))
   {
    var p=line.Split('\t');if(p.Length!=3||p[0].Contains(".")||p[0].Contains("/")||p[0].Contains("\\"))throw new InvalidDataException("Invalid action catalog.");
    var t=new Track{Name=p[0],Phases=I(p[1])};int expected=t.Name.Contains("walk")||t.Name.Contains("canter")?128:t.Name.Contains("rest")?72:t.Name.Contains("death")?97:t.Name.Contains("cheer")?90:t.Name=="mace_melee"?36:50;
    double seconds=(t.Name.Contains("death")?expected-1:expected)/(t.Name.Contains("walk")||t.Name.Contains("canter")?40.0:20.0);
    if(t.Phases!=expected||Math.Abs(F(p[2])-seconds)>1e-5||tracks.ContainsKey(t.Name))throw new InvalidDataException("Invalid source track duration/coverage.");t.Rows=new Row[t.Phases*8];var hit=new HashSet<int>();
    foreach(string row in File.ReadAllLines(Path.Combine(root,t.Name,"frames.tsv")).Skip(1))
    {
     if(row.Length==0)continue;var f=row.Split('\t');if(f.Length!=10||f[1]!="0"||F(f[9])!=64)throw new InvalidDataException("Invalid Cataphract frame.");
     int slot=I(f[0]);if(slot<0||slot>=t.Rows.Length||!hit.Add(slot))throw new InvalidDataException("Duplicate/missing phase.");
     t.Rows[slot]=new Row{Page=I(f[2]),X=I(f[3]),Y=I(f[4]),W=I(f[5]),H=I(f[6]),PX=F(f[7]),PY=F(f[8])};
    }
    if(hit.Count!=t.Rows.Length)throw new InvalidDataException("Incomplete Cataphract action.");
#if CAT_DDS
    dds?.ValidateTrack(t.Name,t.Phases,t.Rows);
#endif
    tracks.Add(t.Name,t);
   }
   string[] required={"mace_walk","lance_walk","mace_canter","lance_canter","mace_rest","lance_rest","mace_rare_rest","lance_rare_rest","medium_lance","downward_lance","mace_melee","mace_cheer","lance_cheer","mace_death","mace_arrow_death","lance_death","lance_arrow_death"};
   if(tracks.Count!=required.Length||required.Any(x=>!tracks.ContainsKey(x)))throw new InvalidDataException("Full seventeen-action first test required.");
#if CAT_DDS
   dds?.ValidateComplete();
#endif
  }
  private static int I(string s)=>int.Parse(s,CultureInfo.InvariantCulture);
  private static float F(string s){float v=float.Parse(s,CultureInfo.InvariantCulture);if(float.IsNaN(v)||float.IsInfinity(v))throw new InvalidDataException("Nonfinite frame.");return v;}
  internal Track Get(string name,int slot)=>GetCore(name,slot,false);
  internal bool TryGet(string name,int slot,out Track track){track=GetCore(name,slot,true);return track!=null;}
  private Track GetCore(string name,int slot,bool deferred)
  {
#if CAT_DDS
   dds?.AssertOwner();
#endif
   Track t=tracks[name];t.Used=Time.realtimeSinceStartup;if(slot<0||slot>=t.Rows.Length)throw new InvalidDataException("Frame outside action.");
   Shader shader=Shader.Find("Unlit/TeamColour");if(shader==null)throw new InvalidOperationException("Native team shader missing.");
   // Constructor-owned metadata stays fixed; Drop resets the resident arrays.
   if(t.Sprites==null){int pages=t.Rows.Max(r=>r.Page)+1;t.Sprites=new Sprite[t.Rows.Length];t.Colors=new Texture2D[pages];t.Materials=new Material[pages][];}
   try
   {
    int page=t.Rows[slot].Page;
    if(t.Colors[page]==null)
    {
     Texture2D c,m;long pageBytes;
#if CAT_DDS
     if(dds!=null){t.Objects.Capacity=Math.Max(t.Objects.Capacity,t.Objects.Count+9);CatDdsBank.Pair pair;if(deferred){if(!dds.TryLoadPair(name,page,Time.frameCount,out pair))return null;}else pair=dds.LoadPair(name,page);c=pair.Colour;m=pair.Mask;pageBytes=pair.Bytes;}
     else
     {
#endif
      t.Objects.Capacity=Math.Max(t.Objects.Capacity,t.Objects.Count+9);
      c=Texture(Path.Combine(root,name,$"page{page}.png"));
      try{m=Texture(Path.Combine(root,name,$"page{page}_m.png"));}catch{ReleaseFailedTexture(c);throw;}
      pageBytes=(long)c.width*c.height*8;
#if CAT_DDS
     }
#endif
     t.Objects.Add(c);t.Objects.Add(m);
     if(c.width!=m.width||c.height!=m.height)throw new InvalidDataException("Color/mask dimensions differ.");t.Colors[page]=c;t.Bytes+=pageBytes;t.Materials[page]=new Material[7];
     for(int level=0;level<7;level++){var mat=new Material(shader);t.Objects.Add(mat);mat.hideFlags=HideFlags.HideAndDontSave;mat.SetTexture("_TeamMask",m);mat.SetFloat("_SpriteCutoff",level==0?0:(level+4f)/20);t.Materials[page][level]=mat;}
    }
    if(t.Sprites[slot]==null)
    {
     Row r=t.Rows[slot];Texture2D c=t.Colors[r.Page];if(r.X<0||r.Y<0||r.W<1||r.H<1||r.X+r.W>c.width||r.Y+r.H>c.height)throw new InvalidDataException("Frame outside page.");
     var sprite=UnityEngine.Sprite.Create(c,new Rect(r.X,r.Y,r.W,r.H),new Vector2(r.PX,r.PY),64,0,SpriteMeshType.FullRect);sprite.name="CAT_TEST_"+name+"_"+slot;sprite.hideFlags=HideFlags.HideAndDontSave;t.Sprites[slot]=sprite;t.Objects.Add(sprite);
    }
    return t;
   }
   catch{
#if CAT_DDS
    dds?.DropPending(name);
#endif
    t.Drop();throw;}
  }
  private static Texture2D Texture(string path)
  {
   Texture2D t=null;
   try
   {
    t=new Texture2D(2,2,TextureFormat.RGBA32,false);t.filterMode=FilterMode.Point;t.wrapMode=TextureWrapMode.Clamp;t.hideFlags=HideFlags.HideAndDontSave;
    if(!t.LoadImage(File.ReadAllBytes(path),true))throw new InvalidDataException(path);return t;
   }
   catch{ReleaseFailedTexture(t);throw;}
  }
  private static void ReleaseFailedTexture(Texture2D texture)
  {
   // Cleanup must not replace the read/decode exception that refused this page.
   try{if(!ReferenceEquals(texture,null))UnityEngine.Object.Destroy(texture);}catch{}
  }
  private const long ResidentBudgetBytes = 384L * 1024 * 1024;

  // Build an active-action snapshot only when a resident track can be evicted.
  internal void TrimIfOverBudget(Func<HashSet<string>> getActive)
  {
   long bytes = ResidentBytesForTrim();
   if (bytes > ResidentBudgetBytes) TrimInactive(getActive(), bytes);
  }

  private long ResidentBytesForTrim()
  {
#if CAT_DDS
   dds?.AssertOwner();
#endif
   // Plain loops: LINQ Sum boxes the dictionary enumerator, which the warm-trim check counts as an allocation per frame.
   long bytes=0;checked{foreach(Track t in tracks.Values)bytes+=t.Bytes;
#if CAT_DDS
   if(dds!=null)bytes+=dds.PendingBytes(null);
#endif
   }
   return bytes;
  }

  internal void Trim(HashSet<string> active)
  {
   long bytes = ResidentBytesForTrim();
   if (bytes <= ResidentBudgetBytes && active != null) return;
   TrimInactive(active, bytes);
  }

  // 0.1.1.11 (Codex 737bf99a7, ported onto 0.1.1.8's deferred pages): the same eviction as 0.1.1.8, now reached only when
  // the resident and pending bytes exceed the budget, so a warm frame builds no active-action snapshot.
  private void TrimInactive(HashSet<string> active, long bytes)
  {
   foreach(var t in tracks.Values.Where(t=>(t.Bytes>0
#if CAT_DDS
    ||(dds?.PendingBytes(t.Name)??0)>0
#endif
    )&&!active.Contains(t.Name)).OrderBy(t=>t.Used)){if(bytes<=ResidentBudgetBytes)break;bytes-=t.Bytes;
#if CAT_DDS
    if(dds!=null){bytes-=dds.PendingBytes(t.Name);dds.DropPending(t.Name);dds.RecordTrim(t.Bytes);}
#endif
    t.Drop();}
  }
  public void Dispose(){
#if CAT_DDS
   dds?.AssertOwner();
#endif
   foreach(var t in tracks.Values)t.Drop();
#if CAT_DDS
   dds?.DropPending(null);
#endif
  }
#if CAT_DDS
  internal bool IsDds{get{return dds!=null;}}
  internal string DdsCounters(){return dds==null?"format=PNG":dds.Counters()+" residentPayloadBytes="+tracks.Values.Sum(t=>t.Bytes)+" residentTracks="+tracks.Values.Count(t=>t.Bytes>0);}
#endif
 }
}
