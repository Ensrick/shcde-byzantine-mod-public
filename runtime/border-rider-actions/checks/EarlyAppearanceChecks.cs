using ByzantineBorderRiderActions;
using ByzantinePreview;
using SHCDESE.API;
using System.Reflection;
using System.Security.Cryptography;
using UnityEngine;

// Production Begin/save callback ordering. Unity/native/archive implementation
// are named shim boundaries; no live game/archive/visual acceptance is claimed.
internal static class EarlyAppearanceChecks
{
 internal static void Run(string folder,bool invalidBridge=false)
 {
  int count=0;void Yes(bool value,string note){if(!value)throw new Exception("FAIL "+note);count++;}
  Directory.CreateDirectory(Path.Combine(folder,"art"));
  string hash=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(typeof(Fixture).Assembly.Location))).ToLowerInvariant();
  File.WriteAllText(Path.Combine(folder,"art/preview.sha256"),invalidBridge?new string('0',64):hash);
  Fixture.Init();spriteLoader.instance=null;Shader.Ready=false;
  var expected=new VariantState(77);expected.Assign(991,1);byte[] saved=expected.Save();
  var log=new BepInEx.Logging.ManualLogSource();
  Runtime.Begin(log,folder);
  Yes(ModSaveDataAPI.Instance.Contains(VariantRuntime.SaveKey),"appearance handler exists before sprites or shaders are ready");
  ModSaveDataAPI.Instance.Restore(VariantRuntime.SaveKey,saved);
  Runtime.Tick();
  Yes(saved.SequenceEqual(ModSaveDataAPI.Instance.Capture(VariantRuntime.SaveKey)),"archive loaded before graphics readiness keeps exact choices and future pools");
  Yes(MonoMod.RuntimeDetour.Hook.Current==null,"waiting graphics does not install a paint hook");
  if(invalidBridge)
  {
   Yes(log.Messages.Any(m=>m.Contains("startup refused")&&m.Contains("appearance-save-owner=retained")),"incompatible identity bridge refuses art while keeping archive ownership");
   var host=GameObject.Components.OfType<Driver>().Single();
   typeof(Driver).GetMethod("OnDestroy",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(host,null);
   Yes(!ModSaveDataAPI.Instance.Contains(VariantRuntime.SaveKey),"bridge-refused persistent owner teardown releases its handler");
   Console.WriteLine($"PASS {count} production incompatible-bridge archive-preservation checks; shim boundaries; no game acceptance.");return;
  }
  Shader.Ready=true;spriteLoader.instance=new(){spritesLoaded=true};
  Runtime.Tick(); // Deliberately missing art: rendering refuses; save state must survive.
  Yes(log.Messages.Any(m=>m.Contains("art disabled")),"missing complete bank disables graphics with a diagnostic");
  Yes(ModSaveDataAPI.Instance.Contains(VariantRuntime.SaveKey),"a graphics fault cannot unregister loaded appearance data");
  Yes(saved.SequenceEqual(ModSaveDataAPI.Instance.Capture(VariantRuntime.SaveKey)),"graphics failure does not erase or reroll the loaded archive payload");
  GameUnitManagerAPI.Instance.FailDiscovery=true;
  Yes(saved.SequenceEqual(ModSaveDataAPI.Instance.Capture(VariantRuntime.SaveKey)),"unavailable native discovery cannot drop the valid save blob");
  ModSaveDataAPI.Instance.Capture(VariantRuntime.SaveKey);
  Yes(log.Messages.Count(m=>m.Contains("stage=save-discovery"))==1,"save discovery failure has one bounded diagnostic");
  byte[] bad={1,2,3,4};
  ModSaveDataAPI.Instance.Restore(VariantRuntime.SaveKey,bad);bad[0]=99;
  Yes(ModSaveDataAPI.Instance.Capture(VariantRuntime.SaveKey).SequenceEqual(new byte[]{1,2,3,4}),"rejected bounded payload is preserved independently of callback buffer reuse");
  byte[] returned=ModSaveDataAPI.Instance.Capture(VariantRuntime.SaveKey);returned[1]=88;
  Yes(ModSaveDataAPI.Instance.Capture(VariantRuntime.SaveKey).SequenceEqual(new byte[]{1,2,3,4}),"save callback buffer reuse cannot mutate retained rejected payload");
  Yes(log.Messages.Any(m=>m.Contains("stage=load reroll=refused")),"malformed state is explicitly faulted, never silently rerolled");
  ModSaveDataAPI.Instance.Restore(VariantRuntime.SaveKey,new byte[1000001]);
  bool refused=false;try{ModSaveDataAPI.Instance.Capture(VariantRuntime.SaveKey);}catch(InvalidDataException){refused=true;}
  Yes(refused,"oversized rejected payload is not retained or falsely replaced with valid empty state; native archive preservation unclaimed");
  ModSaveDataAPI.Instance.Restore(VariantRuntime.SaveKey,saved);
  Yes(saved.SequenceEqual(ModSaveDataAPI.Instance.Capture(VariantRuntime.SaveKey)),"valid subsequent load recovers exact saved state");
  GameUnitManagerAPI.Instance.FailDiscovery=false;
  ModSaveDataAPI.Instance.Unload();
  var fresh=new VariantState(1);fresh.Load(ModSaveDataAPI.Instance.Capture(VariantRuntime.SaveKey));
  Yes(fresh.Count==0,"world unload clears choices so reused global IDs do not inherit the previous map");
  // Test actual discovery cadence and the forced first-visible/save scans on a
  // separately owned archive handler after the Runtime owner has shut down.
  var driver=GameObject.Components.OfType<Driver>().Single();
  typeof(Driver).GetMethod("OnDestroy",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(driver,null);
  Yes(!ModSaveDataAPI.Instance.Contains(VariantRuntime.SaveKey),"actual persistent owner teardown unregisters its own archive handler");
  typeof(Driver).GetMethod("OnDestroy",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(driver,null);
  Yes(MonoMod.RuntimeDetour.Hook.Current==null,"repeated owner teardown remains safe");
  using(var owner=new VariantRuntime(new PreviewBridge(hash),new object(),log,77))
  {
   int tick=100;GameTimeManagerAPI.Ticks=()=>tick;
   owner.Sync();int scans=GameUnitManagerAPI.Instance.Scans;
   for(int i=1;i<VariantRuntime.DiscoveryTickInterval;i++){tick++;owner.Sync();}
   Yes(GameUnitManagerAPI.Instance.Scans==scans,"routine discovery is bounded to four scans per simulation second");
   tick++;owner.Sync();Yes(GameUnitManagerAPI.Instance.Scans==scans+1,"cadence resumes on the next ten-tick boundary");
   Fixture.Tags.Add(991);GameUnitManagerAPI.Instance.Set(1,new(){r_GlobalId=991,r_UnitChimp=(SHCDESE.Interop.eChimps)74,r_ControllableForPlayerId=1});
   Yes(owner.TryAppearance(1,991,out var appearance),"new visible identity forces a complete sorted discovery without waiting for cadence");
   scans=GameUnitManagerAPI.Instance.Scans;ModSaveDataAPI.Instance.Capture(VariantRuntime.SaveKey);
   Yes(GameUnitManagerAPI.Instance.Scans==scans+1,"save forces complete discovery despite cadence");
   ModSaveDataAPI.Instance.Unload();
   fresh.Load(ModSaveDataAPI.Instance.Capture(VariantRuntime.SaveKey));
   Yes(fresh.Count==1,"reused global identity is freshly discovered after map reset");
   Yes(owner.TryAppearance(1,991,out appearance),"new-map identity remains available after saving");
  }
  Console.WriteLine($"PASS {count} production early-load/graphics-fault/owner-teardown checks; fake native, Unity and archive callback boundaries; no game acceptance.");
 }
}
