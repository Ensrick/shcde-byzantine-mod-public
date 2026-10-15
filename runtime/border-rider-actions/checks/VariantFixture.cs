using ByzantineBorderRiderActions;
using System.Security.Cryptography;
using System.Text.Json;

// Synthetic one-pixel archive boundary ONLY. Checks structural gates/runtime
// routing; this is never an art export receipt or evidence of visual variety.
internal static class VariantFixture
{
 internal static void Populate(string assets)
 {
  var entries=new List<object>();var catalog=new System.Text.StringBuilder("axis\tkey\taction\tlayer\tdirectory\n");
  foreach(string line in File.ReadAllLines(Path.Combine(assets,"catalog.tsv")))
  {
   var a=line.Split('\t');string action=a[0];
   foreach(string axis in new[]{"coat","shield"})
   {
    string layer=axis=="coat"?"lower":"upper";string[] keys=axis=="coat"?VariantCatalog.Coats:VariantCatalog.Shields;
    foreach(string key in keys)
    {
     bool alias=key==keys[0];string relative=alias?action+"/"+layer:"variants/"+axis+"/"+key+"/"+action+"/"+layer;
     string dir=Path.Combine(assets,relative);Directory.CreateDirectory(dir);
     if(!alias)foreach(string name in new[]{"frames.tsv","page0.png","page0_m.png"})File.Copy(Path.Combine(assets,action,layer,name),Path.Combine(dir,name),true);
     var files=Directory.GetFiles(dir).ToDictionary(Path.GetFileName,p=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))).ToLowerInvariant());
     entries.Add(new{axis,key,action,layer,directory=relative,alias,frames=int.Parse(a[1])*8,alpha_and_layout_exact=true,changed_rgb_pixels=alias?0:1,files});
     catalog.AppendLine(string.Join("\t",axis,key,action,layer,relative));
    }
   }
  }
  File.WriteAllText(Path.Combine(assets,"variants.json"),JsonSerializer.Serialize(new{schema="border-rider-variants-r166/1",complete=true,coats=VariantCatalog.Coats,shields=VariantCatalog.Shields,selection="independent remaining pools6+7; exact persisted unit choices and future pools",layers=entries,synthetic_fixture=true}));
  File.WriteAllText(Path.Combine(assets,"variant-catalog.tsv"),catalog.ToString());
  File.WriteAllText(Path.Combine(assets,"variant-contract.tsv"),"schema\tborder-rider-variants-r166/1\ncomplete_actions\t29\ncoat_options\t6\nshield_options\t7\nlayer_entries\t377\nlayout\tbase-exact\nselection\tindependent-saved-pools6+7\n");
 }
}
