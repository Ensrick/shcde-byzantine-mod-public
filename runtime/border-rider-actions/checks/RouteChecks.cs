using Mono.Cecil;
using ByzantineBorderRiderActions;
using System.Security.Cryptography;
internal static class RouteChecks
{
 internal static void Run(string game,string assets=null)
 {
  int checks=0;
  void Yes(bool value,string message){if(!value)throw new Exception("FAIL "+message);checks++;}
  var preview=Path.Combine(game,"BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll");
  using var p=ModuleDefinition.ReadModule(preview);
  using var c=ModuleDefinition.ReadModule(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll"));
  using var se=ModuleDefinition.ReadModule(Path.Combine(game,"BepInEx/plugins/000shcdese/SHCDESE.dll"));
  bool Contract(ModuleDefinition mod)
  {
   var swap=mod.GetType("ByzantinePreview.SpriteSwap");var route=mod.GetType("ByzantinePreview.BorderRiderPlacement");
   var binding=swap?.NestedTypes.FirstOrDefault(t=>t.Name=="Binding");
   bool Field(TypeDefinition type,string name,string expected,bool stat=false)=>type?.Fields.Any(f=>f.Name==name && f.FieldType.FullName==expected && f.IsStatic==stat)==true;
   return Field(swap,"bindings","System.Collections.Generic.Dictionary`2<UnityEngine.SpriteRenderer,ByzantinePreview.SpriteSwap/Binding>",true) &&
    Field(binding,"UnitId","System.Int32") && Field(binding,"Chimp","Chimp") &&
    Field(swap,"celebratePreviewActive","System.Boolean",true) && Field(swap,"celebratePreviewStarted","System.Single",true) &&
    route?.Properties.Any(x=>x.Name=="Active"&&x.PropertyType.FullName==route.FullName&&x.GetMethod.IsStatic)==true &&
    route.Properties.Any(x=>x.Name=="IsArmed"&&x.PropertyType.FullName=="System.Boolean"&&!x.GetMethod.IsStatic) &&
    route.Methods.Any(m=>m.Name=="ReadIdentity"&&!m.IsStatic&&m.ReturnType.FullName=="System.Void"&&string.Join(",",m.Parameters.Select(x=>x.ParameterType.FullName))=="System.Int32,System.Int32&,System.Boolean&") &&
    swap.Methods.Any(m=>m.Name=="IsEditorCursor"&&m.IsStatic&&m.ReturnType.FullName=="System.Boolean"&&string.Join(",",m.Parameters.Select(x=>x.ParameterType.FullName))=="UnityEngine.SpriteRenderer");
  }
  Yes(Contract(p),"actual installed Preview private contracts");
  foreach(string field in new[]{"UnitId","Chimp","bindings","celebratePreviewStarted"})
  {
   using var mutant=ModuleDefinition.ReadModule(preview);var swap=mutant.GetType("ByzantinePreview.SpriteSwap");
   var t=field=="UnitId"||field=="Chimp"?swap.NestedTypes.First(x=>x.Name=="Binding"):swap;
   t.Fields.First(x=>x.Name==field).Name="BROKEN_"+field;Yes(!Contract(mutant),"reject renamed private "+field);
  }
  var engine=c.GetType("EngineInterface");Yes(engine.Fields.Any(f=>f.Name=="threadLock"&&f.IsStatic&&f.FieldType.FullName=="System.Object"),"actual engine lock");
  Yes(c.GetType("SpriteMapping").Methods.Any(m=>m.Name=="SetBodySprite"&&m.ReturnType.FullName=="System.Void"&&string.Join(",",m.Parameters.Select(x=>x.ParameterType.FullName))=="UnityEngine.SpriteRenderer,System.Int32,System.Int32,System.Int32,System.Boolean,System.Int32,System.Int32"),"actual managed paint signature");
  Yes(c.GetType("SpriteMapping").Fields.Any(f=>f.Name=="remapColours"&&f.IsPublic&&f.IsStatic&&f.FieldType.FullName=="System.Int32[]"),"actual owner remapping");
  Yes(c.GetType("spriteLoader").Methods.Any(m=>m.Name=="GetGMMaterial"&&m.IsPublic&&m.ReturnType.FullName=="UnityEngine.Material"&&string.Join(",",m.Parameters.Select(x=>x.ParameterType.FullName))=="Enums/GM,System.Int32,System.Int32,UnityEngine.Color&,System.Int32"),"actual native colour/transparency API");
  var unit=se.GetType("SHCDESE.Interop.GameUnit");
  foreach(var f in new[]{("r_GlobalId","System.UInt32"),("r_UnitChimp","SHCDESE.Interop.eChimps"),("r_ControllableForPlayerId","System.UInt16"),("r_UnitSelected","System.UInt16"),("r_AttackingUnitId","System.UInt16"),("r_HeightElevation","System.UInt16")})
   Yes(unit.Fields.Any(x=>x.Name==f.Item1&&x.FieldType.FullName==f.Item2),"named SE field "+f.Item1);
  for(int horse=0;horse<8;horse++)for(int target=0;target<8;target++)for(int phase=0;phase<32;phase++)foreach(bool moving in new[]{false,true})foreach(int file in new[]{194,199})
  {
   int hs=(moving?272:944)+(moving?phase%16:phase)*8+horse,rs=272+phase*8+target;
   Yes(ActionRouter.Try(file,hs,rs,false,false,0,0,out Draw d),"shoot selector coverage");
   Yes(d.Facing==horse&&d.Action==(moving?"moving_aim_":"standing_aim_")+((horse-target+8)&7),"relative direction with fixed horse");
   Yes(d.Phase>=0&&d.Phase<32,"valid shot/gait phase");
  }
  for(int p0=0;p0<16;p0++)foreach(bool alt in new[]{false,true}){int i=ActionRouter.GaitSample(p0*8,alt);Yes(i*5%32==p0*2+(alt?1:0),"actual sampled lower permutation");}
  Yes(ActionRouter.ShotSample(21)<=16&&ActionRouter.ShotSample(22,0)<=16&&ActionRouter.ShotSample(22,.25)>16,"nocked arrow held until native phase22 second entry, absent at release");
  var timeApi=se.GetType("SHCDESE.API.GameTimeManagerAPI");
  Yes(timeApi?.Methods.Any(x=>x.Name=="GetElapsedMapTicks"&&x.IsPublic&&!x.IsStatic&&x.ReturnType.FullName=="System.Int32"&&x.Parameters.Count==0)==true,"actual public simulation tick API");
  using(var unity=ModuleDefinition.ReadModule(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed/UnityEngine.CoreModule.dll")))
   foreach(string name in new[]{"onPreCull","onPostRender"})Yes(unity.GetType("UnityEngine.Camera")?.Fields.Any(x=>x.Name==name&&x.IsStatic&&x.IsPublic&&x.FieldType.FullName=="UnityEngine.Camera/CameraCallback")==true,"actual public camera callback "+name);
  foreach(int samples in new[]{32,64})for(int n=0;n<32;n++)Yes(ActionRouter.GaitSample(n/2*8,n%2!=0,samples)*5%samples==n*(samples/32),"bank-resolution-aware independent gait inverse");
  for(int n=1;n<32;n++)Yes(ActionRouter.ShotSample(n)<=ActionRouter.ShotSample(n+1),"shot clock monotone");
  foreach(int baseSlot in new[]{560,752})for(int f=0;f<8;f++){Yes(ActionRouter.Try(199,baseSlot+23*8+f,baseSlot+23*8+f,false,false,0,0,out Draw d)&&d.Phase==63,"held grounded corpse phase");}
  foreach(int baseSlot in new[]{560,752})
  {
   var seen=new HashSet<int>();int previous=-1;
   for(int phase=0;phase<24;phase++)for(int sub=0;sub<10;sub++)
   {
    ActionRouter.Try(199,baseSlot+phase*8,baseSlot+phase*8,false,false,0,0,out Draw d,sub/10.0);
    Yes(d.Phase>=previous&&d.Phase-previous<=1,"complete fall has no frame skip/reversal before native corpse hold");previous=d.Phase;seen.Add(d.Phase);
   }
   Yes(seen.SetEquals(Enumerable.Range(0,64)),"both falls retain all64 approved frames and held ending");
  }
  for(int f=0;f<8;f++)foreach(bool selected in new[]{false,true})Yes(ActionRouter.Try(194,1200+f,1200+f,false,selected,8,0,out Draw d)&&d.Facing==f&&d.Action==(selected?"spear_attentive":"spear_relaxed"),"all idle directions and selection");
  foreach(int file in new[]{18,40,44,195})Yes(!ActionRouter.Try(file,1200,1200,false,false,0,0,out _),"stock carrier files excluded");
  foreach(int slot in new[]{-1,400,527,528,559,1456})Yes(!ActionRouter.Try(199,slot,slot,false,false,0,0,out _),"unmapped slots excluded");
  for(int i=0;i<9;i++)for(int sub=0;sub<10;sub++)Yes(ActionRouter.Try(194,128+i*8,128+i*8,false,false,0,0,out Draw d,sub/10.0)&&d.Phase>=0&&d.Phase<40,"complete interpolated thrust");
  foreach(int band in new[]{-1,0,1})for(int attack=0;attack<2;attack++)
  {
   var seen=new HashSet<int>();int previous=-1;
   for(int i=0;i<9;i++)for(int sub=0;sub<10;sub++)
   {
    ActionRouter.Try(194,128+(attack*9+i)*8,128,false,false,0,band,out Draw d,sub/10.0);
    Yes(d.Phase>=previous&&d.Phase-previous<=1,"approved thrust and recovery have no frame skip/reversal");previous=d.Phase;seen.Add(d.Phase);
   }
   Yes(seen.SetEquals(Enumerable.Range(0,40)),"both native attacks preserve every approved source frame including final recoil");
  }
  if(assets!=null)
  {
   AssetContract.VerifyHashes(assets);
   foreach(var line in File.ReadAllLines(Path.Combine(assets,"catalog.tsv")))
   {var f=line.Split('\t');foreach(var layer in new[]{"lower","upper"}){var dir=Path.Combine(assets,f[0],layer);var sizes=new List<(int,int)>();for(int i=0;File.Exists(Path.Combine(dir,$"page{i}.png"));i++){var size=AssetContract.Size(Path.Combine(dir,$"page{i}.png"));Yes(size==AssetContract.Size(Path.Combine(dir,$"page{i}_m.png")),"beauty/mask dimensions");sizes.Add(size);}var table=File.ReadAllText(Path.Combine(dir,"frames.tsv"));Yes(AssetContract.Table(table,int.Parse(f[1]),sizes).Count==int.Parse(f[1])*8,"every actual frame/facing");bool rejected=false;try{AssetContract.Table(table[..table.LastIndexOf('\n',table.Length-2)],int.Parse(f[1]),sizes);}catch(InvalidDataException){rejected=true;}Yes(rejected,"missing-facing fixture rejected");}}
   Yes(File.ReadAllText(Path.Combine(assets,"preview.sha256")).Trim()==Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(preview))).ToLowerInvariant(),"exact installed Preview hash");
  }
  Console.WriteLine($"PASS {checks} routing/contract/asset assertions; simulated native slots, actual installed metadata. No game launch or live acceptance.");
 }
}
