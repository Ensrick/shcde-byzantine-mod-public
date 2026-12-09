using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
namespace ByzantineBorderRiderActions
{
 internal sealed class ArtBank:IDisposable
 {
  internal sealed class Track
  {
   internal string Name;internal int Phases;internal double Duration;
   internal readonly List<Row>[] Rows={new List<Row>(),new List<Row>()};
   internal readonly List<(int W,int H)>[] Sizes={new List<(int,int)>(),new List<(int,int)>()};
   internal Vector2[][] Anchors;
  }
  internal sealed class Loaded
  {
   internal Track Track;internal string Key;internal double Used;internal long Bytes;
   internal readonly List<UnityEngine.Object> Objects=new List<UnityEngine.Object>();
   internal readonly Sprite[][] Sprites={null,null};
   internal readonly Material[][][] Materials={null,null};
   internal readonly Dictionary<int,Correction> Corrected=new Dictionary<int,Correction>();
   internal void Destroy(){foreach(var c in Corrected.Values)if(c.Sprite!=null)UnityEngine.Object.Destroy(c.Sprite);Corrected.Clear();foreach(var o in Objects)if(o!=null)UnityEngine.Object.Destroy(o);Objects.Clear();}
  }
  internal sealed class Correction{internal Sprite Sprite;internal long Used;}
  // Seat corrections combine independent 64-phase horse and rider clocks.
  // Keep current renderer references plus a global bounded warm set, rather
  // than all 32,768 phase pairs for every action and shield appearance.
  internal const int WarmCorrectionLimit=1024;
  private long correctionClock;
  internal int CorrectionCount=>cache.Values.Sum(l=>l.Corrected.Count);
  private readonly string root;
  private readonly Dictionary<string,Track> tracks=new Dictionary<string,Track>();
  private readonly Dictionary<string,Loaded> cache=new Dictionary<string,Loaded>();
  private readonly VariantCatalog variants;
  internal ArtBank(string root)
  {
   this.root=root;AssetContract.VerifyHashes(root);
   foreach(string line in File.ReadAllLines(Path.Combine(root,"catalog.tsv")))
   {
    string[] p=line.Split('\t');if(p.Length!=3 || p[0].Contains("/") || p[0].Contains("\\") || p[0].Contains(".."))throw new InvalidDataException("Invalid action catalog.");
    var t=new Track{Name=p[0],Phases=AssetContract.Int(p[1]),Duration=AssetContract.Float(p[2])};
    if(t.Phases<2 || t.Duration<=0 || tracks.ContainsKey(t.Name))throw new InvalidDataException("Invalid action clock.");
    for(int layer=0;layer<2;layer++)
    {
     string dir=Dir(t.Name,layer);
     for(int i=0;File.Exists(Path.Combine(dir,$"page{i}.png"));i++)
     {var size=AssetContract.Size(Path.Combine(dir,$"page{i}.png"));if(size!=AssetContract.Size(Path.Combine(dir,$"page{i}_m.png")) || size.W>SystemInfo.maxTextureSize || size.H>SystemInfo.maxTextureSize)throw new InvalidDataException("Invalid/unsupported atlas page.");t.Sizes[layer].Add(size);}
     t.Rows[layer]=AssetContract.Table(File.ReadAllText(Path.Combine(dir,"frames.tsv")),t.Phases,t.Sizes[layer]);
    }
    tracks.Add(t.Name,t);
   }
   if(tracks.Count!=29)throw new InvalidDataException("The release must have all29 approved base actions.");
   var anchorKeys=new HashSet<string>();
   foreach(string line in File.ReadAllLines(Path.Combine(root,"anchors.tsv")))
   {
    string[] p=line.Split('\t');if(p.Length!=5 || !tracks.TryGetValue(p[0],out Track t))throw new InvalidDataException("Invalid seat anchors.");
    if(t.Anchors==null){t.Anchors=new Vector2[8][];for(int i=0;i<8;i++)t.Anchors[i]=new Vector2[t.Phases];}
    int phase=AssetContract.Int(p[1]),facing=AssetContract.Int(p[2]);if(phase<0||phase>=t.Phases||facing<0||facing>7||!anchorKeys.Add(p[0]+":"+phase+":"+facing))throw new InvalidDataException("Invalid seat anchor index.");
    t.Anchors[facing][phase]=new Vector2(AssetContract.Float(p[3]),AssetContract.Float(p[4]));
   }
   foreach(var t in tracks.Values.Where(t=>t.Name.StartsWith("moving_aim_")||t.Name.StartsWith("standing_aim_")))
    for(int f=0;f<8;f++)for(int phase=0;phase<t.Phases;phase++)if(!anchorKeys.Contains(t.Name+":"+phase+":"+f))throw new InvalidDataException("Missing moving-shot seat anchor.");
   variants=new VariantCatalog(root,tracks.Values);
  }
  private string Dir(string action,int layer)=>Path.Combine(root,action,layer==0?"lower":"upper");
  internal int Phases(string action)=>tracks[action].Phases;
  internal Loaded Get(string action)
   =>Load(action,action,-1,default);
  internal Loaded Get(string action,int layer,Appearance appearance)
  {
   if(layer<0||layer>1)throw new ArgumentOutOfRangeException(nameof(layer));
   string variant=layer==0?VariantCatalog.Coats[appearance.Coat]:VariantCatalog.Shields[appearance.Shield];
   return Load(action,VariantCatalog.Key(action,layer,variant),layer,appearance);
  }
  private Loaded Load(string action,string key,int onlyLayer,Appearance appearance)
  {
   if(cache.TryGetValue(key,out Loaded l)){l.Used=Time.realtimeSinceStartup;return l;}
   Track t=tracks[action];l=new Loaded{Track=t,Key=key,Used=Time.realtimeSinceStartup};
   try
   {
    Shader shader=Shader.Find("Unlit/TeamColour");if(shader==null)throw new InvalidOperationException("Native TeamColour shader not ready.");
    for(int layer=0;layer<2;layer++)
    {
     if(onlyLayer>=0&&layer!=onlyLayer)continue;
     string dir=onlyLayer<0?Dir(action,layer):variants.Directory(action,layer,appearance);
     l.Sprites[layer]=new Sprite[t.Phases*8];l.Materials[layer]=new Material[t.Sizes[layer].Count][];
     var colors=new Texture2D[t.Sizes[layer].Count];
     for(int page=0;page<colors.Length;page++)
     {
      Texture2D c=Texture(Path.Combine(dir,$"page{page}.png"));l.Objects.Add(c);
      Texture2D m=Texture(Path.Combine(dir,$"page{page}_m.png"));l.Objects.Add(m);colors[page]=c;
      l.Bytes+=(long)c.width*c.height*8;var mats=new Material[7];
      for(int level=0;level<7;level++){var mat=new Material(shader){hideFlags=HideFlags.HideAndDontSave};mat.SetTexture("_TeamMask",m);mat.SetFloat("_SpriteCutoff",level==0?0:(level+4f)/20);mats[level]=mat;l.Objects.Add(mat);}l.Materials[layer][page]=mats;
     }
     foreach(Row r in t.Rows[layer]){Sprite sprite=Make(colors[r.Page],r,Vector2.zero);l.Sprites[layer][r.Slot]=sprite;l.Objects.Add(sprite);}
    }
    cache.Add(key,l);return l;
   }
   catch{l.Destroy();throw;}
  }
  internal Sprite Sprite(Loaded l,int layer,int slot,int lowerPhase)
  {
   Sprite ordinary=l.Sprites[layer][slot];if(layer==0 || !(l.Track.Name.StartsWith("moving_aim_")||l.Track.Name.StartsWith("standing_aim_")))return ordinary;
   if(lowerPhase<0||lowerPhase>=l.Track.Phases)throw new ArgumentOutOfRangeException(nameof(lowerPhase));
   int key=slot*l.Track.Phases+lowerPhase;
   if(l.Corrected.TryGetValue(key,out Correction existing)){existing.Used=++correctionClock;return existing.Sprite;}
   int upperPhase=slot/8,facing=slot&7;
   Vector2 delta=l.Track.Anchors[facing][lowerPhase]-l.Track.Anchors[facing][upperPhase];
   Row row=l.Track.Rows[layer].First(r=>r.Slot==slot);Sprite s=Make(ordinary.texture,row,delta);
   l.Corrected.Add(key,new Correction{Sprite=s,Used=++correctionClock});return s;
  }
  private static Sprite Make(Texture2D texture,Row r,Vector2 offset)
  {var s=UnityEngine.Sprite.Create(texture,new Rect(r.X,r.Y,r.W,r.H),new Vector2(r.PX-offset.x/r.W,r.PY-offset.y/r.H),r.PPU,0,SpriteMeshType.FullRect);s.name="BR_R138_"+r.Slot;s.hideFlags=HideFlags.HideAndDontSave;return s;}
  private static Texture2D Texture(string path)
  {var t=new Texture2D(2,2,TextureFormat.RGBA32,false){filterMode=FilterMode.Point,wrapMode=TextureWrapMode.Clamp,hideFlags=HideFlags.HideAndDontSave};if(!t.LoadImage(File.ReadAllBytes(path),true)){UnityEngine.Object.Destroy(t);throw new InvalidDataException(path);}return t;}
  internal void Trim(HashSet<string> inUse,HashSet<Sprite> live=null)
  {
   int count=CorrectionCount;
   if(count>WarmCorrectionLimit)
   {
    var unused=cache.Values.SelectMany(l=>l.Corrected.Select(p=>new{Bank=l,Key=p.Key,Value=p.Value}))
     .Where(p=>live==null||!live.Contains(p.Value.Sprite)).OrderBy(p=>p.Value.Used).ToArray();
    // Active corrections may exceed the warm limit; never destroy a sprite
    // still assigned to a renderer just to satisfy the cache target.
    foreach(var p in unused.Take(Math.Max(0,unused.Length-WarmCorrectionLimit)))
    {UnityEngine.Object.Destroy(p.Value.Sprite);p.Bank.Corrected.Remove(p.Key);}
   }
   long bytes=cache.Values.Sum(x=>x.Bytes);
   foreach(var pair in cache.OrderBy(p=>p.Value.Used).ToArray())
   {if(bytes<=768L*1024*1024)break;if(inUse.Contains(pair.Key))continue;pair.Value.Destroy();bytes-=pair.Value.Bytes;cache.Remove(pair.Key);}
  }
  public void Dispose(){foreach(var l in cache.Values)l.Destroy();cache.Clear();}
 }
}
