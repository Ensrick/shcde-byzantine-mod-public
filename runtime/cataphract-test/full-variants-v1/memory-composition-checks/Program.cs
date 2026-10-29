using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using ByzantineCataphractVariants;
internal static class Program
{
 static Dictionary<string,NativeLayer> Load(string root,int phase,int face)
 {
  string prefix=$"p{phase}_f{face}_";var result=new Dictionary<string,NativeLayer>();
  foreach(string file in Directory.GetFiles(root,prefix+"*.cly"))using(var stream=File.OpenRead(file))result.Add(Path.GetFileName(file).Substring(prefix.Length).Replace(".cly",""),NativeLayer.Read(stream,checked((int)stream.Length)));
  if(result.Count!=74)throw new Exception("All74 actual components required");return result;
 }
 static void Main(string[] args)
 {
  if(args.Length!=3||File.Exists(args[2]))throw new ArgumentException("left packet directory, right packet directory, new result path");
  int count=0,exact=0,maxColour=0,maxMask=0,extentChanges=0;long colourChanges=0,maskChanges=0;
  var examples=new List<object>();byte[] shadow=new byte[384*384];
  foreach(int phase in new[]{111,112})foreach(int face in new[]{0,2,4,6})
  {
   var left=Load(args[0],phase,face);var right=Load(args[1],phase,face);
   foreach(string style in new[]{"lamellar","scale"})foreach(string finish in new[]{"steel","fire_gilded"})foreach(string coat in new[]{"Bay","Black","IronGrey","Chestnut","Palomino","White"})for(int shield=0;shield<23;shield++)foreach(int palette in new[]{0,4,6})
   {
    string core="core_"+style+"_"+finish+(palette==6?"_black":""),s="shield_"+shield.ToString("D2");if(palette==6)s+="_black";else if(palette==4&&left.ContainsKey(s+"_yellow"))s+="_yellow";
    var a=NativeComposer.Compose(new[]{left[core],left["horse_"+coat],left[s]},shadow,384,384,240);var b=NativeComposer.Compose(new[]{right[core],right["horse_"+coat],right[s]},shadow,384,384,240);count++;
    if(a.Width!=b.Width||a.Height!=b.Height||a.Left!=b.Left||a.Top!=b.Top){extentChanges++;continue;}
    int changedColour=0,changedMask=0;
    for(int p=0;p<a.Colour.Length;p++){int d=Math.Abs(a.Colour[p]-b.Colour[p]);if(d!=0){changedColour++;maxColour=Math.Max(maxColour,d);}d=Math.Abs(a.Mask[p]-b.Mask[p]);if(d!=0){changedMask++;maxMask=Math.Max(maxMask,d);}}
    colourChanges+=changedColour;maskChanges+=changedMask;if(changedColour==0&&changedMask==0)exact++;else if(examples.Count<12)examples.Add(new{phase,face,style,finish,coat,shield,palette,changedColour,changedMask});
   }
  }
  var result=new{actualProductionCompositor=true,comparisons=count,exactColourMaskAndExtents=exact,extentChanges,changedColourBytes=colourChanges,changedMaskBytes=maskChanges,maxColourByteDifference=maxColour,maxMaskByteDifference=maxMask,examples,limits="Two phases/four facings, all6coats/23shields/four armor looks/three palette classes. Zero projected-shadow input; no full-action/native-game/author acceptance."};
  string text=JsonSerializer.Serialize(result,new JsonSerializerOptions{WriteIndented=true});File.WriteAllText(args[2],text);Console.WriteLine(text);
 }
}
