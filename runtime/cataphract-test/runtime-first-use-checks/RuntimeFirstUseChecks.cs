// Actual production Runtime/ArtBank/CatDdsBank, with the same external boundaries as existing fixtures.
// The sole test injection replaces Runtime's initialized empty PNG bank with a real DDS bank backed by
// controlled tiny header I/O. It does not replace Runtime, its draw decision, identity bridge or Tick.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.InteropServices;
using ByzantineCataphractTest;
using ByzantineUnits;
using UnityEngine;
internal static class RuntimeFirstUseChecks
{
 private static int checks;
 private static void Check(bool good,string message){checks++;if(!good)throw new InvalidOperationException(message);}
 private sealed class AsyncIo:CatDdsBank.IPrefetchPageIo
 {
  internal int Ready=1,Requests,States,Loads;internal bool FailMask;internal readonly List<Texture2D> Made=new List<Texture2D>();
  public void Inspect(string path,int width,int height,bool colour){}
  public void Prefetch(string path,string hash,int width,int height){Requests++;}
  public int State(string path,string hash,int width,int height){States++;return Ready;}
  public Texture2D Load(string path,string hash,int width,int height,string name){Loads++;if(FailMask&&name.EndsWith("_mask",StringComparison.Ordinal))throw new InvalidDataException("Controlled Runtime mask refusal");var t=new Texture2D(width,height,TextureFormat.BC7,false){name=name,isReadable=false};Made.Add(t);return t;}
  public bool TryLoad(string path,string hash,int width,int height,string name,out Texture2D texture){texture=null;if(Ready!=2)return false;texture=Load(path,hash,width,height,name);return true;}
 }
 public static int Main(string[] args)
 {
  try { Run(args);Console.WriteLine("PASS actual Runtime deferred lifecycle "+checks+" checks; Unity/native/MonoMod/IPageIo are controlled boundaries, not native acceptance.");return 0; }
  catch(Exception error){Console.Error.WriteLine(error);return 1;}
  finally{foreach(IntPtr pointer in SHCDESE.API.GameUnitManagerAPI.Instance.Units.Values)Marshal.FreeHGlobal(pointer);}
 }
 private static void Frame(int value){Time.frameCount=value;Time.realtimeSinceStartup=value/60f;}
 private static unsafe void Owner(Chimp c,int owner){((SHCDESE.API.GameUnit*)SHCDESE.API.GameUnitManagerAPI.Instance.Units[c.objectID])->r_ControllableForPlayerId=owner;}
 private static void Paint(Chimp c)=>SpriteMapping.SetBodySprite(c.sprRenderer,c.file1,c.image1,c.colour1,c.altFrame1Set,c.chopFeet,c.transparency);
 private static void Run(string[] args)
 {
  if(args.Length!=2)throw new ArgumentException("Expected previously verified tiny bound-template and fresh output");
  if(Directory.Exists(args[1]))throw new InvalidDataException("Fresh output required");Directory.CreateDirectory(args[1]);Lifecycle.Assets(Path.Combine(args[1],"art"),false);
  var log=new BepInEx.Logging.ManualLogSource();Runtime.Begin(log,args[1]);Runtime.Tick();Check(log.Lines.Any(x=>x.Contains("art-route-ready")),"actual Runtime initialization and hook installation");
  var io=new AsyncIo();var dds=new ArtBank(args[0],io,true);var field=typeof(Runtime).GetField("bank",BindingFlags.Static|BindingFlags.NonPublic);var original=(ArtBank)field.GetValue(null);field.SetValue(null,dds);original.Dispose();
  var units=new List<Chimp>();Frame(100);AppDomain.CurrentDomain.SetData(ByzantineStartupArt.FirstUseBudget.Slot,null);
  for(int i=1;i<=1000;i++){var made=Lifecycle.Unit(i,10000+i,1,true);units.Add(made.Item1);Paint(made.Item1);}
  Check(io.Loads==0&&io.Requests==2&&io.States==1,"1000 real pending renderers share one background request/poll per page/frame");
  Check(units.All(c=>c.sprRenderer.sprite.name.StartsWith("ByzantineUnits_body_knight-")),"first sight retains Units art while I/O waits");
  Frame(101);io.Ready=2;AppDomain.CurrentDomain.SetData(ByzantineStartupArt.FirstUseBudget.Slot,101);Runtime.Tick();Check(io.Loads==0,"actual Tick honours another plugin's upload slot");
  Frame(102);Runtime.Tick();Check(io.Loads==1&&units.All(c=>c.sprRenderer.sprite.name.StartsWith("ByzantineUnits_body_knight-")),"first free Tick uploads only unpublished colour");
  Frame(103);Runtime.Tick();Check(io.Loads==2&&units.All(c=>c.sprRenderer.sprite.name.StartsWith("CAT_TEST_lance_rest_")),"next Tick atomically publishes exact saved lance art for all1000units");
  var ghost=new SpriteRenderer{name="cursor"};UnitSprites.placement.ArmedVariant=new UnitVariant{Key="byzantine:cataphract"};Frame(104);io.Ready=1;SpriteMapping.SetBodySprite(ghost,44,385,2,false,0,0);Check(ghost.sprite.name.StartsWith("ByzantineUnits_body_knight-"),"pending ghost initially retains original Units cursor art");
  Frame(105);io.Ready=2;Runtime.Tick();Check(io.Loads==3&&ghost.sprite.name.StartsWith("ByzantineUnits_body_knight-"),"pending ghost retries colour from actual Tick without another paint call");
  Frame(106);Runtime.Tick();Check(io.Loads==4&&ghost.sprite.name.StartsWith("CAT_TEST_mace_rest_"),"pending ghost retries mask and publishes original editor action");
  var live=units[0];var held=live.sprRenderer.sprite;var heldMaterial=live.sprRenderer.sharedMaterial;Frame(107);io.Ready=1;live.image1=1;live.chopFeet=20;live.transparency=128;Owner(live,4);Paint(live);
  Check(ReferenceEquals(held,live.sprRenderer.sprite),"new action's pending page retains prior assigned Cat frame after original forward");
  Check(live.sprRenderer.color.r==4&&Math.Abs(live.sprRenderer.color.a-(1-128/255f))<0.00001f&&live.sprRenderer.sharedMaterial.Floats["_SpriteCutoff"]==.45f&&ReferenceEquals(heldMaterial.Textures["_TeamMask"],live.sprRenderer.sharedMaterial.Textures["_TeamMask"]),"CAT-PERF-01 pending presentation keeps current owner transparency cutoff on held original texture pair");
  Frame(108);io.Ready=2;Runtime.Tick();Check(ReferenceEquals(held,live.sprRenderer.sprite),"partial next-action colour never becomes visible");
  Frame(109);Runtime.Tick();Check(live.sprRenderer.sprite.name.StartsWith("CAT_TEST_lance_walk_"),"actual Tick completes next action's requested source frame");
  Frame(110);io.Ready=1;live.image1=577;Paint(live);UnitSprites.placement.Globals.Remove(live.objectID);Runtime.Tick();Check(live.sprRenderer.sprite.name=="NATIVE_576","identity removal during deferral restores current ordinary native request");
  UnitSprites.placement.ArmedVariant=null;Runtime.Tick();Check(ghost.sprite==null,"dismissed pending-capable ghost clears orphaned renderer");
  var failure=units[1];Frame(111);io.Ready=2;failure.image1=577;Paint(failure);var pendingColour=io.Made.Last();io.FailMask=true;Frame(112);Runtime.Tick();
  Check(log.Lines.Any(x=>x.Contains("presentation disabled"))&&MonoMod.RuntimeDetour.Hook.Active==null,"actual Runtime failure path disables presentation and removes its hook");
  Check(pendingColour.Destroyed,"actual Runtime failure disposes unpublished colour resource");
 }
}
