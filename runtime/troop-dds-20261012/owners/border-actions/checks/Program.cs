using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using ByzantineBorderRiderActions;
using ByzantinePreview;
using UnityEngine;
using SHCDESE.API;
using SHCDESE.Interop;

internal static class TransitionProbe {
 private const BindingFlags F=BindingFlags.Static|BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
 private static void Set(object value,string field,object data)=>value.GetType().GetField(field,F).SetValue(value,data);
 private static object Get(object value,string field)=>value.GetType().GetField(field,F).GetValue(value);
 public static int Main(string[] args) {
  if(args.Length!=1)throw new ArgumentException("report path");
  var checks=new List<object>();var failures=new List<string>();
  void Check(bool pass,string name){checks.Add(new{name,passed=pass});if(!pass)failures.Add(name);Console.WriteLine((pass?"PASS ":"FAIL ")+name);}
  string error=null;
  try {
   Type rt=typeof(Plugin).Assembly.GetType("ByzantineBorderRiderActions.Runtime",true);
   Type bt=rt.GetNestedType("Bound",F),ct=rt.GetNestedType("Clock",F);
   var map=(IDictionary)rt.GetField("bound",F).GetValue(null);
   var clocks=(IDictionary)rt.GetField("clocks",F).GetValue(null);
   string previewHash=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(typeof(Fixture).Assembly.Location))).ToLowerInvariant();
   object bridge=Activator.CreateInstance(typeof(Plugin).Assembly.GetType("ByzantineBorderRiderActions.PreviewBridge",true),F,null,new object[]{previewHash},null);
   MethodInfo late=typeof(Driver).GetMethod("LateUpdate",F);var driver=new Driver();
   foreach(var item in new[]{
     (Name:"unsupported_lower",Upper:false,File:40,Image:64,Other:false,Replacement:false),
     (Name:"unsupported_upper",Upper:true,File:18,Image:8,Other:false,Replacement:false),
     (Name:"empty_file",Upper:false,File:0,Image:64,Other:false,Replacement:false),
     (Name:"empty_image",Upper:true,File:18,Image:0,Other:false,Replacement:false),
     (Name:"third_party_lower",Upper:false,File:40,Image:64,Other:true,Replacement:false),
     (Name:"third_party_upper",Upper:true,File:18,Image:8,Other:true,Replacement:false),
     (Name:"replacement_global",Upper:false,File:40,Image:64,Other:false,Replacement:true)}) {
    map.Clear();clocks.Clear();Fixture.Tags.Clear();SpriteMapping.StockCalls=0;SpriteMapping.LastRequest.Clear();SpriteMapping.PostStock=null;
    MonoMod.RuntimeDetour.Hook.Current=null;Time.realtimeSinceStartup=0;
    rt.GetField("failed",F).SetValue(null,false);rt.GetField("ready",F).SetValue(null,true);rt.GetField("scanned",F).SetValue(null,0d);
    rt.GetField("bridge",F).SetValue(null,bridge);var bank=new ArtBank("unused");rt.GetField("bank",F).SetValue(null,bank);
    var log=new BepInEx.Logging.ManualLogSource();rt.GetField("log",F).SetValue(null,log);
    var original=rt.GetField("original",F);original.SetValue(null,Delegate.CreateDelegate(original.FieldType,typeof(SpriteMapping).GetMethod("Stock")));
    var chimp=new Chimp{objectID=1};Fixture.Bind(chimp);Fixture.Tags.Add(101);
    GameUnitManagerAPI.Instance.Set(1,new GameUnit{r_GlobalId=item.Replacement?202u:101u,r_UnitChimp=(eChimps)74,r_ControllableForPlayerId=1});
    SpriteRenderer renderer=item.Upper?chimp.sprRenderer2:chimp.sprRenderer;
    var privateSprite=new Sprite{name="BR-owned"};var privateMaterial=new Material(Shader.Find("Unlit/TeamColour"));
    var otherSprite=new Sprite{name="AnotherMod"};var otherMaterial=new Material(Shader.Find("Unlit/TeamColour"));
    renderer.sprite=item.Other?otherSprite:privateSprite;renderer.sharedMaterial=item.Other?otherMaterial:privateMaterial;
    object binding=Activator.CreateInstance(bt,true);
    Set(binding,"Id",1);Set(binding,"Global",101);Set(binding,"Chimp",chimp);Set(binding,"File",item.Upper?194:199);Set(binding,"Image",1204);
    Set(binding,"Colour",1);Set(binding,"Action","riding");Set(binding,"Sprite",privateSprite);map.Add(renderer,binding);
    clocks.Add(101,Activator.CreateInstance(ct,true));
    if(item.Upper){chimp.file2=item.File;chimp.image2=item.Image;}else{chimp.file1=item.File;chimp.image1=item.Image;}
    late.Invoke(driver,null);
    bool empty=item.File<=0||item.Image<=0;
    int expected=item.Other||empty?0:1;
    Check(SpriteMapping.StockCalls==expected,item.Name+"/original_once_or_empty_skip");
    if(item.Other)Check(ReferenceEquals(renderer.sprite,otherSprite)&&ReferenceEquals(renderer.sharedMaterial,otherMaterial),item.Name+"/third_party_output_preserved");
    else if(empty)Check(renderer.sprite==null&&renderer.sharedMaterial==null,item.Name+"/owned_empty_output_cleared");
    else {
     Check(SpriteMapping.LastRequest.TryGetValue(renderer,out var request)&&request==(item.File,item.Image),item.Name+"/current_native_request_forwarded");
     Check(!ReferenceEquals(renderer.sprite,privateSprite)&&!ReferenceEquals(renderer.sharedMaterial,privateMaterial),item.Name+"/owned_sprite_and_material_restored");
    }
    Check(map.Count==0,item.Name+"/retired_binding_removed");
    Check(clocks.Count==0,item.Name+"/unused_clock_removed");
    Check(bank.TrimInputs.Count==1&&bank.TrimInputs[0].Count==0,item.Name+"/no_retired_action_retained");
    int calls=SpriteMapping.StockCalls;late.Invoke(driver,null);
    Check(SpriteMapping.StockCalls==calls&&map.Count==0,item.Name+"/second_tick_has_no_duplicate_restore");
    Check(!log.Messages.Any(x=>x.Contains("disabled")||x.Contains("refused")),item.Name+"/no_hidden_failure_cleanup");
   }
  }catch(Exception ex){error=ex.ToString();Console.Error.WriteLine(error);}
  bool passed=failures.Count==0&&error==null;
  File.WriteAllText(args[0],JsonSerializer.Serialize(new{schema="actual_owner_layer_retirement_checks/1",passed,failures,error,checks,
    boundary="Actual current owner whole Plugin.cs, PreviewBridge.cs and ActionRouter.cs compiled directly. Existing maintained Border checks Boundary.cs/Fixture.cs supply fake Unity/native identity/original painter and hash-checked Preview member contracts. Only art-bank data/Trim and unused bootstrap are explicit additional world boundaries; loader/Get/Sprite/Awake throw if entered. Actual Driver.LateUpdate -> Runtime.Tick -> existing Restore executes; no prototype Plugin, clocks, camera, variants, SDK production build, native or game acceptance."},new JsonSerializerOptions{WriteIndented=true})+"\n");
  return passed?0:1;
 }
}
