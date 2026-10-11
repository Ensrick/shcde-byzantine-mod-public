using Mono.Cecil;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
if (args.Length != 3) throw new ArgumentException("<game> <sdk-before-sha256> <out>");
string game = Path.GetFullPath(args[0]), sdkHash = args[1];
var resolver = new DefaultAssemblyResolver(); resolver.AddSearchDirectory(Path.Combine(game,"BepInEx/core")); resolver.AddSearchDirectory(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed"));
foreach (var directory in Directory.GetDirectories(Path.Combine(game,"BepInEx/plugins"),"*",SearchOption.AllDirectories)) resolver.AddSearchDirectory(directory);
var rows = new List<object>(); int count = 0, exactPins = 0;
foreach (string file in Directory.GetFiles(Path.Combine(game,"BepInEx/plugins"),"*.dll",SearchOption.AllDirectories)) {
    ModuleDefinition module;
    try { module = ModuleDefinition.ReadModule(file,new ReaderParameters { AssemblyResolver=resolver }); } catch (BadImageFormatException) { continue; }
    using (module) {
        count++;
        if(module.Assembly.Name.Name == "ByzantineSdk") continue;
        var types = Types(module.Types).ToArray();
        var references = module.AssemblyReferences.Where(r => r.Name == "ByzantineSdk").Select(r=>r.FullName).ToArray();
        var deps = types.SelectMany(t=>t.CustomAttributes).Where(a=>a.AttributeType.FullName=="BepInEx.BepInDependency" && a.ConstructorArguments.Any(x=>x.Value as string == "byzantine.sdk")).Select(a=>a.ConstructorArguments.Select(v=>v.Value).ToArray()).ToArray();
        var literals = types.SelectMany(t=>t.Methods).Where(m=>m.HasBody).SelectMany(m=>m.Body.Instructions.Where(i=>i.Operand is string s && (s.Contains("ByzantineSdk",StringComparison.OrdinalIgnoreCase)||s.Equals(sdkHash,StringComparison.OrdinalIgnoreCase))).Select(i=> new { method=m.FullName,text=(string)i.Operand })).ToArray();
        byte[] bytes = File.ReadAllBytes(file);
        bool hashPin = Encoding.UTF8.GetString(bytes).Contains(sdkHash,StringComparison.OrdinalIgnoreCase) || Encoding.Unicode.GetString(bytes).Contains(sdkHash,StringComparison.OrdinalIgnoreCase);
        if(hashPin) exactPins++;
        if(references.Length>0 || deps.Length>0 || literals.Length>0 || hashPin) rows.Add(new { path=Path.GetRelativePath(game,file).Replace('\\','/'), sha256=Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant(), references, dependencies=deps, sdkLiterals=literals, exactBaselineHashPresent=hashPin });
    }
}
if(exactPins>0) throw new Exception("Installed consumer embeds exact prior SDK SHA; review before promotion.");
File.WriteAllText(args[2],JsonSerializer.Serialize(new { schema="sdk_consumer_audit/1", managedModulesScanned=count, exactSdkHashPins=exactPins, consumers=rows, result="PASS", boundary="Managed assembly references/dependency attributes/SDK-named literals and exact SDK SHA byte text audited. Arbitrary computed hashes or external unindexed data are not proven absent." },new JsonSerializerOptions {WriteIndented=true})+"\n");
Console.WriteLine($"PASS installed consumers: {count} managed modules scanned; {rows.Count} consumers; no embedded exact SDK SHA. See SDK literals/dependency minimums in receipt.");
static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> input) { foreach (var t in input) { yield return t; foreach (var n in Types(t.NestedTypes)) yield return n; } }
