using ByzantineUnits;
if(!UnitCatalog.TryFind("byzantine:vanguard",null,out var variant))throw new Exception("missing actual Vanguard catalogue");
string[] paints={"chevrons_white","chevrons_gold","diagonal_white","diagonal_gold","cross_bs_gold","four_discs_gold","crescent_star","flower_border","chi_rho_gold"};
string[]? keys=null;int total=0;
foreach(string shape in new[]{"kite","triangular"})foreach(string paint in paints)
{
 string path=Path.Combine(args[0],"units","Vanguard","shields");
 if(shape=="triangular")path=Path.Combine(path,shape);
 var atlas=AtlasManifest.ReadVerified(Path.Combine(path,paint,"body_skirmisher"),variant);
 var current=atlas.Frames.Select(f=>$"{f.Slot}:{f.Alternate}").Order().ToArray();
 if(keys!=null&&!current.SequenceEqual(keys))throw new Exception("coverage differs: "+shape+"/"+paint);
 keys=current;total+=atlas.Frames.Count;
 if(current.Length!=3288||atlas.Frames.Count(f=>f.Alternate)!=512)throw new Exception("modern bank count differs");
 foreach(int slot in Enumerable.Range(768,120))if(!atlas.Frames.Any(f=>f.Slot==slot&&!f.Alternate))throw new Exception("dig missing: "+slot);
 if(!atlas.Frames.Any(f=>f.Slot==4575)||!atlas.Frames.Any(f=>f.Slot==3551))throw new Exception("idle/cheer incomplete");
 Console.WriteLine($"PASS actual production manifest {shape}/{paint}: {current.Length} keys, {atlas.Manifest.Pages.Count} pages");
}
var full=AtlasManifest.ReadVerified(Path.Combine(args[0],"units","Vanguard","body_skirmisher"),variant);
Console.WriteLine($"PASS18 identical-key banks; {total} total keys; default {full.Frames.Count} keys. Native game output not tested.");
