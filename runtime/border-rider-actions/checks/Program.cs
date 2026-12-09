using Mono.Cecil;
var game = args[0];
if(game=="export-demand"){ExportDemand.Write(args[1]);return;}
if(game=="export-alias-table"){ExportDemand.VerifyAtlas(args[1],args[2]);return;}
if(game=="r170-early-save"){EarlyAppearanceChecks.Run(args[1]);return;}
if(game=="r170-bad-bridge-save"){EarlyAppearanceChecks.Run(args[1],true);return;}
if(game=="r166-variants"){R166VariantChecks.Run();return;}
if(game=="r164"){R164Checks.Run(args[1]);return;}
if(game=="r164-playback"){R164Playback.Write(args[1]);return;}
if(game=="playback"){PlaybackPlan.Write(args[1]);return;}
if(game=="lifecycle"){LifecycleChecks.Run(args[1]);return;}
if(args.Length>1 && args[1]=="test"){RouteChecks.Run(game,args.Length>2?args[2]:null);return;}
foreach (var (path, names) in new [] {
 ("BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll", new[]{"ByzantinePreview.SpriteSwap", "ByzantinePreview.BorderRiderPlacement"}),
 ("Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll",new[]{"Chimp","SpriteMapping","spriteLoader","EngineInterface"}),
 ("BepInEx/plugins/000shcdese/SHCDESE.dll",new[]{"SHCDESE.Interop.GameUnit"}) }) {
 using var mod=ModuleDefinition.ReadModule(Path.Combine(game,path));
 foreach(var name in names) {
  var t=mod.GetType(name); if(t==null){Console.WriteLine("MISSING "+name);continue;}
  Console.WriteLine("TYPE "+t.FullName);
  foreach(var f in t.Fields.Where(f=>name!="SHCDESE.Interop.GameUnit" || f.Name.StartsWith("r_"))) Console.WriteLine("  FIELD "+f.FieldType.FullName+" "+f.Name);
  foreach(var p in t.Properties) Console.WriteLine("  PROPERTY "+p.PropertyType.FullName+" "+p.Name);
  foreach(var m in t.Methods.Where(m=>m.Name.Contains("BodySprite")||m.Name.Contains("Identity")||m.Name.Contains("IsArmed")||m.Name.Contains("Color")||m.Name.Contains("Colour"))) {Console.WriteLine("  METHOD "+m.FullName);if(m.Name=="SetBodySprite")foreach(var il in m.Body.Instructions)Console.WriteLine("    "+il);}
  foreach(var n in t.NestedTypes.Where(n=>n.Name=="Binding")) foreach(var f in n.Fields) Console.WriteLine("  BINDING "+f.FieldType.FullName+" "+f.Name);
 }
}
