using ByzantineAbiGuard;
using System;
using System.IO;
using System.Linq;

// usage: GuardChecks <game folder> [expected broken assembly name]...
// Prints one line per plugin assembly exactly as the in-game guard classifies it, then
// "MATCH" when the set of incompatible assemblies equals the expected set (pass the names
// AbiCheck reports as BROKEN for the same game state), "MISMATCH" otherwise (exit 2).
var game = args[0];
var expected = args.Skip(1).ToHashSet(StringComparer.OrdinalIgnoreCase);
var data = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Managed");
var start = DateTime.UtcNow;
using var scanner = new LinkScanner(data, Path.Combine(game, "BepInEx", "core"), Path.Combine(game, "BepInEx", "plugins"));
var broken = new System.Collections.Generic.HashSet<string>(StringComparer.OrdinalIgnoreCase);
int n = 0;
foreach (var path in scanner.Targets())
{
    var r = scanner.Check(path);
    if (r == null) continue;
    n++;
    Console.WriteLine($"{(r.Missing.Count == 0 ? "OK          " : "INCOMPATIBLE")} {r.Assembly} {r.Version} ({r.Missing.Count})");
    foreach (var m in r.Missing.Take(5)) Console.WriteLine("    " + m);
    if (r.Missing.Count > 0) broken.Add(r.Assembly);
}
Console.WriteLine($"{n} assemblies, {broken.Count} incompatible, SE {scanner.ScriptExtenderVersion}, {(DateTime.UtcNow - start).TotalMilliseconds:0} ms");
bool match = broken.SetEquals(expected);
Console.WriteLine(match ? "MATCH: the guard's verdicts equal the expected set" : "MISMATCH: expected [" + string.Join(",", expected) + "] got [" + string.Join(",", broken) + "]");
return match ? 0 : 2;
