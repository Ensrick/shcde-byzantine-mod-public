using BepInEx;
using BepInEx.Logging;
using MonoMod.RuntimeDetour;
using SHCDESE.API;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEngine;
namespace ByzantineCataphractTest
{
 [BepInPlugin("ByzantineCataphractTest","Cataphract first art test",Plugin.Version)]
 [BepInDependency("000shcdese")][BepInDependency("ByzantineUnits")]
 public sealed class Plugin:BaseUnityPlugin
 {
#if CAT_DDS
  internal const string Version="0.1.1.12";
#else
  internal const string Version="0.1.0";
#endif
  private void Awake(){
   string folder=Path.GetDirectoryName(typeof(Plugin).Assembly.Location);
#if CAT_DDS
   var selectedRoot=ArtBank.ResolveRoot(folder);
   if(selectedRoot.IsDds&&File.Exists(Path.Combine(selectedRoot.Root,CatDdsBank.Marker)))ByzantineTroopDds.ArtEvidence.BootstrapOwner(this,false);
   Runtime.Begin(Logger,folder,selectedRoot);
#else
   Runtime.Begin(Logger,folder);
#endif
  }
 }
 public sealed class Driver:MonoBehaviour
 {
  internal static void StartDriver(){var go=new GameObject("CataphractTest.Driver"){hideFlags=HideFlags.HideAndDontSave};DontDestroyOnLoad(go);go.AddComponent<Driver>();}
  private void LateUpdate()=>Runtime.Tick();
 }
 internal static class Runtime
 {
  private delegate void Paint(SpriteRenderer r,int file,int image,int colour,bool alternate,int chop,int transparency);
  // Independent process-lifetime camera sample identity; like the prior text
  // key, action uses ordinal value equality and null is the empty action.
  private readonly struct ObservationKey:IEquatable<ObservationKey>
  {
   private readonly int global;private readonly string action;private readonly bool match;
   internal ObservationKey(int global,string action,bool match){this.global=global;this.action=action??string.Empty;this.match=match;}
   public bool Equals(ObservationKey other)=>global==other.global&&match==other.match&&string.Equals(action??string.Empty,other.action??string.Empty,StringComparison.Ordinal);
   public override bool Equals(object value)=>value is ObservationKey other&&Equals(other);
   public override int GetHashCode(){unchecked{return (((global*397)^StringComparer.Ordinal.GetHashCode(action??string.Empty))*397)^(match?1:0);}}
  }
  private sealed class Bound{internal int Id,Global,Image,Colour,Chop,Transparency;internal bool Alternate,Ghost;internal Chimp Chimp;internal Sprite Sprite;internal Material Material;internal Material[] Materials;internal Color Tint;internal bool HasArt;internal string Action,PendingAction;internal int Phase,Facing;}
  private static Paint original;private static Hook hook;private static UnitsBridge bridge;private static ArtBank bank;private static ManualLogSource log;private static string root;private static object engineLock;private static bool failed,ready,painting;private static double scanned=-1;
  private static readonly Dictionary<SpriteRenderer,Bound> bound=new Dictionary<SpriteRenderer,Bound>();
  // 0.1.1.11: built only when the bank is over budget; includes each binding's pending action (0.1.1.8).
  private static readonly Func<HashSet<string>> collectActiveActions = () =>
  {
   var active=new HashSet<string>(bound.Values.Select(b=>b.Action));
   foreach(var b in bound.Values)if(b.PendingAction!=null)active.Add(b.PendingAction);
   return active;
  };
  private static readonly Dictionary<int,ActionClock> clocks=new Dictionary<int,ActionClock>();
  private static readonly ClockRetention clockRetention=new ClockRetention();
  private static readonly DiagnosticHistory messages=new DiagnosticHistory(false);private static readonly HashSet<ObservationKey> observed=new HashSet<ObservationKey>();private static long paints,matches,lost;
#if CAT_DDS
  private static float ddsCounterAt=-1;
  private static ArtBank.RootSelection selectedArt;
#endif
#if CAT_DDS
  internal static void Begin(ManualLogSource logger,string folder,ArtBank.RootSelection selectedRoot=null)
#else
  internal static void Begin(ManualLogSource logger,string folder)
#endif
  {
   log=logger;
#if CAT_DDS
   selectedArt=selectedRoot??new ArtBank.RootSelection(Path.Combine(folder,"art"),false);root=selectedArt.Root;
#else
   root=Path.Combine(folder,"art");
#endif
   try{bridge=new UnitsBridge(File.ReadAllText(Path.Combine(root,"units.sha256")).Trim());var gate=typeof(EngineInterface).GetField("threadLock",BindingFlags.Static|BindingFlags.NonPublic);if(gate==null||gate.FieldType!=typeof(object))throw new MissingFieldException("EngineInterface.threadLock:System.Object");engineLock=gate.GetValue(null)??throw new MissingFieldException("EngineInterface.threadLock value");Driver.StartDriver();log.LogInfo("[CAT_TEST] loaded version="+Plugin.Version+" dependency-contract=accepted; driver started, assets/startup/draw remain separate");}
   catch(Exception e){failed=true;log.LogError("[CAT_TEST] startup refused; existing Cataphracts retained: "+e);}
  }
  private static bool Existing(Sprite s)=>s!=null&&s.name.StartsWith("ByzantineUnits_body_knight-",StringComparison.Ordinal);
  internal static void Tick()
  {
   if(failed||painting)return;
   try
   {
    if(!ready)
    {
     if(!bridge.Ready||spriteLoader.instance==null||!spriteLoader.instance.spritesLoaded||Shader.Find("Unlit/TeamColour")==null){if(messages.Wait())log.LogInfo("[CAT_TEST] driver alive; waiting for native sprite/shader/identity readiness");return;}
#if CAT_DDS
     bank=new ArtBank(root,null,selectedArt.IsDds);
#else
     bank=new ArtBank(root);
#endif
     var method=typeof(SpriteMapping).GetMethod("SetBodySprite",BindingFlags.Public|BindingFlags.Static,null,new[]{typeof(SpriteRenderer),typeof(int),typeof(int),typeof(int),typeof(bool),typeof(int),typeof(int)},null);
     if(method==null)throw new MissingMethodException("SpriteMapping.SetBodySprite");hook=new Hook(method,(Paint)AfterPaint);original=hook.GenerateTrampoline<Paint>();ready=true;Camera.onPreCull+=BeforeCamera;Camera.onPostRender+=AfterCamera;
     log.LogInfo("[BZSTAT] writer-registry writer=CataphractTest category=per-unit-art identity=exact-saved-Units-global stock=excluded nativeWrites=none");
     log.LogInfo("[BZSTAT] profile writer=CataphractTest appearance=steel-scale/Black-horse/round-white-flower weapons=saved-mace+lance actions=17 source-motion=unchanged clock=simulation/40");
     log.LogInfo("[CAT_TEST] art-route-ready; author appearance/feel and full cosmetic variants remain pending");
    }
    if(scanned<0||Time.realtimeSinceStartup-scanned>=1)
    {
     scanned=Time.realtimeSinceStartup;
     foreach(var r in bridge.Renderers())if(r!=null&&!bound.ContainsKey(r)&&Existing(r.sprite)&&bridge.Bound(r,out _,out _,out Chimp c))
     {bool first=ReferenceEquals(r,c.sprRenderer);if((first?c.file1:c.file2)==44)SpriteMapping.SetBodySprite(r,44,first?c.image1:c.image2,first?c.colour1:c.colour2,first&&c.altFrame1Set,c.chopFeet,c.transparency);}
    }
    foreach(var pair in bound.ToArray())
    {
     var r=pair.Key;var b=pair.Value;
     if(r==null){bound.Remove(r);continue;}
     if(b.Ghost){if(!bridge.Ghost(r)){Restore(r,b);bound.Remove(r);}else if(b.PendingAction!=null)DrawFrame(r,44,b.Image,b.Colour,b.Alternate,b.Chop,b.Transparency);continue;}
     if(!bridge.Bound(r,out int id,out int global,out Chimp c)||id!=b.Id||global!=b.Global){if(ReferenceEquals(r.sprite,b.Sprite))Restore(r,b);bound.Remove(r);continue;}
     if(!ReferenceEquals(r.sprite,b.Sprite)&&!Existing(r.sprite))continue;
     bool first=ReferenceEquals(r,c.sprRenderer);if((first?c.file1:c.file2)!=44){bound.Remove(r);continue;}
     DrawFrame(r,44,first?c.image1:c.image2,first?c.colour1:c.colour2,first&&c.altFrame1Set,c.chopFeet,c.transparency);
    }
    clockRetention.Begin();foreach(var b in bound.Values)if(!b.Ghost)clockRetention.Keep(b.Global);clockRetention.Prune(clocks);
    bank.TrimIfOverBudget(collectActiveActions);
   }
   catch(Exception e){Fail(e);}
  }
  private static void BeforeCamera(Camera c){if(ready&&!failed)Tick();}
  private static void AfterCamera(Camera camera)
  {
   if(!ready||failed)return;
   foreach(var pair in bound)
   {
    var r=pair.Key;var b=pair.Value;if(r==null||b.Ghost||!b.HasArt)continue;bool match=ReferenceEquals(r.sprite,b.Sprite);if(match)matches++;else lost++;
    if(!r.isVisible||observed.Count>=64)continue;
    var key=new ObservationKey(b.Global,b.Action,match);if(!observed.Add(key))continue;
    log.LogInfo("[BZSTAT] readback writer=CataphractTest unit="+b.Id+" global="+b.Global+" bank="+b.Action+" phase="+b.Phase+" facing="+b.Facing+" nativeImage="+b.Image);
    log.LogInfo("[BZSTAT] observed-outcome writer=CataphractTest global="+b.Global+" observation=post-camera-assignment match="+match+" pixelAppearance=author-QA");
   }
   bool emitCounters=messages.Counters();
#if CAT_DDS
   if(bank.IsDds&&(ddsCounterAt<0||Time.realtimeSinceStartup-ddsCounterAt>=10)){ddsCounterAt=Time.realtimeSinceStartup;emitCounters=true;}
#endif
   if(emitCounters){
    string ddsCounters="";
#if CAT_DDS
    if(bank.IsDds)ddsCounters=" "+bank.DdsCounters();
#endif
    log.LogInfo("[BZSTAT] counters writer=CataphractTest paints="+paints+" assignedMatches="+matches+" assignedLost="+lost+" sampleCap=64; unsampled/offscreen=unknown"+ddsCounters);
   }
  }
  private static void AfterPaint(SpriteRenderer r,int file,int image,int colour,bool alternate,int chop,int transparency)
  {
   original(r,file,image,colour,alternate,chop,transparency);if(failed||r==null)return;
   if(file!=44){bound.Remove(r);return;}if(!Existing(r.sprite)){bound.Remove(r);return;}
   try{DrawFrame(r,file,image,colour,alternate,chop,transparency);}catch(Exception e){Fail(e);}
  }
  private static void DrawFrame(SpriteRenderer r,int file,int image,int colour,bool alternate,int chop,int transparency)
  {
   bool ghost=bridge.Ghost(r);int id=0,global=0,owner=colour;Chimp c=null;Draw draw;
   if(ghost)draw=new Draw("mace_rest",0,(image-1)&7);
   else
   {
    if(!bridge.Bound(r,out id,out global,out c)||!Read(id,global,out owner,out bool selected,out int tick)){bound.Remove(r);return;}
    if(!clocks.TryGetValue(global,out var clock))clocks.Add(global,clock=new ActionClock());
    var choice=clock.Select(image-1,alternate,tick,bridge.Weapon(global,image-1),global,selected,bridge.Cheer);if(!choice.HasValue){bound.Remove(r);return;}draw=choice.Value;
   }
   // Holding an unloaded action holds only geometry/texture, never the live
   // palette, transparency or foot cutoff of its current native request.
   int remapped=owner>=0&&owner<=8?SpriteMapping.remapColours[owner]:owner;spriteLoader.instance.GetGMMaterial((Enums.GM)44,remapped,chop,out Color tint,transparency);
   int cutoff=chop>0?Math.Min(6,chop/4):0;
   int slot=draw.Phase*8+draw.Facing;
   if(!bank.TryGet(draw.Action,slot,out var track))
   {
    // Keep an already assigned Cataphract frame while the next page is verified
    // and uploaded. A first sight keeps native/Units art, and is retried by Tick.
    if(!bound.TryGetValue(r,out var prior)||prior.Id!=id||prior.Global!=global||prior.Ghost!=ghost)
     bound[r]=prior=new Bound{Id=id,Global=global,Chimp=c,Image=image,Colour=colour,Alternate=alternate,Chop=chop,Transparency=transparency,Ghost=ghost,Sprite=r.sprite,Material=r.sharedMaterial,Tint=r.color,Action=draw.Action};
    prior.PendingAction=draw.Action;prior.Image=image;prior.Colour=colour;prior.Alternate=alternate;prior.Chop=chop;prior.Transparency=transparency;
    if(prior.HasArt){prior.Material=prior.Materials[cutoff];prior.Tint=tint;r.sprite=prior.Sprite;r.sharedMaterial=prior.Material;r.color=prior.Tint;}
    return;
   }if(slot<0||slot>=track.Sprites.Length)throw new InvalidDataException("Cataphract source phase outside complete bank.");
   var row=track.Rows[slot];r.sprite=track.Sprites[slot];r.sharedMaterial=track.Materials[row.Page][cutoff];r.color=tint;
   bound[r]=new Bound{Id=id,Global=global,Chimp=c,Image=image,Colour=colour,Alternate=alternate,Chop=chop,Transparency=transparency,Ghost=ghost,Sprite=r.sprite,Material=r.sharedMaterial,Materials=track.Materials[row.Page],Tint=r.color,HasArt=true,Action=draw.Action,Phase=draw.Phase,Facing=draw.Facing};paints++;
   if(!ghost&&messages.Sight(global)&&messages.Count<128)log.LogInfo("[BZSTAT] first-sight writer=CataphractTest unit="+id+" global="+global+" owner="+owner+" bank="+draw.Action+" nativeImage="+image);
   if(messages.Action(draw.Action))log.LogInfo("[CAT_TEST] first-action="+draw.Action+" global="+global);
  }
  private static unsafe bool Read(int id,int global,out int owner,out bool selected,out int tick)
  {
   owner=0;selected=false;tick=0;lock(engineLock){if(!GameUnitManagerAPI.Instance.TryGetUnitById(id,out var unit)||unit==null||unit->r_GlobalId!=(uint)global||(int)unit->r_UnitChimp!=28)return false;owner=unit->r_ControllableForPlayerId;selected=unit->r_UnitSelected!=0;tick=GameTimeManagerAPI.Instance.GetElapsedMapTicks();return owner>=0&&owner<=8;}
  }
  private static void Restore(SpriteRenderer r,Bound b)
  {
   Chimp c=bridge.CurrentChimp(r);bool first=c!=null&&ReferenceEquals(r,c.sprRenderer),second=c!=null&&ReferenceEquals(r,c.sprRenderer2);
   if(!first&&!second){r.sprite=null;r.sharedMaterial=null;return;}
   int file=first?c.file1:c.file2,image=first?c.image1:c.image2;
   if(file<=0||image<=0){r.sprite=null;r.sharedMaterial=null;return;}
   painting=true;try{original(r,file,image,first?c.colour1:c.colour2,first&&c.altFrame1Set,c.chopFeet,c.transparency);}finally{painting=false;}
  }
  private static void Fail(Exception e)
  {
   failed=true;log.LogError("[CAT_TEST] presentation disabled; restoring existing Cataphracts: "+e);
   bool restored=true;foreach(var pair in bound.ToArray())if(pair.Key!=null&&ReferenceEquals(pair.Key.sprite,pair.Value.Sprite))try{Restore(pair.Key,pair.Value);}catch(Exception restore){restored=false;log.LogError("[CAT_TEST] restoration failed; resources retained: "+restore.Message);}
   bound.Clear();clocks.Clear();Camera.onPreCull-=BeforeCamera;Camera.onPostRender-=AfterCamera;
   try{hook?.Dispose();hook=null;if(restored){bank?.Dispose();bank=null;}}catch(Exception cleanup){log.LogError("[CAT_TEST] cleanup retained resources: "+cleanup.Message);}
  }
 }
}
