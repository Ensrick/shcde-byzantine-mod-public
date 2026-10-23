using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using ByzantineCataphractTest;
static class Program
{
 static int checks;
 static void Check(bool value,string name){if(!value)throw new Exception(name);checks++;}
 static TypeDefinition Find(AssemblyDefinition a,string n)=>a.MainModule.GetType(n)??throw new Exception("Missing "+n);
 static void Contract(AssemblyDefinition a)
 {
  var swap=Find(a,"ByzantineUnits.UnitSprites");var route=Find(a,"ByzantineUnits.UnitPlacement");var binding=swap.NestedTypes.Single(t=>t.Name=="Binding");
  foreach(var p in new[]{("placement","ByzantineUnits.UnitPlacement"),("cheerActive","System.Boolean")})Check(swap.Fields.Any(f=>f.Name==p.Item1&&f.FieldType.FullName==p.Item2&&f.IsStatic),p.Item1);
  Check(swap.Fields.Single(f=>f.Name=="bindings").FieldType.FullName.StartsWith("System.Collections.Generic.Dictionary`2<UnityEngine.SpriteRenderer,ByzantineUnits.UnitSprites/Binding>"),"binding dictionary");
  Check(binding.Fields.Any(f=>f.Name=="UnitId"&&f.FieldType.FullName=="System.Int32"),"bound id");Check(binding.Fields.Any(f=>f.Name=="Chimp"&&f.FieldType.FullName=="Chimp"),"bound chimp");
  var tag=route.Methods.Single(m=>m.Name=="TryReadTag");Check(tag.ReturnType.FullName=="System.Boolean"&&tag.Parameters.Select(p=>p.ParameterType.FullName).SequenceEqual(new[]{"System.Int32","System.Int32&","ByzantineUnits.UnitVariant&","System.Int32&","System.Int32&"}),"exact Tag signature");
  Check(route.Properties.Any(p=>p.Name=="ArmedVariant"&&p.PropertyType.FullName=="ByzantineUnits.UnitVariant"),"armed variant");
  var app=route.Methods.Single(m=>m.Name=="CataphractAppearanceFor");Check(app.ReturnType.FullName=="ByzantineHorse.CataphractAppearance"&&app.Parameters.Count==1&&app.Parameters[0].ParameterType.FullName=="System.Int32","appearance signature");
  Check(Find(a,app.ReturnType.FullName).Fields.Any(f=>f.Name=="Weapon"&&f.FieldType.FullName=="ByzantineHorse.CataphractWeapon"),"weapon field");
  Check(swap.Methods.Any(m=>m.Name=="IsEditorCursor"&&m.IsStatic&&m.ReturnType.FullName=="System.Boolean"&&m.Parameters.Count==1&&m.Parameters[0].ParameterType.FullName=="UnityEngine.SpriteRenderer"),"cursor signature");
 }
 static void Main(string[] args)
 {
  string path=args.Length>0?args[0]:@"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition\BepInEx\plugins\ByzantineUnits\ByzantineUnits.dll";
  using(var a=AssemblyDefinition.ReadAssembly(path))Contract(a);
  string managed=Path.GetFullPath(Path.Combine(Path.GetDirectoryName(path),"../../..","Stronghold Crusader Definitive Edition_Data","Managed","Assembly-CSharp.dll"));
  using(var a=AssemblyDefinition.ReadAssembly(managed))Check(Find(a,"EngineInterface").Fields.Any(f=>f.Name=="threadLock"&&f.IsStatic&&f.IsPrivate&&f.FieldType.FullName=="System.Object"),"actual EngineInterface lock contract");
  foreach(string mutation in new[]{"placement","cheerActive","bindings"})using(var a=AssemblyDefinition.ReadAssembly(path))
  {Find(a,"ByzantineUnits.UnitSprites").Fields.Single(f=>f.Name==mutation).Name+="_changed";bool refused=false;try{Contract(a);}catch{refused=true;}Check(refused,"actual metadata mutation refused "+mutation);}
  foreach(int weapon in new[]{0,1})
  {
   for(int facing=0;facing<8;facing++)
   {
    var c=new ActionClock();var first=c.Select(384+facing,false,100,weapon,7,false,false).Value;Check(first.Action==(weapon==0?"mace_rest":"lance_rest")&&first.Phase==0&&first.Facing==facing,"idle eight facings");
    Check(c.Select(384+facing,false,100,weapon,7,false,false).Value.Phase==0,"paused simulation");
    Check(c.Select(384+facing,false,244,weapon,7,false,false).Value.Phase==0,"full idle loop");
    Check(c.Select(384+facing,false,676,weapon,7,false,false).Value.Action.Contains("rare_rest"),"rare fifth idle only");
    Check(!c.Select(384+facing,false,676,weapon,7,true,false).Value.Action.Contains("rare_rest"),"selected no head shake");
    Check(c.Select(384+facing,false,20,weapon,7,false,false).Value.Phase==0,"load/reset clock");
   }
   var gait=new ActionClock();int tick=1;
   for(int cycle=0;cycle<8;cycle++)for(int p=0;p<32;p++)
   {var d=gait.Select((p/2)*8+3,(p&1)==1,tick++,weapon,8,false,false).Value;Check(d.Phase==(cycle%4)*32+p&&d.Facing==3,"full128 gait/alternate/cloth period");}
   var attack=new ActionClock();attack.Select(576,false,0,weapon,2,false,false);
   double length=weapon==0?1.8:2.5;var late=attack.Select(576,false,(int)(length*40)-1,weapon,2,false,false).Value;
   Check(late.Phase==(weapon==0?35:49),"full attack recovery survives native phase reset");
   var death=new ActionClock();death.Select(1440,false,0,weapon,2,false,false);
   Check(death.Select(1631,false,192,weapon,2,false,false).Value.Phase==96,"full death source endpoint");
   Check(death.Select(1631,false,400,weapon,2,false,false).Value.Phase==96,"corpse hold");
   var existing=new ActionClock();Check(existing.Select(1631,false,900,weapon,2,false,false).Value.Phase==96,"existing corpse no replay");
   var cheer=new ActionClock();Check(cheer.Select(384,false,0,weapon,2,false,true).Value.Action.EndsWith("cheer"),"developer cheer");
   Check(cheer.Select(384,false,170,weapon,2,false,false).Value.Phase==85,"cheer complete tail");
  }
  Check(!new ActionClock().Select(384,false,0,0,0,false,false).HasValue,"untagged global rejected");
  Check(!new ActionClock().Select(256,false,0,0,1,false,false).HasValue,"unknown native slots retained");
  Console.WriteLine("PASS "+checks+" production clock/private actual-metadata checks; Unity/MonoMod/native lifecycle and actual rendering not exercised by this offline suite.");
 }
}
