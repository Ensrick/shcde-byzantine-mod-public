using System;
using System.IO;
using System.Reflection;
using ByzantineIconBearer;
using ByzantineUnits;
using SHCDESE.API;
using UnityEngine;

internal static partial class Program
{
 private static void VictoryFrame(AttackArt art,int slot,out Sprite sprite,out Material[] materials)
 {
  // Reflection lets this same fixture compile against the historical loader
  // (which has no private victory method) and reproduce its actual idle result.
  object[] args={slot,null,null};
  typeof(AttackArt).GetMethod("FrameAt",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(art,args);
  sprite=(Sprite)args[1];materials=(Material[])args[2];
 }
 private static int VictoryChecks(string source)
 {
  if(string.IsNullOrEmpty(source))throw new ArgumentException("Supply ICON_BEARER_TEST_VICTORY_ATLAS");
  string target=Path.Combine(AppContext.BaseDirectory,"victory");Directory.CreateDirectory(target);
  foreach(string file in Directory.GetFiles(source))File.Copy(file,Path.Combine(target,Path.GetFileName(file)),true);
  Reset();Start();var r=Bind(nativeSlot:640,facing:3);
  var motion=IconBearerController.Motions[30];motion.State=0;motion.LastBeat=0;
  Paint();Check(SameScaled(r.sprite,UnitSprites.artByVariant[0].Normal[643].Sprite),"Before Cheer, existing idle remains");
  UnitSprites.cheerActive=true;UnitSprites.cheerStarted=Time.realtimeSinceStartup;
  Paint();
  if(!Stage("victory-art-ready"))
  {
   Check(SameScaled(r.sprite,UnitSprites.artByVariant[0].Normal[643].Sprite),"Baseline really draws idle instead of victory");
   Console.WriteLine("EXPECTED_MISSING_PRIVATE_VICTORY_ROUTE: actual 0.1.4 Paint stays idle after developer Cheer.");return 17;
  }
  var art=(AttackArt)typeof(Plugin).GetField("victory",BindingFlags.Static|BindingFlags.NonPublic).GetValue(null);
  float epoch=UnitSprites.cheerStarted;
  for(int phase=0;phase<136;phase++)for(int facing=0;facing<8;facing++)
  {
   Time.realtimeSinceStartup=epoch+phase/30f+0.00005f;motion.Facing=facing;
   UnitSprites.cheerActive=phase<105; // production owner ends at 3.5s
   Paint();VictoryFrame(art,phase*8+facing,out Sprite expected,out Material[] mats);
   Check(SameScaled(r.sprite,expected),"Complete native-physics phase/facing "+phase+"/"+facing);
   Check(ReferenceEquals(r.sharedMaterial,mats[0]),"Production team-mask material "+phase+"/"+facing);
  }
  Check(motion.State==0&&motion.Target==0&&motion.Counter==0,"Cheer never changes combat/healing state, target or counter");
  Time.realtimeSinceStartup=epoch+136/30f;Paint();
  Check(SameScaled(r.sprite,UnitSprites.artByVariant[0].Normal[647].Sprite),"Complete recovery returns to current facing idle");
  Time.realtimeSinceStartup+=1;UnitSprites.cheerStarted=Time.realtimeSinceStartup;UnitSprites.cheerActive=true;
  motion.Facing=1;Paint();VictoryFrame(art,1,out Sprite first,out _);
  Check(SameScaled(r.sprite,first),"Next developer click restarts at first approved frame");
  Time.realtimeSinceStartup+=1;UnitSprites.cheerActive=false;Paint();
  Check(SameScaled(r.sprite,UnitSprites.artByVariant[0].Normal[641].Sprite),"Explicit early Stop restores idle");
  Time.realtimeSinceStartup+=1;UnitSprites.cheerStarted=Time.realtimeSinceStartup;UnitSprites.cheerActive=true;
  motion.State=101;motion.Speed=2;motion.Facing=0;UnitSprites.bindings[r].Image=1;Paint();
  Check(SameScaled(r.sprite,UnitSprites.artByVariant[0].Normal[0].Sprite),"Moving unit ignores Cheer and keeps walk");
  motion.State=106;motion.Variant=1;Paint();
  Check(r.sprite.name.Contains("IconBearerAttack"),"Fighting unit keeps accepted attack during Cheer");
  var stock=Bind(id:23,global:53,key:"stock:healer");Paint();
  Check(stock.sprite.name=="native-run","Stock healer untouched during Cheer");
  var recycled=Bind(id:24,global:54);var recycledNative=recycled.sprite;UnitsPlugin.placement.Tags[24]=Tuple.Create(99,new UnitVariant());Paint();
  Check(SameScaled(recycled.sprite,recycledNative),"Recycled identity without matching live snapshot receives no victory; existing exact-tag size fallback preserved");
  var mp=Bind(id:25,global:55);GameNetworkAPI.Multiplayer=true;Paint();
  Check(mp.sprite.name=="native-run","Multiplayer untouched during Cheer");GameNetworkAPI.Multiplayer=false;
  var corpse=Bind(id:26,global:56);IconBearerController.Motions.Remove(56);corpse.sprite=new Sprite("native-death");Paint();
  Check(corpse.sprite.name.Contains("native-death"),"Dead or missing live snapshot keeps death pose");
  motion.State=0;UnitSprites.bindings[r].ChopFeet=24;Paint();
  VictoryFrame(art,0,out _,out Material[] chopMats);
  Check(ReferenceEquals(r.sharedMaterial,chopMats[6]),"Cheer preserves native six-step foot chopping");
  UnitsPlugin.placement=new Placement();r.sprite=new Sprite("owner-replaced");Paint();
  Check(r.sprite.name=="owner-replaced","Replaced owner suspends stale Cheer identity");
  Reset();
  string manifestPath=Path.Combine(target,"manifest.json"),saved=File.ReadAllText(manifestPath);
  try
  {
   File.WriteAllText(manifestPath,saved.Replace("IconBearerVictory","WrongUnit"));Start();
   Check(Stage("controller-ready")&&Stage("victory-inactive")&&!Stage("victory-art-ready"),"Bad Cheer bank leaves accepted combat active with explicit capability failure");
  }
  finally{Reset();File.WriteAllText(manifestPath,saved);}
  Console.WriteLine("ALL ICON BEARER VICTORY CHECKS PASSED: "+assertions+" assertions; actual entry/adapter/loader/Paint, full eight-facing 136-phase recovery, restart/cancel, combat/stock/MP/death/isolation. Unity host and native controller are doubles.");
  return 0;
 }
}
