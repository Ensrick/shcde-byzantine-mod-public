using Mono.Cecil;
using System.Security.Cryptography;
using System.Text.Json;

if (args.Length != 4) throw new Exception("Pass installed DLL, candidate DLL, game directory, report path.");
string Sha(string path) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path)));
const string baseline = "06F6AACC58FA2D0E8C01C0CE27446AB5011F86E3D9D02B5CC874133607EA976B";
if (Sha(args[0]) != baseline) throw new Exception("Installed runtime changed; re-audit before releasing.");
var resolver = new DefaultAssemblyResolver();
foreach (string dir in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed" })
    resolver.AddSearchDirectory(Path.Combine(args[2], dir));
using var before = ModuleDefinition.ReadModule(args[0], new ReaderParameters { AssemblyResolver = resolver });
using var after = ModuleDefinition.ReadModule(args[1], new ReaderParameters { AssemblyResolver = resolver });
IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> ts) => ts.SelectMany(t => new[] { t }.Concat(Types(t.NestedTypes)));
bool Owned(string name) => new[] { "FireSiphonerCombat", "FireSiphonerFlames", "FireSiphonerRange", "FireStreamRule", "FireSiphonerMelee" }
    .Any(n => name == "ByzantineUnits." + n || name.StartsWith("ByzantineUnits." + n + "/", StringComparison.Ordinal));
string Normalize(object value) => (value?.ToString() ?? "null")
    .Replace("Byzantine units 0.1.43 waiting for the Script Extender;", "Byzantine units RELEASE_VERSION waiting for the Script Extender;")
    .Replace("0.1.44", "RELEASE_VERSION").Replace("0.1.45", "RELEASE_VERSION").Replace("0.1.46", "RELEASE_VERSION");
string Method(MethodDefinition m) => m.Attributes + "|" + m.ImplAttributes + "|" +
    (!m.HasBody ? "no-body" : m.Body.InitLocals + "|" + string.Join(",", m.Body.Variables.Select(v => v.VariableType.FullName)) + "|" +
    string.Join("\n", m.Body.Instructions.Select(i => i.OpCode.Code + ":" + Normalize(i.Operand))) + "|" +
    string.Join("\n", m.Body.ExceptionHandlers.Select(e => e.HandlerType + ":" + e.CatchType + ":" + e.TryStart?.Offset + ":" + e.TryEnd?.Offset + ":" + e.HandlerStart?.Offset + ":" + e.HandlerEnd?.Offset + ":" + e.FilterStart?.Offset)));
string Attr(CustomAttribute a) => a.AttributeType.FullName + ":" + string.Join(",", a.ConstructorArguments.Select(v => Normalize(v.Value)));
string Layout(TypeDefinition t) => t.Attributes + "|" + t.BaseType + "|" + t.PackingSize + "|" + t.ClassSize + "|" +
    string.Join(",", t.Interfaces.Select(i => i.InterfaceType.FullName)) + "|" +
    string.Join("\n", t.Fields.Where(f => !(t.FullName == "ByzantineUnits.UnitsPlugin" && f.Name == "siphonMelee")).Select(f => f.FullName + ":" + f.Attributes + ":" + f.Offset + ":" + Normalize(f.Constant))) + "|" +
    string.Join("\n", t.CustomAttributes.Select(Attr)) + "|" +
    string.Join("\n", t.Properties.Select(p => p.FullName + ":" + p.Attributes + ":" + p.GetMethod + ":" + p.SetMethod)) + "|" +
    string.Join("\n", t.Events.Select(e => e.FullName + ":" + e.Attributes + ":" + e.AddMethod + ":" + e.RemoveMethod));
bool Allowed(MethodDefinition m) =>
    (m.DeclaringType.FullName == "ByzantineUnits.FireDamageHook" && (m.Name == "OnBurn" || m.Name == "ApplyStreamBurn")) ||
    (m.DeclaringType.FullName == "ByzantineUnits.UnitArtLoader" && m.Name == "Load") ||
    (m.DeclaringType.FullName == "ByzantineUnits.UnitsPlugin" && m.Name == "Start");
var oldTypes = Types(before.Types).Where(t => !Owned(t.FullName)).ToDictionary(t => t.FullName);
var newTypes = Types(after.Types).Where(t => !Owned(t.FullName)).ToDictionary(t => t.FullName);
if (!oldTypes.Keys.Order().SequenceEqual(newTypes.Keys.Order())) throw new Exception("Unrelated types added/removed.");
var errors = new List<string>(); int preserved = 0;
foreach (var pair in oldTypes)
{
    var other = newTypes[pair.Key];
    if (Layout(pair.Value) != Layout(other)) errors.Add("layout: " + pair.Key);
    var oldMethods = pair.Value.Methods.Where(m => !Allowed(m)).ToDictionary(m => m.FullName, Method);
    var newMethods = other.Methods.Where(m => !Allowed(m)).ToDictionary(m => m.FullName, Method);
    if (!oldMethods.Keys.Order().SequenceEqual(newMethods.Keys.Order())) errors.Add("members: " + pair.Key);
    foreach (var method in oldMethods)
        if (!newMethods.TryGetValue(method.Key, out var body) || body != method.Value) errors.Add(method.Key);
        else preserved++;
}
if (!before.AssemblyReferences.Select(r => r.FullName).Order().SequenceEqual(after.AssemblyReferences.Select(r => r.FullName).Order()))
    errors.Add("assembly references");
if (after.Assembly.Name.Version != new Version(0, 1, 46, 0)) errors.Add("candidate version");
if (errors.Count != 0) throw new Exception("Unrelated compiled changes: " + string.Join("\n", errors));
File.WriteAllText(args[3], JsonSerializer.Serialize(new { baselineSha256 = baseline, candidateSha256 = Sha(args[1]), version = "0.1.46",
    preservedMethods = preserved, preservedTypes = oldTypes.Count, scope = "Five Siphoner classes, two scoped fire-hook methods, exact sprite load scale, and startup wiring; Medium/Garrison and armor audio preserved.", liveAcceptance = "pending author" }, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine($"PASS: {preserved} unrelated compiled methods and {oldTypes.Count} type layouts preserved; Fire Siphoner 0.1.46.");
