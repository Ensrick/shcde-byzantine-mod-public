using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;

// Executes the actual installed compiled selectors. Native identity/AI reads,
// renderer assignment and Unity output are explicitly outside this boundary.
if (args.Length != 3) throw new Exception("installed.dll frames.tsv receipt.json");
Assembly installed = Assembly.LoadFile(Path.GetFullPath(args[0]));
Type Type(string name) => installed.GetType("ByzantineUnits." + name, true);
MethodInfo Method(string name, string member) => Type(name).GetMethod(member, BindingFlags.Public | BindingFlags.Static);
var patterns = Method("SentinelSlots", "Pattern");
var slots = Method("SentinelSlots", "ArtSlot");
var remap = Method("SlotRemap", "ArtSlot");
var melee = Method("SentinelMeleeAnimation", "ArtSlot");
var ranged = Method("SentinelRangedAnimation", "ArtSlot");
var normal = new HashSet<int>(File.ReadLines(args[1]).Skip(1).Select(s => s.Split('\t')).Where(f => f[1] == "0").Select(f => int.Parse(f[0])));
Func<int, bool> has = normal.Contains;
int[] globals = new int[7];
for (int global = 1; globals.Any(g => g == 0); global++)
{
    int bank = (int)patterns.Invoke(null, new object[] {global});
    if (globals[bank] == 0) globals[bank] = global;
}
int cases = 0;
foreach (int global in globals)
foreach ((int state, int first) in new[] {(111,1176),(113,1368),(114,1560),(115,1560),(116,1560)})
foreach (int facing in Enumerable.Range(0,8))
{
    object ms = Activator.CreateInstance(Type("SentinelMeleeAnimation").GetNestedType("State"));
    object rs = Activator.CreateInstance(Type("SentinelRangedAnimation").GetNestedType("State"));
    long tick = 0;
    int Select(int owner, int native)
    {
        int fallback = (int)remap.Invoke(null, new object[] {18,native,owner,facing,has});
        fallback = (int)slots.Invoke(null, new object[] {native,fallback,owner,0,global,false,has});
        object[] ma = {ms,tick,global,owner,native,facing,fallback,has};
        fallback = (int)melee.Invoke(null,ma); ms=ma[0];
        object[] ra = {rs,tick,global,owner,native,facing,0,true,fallback,has,owner};
        fallback = (int)ranged.Invoke(null,ra); rs=ra[0];
        tick += 3;
        return fallback;
    }
    // Enter from a real initialized shot, including a living enemy target.
    Select(4,256+facing); Select(5,320+facing); Select(6,384+facing);
    int bank = (int)patterns.Invoke(null,new object[] {global});
    foreach (int phase in Enumerable.Range(0,24))
    {
        int native = first+phase*8+facing;
        int chosen = Select(state,native);
        if (chosen != native+bank*2048) throw new Exception($"Death replaced: state={state},bank={bank},phase={phase},facing={facing},actual={chosen}");
        cases++;
    }
    int corpse = first+23*8+facing;
    if (Select(110,corpse) != corpse+bank*2048) throw new Exception("Corpse remapped");
    cases++;
}
var receipt = new { passed=true, cases, version=installed.GetName().Version.ToString(),
    installedSHA256=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(args[0]))).ToLowerInvariant(),
    frameTableSHA256=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(args[1]))).ToLowerInvariant(),
    compiledMethods=new[] {remap.ToString(),slots.ToString(),melee.ToString(),ranged.ToString()},
    coverage="All seven patterns, eight facings,24 phases plus corpse, native111/113/114/115/116, entered from initialized ranged shot with living target",
    limits="Native identity/AI reads, callback invocation, Mono lifecycle, material/cutaway and final Unity output are not exercised; author live report remains open" };
File.WriteAllText(args[2],JsonSerializer.Serialize(receipt,new JsonSerializerOptions {WriteIndented=true}));
Console.WriteLine($"PASS {cases} actual compiled installed death/corpse selector cases; live output unverified");
