using ByzantineBorderRiderActions;
using ByzantinePreview;
using UnityEngine;
using SHCDESE.API;
using SHCDESE.Interop;
using System.Reflection;
using System.Security.Cryptography;
internal static class LifecycleChecks{
 internal static void Run(string folder){
  Directory.CreateDirectory(folder);string assets=Path.Combine(folder,"art");Directory.CreateDirectory(assets);int count=0;
  void Yes(bool pass,string note){if(!pass)throw new Exception("FAIL "+note);count++;}
  var names=new List<(string,int,double)>{("spear_relaxed",64,32.0/3),("spear_attentive",64,32.0/3),("spear_lift",77,76.0/30),("riding",32,.8),("bow_riding",32,4),("medium",40,1),("high",40,1),("low",40,1),("relaxed",64,32.0/3),("selected",64,4),("cheer",48,4),("death",64,145.0/30),("arrow_death",64,145.0/30)};
  for(int i=0;i<8;i++){names.Add(("standing_aim_"+i,64,4));names.Add(("moving_aim_"+i,64,4));}
  byte[] png=Convert.FromBase64String("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVQIHWP4z8DwHwAFgAI/ScLbtAAAAABJRU5ErkJggg==");
  File.WriteAllText(Path.Combine(assets,"catalog.tsv"),string.Join("\n",names.Select(n=>$"{n.Item1}\t{n.Item2}\t{n.Item3.ToString(System.Globalization.CultureInfo.InvariantCulture)}"))+"\n");
  var anchors=new System.Text.StringBuilder();
  foreach(var n in names){foreach(string layer in new[]{"lower","upper"}){string dir=Path.Combine(assets,n.Item1,layer);Directory.CreateDirectory(dir);File.WriteAllBytes(Path.Combine(dir,"page0.png"),png);File.WriteAllBytes(Path.Combine(dir,"page0_m.png"),png);File.WriteAllText(Path.Combine(dir,"frames.tsv"),"slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n"+string.Join("\n",Enumerable.Range(0,n.Item2*8).Select(slot=>$"{slot}\t0\t0\t0\t0\t1\t1\t0.5\t0.5\t64"))+"\n");}if(n.Item1.StartsWith("moving_aim_")||n.Item1.StartsWith("standing_aim_"))for(int phase=0;phase<n.Item2;phase++)for(int f=0;f<8;f++)anchors.AppendLine($"{n.Item1}\t{phase}\t{f}\t{phase}\t{phase}");}
  File.WriteAllText(Path.Combine(assets,"anchors.tsv"),anchors.ToString());
  // Explicitly synthetic art proof boundary, not a claim about these one-pixel
  // test textures. Actual layer content is verified by the native pixel suite.
  string layerContract="schema\tborder-rider-layers-r164/1\ncomplete_actions\t29\nisolation\tcamera-ray-after-evaluation\nupper_pixels_in_lower\t0\nanchor_families\tstanding+moving\ninputs_sha256\t"+new string('a',64)+"\n";
  bool oldBankRejected=false;try{AssetContract.VerifyLayerContract(assets);}catch(FileNotFoundException){oldBankRejected=true;}Yes(oldBankRejected,"production refuses an old atlas bank without corrected layer evidence");
  File.WriteAllText(Path.Combine(assets,"layer-contract.tsv"),layerContract);AssetContract.VerifyLayerContract(assets);
  File.WriteAllText(Path.Combine(assets,"layer-contract.tsv"),layerContract.Replace("upper_pixels_in_lower\t0","upper_pixels_in_lower\t1"));bool leakRejected=false;try{AssetContract.VerifyLayerContract(assets);}catch(InvalidDataException){leakRejected=true;}Yes(leakRejected,"production refuses a layer contract with duplicate upper pixels");
  File.WriteAllText(Path.Combine(assets,"layer-contract.tsv"),layerContract);
  string fakePreview=typeof(Fixture).Assembly.Location;string hash=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(fakePreview))).ToLowerInvariant();File.WriteAllText(Path.Combine(assets,"preview.sha256"),hash);
  void Hashes()=>File.WriteAllText(Path.Combine(assets,"sha256.tsv"),string.Join("\n",Directory.GetFiles(assets,"*",SearchOption.AllDirectories).Where(p=>!p.EndsWith("sha256.tsv")).Select(p=>$"{Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))).ToLowerInvariant()}\t{Path.GetRelativePath(assets,p).Replace('\\','/')}"))+"\n");
  Hashes();bool noVariants=false;try{new ArtBank(assets);}catch(FileNotFoundException e){noVariants=e.FileName.EndsWith("variant-contract.tsv");}Yes(noVariants,"hash-valid complete base-only package cannot activate the variant runtime");
  VariantFixture.Populate(assets);
  File.WriteAllText(Path.Combine(assets,"sha256.tsv"),string.Join("\n",Directory.GetFiles(assets,"*",SearchOption.AllDirectories).Where(p=>!p.EndsWith("sha256.tsv")).Select(p=>$"{Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))).ToLowerInvariant()}\t{Path.GetRelativePath(assets,p).Replace('\\','/')}"))+"\n");
  var log=new BepInEx.Logging.ManualLogSource();Fixture.Init();spriteLoader.instance=null;
  // Match production's assembly-adjacent art layout, then call the real Awake
  // and the actual persistent driver's LateUpdate, not controller-only entry.
  string adjacent=Path.Combine(Path.GetDirectoryName(typeof(Plugin).Assembly.Location),"art");Directory.CreateDirectory(adjacent);
  foreach(string src in Directory.GetFiles(assets,"*",SearchOption.AllDirectories)){string dest=Path.Combine(adjacent,Path.GetRelativePath(assets,src));Directory.CreateDirectory(Path.GetDirectoryName(dest));File.Copy(src,dest,true);}
  var shell=new Plugin{Logger=log};typeof(Plugin).GetMethod("Awake",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(shell,null);
  Driver driver=GameObject.Components.OfType<Driver>().Single();Yes(UnityEngine.Object.PersistentObjects.Any(o=>o.name=="BorderRiderActions.Driver"),"actual Awake creates a persistent driver host");UnityEngine.Object.Destroy(shell);
  void Step()=>typeof(Driver).GetMethod("LateUpdate",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(driver,null);
  Step();Yes(shell.Destroyed&&!driver.Destroyed&&MonoMod.RuntimeDetour.Hook.Current==null,"destroyed plugin shell does not remove the waiting persistent driver");
  bool mismatch=false;try{new PreviewBridge(new string('0',64));}catch(InvalidDataException){mismatch=true;}Yes(mismatch,"production bridge refuses a changed dependency hash");
  spriteLoader.instance=new(){spritesLoaded=true};Step();Yes(MonoMod.RuntimeDetour.Hook.Current!=null&&log.Messages.Any(x=>x.Contains("art-route-ready")),"production Begin/driver bank and managed hook activate");
  var c=new Chimp{objectID=1};Fixture.Bind(c);Fixture.Tags.Add(101);GameUnit unit=new(){r_GlobalId=101,r_UnitChimp=(eChimps)74,r_ControllableForPlayerId=1};GameUnitManagerAPI.Instance.Set(1,unit);
  void PaintBoth(){SpriteMapping.SetBodySprite(c.sprRenderer,c.file1,c.image1,7,c.altFrame1Set,c.chopFeet,c.transparency);SpriteMapping.SetBodySprite(c.sprRenderer2,c.file2,c.image2,1,false,c.chopFeet,c.transparency);}
  int before=SpriteMapping.StockCalls;PaintBoth();Yes(SpriteMapping.StockCalls==before+2,"one original forwarding per real paint");Yes(c.sprRenderer.sprite.name.StartsWith("BR_R138_")&&c.sprRenderer2.sprite.name.StartsWith("BR_R138_"),"both assigned private layers");Yes(c.sprRenderer.color.r==.1f&&c.sprRenderer2.color.r==.1f,"horse gets owner, not native coat palette7");
  // A Chimp can be bound and painted by Preview before our late shader hook
  // becomes ready. No new native paint is guaranteed during a long rest idle.
  var late=new Chimp{objectID=3};Fixture.Bind(late);Fixture.Tags.Add(303);GameUnitManagerAPI.Instance.Set(3,new(){r_GlobalId=303,r_UnitChimp=(eChimps)74,r_ControllableForPlayerId=2});
  SpriteMapping.Stock(late.sprRenderer,199,late.image1,7,false,0,0);SpriteMapping.Stock(late.sprRenderer2,194,late.image2,2,false,0,0);
  Yes(late.sprRenderer.sprite.name.StartsWith("ByzantinePreview_body_horse_archer"),"fixture starts with an unobserved old Preview paint");
  Time.realtimeSinceStartup=1.25f;Step();Yes(late.sprRenderer.sprite.name.StartsWith("BR_R138_")&&late.sprRenderer2.sprite.name.StartsWith("BR_R138_"),"discovery replaces both late-bound layers without a native paint");
  Fixture.Tags.Remove(303);Step();Yes(late.sprRenderer.sprite.name=="Stock"&&late.sprRenderer2.sprite.name=="Stock","discovered renderer obeys identity removal and restoration");
  unit.r_ControllableForPlayerId=5;unit.r_UnitSelected=1;GameUnitManagerAPI.Instance.Set(1,unit);Step();Yes(c.sprRenderer.color.r==.5f&&log.Messages.Any(x=>x.Contains("spear_attentive")),"ownership/selection updates via production driver");
  SpriteMapping.Stock(c.sprRenderer,199,c.image1,7,c.altFrame1Set,0,0);
  Time.realtimeSinceStartup+=.025f;Step();
  Yes(c.sprRenderer.sprite.name.StartsWith("BR_R138_")&&c.sprRenderer2.sprite.name.StartsWith("BR_R138_"),"same-identity late Preview repaint cannot leave one fallback layer flickering beside private art");
  int OutputPhase(SpriteRenderer renderer){var map=(System.Collections.IDictionary)typeof(Runtime).GetField("bound",BindingFlags.Static|BindingFlags.NonPublic).GetValue(null);object b=map[renderer];return (int)b.GetType().GetField("Phase",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(b);}
  int ticks=100;GameTimeManagerAPI.Ticks=()=>ticks;c.image1=948;c.image2=292;PaintBoth();int h0=OutputPhase(c.sprRenderer),r0=OutputPhase(c.sprRenderer2);
  ticks++;Step();Yes(OutputPhase(c.sprRenderer)==h0&&OutputPhase(c.sprRenderer2)>r0,"native rider half-key progresses while independent standing horse phase stays fixed");
  byte[] archive=ModSaveDataAPI.Instance.Capture(VariantRuntime.SaveKey);
  ModSaveDataAPI.Instance.Unload();ModSaveDataAPI.Instance.Restore(VariantRuntime.SaveKey,archive);
  ticks=6000;PaintBoth();
  Yes(OutputPhase(c.sprRenderer)==h0&&OutputPhase(c.sprRenderer2)==r0,"synchronous reload with reused identity, unchanged native shot key and higher map tick resets both presentation clocks before painting");
  int hp=OutputPhase(c.sprRenderer),rp=OutputPhase(c.sprRenderer2);Time.realtimeSinceStartup+=100;Step();Yes(OutputPhase(c.sprRenderer)==hp&&OutputPhase(c.sprRenderer2)==rp,"paused simulation holds both shooting layers despite a long wall-clock delay");
  c.image1=276;c.image2=436;PaintBoth();rp=OutputPhase(c.sprRenderer2);c.image1+=8;ticks++;PaintBoth();Yes(OutputPhase(c.sprRenderer2)==rp,"horse gait changes never reset or advance a held aiming rider");
  SpriteMapping.Stock(c.sprRenderer2,194,c.image2,1,false,0,0);Camera.Cull();Camera.Rendered();
  Yes(c.sprRenderer2.sprite.name.StartsWith("BR_R138_")&&log.Messages.Any(x=>x.Contains("observation=post-camera-assignment match=True")),"actual registered pre-cull callback repairs late repaint and bounded post-render readback observes assigned pair");
  Yes(log.Messages.Count(x=>x.Contains("observed-outcome"))<=64,"camera observation is bounded; assignment is not asserted to prove pixels");
  before=SpriteMapping.StockCalls;Camera.Cull();Camera.Cull();Yes(SpriteMapping.StockCalls==before,"quiet additional cameras do not repaint every private unit again");
  GameTimeManagerAPI.Ticks=()=> (int)Math.Round(Time.realtimeSinceStartup*40);
  c.image1=276;c.image2=274;Time.realtimeSinceStartup=2;PaintBoth();Yes(log.Messages.Any(x=>x.Contains("moving_aim_2")),"two independent horse/aim directions reach production bank");
  c.image1=132;c.image2=132;PaintBoth();Time.realtimeSinceStartup+=.15f;Step();Yes(log.Messages.Any(x=>x.Contains("first-action=medium")),"melee action entry");
  c.image1=c.image2=1204;PaintBoth();Yes(log.Messages.Any(x=>x.Contains("first-action=spear_lift"))==false,"selected does not force rest lift");unit.r_UnitSelected=0;GameUnitManagerAPI.Instance.Set(1,unit);PaintBoth();Yes(log.Messages.Any(x=>x.Contains("first-action=spear_lift")),"return from melee presents approved spear lift");
  Time.realtimeSinceStartup+=2.54f;Step();Yes(c.sprRenderer.sprite.name=="BR_R138_3"&&c.sprRenderer2.sprite.name=="BR_R138_3","spear lift joins the first relaxed frame without skipping into the idle loop");
  unit.r_UnitSelected=1;GameUnitManagerAPI.Instance.Set(1,unit);PaintBoth();Yes(c.sprRenderer.sprite.name=="BR_R138_3","selected idle starts attentive clock at frame0");
  Time.realtimeSinceStartup+=3;Step();unit.r_UnitSelected=0;GameUnitManagerAPI.Instance.Set(1,unit);PaintBoth();
  var bindings=(System.Collections.IDictionary)typeof(Runtime).GetField("bound",BindingFlags.Static|BindingFlags.NonPublic).GetValue(null);
  object tracked=bindings[c.sprRenderer];Yes((string)tracked.GetType().GetField("Action",BindingFlags.Instance|BindingFlags.NonPublic).GetValue(tracked)=="spear_lift","late deselection starts the approved upright lift instead of an instant pose jump");
  Fixture.StartCheer();PaintBoth();Yes(log.Messages.Any(x=>x.Contains("first-action=cheer")),"existing developer button starts cheer");
  c.image1=c.image2=748;PaintBoth();Yes(c.sprRenderer.sprite.name=="BR_R138_507","ordinary final corpse exact phase63/facing3");c.image1=c.image2=940;PaintBoth();Yes(log.Messages.Any(x=>x.Contains("first-action=arrow_death")),"arrow death assigned");
  Fixture.Tags.Clear();c.file1=40;c.file2=18;c.image1=64;c.image2=8;Step();Yes(c.sprRenderer.sprite.name=="Stock"&&c.sprRenderer2.sprite.name=="Stock","map/load identity reset restores stock without a new native paint");
  Yes(SpriteMapping.LastRequest[c.sprRenderer]==(40,64)&&SpriteMapping.LastRequest[c.sprRenderer2]==(18,8),"pooled renderer restoration forwards its current native request, not the previous rider request");
  c.file1=199;c.file2=194;c.image1=c.image2=940;Fixture.Tags.Add(101);PaintBoth();Yes(c.sprRenderer.sprite.name.StartsWith("BR_R138_"),"loaded exact identity reacquired");
  Fixture.Tags.Clear();c.file1=c.file2=c.image1=c.image2=0;before=SpriteMapping.StockCalls;Step();Yes(c.sprRenderer.sprite==null&&c.sprRenderer2.sprite==null&&SpriteMapping.StockCalls==before,"empty pooled layers clear private art without issuing an invalid native image0 request");
  c.file1=199;c.file2=194;c.image1=c.image2=940;Fixture.Tags.Add(101);PaintBoth();
  unit.r_GlobalId=202;GameUnitManagerAPI.Instance.Set(1,unit);PaintBoth();Yes(c.sprRenderer.sprite.name=="Stock","recycled unit ID has no private art");unit.r_GlobalId=101;unit.r_UnitChimp=(eChimps)25;GameUnitManagerAPI.Instance.Set(1,unit);PaintBoth();Yes(c.sprRenderer.sprite.name=="Stock","different carrier cannot borrow identity");
  unit.r_UnitChimp=(eChimps)74;GameUnitManagerAPI.Instance.Set(1,unit);c.image1=c.image2=132;unit.r_AttackingUnitId=2;GameUnitManagerAPI.Instance.Set(1,unit);GameUnitManagerAPI.Instance.Set(2,new(){r_HeightElevation=40});Texture2D.FailNext=true;PaintBoth();Yes(log.Messages.Any(x=>x.Contains("frame refused")),"missing/bad texture fails closed and logs once");
  SpriteMapping.PostStock=(r,file,image)=>r.sprite=new(){name="AnotherMod"};PaintBoth();Yes(c.sprRenderer.sprite.name=="AnotherMod","another mod's sprite is retained");Fixture.Init();
  Fixture.Ghost1=new();Fixture.Ghost2=new();Fixture.Armed=true;SpriteMapping.SetBodySprite(Fixture.Ghost1,199,1204,1,false,0,0);SpriteMapping.SetBodySprite(Fixture.Ghost2,194,1204,1,false,0,0);Step();Yes(Fixture.Ghost1.sprite.name.StartsWith("BR_R138_")&&!Fixture.Ghost1.sprite.Destroyed,"paired ghost retained in cache");Fixture.Armed=false;Step();Yes(Fixture.Ghost1.sprite.name=="Stock"&&Fixture.Ghost2.sprite.name=="Stock","both disarmed ghosts restore without an extra native paint");
  var bank=new ArtBank(assets);var loaded=bank.Get("moving_aim_0");var corrected=bank.Sprite(loaded,1,3,2);Yes(corrected.pivot.x==-1.5f&&corrected.pivot.y==-1.5f,"production pivot seat translation");loaded.Bytes=1024L*1024*1024;bank.Trim(new(){"moving_aim_0"});Yes(!corrected.Destroyed,"no eviction of active sprites");bank.Trim(new());Yes(corrected.Destroyed,"unused textures evicted");
  var lowers=new HashSet<ArtBank.Loaded>();var uppers=new HashSet<ArtBank.Loaded>();
  for(int coat=0;coat<6;coat++)for(int shield=0;shield<7;shield++)
  {var appearance=new Appearance(coat,shield);var lower=bank.Get("riding",0,appearance);var upper=bank.Get("riding",1,appearance);lowers.Add(lower);uppers.Add(upper);Yes(lower.Sprites[1]==null&&upper.Sprites[0]==null,"each appearance cache loads its requested layer only");}
  Yes(lowers.Count==6&&uppers.Count==7,"all42 combinations reuse exactly13 independent layer banks, not42 full duplicated banks");
  var aimed=bank.Get("standing_aim_7",1,new Appearance(5,6));
  var keep=bank.Sprite(aimed,1,511,63);var live=new HashSet<Sprite>{keep};
  var keys=new HashSet<string>(uppers.Concat(lowers).Select(l=>l.Key)){aimed.Key};
  // Exercise the full 64 upper phases x8 facings x64 lower phases. Trim
  // at the same per-update boundary as Runtime; keep one live seat correction.
  for(int slot=0;slot<512;slot++)
  {
   for(int lower=0;lower<64;lower++)bank.Sprite(aimed,1,slot,lower);
   bank.Trim(keys,live);
   if(bank.CorrectionCount>ArtBank.WarmCorrectionLimit+live.Count)throw new Exception("Unbounded corrected sprite cache");
  }
  Yes(!keep.Destroyed&&ReferenceEquals(bank.Sprite(aimed,1,511,63),keep),"full64-phase cross-product preserves a currently rendered correction");
  Yes(bank.CorrectionCount<=ArtBank.WarmCorrectionLimit+1,"32,768 aiming combinations retain only live sprites plus1024 global warm corrections");
  var far=bank.Sprite(aimed,1,511,0);Yes(far.pivot.x==63.5f&&far.pivot.y==63.5f,"standing aim7 handles phase63 tophase0 seat delta");
  Yes(!aimed.Objects.Contains(far)&&aimed.Corrected.Values.Any(c=>ReferenceEquals(c.Sprite,far)),"evictable corrections are not retained again in the fixed object list");
  bank.Dispose();
  Yes(keep.Destroyed&&far.Destroyed,"owner disposal releases retained live and warm corrections");
  Console.WriteLine($"PASS {count} production initialization/bridge/output/lifecycle checks. Boundaries: fake Unity/MonoMod dispatch/native unit store; actual production source unchanged. Real game activation/appearance pending author.");
 }
}
