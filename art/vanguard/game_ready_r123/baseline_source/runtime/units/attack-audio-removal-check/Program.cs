using Mono.Cecil;
using System.Security.Cryptography;
using System.Text.Json;

if (args.Length != 4) throw new Exception("Pass installed DLL, candidate DLL, game directory, report path.");
string Sha(string path) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path)));
const string baseline = "A433D2F7C8073BB935350BECE327A14397224639D96F8359C356A96925DC7424";
if (Sha(args[0]) != baseline) throw new Exception("Installed runtime changed; re-audit before releasing.");
var resolver = new DefaultAssemblyResolver();
foreach (string dir in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed" })
    resolver.AddSearchDirectory(Path.Combine(args[2], dir));
using var before = ModuleDefinition.ReadModule(args[0], new ReaderParameters { AssemblyResolver = resolver });
using var after = ModuleDefinition.ReadModule(args[1], new ReaderParameters { AssemblyResolver = resolver });
IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> ts) => ts.SelectMany(t => new[] { t }.Concat(Types(t.NestedTypes)));
bool Owned(string name) => name == "ByzantineUnits.FireSiphonerMelee" ||
    name.StartsWith("ByzantineUnits.FireSiphonerMelee/", StringComparison.Ordinal);
string Normalize(object value) => (value?.ToString() ?? "null")
    .Replace("0.1.48", "RELEASE_VERSION").Replace("0.1.49", "RELEASE_VERSION");

string Method(MethodDefinition m) => m.Attributes + "|" + m.ImplAttributes + "|" +
    (!m.HasBody ? "no-body" : m.Body.InitLocals + "|" + string.Join(",", m.Body.Variables.Select(v => v.VariableType.FullName)) + "|" +
    string.Join("\n", m.Body.Instructions.Select(i => i.OpCode.Code + ":" + Normalize(i.Operand))) + "|" +
    string.Join("\n", m.Body.ExceptionHandlers.Select(e => e.HandlerType + ":" + e.CatchType + ":" + e.TryStart?.Offset + ":" + e.TryEnd?.Offset + ":" + e.HandlerStart?.Offset + ":" + e.HandlerEnd?.Offset + ":" + e.FilterStart?.Offset)));
string Attr(CustomAttribute a) => a.AttributeType.FullName + ":" + string.Join(",", a.ConstructorArguments.Select(v => Normalize(v.Value)));
string Layout(TypeDefinition t) => t.Attributes + "|" + t.BaseType + "|" + t.PackingSize + "|" + t.ClassSize + "|" +
    string.Join(",", t.Interfaces.Select(i => i.InterfaceType.FullName)) + "|" +
    string.Join("\n", t.Fields.Select(f => f.FullName + ":" + f.Attributes + ":" + f.Offset + ":" + Normalize(f.Constant))) + "|" +
    string.Join("\n", t.CustomAttributes.Select(Attr)) + "|" +
    string.Join("\n", t.Properties.Select(p => p.FullName + ":" + p.Attributes + ":" + p.GetMethod + ":" + p.SetMethod)) + "|" +
    string.Join("\n", t.Events.Select(e => e.FullName + ":" + e.Attributes + ":" + e.AddMethod + ":" + e.RemoveMethod));
var oldTypes = Types(before.Types).Where(t => !Owned(t.FullName)).ToDictionary(t => t.FullName);
var newTypes = Types(after.Types).Where(t => !Owned(t.FullName)).ToDictionary(t => t.FullName);
if (!oldTypes.Keys.Order().SequenceEqual(newTypes.Keys.Order())) throw new Exception("Unrelated types added/removed.");
var errors = new List<string>(); int preserved = 0;
foreach (var pair in oldTypes)
{
    var other = newTypes[pair.Key];
    if (Layout(pair.Value) != Layout(other)) errors.Add("layout: " + pair.Key);
    var oldMethods = pair.Value.Methods.ToDictionary(m => m.FullName, Method);
    var newMethods = other.Methods.ToDictionary(m => m.FullName, Method);
    if (!oldMethods.Keys.Order().SequenceEqual(newMethods.Keys.Order())) errors.Add("members: " + pair.Key);
    foreach (var method in oldMethods)
        if (!newMethods.TryGetValue(method.Key, out var body) || body != method.Value) errors.Add(method.Key);
        else preserved++;
}
if (!before.AssemblyReferences.Select(r => r.FullName).Order().SequenceEqual(after.AssemblyReferences.Select(r => r.FullName).Order()))
    errors.Add("assembly references");
if (after.Assembly.Name.Version != new Version(0, 1, 49, 0)) errors.Add("candidate version");
var siphoner = after.Types.Single(t => t.FullName == "ByzantineUnits.FireSiphonerMelee");
var forbiddenCalls = Types(new[] { siphoner }).SelectMany(t => t.Methods).Where(m => m.HasBody)
    .SelectMany(m => m.Body.Instructions).Select(i => i.Operand).OfType<MethodReference>()
    .Where(m => m.FullName.Contains("OnUnitTakeMeleeDamage") || m.FullName.Contains("GetDelegateForFunctionPointer") ||
        m.FullName.Contains("playSFX", StringComparison.OrdinalIgnoreCase) ||
        m.FullName.Contains("Audio", StringComparison.OrdinalIgnoreCase) ||
        m.FullName.Contains("Sound", StringComparison.OrdinalIgnoreCase)).ToArray();
if (forbiddenCalls.Length != 0 || siphoner.Methods.Any(m => m.Name == "OnMelee") ||
    siphoner.NestedTypes.Count != 0 || siphoner.Fields.Any(f => f.Name == "sound" || f.Name == "contacts"))
    errors.Add("Fire Siphoner custom attack sound path still present");
if (!siphoner.Methods.Any(m => m.Name == "OnTick")) errors.Add("Visual cadence was removed");
if (errors.Count != 0) throw new Exception("Unrelated compiled changes: " + string.Join("\n", errors));
File.WriteAllText(args[3], JsonSerializer.Serialize(new { baselineSha256 = baseline, candidateSha256 = Sha(args[1]), version = "0.1.49",
    preservedMethods = preserved, preservedTypes = oldTypes.Count, scope = "FireSiphonerMelee sound producer removed and release metadata only; all other code including Sentinel/Garrison/audio preserved.", liveAcceptance = "pending author" }, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine($"PASS: {preserved} unrelated compiled methods and {oldTypes.Count} type layouts preserved; Fire Siphoner sound removal 0.1.49.");
