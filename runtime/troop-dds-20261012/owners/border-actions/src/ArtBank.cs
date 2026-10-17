using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using ByzantineTroopDds;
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
   internal Track Track;internal double Used;internal long Bytes;
   internal readonly List<UnityEngine.Object> Objects=new List<UnityEngine.Object>();
   internal readonly Sprite[][] Sprites={null,null};
   internal readonly Material[][][] Materials={null,null};
   internal readonly Dictionary<int,Sprite> Corrected=new Dictionary<int,Sprite>();
   internal void Destroy(){foreach(var o in Objects)if(o!=null)UnityEngine.Object.Destroy(o);Objects.Clear();}
  }
  private readonly string root;
  private readonly Dictionary<string,Track> tracks=new Dictionary<string,Track>();
  private readonly Dictionary<string,Loaded> cache=new Dictionary<string,Loaded>();
  internal ArtBank(string root)
  {
   ArtOperation metadata=ArtScopeGuard.Begin("metadata",root);
   try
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
     for(int i=0;File.Exists(Path.Combine(dir,$"page{i}.dds"));i++)
     {var size=AssetContract.Size(Path.Combine(dir,$"page{i}.dds"));if(size!=AssetContract.Size(Path.Combine(dir,$"page{i}_m.dds")) || size.W>SystemInfo.maxTextureSize || size.H>SystemInfo.maxTextureSize)throw new InvalidDataException("Invalid/unsupported atlas page.");t.Sizes[layer].Add(size);}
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
   foreach(var t in tracks.Values.Where(t=>t.Name.StartsWith("moving_aim_")))
    for(int f=0;f<8;f++)for(int phase=0;phase<t.Phases;phase++)if(!anchorKeys.Contains(t.Name+":"+phase+":"+f))throw new InvalidDataException("Missing moving-shot seat anchor.");
    ArtScopeGuard.Complete(metadata,0,0);
   }
   catch(Exception error){ArtScopeGuard.Fail(metadata,error);throw;}
   finally{ArtScopeGuard.Dispose(metadata);}
  }
  private string Dir(string action,int layer)=>Path.Combine(root,action,layer==0?"lower":"upper");
  internal Loaded Get(string action)
  {
   if(cache.TryGetValue(action,out Loaded l)){l.Used=Time.realtimeSinceStartup;return l;}
   Track t=tracks[action];l=new Loaded{Track=t,Used=Time.realtimeSinceStartup};
   ArtOperation realization=ArtScopeGuard.BeginOriginalContext("bank-realization",action);
   try
   {
    Shader shader=Shader.Find("Unlit/TeamColour");if(shader==null)throw new InvalidOperationException("Native TeamColour shader not ready.");
    for(int layer=0;layer<2;layer++)
    {
     l.Sprites[layer]=new Sprite[t.Phases*8];l.Materials[layer]=new Material[t.Sizes[layer].Count][];
     var colors=new Texture2D[t.Sizes[layer].Count];
     for(int page=0;page<colors.Length;page++)
     {
      Texture2D c=Texture(Path.Combine(Dir(action,layer),$"page{page}.dds"));Keep(l,c);
      Texture2D m=Texture(Path.Combine(Dir(action,layer),$"page{page}_m.dds"));Keep(l,m);colors[page]=c;
      l.Bytes+=DdsTexture.PayloadBytes(c)+DdsTexture.PayloadBytes(m);var mats=new Material[7];
      for(int level=0;level<7;level++)
      {
       Material mat;
       ArtOperation material=ArtScopeGuard.BeginOriginalContext("material-create",action);
       try{mat=new Material(shader);Keep(l,mat);ArtScopeGuard.Complete(material,0,0);}
       catch(Exception error){ArtScopeGuard.Fail(material,error);throw;}
       finally{ArtScopeGuard.Dispose(material);}
       mat.hideFlags=HideFlags.HideAndDontSave;mat.SetTexture("_TeamMask",m);mat.SetFloat("_SpriteCutoff",level==0?0:(level+4f)/20);mats[level]=mat;
      }
      l.Materials[layer][page]=mats;
     }
     foreach(Row r in t.Rows[layer]){Sprite sprite=Make(l,colors[r.Page],r,Vector2.zero);l.Sprites[layer][r.Slot]=sprite;}
    }
    cache.Add(action,l);ArtScopeGuard.Complete(realization,0,0);return l;
   }
   catch(Exception error){ArtScopeGuard.Fail(realization,error);l.Destroy();throw;}
   finally{ArtScopeGuard.Dispose(realization);}
  }
  internal Sprite Sprite(Loaded l,int layer,int slot,int lowerPhase)
  {
   Sprite ordinary=l.Sprites[layer][slot];if(layer==0 || !l.Track.Name.StartsWith("moving_aim_"))return ordinary;
   int key=slot*32+lowerPhase;if(l.Corrected.TryGetValue(key,out Sprite s))return s;
   int upperPhase=slot/8,facing=slot&7;
   Vector2 delta=l.Track.Anchors[facing][lowerPhase]-l.Track.Anchors[facing][upperPhase];
   Row row=l.Track.Rows[layer].First(r=>r.Slot==slot);s=Make(l,ordinary.texture,row,delta);l.Corrected.Add(key,s);return s;
  }
  private static Sprite Make(Loaded l,Texture2D texture,Row r,Vector2 offset)
  {
   Sprite s;
   ArtOperation sprite=ArtScopeGuard.BeginOriginalContext("sprite-create","UnityEngine.Sprite ByzantineBorderRiderActions.ArtBank::Make(ByzantineBorderRiderActions.ArtBank/Loaded,UnityEngine.Texture2D,ByzantineBorderRiderActions.Row,UnityEngine.Vector2)");
   try{s=UnityEngine.Sprite.Create(texture,new Rect(r.X,r.Y,r.W,r.H),new Vector2(r.PX-offset.x/r.W,r.PY-offset.y/r.H),r.PPU,0,SpriteMeshType.FullRect);Keep(l,s);ArtScopeGuard.Complete(sprite,0,0);}
   catch(Exception error){ArtScopeGuard.Fail(sprite,error);throw;}
   finally{ArtScopeGuard.Dispose(sprite);}
   s.name="BR_R138_"+r.Slot;s.hideFlags=HideFlags.HideAndDontSave;return s;
  }
  private static void Keep(Loaded l,UnityEngine.Object value)
  {
   ArtOperation keep=null;bool registered=false;
   try{keep=ArtScopeGuard.Begin("keep",l.Track.Name);l.Objects.Add(value);registered=true;ArtScopeGuard.Complete(keep,0,0);}
   catch(Exception error)
   {
    ArtScopeGuard.Fail(keep,error);
    if(!registered)
     try{if(value!=null)UnityEngine.Object.Destroy(value);}
     catch(Exception cleanup){ArtScopeGuard.Fail(keep,cleanup);}
    throw;
   }
   finally{ArtScopeGuard.Dispose(keep);}
  }
  private static Texture2D Texture(string path)
  {byte[] data=ArtScopeGuard.ReadAll(path);var info=DdsHeader.Validate(data,data.LongLength,path);return DdsTexture.Upload(data,info.Width,info.Height,Path.GetFileName(path));}
  internal void Trim(HashSet<string> inUse)
  {
   long bytes=cache.Values.Sum(x=>x.Bytes);
   foreach(var pair in cache.OrderBy(p=>p.Value.Used).ToArray())
   {if(bytes<=768L*1024*1024)break;if(inUse.Contains(pair.Key))continue;pair.Value.Destroy();bytes-=pair.Value.Bytes;cache.Remove(pair.Key);}
  }
  public void Dispose(){foreach(var l in cache.Values)l.Destroy();cache.Clear();}
 }
}
