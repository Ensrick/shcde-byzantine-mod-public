using ByzantineBorderRiderActions;
using ByzantinePreview;
using SHCDESE.API;
using SHCDESE.Interop;
using System.Reflection;
using System.Security.Cryptography;

internal static class R166VariantChecks
{
 internal static void Run()
 {
  int checks=0;void Yes(bool value,string why){if(!value)throw new Exception("FAIL "+why);checks++;}
  string Card(Appearance a)=>a.Coat+":"+a.Shield;
  var expected=new VariantState(77);
  var want=new Dictionary<int,string>();
  for(int global=101;global<=142;global++)want[global]=Card(expected.Assign(global,1));
  // Native slot order is deliberately the reverse of global creation order.
  // Every one is offscreen: no Chimp/SpriteRenderer binding is provided.
  for(int id=1;id<=42;id++)
  {
   int global=143-id;Fixture.Tags.Add(global);
   GameUnitManagerAPI.Instance.Set(id,new(){r_GlobalId=(uint)global,r_UnitChimp=(eChimps)74,r_ControllableForPlayerId=1});
  }
  GameUnitManagerAPI.Instance.Set(200,new(){r_GlobalId=900,r_UnitChimp=(eChimps)74,r_ControllableForPlayerId=1});
  string hash=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(typeof(Fixture).Assembly.Location))).ToLowerInvariant();
  var bridge=new PreviewBridge(hash);var log=new BepInEx.Logging.ManualLogSource();
  object engine=typeof(EngineInterface).GetField("threadLock",BindingFlags.Static|BindingFlags.NonPublic).GetValue(null);
  using(var runtime=new VariantRuntime(bridge,engine,log,77))
  {
   runtime.Sync(true);
   for(int id=1;id<=42;id++){Yes(runtime.TryAppearance(id,143-id,out var a)&&Card(a)==want[143-id],"offscreen discoveries use creation order, not renderer/native slot order");}
   Yes(!runtime.TryAppearance(200,900,out _),"stock Horse Archer excluded");
   Yes(!runtime.TryAppearance(1,141,out _),"mismatched global identity refused");
   Fixture.Tags.Add(143);GameUnitManagerAPI.Instance.Set(43,new(){r_GlobalId=143,r_UnitChimp=(eChimps)74,r_ControllableForPlayerId=1});
   Yes(runtime.TryAppearance(43,143,out var next)&&Card(next)==Card(expected.Assign(143,1)),"stock discovery and duplicate render lookup do not consume pools");
   for(int n=0;n<50;n++)Yes(runtime.TryAppearance(43,143,out var again)&&Card(again)==Card(next),"repeat layers/frames preserve both choices");
   GameUnitManagerAPI.Instance.Set(43,new(){r_GlobalId=143,r_UnitChimp=(eChimps)74,r_ControllableForPlayerId=2});
   Yes(runtime.TryAppearance(43,143,out var transferred)&&Card(transferred)==Card(next),"owner transfer preserves appearance");
   byte[] saved=ModSaveDataAPI.Instance.Capture(VariantRuntime.SaveKey);
   ModSaveDataAPI.Instance.Unload();ModSaveDataAPI.Instance.Restore(VariantRuntime.SaveKey,saved);
   Yes(runtime.TryAppearance(43,143,out var restored)&&Card(restored)==Card(next),"actual registered save/unload/load callbacks preserve appearance");
   Yes(saved.SequenceEqual(ModSaveDataAPI.Instance.Capture(VariantRuntime.SaveKey)),"registered save replay preserves future pool state exactly");
   GameUnitManagerAPI.Instance.Set(1,new(){r_GlobalId=1001,r_UnitChimp=(eChimps)74,r_ControllableForPlayerId=1});
   Yes(!runtime.TryAppearance(1,142,out _)&&!runtime.TryAppearance(1,1001,out _),"recycled native slot cannot inherit an old saved choice or tag");
   Fixture.Tags.Add(1001);
   Yes(runtime.TryAppearance(1,1001,out var recycled)&&Card(recycled)==Card(expected.Assign(1001,1)),"new exact identity gets next independent pool entries");
   bool duplicate=false;try{using var other=new VariantRuntime(bridge,engine,log,88);}catch(InvalidOperationException){duplicate=true;}
   Yes(duplicate&&ModSaveDataAPI.Instance.Contains(VariantRuntime.SaveKey),"duplicate save owner refused without removing original");
   ModSaveDataAPI.Instance.Restore(VariantRuntime.SaveKey,new byte[]{1,2,3});
   bool refused=false;try{runtime.TryAppearance(43,143,out _);}catch(InvalidDataException){refused=true;}
   Yes(refused&&log.Messages.Any(x=>x.Contains("reroll=refused")),"malformed load is logged and blocks reroll until ordinary driver cleanup");
   Yes(ModSaveDataAPI.Instance.Contains(VariantRuntime.SaveKey),"load callback does not mutate SE handler enumeration");
  }
  Yes(!ModSaveDataAPI.Instance.Contains(VariantRuntime.SaveKey),"ordinary disposal detaches only owned save handler");
  Console.WriteLine($"PASS {checks} production VariantRuntime/PreviewBridge save and discovery checks. Boundaries: fake native unit store, real named callback entry via shim API, no game/Unity rendering or actual archive backend claimed.");
 }
}
