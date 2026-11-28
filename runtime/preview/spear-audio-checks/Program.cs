using ByzantinePreview;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection.Metadata;
using System.Reflection.PortableExecutable;
using System.Text.Json;

void Check(bool pass, string label) { if (!pass) throw new Exception(label); }
var cadence = new SpearImpactCadence();
for (int contact = 0; contact < 100; contact++)
    for (uint attacker = 1; attacker <= 20; attacker++)
        Check(cadence.ShouldPlay(attacker) == (contact % 2 == 0), "cadence must alternate independently per attacker");
Check(cadence.ShouldPlay(501) && !cadence.ShouldPlay(501) && cadence.ShouldPlay(502), "new/recycled identities share cadence");
cadence.Clear();
Check(cadence.ShouldPlay(502), "map reset must reset cadence");
Console.WriteLine("PASS: 2,000 interleaved contacts alternate per attacker; new identities and map resets start with playback.");
var hits = new SpearHitShuffle(17);
int previous = -1;
for (int bag = 0; bag < 1000; bag++)
{
    var seen = new HashSet<int>();
    for (int i = 0; i < 16; i++)
    {
        int clip = hits.Next(0, 16);
        Check(clip != previous && seen.Add(clip), "repeated audible impact");
        previous = clip;
    }
    Check(seen.Count == 16, "missing clip from audible bag");
}
for (int seed = 0; seed < 100; seed++)
{
    var kills = new SpearKillMix(seed);
    for (int bag = 0; bag < 100; bag++)
    {
        int spear = 0, native = 0;
        for (int i = 0; i < 3; i++)
        {
            // Noneligible audio must not consume the next kill's choice.
            Check(kills.Next(182) == 182 && kills.Next(112) == 112 && kills.Next(120) == 120,
                "female/siege/pain audio changed");
            int original = (bag + i) % 2 == 0 ? 240 : 241;
            int result = kills.Next(original);
            if (result == original) native++;
            else { Check(result == (original == 240 ? 118 : 153), "wrong spear death bank"); spear++; }
        }
        Check(spear == 2 && native == 1, "kill mix is not 2 spear to 1 native");
    }
}
for (int id = 0; id < 329; id++)
{
    int expected = id == 240 ? 118 : id == 241 ? 153 : id == 186 || id == 242 ? 187 : id;
    Check(SpearKillMix.SpearEquivalent(id) == expected, "unexpected sound mapping " + id);
}
var special = new SpearKillMix(42); int specials = 0;
for (int i = 0; i < 3; i++) if (special.Next(i % 2 == 0 ? 186 : 242) == 187) specials++;
Check(specials == 2, "special victim polearm mix");
// PRV-05: special-victim cues arrive at the attacker's tile (186 for Pikeman carriers = Hoplites, 242 for
// types 3/55/84); every other eligible kill cue at the victim's tile.
int tileChecks = 0;
foreach (int sound in new[] { 240, 241, 186, 242 })
{
    Check(SpearKillMix.AcceptsCueTile(sound, 10, 20, 10, 20, 11, 21), "victim-tile cue " + sound + " rejected"); tileChecks++;
    Check(SpearKillMix.AcceptsCueTile(sound, 7, 7, 7, 7, 7, 7), "shared-tile cue " + sound + " rejected"); tileChecks++;
}
Check(SpearKillMix.AcceptsCueTile(186, 11, 21, 10, 20, 11, 21), "Hoplite special-victim 186 at the attacker tile rejected (PRV-05)"); tileChecks++;
Check(SpearKillMix.AcceptsCueTile(242, 11, 21, 10, 20, 11, 21), "special-victim 242 at the attacker tile rejected"); tileChecks++;
foreach (int sound in new[] { 240, 241, 118, 153, 187, 182, 0 })
{
    Check(!SpearKillMix.AcceptsCueTile(sound, 11, 21, 10, 20, 11, 21), "non-special cue " + sound + " accepted at the attacker tile"); tileChecks++;
}
foreach (int sound in new[] { 186, 242, 240 })
{
    Check(!SpearKillMix.AcceptsCueTile(sound, 30, 40, 10, 20, 11, 21), "cue " + sound + " at an unrelated tile accepted"); tileChecks++;
    Check(!SpearKillMix.AcceptsCueTile(sound, 10, 21, 10, 20, 11, 22), "cue " + sound + " matching one coordinate accepted"); tileChecks++;
}
Console.WriteLine("PASS: " + tileChecks + " kill-cue tile cases (PRV-05 special-victim 186 at the attacker tile).");
Console.WriteLine("PASS: 16,000 impact selections cover every clip without adjacent repeats; 30,000 kill choices have exact shuffled 2:1 groups; both native spear death banks and special victim branch; other 325 banks unchanged by mapping.");
if (args.Length == 2)
{
    var before = Methods(args[0]); var after = Methods(args[1]);
    Check(before.Count == after.Count && before.All(pair => after.TryGetValue(pair.Key, out string value) && value == pair.Value),
        "rebuilt baseline method/signature/exception metadata differs from installed assembly");
    Console.WriteLine("PASS: all " + before.Count + " installed method bodies/signatures match the isolated rebuilt baseline (build metadata may differ).");
}

Dictionary<string, string> Methods(string path)
{
    using var stream = File.OpenRead(path); using var pe = new PEReader(stream);
    var md = pe.GetMetadataReader(); var result = new Dictionary<string, string>();
    string TypeName(TypeDefinitionHandle handle)
    {
        var definition = md.GetTypeDefinition(handle); var parent = definition.GetDeclaringType();
        return parent.IsNil ? md.GetString(definition.Namespace) + "." + md.GetString(definition.Name)
            : TypeName(parent) + "+" + md.GetString(definition.Name);
    }
    foreach (var th in md.TypeDefinitions)
    {
        var type = md.GetTypeDefinition(th); string owner = TypeName(th);
        foreach (var mh in type.GetMethods())
        {
            var method = md.GetMethodDefinition(mh);
            string key = owner + "/" + md.GetString(method.Name) + "/" + Convert.ToHexString(md.GetBlobBytes(method.Signature));
            if (method.RelativeVirtualAddress == 0) { result.Add(key, "abstract"); continue; }
            var body = pe.GetMethodBody(method.RelativeVirtualAddress);
            string locals = body.LocalSignature.IsNil ? "" : Convert.ToHexString(md.GetBlobBytes(md.GetStandaloneSignature(body.LocalSignature).Signature));
            result.Add(key, JsonSerializer.Serialize(new { IL = Convert.ToHexString(body.GetILBytes()), body.MaxStack,
                body.LocalVariablesInitialized, Locals = locals,
                Exceptions = body.ExceptionRegions.Select(e => new { e.Kind, e.TryOffset, e.TryLength, e.HandlerOffset, e.HandlerLength, e.FilterOffset, Catch = e.CatchType.IsNil ? 0 : System.Reflection.Metadata.Ecma335.MetadataTokens.GetToken(e.CatchType) }).ToArray() }));
        }
    }
    return result;
}
