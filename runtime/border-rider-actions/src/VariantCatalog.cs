using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineBorderRiderActions
{
 internal sealed class VariantCatalog
 {
  internal static readonly string[] Coats={"Bay","Black","IronGrey","Chestnut","Palomino","White"};
  internal static readonly string[] Shields={"chi_rho","flower_border","crescent_star","tetragrammatic_cross","four_discs_cross","scalloped_star","diamond_ring"};
  private readonly Dictionary<string,string> directories=new Dictionary<string,string>(StringComparer.Ordinal);
  internal VariantCatalog(string root,IEnumerable<ArtBank.Track> tracks)
  {
   var proof=new Dictionary<string,string>(StringComparer.Ordinal);
   foreach(string line in File.ReadAllLines(Path.Combine(root,"variant-contract.tsv")))
   {var p=line.Split('\t');if(p.Length!=2||proof.ContainsKey(p[0]))throw new InvalidDataException("Invalid variant proof.");proof.Add(p[0],p[1]);}
   foreach(var item in new[]{("schema","border-rider-variants-r166/1"),("complete_actions","29"),("coat_options","6"),("shield_options","7"),("layer_entries","377"),("layout","base-exact"),("selection","independent-saved-pools6+7")})
    if(!proof.TryGetValue(item.Item1,out string v)||v!=item.Item2)throw new InvalidDataException("Missing complete variant proof: "+item.Item1);
   if(!File.Exists(Path.Combine(root,"variants.json")))throw new InvalidDataException("Missing variant export evidence.");
   var actions=tracks.ToDictionary(t=>t.Name,StringComparer.Ordinal);
   string[] lines=File.ReadAllLines(Path.Combine(root,"variant-catalog.tsv"));
   if(lines.Length==0||lines[0]!="axis\tkey\taction\tlayer\tdirectory")throw new InvalidDataException("Invalid variant catalog header.");
   foreach(string line in lines.Skip(1))
   {
    string[] p=line.Split('\t');if(p.Length!=5||!actions.TryGetValue(p[2],out var track))throw new InvalidDataException("Unknown variant action.");
    int layer=p[0]=="coat"?0:p[0]=="shield"?1:-1;
    if(layer<0||!(layer==0?Coats:Shields).Contains(p[1])||p[3]!=(layer==0?"lower":"upper"))throw new InvalidDataException("Unknown variant axis/key/layer.");
    string expected=p[1]==(layer==0?Coats[0]:Shields[0])?p[2]+"/"+p[3]:"variants/"+p[0]+"/"+p[1]+"/"+p[2]+"/"+p[3];
    if(p[4]!=expected)throw new InvalidDataException("Noncanonical variant directory.");
    string key=Key(p[2],layer,p[1]);if(directories.ContainsKey(key))throw new InvalidDataException("Duplicate variant entry.");
    string dir=Path.Combine(root,p[4]),baseline=Path.Combine(root,p[2],p[3]);
    if(!File.ReadAllBytes(Path.Combine(dir,"frames.tsv")).SequenceEqual(File.ReadAllBytes(Path.Combine(baseline,"frames.tsv"))))throw new InvalidDataException("Variant changed frame layout/pivots.");
    for(int page=0;page<track.Sizes[layer].Count;page++)foreach(string suffix in new[]{".png","_m.png"})
     if(AssetContract.Size(Path.Combine(dir,"page"+page+suffix))!=track.Sizes[layer][page])throw new InvalidDataException("Variant changed atlas dimensions.");
    if(File.Exists(Path.Combine(dir,"page"+track.Sizes[layer].Count+".png")))throw new InvalidDataException("Unexpected variant page.");
    directories.Add(key,dir);
   }
   if(directories.Count!=377)throw new InvalidDataException("All six coats/seven shields are required for all29 actions.");
   foreach(var action in actions.Keys)for(int layer=0;layer<2;layer++)foreach(var key in layer==0?Coats:Shields)
    if(!directories.ContainsKey(Key(action,layer,key)))throw new InvalidDataException("Missing variant: "+action+"/"+key);
  }
  internal static string Key(string action,int layer,string variant)=>action+"|"+layer+"|"+variant;
  internal string Directory(string action,int layer,Appearance appearance)
   =>directories[Key(action,layer,layer==0?Coats[appearance.Coat]:Shields[appearance.Shield])];
 }
}
