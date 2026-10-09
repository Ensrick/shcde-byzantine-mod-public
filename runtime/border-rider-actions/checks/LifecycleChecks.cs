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
  for(int i=0;i<8;i++){names.Add(("standing_aim_"+i,32,4));names.Add(("moving_aim_"+i,32,4));}
  byte[] png=Convert.FromBase64String("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVQIHWP4z8DwHwAFgAI/ScLbtAAAAABJRU5ErkJggg==");
  File.WriteAllText(Path.Combine(assets,"catalog.tsv"),string.Join("\n",names.Select(n=>$"{n.Item1}\t{n.Item2}\t{n.Item3.ToString(System.Globalization.CultureInfo.InvariantCulture)}"))+"\n");
  var anchors=new System.Text.StringBuilder();
  foreach(var n in names){foreach(string layer in new[]{"lower","upper"}){string dir=Path.Combine(assets,n.Item1,layer);Directory.CreateDirectory(dir);File.WriteAllBytes(Path.Combine(dir,"page0.png"),png);File.WriteAllBytes(Path.Combine(dir,"page0_m.png"),png);File.WriteAllText(Path.Combine(dir,"frames.tsv"),"slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n"+string.Join("\n",Enumerable.Range(0,n.Item2*8).Select(slot=>$"{slot}\t0\t0\t0\t0\t1\t1\t0.5\t0.5\t64"))+"\n");}if(n.Item1.StartsWith("moving_aim_"))for(int phase=0;phase<32;phase++)for(int f=0;f<8;f++)anchors.AppendLine($"{n.Item1}\t{phase}\t{f}\t{phase}\t{phase}");}
  File.WriteAllText(Path.Combine(assets,"anchors.tsv"),anchors.ToString());
  string fakePreview=typeof(Fixture).Assembly.Location;string hash=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(fakePreview))).ToLowerInvariant();File.WriteAllText(Path.Combine(assets,"preview.sha256"),hash);
  File.WriteAllText(Path.Combine(assets,"sha256.tsv"),string.Join("\n",Directory.GetFiles(assets,"*",SearchOption.AllDirectories).Where(p=>!p.EndsWith("sha256.tsv")).Select(p=>$"{Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))).ToLowerInvariant()}\t{Path.GetRelativePath(assets,p).Replace('\\','/')}"))+"\n");
  var log=new BepInEx.Logging.ManualLogSource();Fixture.Init();spriteLoader.instance=null;
  Runtime.Begin(log,folder);Runtime.Tick();Yes(MonoMod.RuntimeDetour.Hook.Current==null,"delayed dependency no hook");
  bool mismatch=false;try{new PreviewBridge(new string('0',64));}catch(InvalidDataException){mismatch=true;}Yes(mismatch,"production bridge refuses a changed dependency hash");
  spriteLoader.instance=new(){spritesLoaded=true};Runtime.Tick();Yes(MonoMod.RuntimeDetour.Hook.Current!=null&&log.Messages.Any(x=>x.Contains("art-route-ready")),"production Begin/driver bank and managed hook activate");
  var c=new Chimp{objectID=1};Fixture.Bind(c);Fixture.Tags.Add(101);GameUnit unit=new(){r_GlobalId=101,r_UnitChimp=(eChimps)74,r_ControllableForPlayerId=1};GameUnitManagerAPI.Instance.Set(1,unit);
  void PaintBoth(){SpriteMapping.SetBodySprite(c.sprRenderer,c.file1,c.image1,7,c.altFrame1Set,c.chopFeet,c.transparency);SpriteMapping.SetBodySprite(c.sprRenderer2,c.file2,c.image2,1,false,c.chopFeet,c.transparency);}
  int before=SpriteMapping.StockCalls;PaintBoth();Yes(SpriteMapping.StockCalls==before+2,"one original forwarding per real paint");Yes(c.sprRenderer.sprite.name.StartsWith("BR_R138_")&&c.sprRenderer2.sprite.name.StartsWith("BR_R138_"),"both assigned private layers");Yes(c.sprRenderer.color.r==.1f&&c.sprRenderer2.color.r==.1f,"horse gets owner, not native coat palette7");
  unit.r_ControllableForPlayerId=5;unit.r_UnitSelected=1;GameUnitManagerAPI.Instance.Set(1,unit);Runtime.Tick();Yes(c.sprRenderer.color.r==.5f&&log.Messages.Any(x=>x.Contains("spear_attentive")),"ownership/selection updates via production driver");
  c.image1=276;c.image2=274;Time.realtimeSinceStartup=2;PaintBoth();Yes(log.Messages.Any(x=>x.Contains("moving_aim_2")),"two independent horse/aim directions reach production bank");
  c.image1=132;c.image2=132;PaintBoth();Time.realtimeSinceStartup+=.15f;Runtime.Tick();Yes(log.Messages.Any(x=>x.Contains("first-action=medium")),"melee action entry");
  c.image1=c.image2=1204;PaintBoth();Yes(log.Messages.Any(x=>x.Contains("first-action=spear_lift"))==false,"selected does not force rest lift");unit.r_UnitSelected=0;GameUnitManagerAPI.Instance.Set(1,unit);PaintBoth();Yes(log.Messages.Any(x=>x.Contains("first-action=spear_lift")),"return from melee presents approved spear lift");
  Fixture.StartCheer();PaintBoth();Yes(log.Messages.Any(x=>x.Contains("first-action=cheer")),"existing developer button starts cheer");
  c.image1=c.image2=748;PaintBoth();Yes(c.sprRenderer.sprite.name=="BR_R138_507","ordinary final corpse exact phase63/facing3");c.image1=c.image2=940;PaintBoth();Yes(log.Messages.Any(x=>x.Contains("first-action=arrow_death")),"arrow death assigned");
  Fixture.Tags.Clear();Runtime.Tick();Yes(c.sprRenderer.sprite.name=="Stock"&&c.sprRenderer2.sprite.name=="Stock","map/load identity reset restores stock without a new native paint");Fixture.Tags.Add(101);PaintBoth();Yes(c.sprRenderer.sprite.name.StartsWith("BR_R138_"),"loaded exact identity reacquired");
  unit.r_GlobalId=202;GameUnitManagerAPI.Instance.Set(1,unit);PaintBoth();Yes(c.sprRenderer.sprite.name=="Stock","recycled unit ID has no private art");unit.r_GlobalId=101;unit.r_UnitChimp=(eChimps)25;GameUnitManagerAPI.Instance.Set(1,unit);PaintBoth();Yes(c.sprRenderer.sprite.name=="Stock","different carrier cannot borrow identity");
  unit.r_UnitChimp=(eChimps)74;GameUnitManagerAPI.Instance.Set(1,unit);c.image1=c.image2=132;unit.r_AttackingUnitId=2;GameUnitManagerAPI.Instance.Set(1,unit);GameUnitManagerAPI.Instance.Set(2,new(){r_HeightElevation=40});Texture2D.FailNext=true;PaintBoth();Yes(log.Messages.Any(x=>x.Contains("frame refused")),"missing/bad texture fails closed and logs once");
  SpriteMapping.PostStock=(r,file,image)=>r.sprite=new(){name="AnotherMod"};PaintBoth();Yes(c.sprRenderer.sprite.name=="AnotherMod","another mod's sprite is retained");Fixture.Init();
  Fixture.Ghost1=new();Fixture.Ghost2=new();Fixture.Armed=true;SpriteMapping.SetBodySprite(Fixture.Ghost1,199,1204,1,false,0,0);SpriteMapping.SetBodySprite(Fixture.Ghost2,194,1204,1,false,0,0);Runtime.Tick();Yes(Fixture.Ghost1.sprite.name.StartsWith("BR_R138_")&&!Fixture.Ghost1.sprite.Destroyed,"paired ghost retained in cache");Fixture.Armed=false;SpriteMapping.SetBodySprite(Fixture.Ghost1,199,1204,1,false,0,0);Runtime.Tick();Yes(Fixture.Ghost1.sprite.name=="Stock","disarmed ghost native restoration");
  var bank=new ArtBank(assets);var loaded=bank.Get("moving_aim_0");var corrected=bank.Sprite(loaded,1,3,2);Yes(corrected.pivot.x==-1.5f&&corrected.pivot.y==-1.5f,"production pivot seat translation");loaded.Bytes=1024L*1024*1024;bank.Trim(new(){"moving_aim_0"});Yes(!corrected.Destroyed,"no eviction of active sprites");bank.Trim(new());Yes(corrected.Destroyed,"unused textures evicted");bank.Dispose();
  Console.WriteLine($"PASS {count} production initialization/bridge/output/lifecycle checks. Boundaries: fake Unity/MonoMod dispatch/native unit store; actual production source unchanged. Real game activation/appearance pending author.");
 }
}
