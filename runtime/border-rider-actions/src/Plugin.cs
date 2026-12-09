using BepInEx;
using BepInEx.Logging;
using MonoMod.RuntimeDetour;
using SHCDESE.API;
using SHCDESE.Interop;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEngine;
namespace ByzantineBorderRiderActions
{
 [BepInPlugin("ByzantineBorderRiderActions","Border Rider approved action bank","0.1.3")]
 [BepInDependency("000shcdese")]
 [BepInDependency("ByzantinePreview")]
 [BepInDependency("ByzantineUnits",BepInDependency.DependencyFlags.SoftDependency)]
 public sealed class Plugin:BaseUnityPlugin
 {
  private void Awake(){Runtime.Begin(Logger,Path.GetDirectoryName(typeof(Plugin).Assembly.Location));}
 }
 public sealed class Driver:MonoBehaviour
 {
  internal static void Run(){var host=new GameObject("BorderRiderActions.Driver"){hideFlags=HideFlags.HideAndDontSave};DontDestroyOnLoad(host);host.AddComponent<Driver>();}
  private void LateUpdate()=>Runtime.Tick();
  private void OnDestroy()=>Runtime.Shutdown();
 }
 internal static class Runtime
 {
  private delegate void Paint(SpriteRenderer renderer,int file,int image,int colour,bool alternate,int chop,int transparency);
  private static Paint original;private static Hook hook;private static ArtBank bank;private static PreviewBridge bridge;
  private static VariantRuntime variants;
  private static ManualLogSource log;private static string root;private static object engineLock;private static bool failed,ready,pairDirty;private static double scanned=-1;
  private static readonly HashSet<string> messages=new HashSet<string>();
  private static readonly HashSet<int> seenUnits=new HashSet<int>();
  private static readonly HashSet<string> cameraSamples=new HashSet<string>();
  private static long cameraPasses,cameraMatches,cameraLost;
  private static int appearanceEpoch=-1;
  private const double LiftSeconds=76.0/30;
  private sealed class Clock{internal int Kind=-1,NativePhase=-1,ShotPhase=-1,LastTick=-1;internal double Idle,Changed,ShotChanged;internal bool Lift,SelectionSeen,Selected;}
  private sealed class Bound{internal int Id,Global,File,Image,Colour,Chop,Transparency,Phase,Facing,SeatPhase,Coat,Shield;internal bool Alternate,Ghost;internal Chimp Chimp;internal string Action,CacheKey;internal Sprite Sprite;}
  private static readonly Dictionary<int,Clock> clocks=new Dictionary<int,Clock>();
  private static readonly Dictionary<SpriteRenderer,Bound> bound=new Dictionary<SpriteRenderer,Bound>();
  internal static void Begin(ManualLogSource logger,string directory)
  {
   log=logger;root=Path.Combine(directory,"art");
   bool ownsDriver=false;
   try{
    engineLock=typeof(EngineInterface).GetField("threadLock",BindingFlags.NonPublic|BindingFlags.Static)?.GetValue(null)??throw new MissingFieldException("EngineInterface.threadLock");
    // Archive callbacks must exist before a map can load, independently of
    // shader/texture readiness. SE does not replay loads on late registration.
    variants=new VariantRuntime(null,engineLock,log);Driver.Run();ownsDriver=true;
    bridge=new PreviewBridge(File.ReadAllText(Path.Combine(root,"preview.sha256")).Trim());variants.BindBridge(bridge);}
   catch(Exception e){failed=true;if(!ownsDriver)try{variants?.Dispose();variants=null;}catch(Exception cleanup){log.LogError("[BR_R138] startup appearance cleanup refused: "+cleanup.Message);}log.LogError("[BR_R138] startup refused; existing Border Rider kept; appearance-save-owner="+(ownsDriver?"retained":"unavailable")+": "+e);}
  }
  internal static void Tick()
  {
   if(failed)return;
   try
   {
    if(!ready)
    {
     if(spriteLoader.instance==null || !spriteLoader.instance.spritesLoaded || Shader.Find("Unlit/TeamColour")==null){if(messages.Add("waiting"))log.LogInfo("[BR_R138] driver alive; waiting for native sprites/shader");return;}
     AssetContract.VerifyLayerContract(root);bank=new ArtBank(root);
     MethodInfo method=typeof(SpriteMapping).GetMethod("SetBodySprite",BindingFlags.Public|BindingFlags.Static,null,new[]{typeof(SpriteRenderer),typeof(int),typeof(int),typeof(int),typeof(bool),typeof(int),typeof(int)},null);
     hook=new Hook(method,(Paint)AfterPaint);original=hook.GenerateTrampoline<Paint>();ready=true;
     Camera.onPreCull+=BeforeCamera;Camera.onPostRender+=AfterCamera;
     log.LogInfo("[BZSTAT] writer-registry writer=BorderRiderActions category=per-unit-art identity=saved-Preview-global stock=excluded nativeWrites=none");
     log.LogInfo("[BZSTAT] profile writer=BorderRiderActions clock=public-map-ticks/40 shot-gait=independent layers=paired owner=actual-player");
     log.LogInfo("[BR_R138] art-route-ready version=0.1.3 actions=29 horse-aim=64 standing+moving exact saved identity; coats=6 shields=7 saved=choices+independent-pools; no native writes; complete current assets and author QA are separate gates");
    }
    SyncWorldEpoch();variants.Sync();
    if(Time.realtimeSinceStartup-scanned>=1 || scanned<0)
    {
     scanned=Time.realtimeSinceStartup;
     foreach(var renderer in bridge.Renderers())
     {
      if(renderer==null || bound.ContainsKey(renderer) || renderer.sprite==null || !renderer.sprite.name.StartsWith("ByzantinePreview_body_horse_archer",StringComparison.Ordinal) ||
       !bridge.Bound(renderer,out _,out _,out Chimp chimp))continue;
      bool lower=ReferenceEquals(renderer,chimp.sprRenderer);int file=lower?chimp.file1:chimp.file2;
      if(file==199 || file==194)SpriteMapping.SetBodySprite(renderer,file,lower?chimp.image1:chimp.image2,lower?chimp.colour1:chimp.colour2,lower&&chimp.altFrame1Set,chimp.chopFeet,chimp.transparency);
     }
    }
    foreach(var pair in bound.ToArray())
    {
     SpriteRenderer renderer=pair.Key;Bound b=pair.Value;
     if(b.Ghost)
     {if(renderer==null || !bridge.Ghost(renderer)){if(renderer!=null&&ReferenceEquals(renderer.sprite,b.Sprite))Restore(renderer,b);bound.Remove(renderer);continue;}if(ReferenceEquals(renderer.sprite,b.Sprite))SpriteMapping.SetBodySprite(renderer,b.File,b.Image,b.Colour,b.Alternate,b.Chop,b.Transparency);continue;}
     if(renderer==null || !bridge.Bound(renderer,out int id,out int global,out Chimp chimp) || id!=b.Id || global!=b.Global)
     {if(renderer!=null && ReferenceEquals(renderer.sprite,b.Sprite))Restore(renderer,b);bound.Remove(renderer);continue;}
     int file=ReferenceEquals(renderer,chimp.sprRenderer)?chimp.file1:chimp.file2;
     if(file!=199 && file!=194){bound.Remove(renderer);continue;}
     // Never replay an obsolete request after pooling or a third-party repaint.
     if(!ReferenceEquals(renderer.sprite,b.Sprite)&&!IsPreviewFrame(renderer.sprite))continue;
     int image=file==199?chimp.image1:chimp.image2,colour=file==199?chimp.colour1:chimp.colour2;
     SpriteMapping.SetBodySprite(renderer,file,image,colour,file==199&&chimp.altFrame1Set,chimp.chopFeet,chimp.transparency);
    }
    var alive=new HashSet<int>(bound.Values.Select(b=>b.Global));
    foreach(int global in clocks.Keys.Where(g=>!alive.Contains(g)).ToArray())clocks.Remove(global);
    bank.Trim(new HashSet<string>(bound.Values.Select(b=>b.CacheKey)),new HashSet<Sprite>(bound.Values.Select(b=>b.Sprite)));
    pairDirty=false;
   }
   catch(Exception e){Fail(e);}
  }
  private static bool IsPreviewFrame(Sprite sprite)=>sprite!=null&&sprite.name.StartsWith("ByzantinePreview_body_horse_archer",StringComparison.Ordinal);
  private static void SyncWorldEpoch()
  {
   int epoch=variants.Epoch;if(epoch==appearanceEpoch)return;
   // Save callbacks publish only a scalar epoch. Presentation state changes on
   // Unity's paint/update path, including synchronous reloads with reused IDs
   // and equal/higher ticks where a missing-bindings observation never occurs.
   clocks.Clear();appearanceEpoch=epoch;
  }
  private static void BeforeCamera(Camera camera)
  {
   // Only repair paints that arrived after LateUpdate (or bypassed our hook).
   // Quiet additional cameras must not double all per-unit repaint work.
   if(pairDirty||bound.Any(p=>p.Key!=null&&IsPreviewFrame(p.Key.sprite)))Tick();
  }
  private static void AfterCamera(Camera camera)
  {
   if(failed||!ready)return;cameraPasses++;
   foreach(var pair in bound)
   {
    SpriteRenderer renderer=pair.Key;Bound b=pair.Value;if(renderer==null||b.Ghost)continue;
    bool match=ReferenceEquals(renderer.sprite,b.Sprite);if(match)cameraMatches++;else cameraLost++;
    if(!renderer.isVisible)continue; // Offscreen assignment is not a successful draw observation.
    string key=b.Global+":"+b.Action+":"+b.File+":"+match;
    if(cameraSamples.Count>=64||!cameraSamples.Add(key))continue;
    log.LogInfo("[BZSTAT] readback writer=BorderRiderActions unit="+b.Id+" global="+b.Global+" bank="+b.Action+" layer="+b.File+" phase="+b.Phase+" facing="+b.Facing+" seat="+b.SeatPhase+" nativeImage="+b.Image+" coat="+VariantCatalog.Coats[b.Coat]+" shield="+VariantCatalog.Shields[b.Shield]);
    log.LogInfo("[BZSTAT] observed-outcome writer=BorderRiderActions global="+b.Global+" observation=post-camera-assignment match="+match+" rendererVisible="+renderer.isVisible+" pixelAppearance=author-QA");
   }
   if(messages.Add("camera-counters"))log.LogInfo("[BZSTAT] counters writer=BorderRiderActions cameraPasses="+cameraPasses+" assignedMatches="+cameraMatches+" assignedLost="+cameraLost+" sampleCap=64; offscreen and unsampled are unknown");
  }
  private static void AfterPaint(SpriteRenderer renderer,int file,int image,int colour,bool alternate,int chop,int transparency)
  {
   original(renderer,file,image,colour,alternate,chop,transparency);
   pairDirty=true;
   if(failed || renderer==null)return;
   if(file!=199 && file!=194){bound.Remove(renderer);return;}
   try
   {
    SyncWorldEpoch();
    bool ghost=bridge.Ghost(renderer);
    if(!ghost && !bridge.Bound(renderer,out _,out _,out _)){bound.Remove(renderer);return;}
    // The existing Preview owns the prerequisite identity/ghost result. Do not
    // cover a sprite another plugin painted after it in the inner chain.
    if(!IsPreviewFrame(renderer.sprite)){bound.Remove(renderer);return;}
    int id=0,global=0,owner=colour,aimBand=0;bool selected=false;Chimp c=null;Draw draw;int lowerPhase=0;
    if(ghost)draw=new Draw("spear_relaxed",0,(image-1)&7);
    else
    {
     if(!bridge.Bound(renderer,out id,out global,out c) || !Read(id,global,out owner,out selected,out aimBand,out int mapTick)){bound.Remove(renderer);return;}
     int horseSlot=(file==199?image:c.image1)-1,riderSlot=(file==194?image:c.image2)-1;
     bool alt=file==199?alternate:c.altFrame1Set;
     if(!clocks.TryGetValue(global,out Clock clock))clocks.Add(global,clock=new Clock());
     int kind=horseSlot<128?1:horseSlot<272?2:horseSlot>=1200?3:4;
     // All presentation clocks follow simulation time: pause, speed changes,
     // load and wall-clock delays must not advance one layer independently.
     double now=mapTick/40.0;
     if(mapTick<clock.LastTick){clock.Kind=-1;clock.NativePhase=clock.ShotPhase=-1;clock.Idle=now;clock.Lift=false;clock.SelectionSeen=false;}
     clock.LastTick=mapTick;
     bool selectionChanged=clock.SelectionSeen&&selected!=clock.Selected;
     if(kind==3&&(kind!=clock.Kind||selectionChanged))
     {
      clock.Idle=now;
      clock.Lift=!selected&&(clock.Kind==1||clock.Kind==2||clock.Kind==3&&selectionChanged);
     }
     clock.Kind=kind;clock.SelectionSeen=true;clock.Selected=selected;
     int phase=horseSlot/8;if(phase!=clock.NativePhase){clock.NativePhase=phase;clock.Changed=now;}
     int shotPhase=riderSlot>=272&&riderSlot<=527?(riderSlot-272)/8+1:-1;
     if(shotPhase!=clock.ShotPhase){clock.ShotPhase=shotPhase;clock.ShotChanged=now;}
     double phaseSeconds=horseSlot>=560&&horseSlot<=943?.075:.1;
     double idleElapsed=Math.Max(0,now-clock.Idle-(clock.Lift&&!selected?LiftSeconds:0));
     if(!ActionRouter.Try(file,horseSlot,riderSlot,alt,selected,idleElapsed,aimBand,out draw,(now-clock.Changed)/phaseSeconds)){bound.Remove(renderer);return;}
     if(draw.Action.StartsWith("moving_aim_",StringComparison.Ordinal)||draw.Action.StartsWith("standing_aim_",StringComparison.Ordinal))
     {
      int samples=bank.Phases(draw.Action);double shotSeconds=shotPhase==21?.1:shotPhase==22||shotPhase==32?.2:.05;
      double fraction=file==194?(now-clock.ShotChanged)/shotSeconds:(now-clock.Changed)/.1;
      ActionRouter.Try(file,horseSlot,riderSlot,alt,selected,idleElapsed,aimBand,out draw,fraction,samples);
      ActionRouter.Try(199,horseSlot,riderSlot,alt,selected,idleElapsed,aimBand,out Draw lower,(now-clock.Changed)/.1,samples);
      lowerPhase=lower.Phase;
     }
     if(kind==3 && !selected && clock.Lift && now-clock.Idle<LiftSeconds)
      draw=new Draw("spear_lift",Math.Min(76,(int)Math.Floor((now-clock.Idle)*30)),draw.Facing);
     if(kind==3 && bridge.Cheer(Time.realtimeSinceStartup,out double cheerSeconds))draw=new Draw("cheer",Math.Min(47,(int)Math.Floor(cheerSeconds*12)),draw.Facing);
    }
    Appearance appearance=default;
    if(!ghost&&!variants.TryAppearance(id,global,out appearance)){bound.Remove(renderer);return;}
    int layer=file==199?0:1;ArtBank.Loaded loaded=bank.Get(draw.Action,layer,appearance);
    Row row=loaded.Track.Rows[layer][draw.Slot];Sprite s=bank.Sprite(loaded,layer,draw.Slot,lowerPhase);
    // The native horse palette is coat colour, not team colour. Both private
    // layers instead receive the rider palette for the actual owner and its
    // native remapping/transparency. No blanket tint changes horse coat pixels.
    int remapped=owner>=0&&owner<=8?SpriteMapping.remapColours[owner]:owner;
    spriteLoader.instance.GetGMMaterial((Enums.GM)194,remapped,chop,out Color tint,transparency);
    renderer.sprite=s;renderer.sharedMaterial=loaded.Materials[layer][row.Page][chop>0?Math.Min(6,chop/4):0];renderer.color=tint;
    bound[renderer]=new Bound{Id=id,Global=global,Chimp=c,File=file,Image=image,Colour=colour,Alternate=alternate,Ghost=ghost,Chop=chop,Transparency=transparency,Action=draw.Action,CacheKey=loaded.Key,Coat=appearance.Coat,Shield=appearance.Shield,Sprite=s,Phase=draw.Phase,Facing=draw.Facing,SeatPhase=lowerPhase};
    if(!ghost&&seenUnits.Count<64&&seenUnits.Add(global))log.LogInfo("[BZSTAT] first-sight writer=BorderRiderActions unit="+id+" global="+global+" owner="+owner+" nativeLower="+c.image1+" nativeUpper="+c.image2+" bank="+draw.Action+" coat="+VariantCatalog.Coats[appearance.Coat]+" shield="+VariantCatalog.Shields[appearance.Shield]);
    if(messages.Add(draw.Action))log.LogInfo("[BR_R138] first-action="+draw.Action+" global="+global+" owner="+owner);
   }
   catch(Exception e){if(messages.Add("paint:"+e.GetType().Name))log.LogError("[BR_R138] frame refused; existing Preview frame kept: "+e);}
  }
  private static unsafe bool Read(int id,int global,out int owner,out bool selected,out int aimBand,out int mapTick)
  {
   owner=0;selected=false;aimBand=mapTick=0;lock(engineLock)
   {
    if(!GameUnitManagerAPI.Instance.TryGetUnitById(id,out GameUnit* unit) || unit==null || unit->r_GlobalId!=(uint)global || (int)unit->r_UnitChimp!=74)return false;
    owner=unit->r_ControllableForPlayerId;selected=unit->r_UnitSelected!=0;if(owner<0||owner>8)return false;
    mapTick=GameTimeManagerAPI.Instance.GetElapsedMapTicks();
    int targetId=unit->r_AttackingUnitId;
    if(targetId>0 && GameUnitManagerAPI.Instance.TryGetUnitById(targetId,out GameUnit* target) && target!=null)
    {int difference=(int)target->r_HeightElevation-unit->r_HeightElevation;aimBand=difference>=15?1:difference<=-15?-1:0;}
    return true;
   }
  }
  private static void Fail(Exception e)
  {
   failed=true;log.LogError("[BR_R138] art disabled; restoring existing Preview: "+e);
   bool restored=true;
   foreach(var pair in bound.ToArray())if(pair.Key!=null && ReferenceEquals(pair.Key.sprite,pair.Value.Sprite))
   {try{Restore(pair.Key,pair.Value);}catch(Exception restore){restored=false;log.LogError("[BR_R138] restoration refused: "+restore.Message);}}
   bound.Clear();clocks.Clear();
   // A graphics fault must not remove already loaded appearance archive data.
   // The persistent owner's teardown, not texture readiness, owns registration.
   // Retain delegates/assets if unhooking fails, so no renderer references freed textures.
   Camera.onPreCull-=BeforeCamera;Camera.onPostRender-=AfterCamera;
   try{hook?.Dispose();hook=null;original=null;if(restored){bank?.Dispose();bank=null;}}catch(Exception dispose){log.LogError("[BR_R138] cleanup retained assets: "+dispose.Message);}
  }
  internal static void Shutdown()
  {
   if(!failed)Fail(new OperationCanceledException("Persistent Border Rider art owner destroyed."));
   try{variants?.Dispose();variants=null;}catch(Exception error){log?.LogError("[BR_R138] appearance owner teardown refused: "+error.Message);}
  }
  private static void Restore(SpriteRenderer renderer,Bound b)
  {
   Chimp c=bridge.CurrentChimp(renderer);
   bool lower=c!=null&&ReferenceEquals(renderer,c.sprRenderer),upper=c!=null&&ReferenceEquals(renderer,c.sprRenderer2);
   if(lower||upper)
   {
    int file=lower?c.file1:c.file2,image=lower?c.image1:c.image2;
    // An empty pooled layer has no valid native request to replay.
    if(file<=0||image<=0){renderer.sprite=null;renderer.sharedMaterial=null;return;}
    original(renderer,file,image,lower?c.colour1:c.colour2,lower&&c.altFrame1Set,c.chopFeet,c.transparency);
   }
   else original(renderer,b.File,b.Image,b.Colour,b.Alternate,b.Chop,b.Transparency);
  }
 }
}
