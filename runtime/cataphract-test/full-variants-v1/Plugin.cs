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
using ByzantineCataphractVariants;
namespace ByzantineCataphractTest
{
 [BepInPlugin("ByzantineCataphractTest","Cataphract appearance pools","0.2.0")]
 [BepInDependency("000shcdese")][BepInDependency("ByzantineUnits")]
 public sealed class Plugin:BaseUnityPlugin
 {
  private void Awake(){
   string folder=Path.GetDirectoryName(typeof(Plugin).Assembly.Location);
   var selectedRoot=ArtBank.ResolveRoot(folder);
   if(selectedRoot.IsDds&&File.Exists(Path.Combine(selectedRoot.Root,CatDdsBank.Marker)))ByzantineTroopDds.ArtEvidence.BootstrapOwner(this,false);
   Runtime.Begin(Logger,folder,selectedRoot);
  }
  private void OnDestroy(){Runtime.Stop();}
 }
 public sealed class Driver:MonoBehaviour
 {
  internal static void StartDriver(){var go=new GameObject("CataphractTest.Driver"){hideFlags=HideFlags.HideAndDontSave};DontDestroyOnLoad(go);go.AddComponent<Driver>();}
  private void LateUpdate()=>Runtime.Tick();
 }
 internal static class Runtime
 {
  private delegate void Paint(SpriteRenderer r,int file,int image,int colour,bool alternate,int chop,int transparency);
  private sealed class Bound{internal int Id,Global,Image,Colour,Chop,Transparency;internal bool Alternate,Ghost;internal Chimp Chimp;internal Sprite Sprite;internal string Action,CacheKey,AppearanceKey;internal int Phase,Facing;}
  private static Paint original;private static Hook hook;private static UnitsBridge bridge;private static ArtBank bank;private static ManualLogSource log;private static string root;private static object engineLock;private static bool failed,ready,painting;private static double scanned=-1;
  private static readonly Dictionary<SpriteRenderer,Bound> bound=new Dictionary<SpriteRenderer,Bound>();
  private static readonly Func<HashSet<string>> collectActiveActions =
      () => new HashSet<string>(bound.Values.Select(binding => binding.Action));
  private static readonly Dictionary<int,ActionClock> clocks=new Dictionary<int,ActionClock>();
  private static readonly ClockRetention clockRetention=new ClockRetention();
  private static readonly DiagnosticHistory messages=new DiagnosticHistory(true);private static readonly HashSet<string> observed=new HashSet<string>();private static long paints,matches,lost;
  private static FrameCache cache;private static Enrollment enrollment;private static long fullFrames,heldFrames,fallbackFrames;private static int pumpFrame=-1;private static double counterAt=-1;
  private static ArtBank.RootSelection selectedArt;
  internal static void Begin(ManualLogSource logger,string folder,ArtBank.RootSelection selectedRoot=null)
  {
   log=logger;selectedArt=selectedRoot??new ArtBank.RootSelection(Path.Combine(folder,"art"),false);root=selectedArt.Root;
   try{bridge=new UnitsBridge(File.ReadAllText(Path.Combine(root,"units.sha256")).Trim());var gate=typeof(EngineInterface).GetField("threadLock",BindingFlags.Static|BindingFlags.NonPublic);if(gate==null||gate.FieldType!=typeof(object))throw new MissingFieldException("EngineInterface.threadLock:System.Object");engineLock=gate.GetValue(null)??throw new MissingFieldException("EngineInterface.threadLock value");enrollment=new Enrollment(bridge,engineLock,log);enrollment.Install();cache=new FrameCache(Path.Combine(folder,"variants"));Driver.StartDriver();log.LogInfo("[CAT_TEST] loaded version=0.2.0 dependency-contract=accepted; assets/enrollment/draw remain separate");}
   catch(Exception e){failed=true;enrollment?.Dispose();cache?.Dispose();log.LogError("[CAT_TEST] startup refused; existing Cataphracts retained: "+e);}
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
     bank=new ArtBank(root,null,selectedArt.IsDds);var method=typeof(SpriteMapping).GetMethod("SetBodySprite",BindingFlags.Public|BindingFlags.Static,null,new[]{typeof(SpriteRenderer),typeof(int),typeof(int),typeof(int),typeof(bool),typeof(int),typeof(int)},null);
     foreach(string action in new[]{"mace_rest","lance_rest"})for(int face=0;face<8;face++)bank.Get(action,face);
     if(method==null)throw new MissingMethodException("SpriteMapping.SetBodySprite");hook=new Hook(method,(Paint)AfterPaint);original=hook.GenerateTrampoline<Paint>();ready=true;Camera.onPreCull+=BeforeCamera;Camera.onPostRender+=AfterCamera;
     log.LogInfo("[BZSTAT] writer-registry writer=CataphractTest category=per-unit-art identity=exact-saved-Units-global stock=excluded nativeWrites=none");
     log.LogInfo("[BZSTAT] profile writer=CataphractTest appearance=saved-six-coats/23-shields/two-styles/two-finishes/two-weapons actions=17 source-motion=unchanged clock=simulation/40");
     log.LogInfo("[CAT_TEST] art-route-ready; complete asset draws/native verification/author full-pool acceptance remain separate");
    }
    enrollment.Drain();if(pumpFrame!=Time.frameCount){pumpFrame=Time.frameCount;cache.Pump(new HashSet<string>(bound.Values.Where(v=>v.CacheKey!=null).Select(v=>v.CacheKey)));}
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
     if(b.Ghost){if(!bridge.Ghost(r)){Restore(r,b);bound.Remove(r);}continue;}
     if(!bridge.Bound(r,out int id,out int global,out Chimp c)||id!=b.Id||global!=b.Global){if(ReferenceEquals(r.sprite,b.Sprite))Restore(r,b);bound.Remove(r);continue;}
     if(!ReferenceEquals(r.sprite,b.Sprite)&&!Existing(r.sprite))continue;
     bool first=ReferenceEquals(r,c.sprRenderer);if((first?c.file1:c.file2)!=44){bound.Remove(r);continue;}
     DrawFrame(r,44,first?c.image1:c.image2,first?c.colour1:c.colour2,first&&c.altFrame1Set,c.chopFeet,c.transparency);
    }
    clockRetention.Begin();foreach(var b in bound.Values)if(!b.Ghost)clockRetention.Keep(b.Global);clockRetention.Prune(clocks);
    bank.TrimIfOverBudget(collectActiveActions);
    if(counterAt<0||Time.realtimeSinceStartup-counterAt>=10){counterAt=Time.realtimeSinceStartup;Counters();}
   }
   catch(Exception e){Fail(e);}
  }
  private static void BeforeCamera(Camera c){if(ready&&!failed)Tick();}
  private static void AfterCamera(Camera camera)
  {
   if(!ready||failed)return;
   foreach(var pair in bound)
   {
    var r=pair.Key;var b=pair.Value;if(r==null||b.Ghost)continue;bool match=ReferenceEquals(r.sprite,b.Sprite);if(match)matches++;else lost++;
    if(!r.isVisible||observed.Count>=64)continue;
    string key=b.Global+":"+b.Action+":"+match+":"+(b.CacheKey!=null);if(!observed.Add(key))continue;
    log.LogInfo("[BZSTAT] readback writer=CataphractTest unit="+b.Id+" global="+b.Global+" bank="+b.Action+" phase="+b.Phase+" facing="+b.Facing+" nativeImage="+b.Image);
    log.LogInfo("[BZSTAT] observed-outcome writer=CataphractTest global="+b.Global+" observation=post-camera-assignment match="+match+" composed="+(b.CacheKey!=null)+" appearance="+b.AppearanceKey+" pixelAppearance=author-QA");
   }
   if(messages.Counters())log.LogInfo("[BZSTAT] counters writer=CataphractTest paints="+paints+" assignedMatches="+matches+" assignedLost="+lost+" sampleCap=64; unsampled/offscreen=unknown");
  }
  private static void AfterPaint(SpriteRenderer r,int file,int image,int colour,bool alternate,int chop,int transparency)
  {
   original(r,file,image,colour,alternate,chop,transparency);if(failed||r==null)return;
   if(file!=44){bound.Remove(r);return;}if(!Existing(r.sprite)){bound.Remove(r);return;}
   try{DrawFrame(r,file,image,colour,alternate,chop,transparency);}catch(Exception e){Fail(e);}
  }
  private static void DrawFrame(SpriteRenderer r,int file,int image,int colour,bool alternate,int chop,int transparency)
  {
   bool ghost=bridge.Ghost(r);int id=0,global=0,owner=colour;Chimp c=null;Draw draw;Appearance look=Appearance.FirstTest(Weapon.Mace);bool have=ghost;
   if(ghost)draw=new Draw("mace_rest",0,(image-1)&7);
   else
   {
    if(!bridge.Bound(r,out id,out global,out c)||!Read(id,global,out owner,out bool selected,out int tick)){bound.Remove(r);return;}
    if(!clocks.TryGetValue(global,out var clock))clocks.Add(global,clock=new ActionClock());
    have=enrollment.TryGet(global,out look);int weapon=have&&look.Weapon!=Weapon.Native?(int)look.Weapon:bridge.Weapon(global,image-1);
    var choice=clock.Select(image-1,alternate,tick,weapon,global,selected,bridge.Cheer);if(!choice.HasValue){bound.Remove(r);return;}draw=choice.Value;
   }
   int slot=draw.Phase*8+draw.Facing;
   int remapped=owner>=0&&owner<=8?SpriteMapping.remapColours[owner]:owner;spriteLoader.instance.GetGMMaterial((Enums.GM)44,remapped,chop,out Color tint,transparency);
   string cacheKey=null,appearanceKey=null;
   if(have)
   {
    var request=new FrameCache.Request(draw.Action,slot,look,remapped);appearanceKey=(int)look.Coat+"/"+(int)look.Armor+"/"+(int)look.Finish+"/"+look.Shield+"/"+request.Palette;
    if(cache.Get(request,out var frame)){r.sprite=frame.Sprite;r.sharedMaterial=frame.Materials[chop>0?Math.Min(6,chop/4):0];cacheKey=request.Key;fullFrames++;}
    else if(bound.TryGetValue(r,out var previous)&&previous.Global==global&&previous.CacheKey!=null&&previous.AppearanceKey==appearanceKey&&cache.TryCached(previous.CacheKey,out var retained))
    {r.sprite=retained.Sprite;r.sharedMaterial=retained.Materials[chop>0?Math.Min(6,chop/4):0];cacheKey=previous.CacheKey;draw=new Draw(previous.Action,previous.Phase,previous.Facing);heldFrames++;}
   }
   if(cacheKey==null)
   {var track=bank.Get(draw.Action,slot);var row=track.Rows[slot];r.sprite=track.Sprites[slot];r.sharedMaterial=track.Materials[row.Page][chop>0?Math.Min(6,chop/4):0];fallbackFrames++;}
   r.color=tint;
   bound[r]=new Bound{Id=id,Global=global,Chimp=c,Image=image,Colour=colour,Alternate=alternate,Chop=chop,Transparency=transparency,Ghost=ghost,Sprite=r.sprite,Action=draw.Action,Phase=draw.Phase,Facing=draw.Facing,CacheKey=cacheKey,AppearanceKey=appearanceKey};paints++;
   if(!ghost&&messages.Sight(global)&&messages.Count<128)log.LogInfo("[BZSTAT] first-sight writer=CataphractTest unit="+id+" global="+global+" owner="+owner+" bank="+draw.Action+" nativeImage="+image);
   if(messages.Action(draw.Action))log.LogInfo("[CAT_TEST] first-action="+draw.Action+" global="+global);
   if(cacheKey!=null&&messages.Full(global)&&messages.Count<256)log.LogInfo("[BZSTAT] effective-profile writer=CataphractVariants global="+global+" palette="+remapped+" appearance="+appearanceKey+" bank="+draw.Action+" slot="+(draw.Phase*8+draw.Facing)+" composed=true source-motion=unchanged");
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
  {Release(e,true);}
  private static void Release(Exception e,bool fault)
  {
   failed=true;if(fault)log.LogError("[CAT_TEST] presentation disabled; restoring existing Cataphracts: "+e);else log.LogInfo("[CAT_TEST] shutdown; restoring current native sprites before releasing owned resources.");
   bool restored=true;foreach(var pair in bound.ToArray())if(pair.Key!=null&&ReferenceEquals(pair.Key.sprite,pair.Value.Sprite))try{Restore(pair.Key,pair.Value);}catch(Exception restore){restored=false;log.LogError("[CAT_TEST] restoration failed; resources retained: "+restore.Message);}
   bound.Clear();clocks.Clear();Camera.onPreCull-=BeforeCamera;Camera.onPostRender-=AfterCamera;
   try{hook?.Dispose();hook=null;cache?.StopWorkers();if(restored){cache?.Dispose();cache=null;bank?.Dispose();bank=null;}}catch(Exception cleanup){log.LogError("[CAT_TEST] cleanup retained resources: "+cleanup.Message);}
  }
  private static void Counters(){log?.LogInfo("[BZSTAT] counters writer=CataphractVariants fullFrames="+fullFrames+" heldFrames="+heldFrames+" firstTestFallbackFrames="+fallbackFrames+" matches="+matches+" lost="+lost+" "+enrollment?.Counters()+" "+cache?.Counters()+" "+bank?.DdsCounters());}
  internal static void Stop()
  {
   Counters();if(!failed)Release(null,false);
   enrollment?.Dispose();enrollment=null;
  }
 }
}
