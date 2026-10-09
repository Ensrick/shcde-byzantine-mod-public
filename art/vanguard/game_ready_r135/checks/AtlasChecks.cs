using ByzantineUnits;
if(!UnitCatalog.TryFind("byzantine:vanguard",null,out var variant))throw new Exception("missing actual Vanguard catalogue");
string[] patterns={"chevrons_white","chevrons_gold","diagonal_white","diagonal_gold","cross_bs_gold","four_discs_gold","crescent_star","flower_border","chi_rho_gold"};
string[] keys=null;int frames=0;
foreach(string key in patterns)
{
 var atlas=AtlasManifest.ReadVerified(Path.Combine(args[0],"units","Vanguard","shields",key,"body_skirmisher"),variant);
 var current=atlas.Frames.Select(f=>$"{f.Slot}:{f.Alternate}").Order().ToArray();
 if(keys!=null&&!current.SequenceEqual(keys))throw new Exception("variant coverage differs: "+key);
 keys=current;frames+=atlas.Frames.Count;
 if(!atlas.Frames.Any(f=>f.Slot==4575)||!atlas.Frames.Any(f=>f.Alternate)||!atlas.Frames.Any(f=>f.Slot>=3200&&f.Slot<3552))throw new Exception("required bank coverage missing: "+key);
 Console.WriteLine($"PASS actual production manifest {key}: {atlas.Frames.Count} keys, {atlas.Manifest.Pages.Count} pages");
}
var full=AtlasManifest.ReadVerified(Path.Combine(args[0],"units","Vanguard","body_skirmisher"),variant);
Console.WriteLine($"PASS nine identical-key appearance banks, {frames} total keys; default {full.Frames.Count} keys");
