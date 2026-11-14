using System;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using ByzantineCataphractTest;
using ByzantineUnits;
using UnityEngine;
static class Lifecycle
{
 static int n;static void Check(bool ok,string s){if(!ok)throw new Exception(s);n++;}
 static string Hash(string p){using(var h=SHA256.Create())return Convert.ToHexString(h.ComputeHash(File.ReadAllBytes(p))).ToLowerInvariant();}
 static void Assets(string root,bool wrong)
 {
  var actions=new[]{"mace_walk","lance_walk","mace_canter","lance_canter","mace_rest","lance_rest","mace_rare_rest","lance_rare_rest","medium_lance","downward_lance","mace_melee","mace_cheer","lance_cheer","mace_death","mace_arrow_death","lance_death","lance_arrow_death"};
  Directory.CreateDirectory(root);File.WriteAllText(Path.Combine(root,"units.sha256"),wrong?new string('0',64):Hash(typeof(UnitVariant).Assembly.Location));
  File.WriteAllLines(Path.Combine(root,"catalog.tsv"),actions.Select(x=>x+"\t"+(x.Contains("walk")||x.Contains("canter")?128:x.Contains("rest")?72:x.Contains("death")?97:x.Contains("cheer")?90:x=="mace_melee"?36:50)+"\t"+(x.Contains("walk")||x.Contains("canter")?"3.2":x.Contains("rest")?"3.6":x.Contains("death")?"4.8":x.Contains("cheer")?"4.5":x=="mace_melee"?"1.8":"2.5")));
  foreach(var action in actions)
  {
   string dir=Path.Combine(root,action);Directory.CreateDirectory(dir);File.WriteAllBytes(Path.Combine(dir,"page0.png"),new byte[]{1});File.WriteAllBytes(Path.Combine(dir,"page0_m.png"),new byte[]{1});
   int phases=action.Contains("walk")||action.Contains("canter")?128:action.Contains("rest")?72:action.Contains("death")?97:action.Contains("cheer")?90:action=="mace_melee"?36:50;
   File.WriteAllLines(Path.Combine(dir,"frames.tsv"),new[]{"slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu"}.Concat(Enumerable.Range(0,phases*8).Select(i=>i+"\t0\t0\t0\t0\t1\t1\t0\t0\t64")));
  }
  File.WriteAllLines(Path.Combine(root,"sha256.tsv"),Directory.GetFiles(root,"*",SearchOption.AllDirectories).Select(p=>Hash(p)+"\t"+Path.GetRelativePath(root,p).Replace('\\','/')));
 }
 static unsafe (Chimp,SpriteRenderer) Unit(int id,int global,int weapon,bool tagged)
 {
  var r=new SpriteRenderer();var c=new Chimp{objectID=id,sprRenderer=r};UnitSprites.bindings[r]=new UnitSprites.Binding{UnitId=id,Chimp=c};
  if(tagged){UnitSprites.placement.Globals[id]=global;UnitSprites.placement.Appearances[global]=new ByzantineHorse.CataphractAppearance{Weapon=(ByzantineHorse.CataphractWeapon)weapon};}
  IntPtr ptr=Marshal.AllocHGlobal(sizeof(SHCDESE.API.GameUnit));*(SHCDESE.API.GameUnit*)ptr=new SHCDESE.API.GameUnit{r_GlobalId=(uint)global,r_UnitChimp=28,r_ControllableForPlayerId=1};SHCDESE.API.GameUnitManagerAPI.Instance.Units[id]=ptr;return(c,r);
 }
 static void Paint(Chimp c)=>SpriteMapping.SetBodySprite(c.sprRenderer,c.file1,c.image1,c.colour1,c.altFrame1Set,c.chopFeet,c.transparency);
 static unsafe int Main(string[] args)
 {
  try{Run(args);return 0;}
  catch(Exception error){Console.Error.WriteLine(error);return 1;}
 }
 static unsafe void Run(string[] args)
 {
  string mode=args[0],folder=args[1];Directory.CreateDirectory(folder);Assets(Path.Combine(folder,"art"),mode=="hash");var log=new BepInEx.Logging.ManualLogSource();
  if(mode=="missing")File.Delete(Path.Combine(folder,"art","mace_rest","page0.png"));
  bool delay=mode=="delay";if(delay)spriteLoader.instance.spritesLoaded=false;
  Runtime.Begin(log,folder);Runtime.Tick();
  if(mode=="hash"||mode=="missing"){Check(log.Lines.Any(x=>x.Contains("refused")||x.Contains("disabled")),"bad prerequisite refused");Check(MonoMod.RuntimeDetour.Hook.Active==null,"no hook after refusal");}
  else
  {
   if(delay){Check(MonoMod.RuntimeDetour.Hook.Active==null,"delayed readiness inert");spriteLoader.instance.spritesLoaded=true;Runtime.Tick();}
   Check(log.Lines.Any(x=>x.Contains("art-route-ready")),"actual production initialization");
   var (a,ra)=Unit(1,101,0,true);var (b,rb)=Unit(2,102,1,true);var (stock,rs)=Unit(3,103,0,false);
   int before=SpriteMapping.Calls;Paint(a);Check(SpriteMapping.Calls==before+1,"forward exactly once");Paint(b);Paint(stock);
   Check(ra.sprite.name.StartsWith("CAT_TEST_mace_rest_"),"exact saved mace");Check(rb.sprite.name.StartsWith("CAT_TEST_lance_rest_"),"exact saved lance");Check(rs.sprite.name.StartsWith("NATIVE_"),"ordinary Knight retained");
   SHCDESE.API.GameTimeManagerAPI.Instance.Ticks=20;Runtime.Tick();Check(ra.sprite.name.EndsWith("_80"),"simulation source phase");var paused=ra.sprite;Runtime.Tick();Check(ReferenceEquals(paused,ra.sprite),"paused sprite stable");
   ra.sprite=new Sprite{name="ByzantineUnits_body_knight-384"};Camera.Before();Check(ra.sprite.name.StartsWith("CAT_TEST_"),"late legacy repaint repaired");
   var other=new Sprite{name="OTHER_MOD"};ra.sprite=other;Runtime.Tick();Check(ReferenceEquals(ra.sprite,other),"third-party replacement retained");Paint(a);
   ((SHCDESE.API.GameUnit*)SHCDESE.API.GameUnitManagerAPI.Instance.Units[1])->r_ControllableForPlayerId=4;Runtime.Tick();Check(ra.color.r==4,"current owner palette");
   Camera.After();Check(log.Lines.Any(x=>x.Contains("observed-outcome")&&x.Contains("match=True")),"bounded camera assignment evidence");
   UnitSprites.placement.Globals.Remove(1);a.image1=401;a.colour1=7;Runtime.Tick();Check(ra.sprite.name=="NATIVE_400"&&ra.color.r==7,"pooled untagged renderer uses current native request");
   SHCDESE.API.GameTimeManagerAPI.Instance.Ticks=0;Runtime.Tick();Check(rb.sprite.name.EndsWith("_0"),"load tick reset");
   foreach(IntPtr ptr in SHCDESE.API.GameUnitManagerAPI.Instance.Units.Values)Marshal.FreeHGlobal(ptr);
  }
  Console.WriteLine("PASS production lifecycle "+mode+" "+n+" checks; Unity/texture/shader/native-store/MonoMod are explicit test doubles, not game acceptance.");
 }
}
