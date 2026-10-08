// AbiMigrate: rebinds an already-built plugin DLL from the Script Extender 2.12 fork ABI to the
// official SE 2.14 ABI without touching anything else, so the exact installed behaviour survives.
//
// Incident 2026-10-08 (docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md). Several installed plugins
// were built from uncommitted working trees, so a rebuild from git cannot reproduce them. This tool
// edits only the IL that names the SE members SE 2.14 retyped or moved, using replacements that read
// exactly the same bytes as before (proved separately by tools/abi/AbiMigrateVerify, which re-reads
// both files and requires every other instruction, type, member, attribute and resource to match):
//
//   R1  ldfld uint8  GameUnit::r_ControllableForPlayerId   ->  ldfld uint16 r_ControllableForPlayerId; conv.u1
//   R2  ldfld uint8  GameUnit::N00000569 (byte +0x93)      ->  ldfld uint16 r_ControllableForPlayerId; ldc.i4.8; shr.un; conv.u1
//   R3  ldfld uint32 GameUnit::N0000019A; conv.u2          ->  ldfld uint16 r_IsKilledByProjectile; conv.u2   (same low word, +0x29C)
//   R4  X; ldfld uint32 GameUnit::N00000206 (X = ldloc/ldarg)
//                                                          ->  X; ldfld uint16 N00000206; X; ldfld uint8 N00006A16; ldc.i4.s 16; shl; or;
//                                                                 X; ldfld uint8 N00006A1A; ldc.i4.s 24; shl; or   (same 32 bits, +0x44C)
//   R5  ldflda uint8 GameUnit::r_ControllableForPlayerId   ->  ldflda uint16 r_ControllableForPlayerId   (same address +0x92)
//   T1  (--sdk) type references [SHCDESE]SHCDESE.API.X that SE 2.14 lacks and ByzantineSdk defines
//       -> [ByzantineSdk]ByzantineSdk.X, plus a hard [BepInDependency] on the SDK plugin for load order.
//   V1  the [BepInPlugin] version string becomes --plugin-version (a new number for new bytes).
//   A1  the SHCDESE assembly reference version becomes the target SE's version (binding is by simple name).
// Any other use of a member SE 2.14 removed or retyped is refused with the method name.
using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;
using Mono.Cecil.Rocks;

string inPath = null, outPath = null, seDir = null, sdkPath = null, pluginVersion = null, receiptPath = null, gameDir = null;
for (int i = 0; i < args.Length; i++)
{
    string Next() => i + 1 < args.Length ? args[++i] : throw new ArgumentException("missing value for " + args[i]);
    switch (args[i])
    {
        case "--in": inPath = Path.GetFullPath(Next()); break;
        case "--out": outPath = Path.GetFullPath(Next()); break;
        case "--se-dir": seDir = Path.GetFullPath(Next()); break;
        case "--sdk": sdkPath = Path.GetFullPath(Next()); break;
        case "--plugin-version": pluginVersion = Next(); break;
        case "--receipt": receiptPath = Next(); break;
        case "--game": gameDir = Path.GetFullPath(Next()); break;
        default: return Fail("unknown argument " + args[i]);
    }
}
if (inPath == null || outPath == null || seDir == null || pluginVersion == null || gameDir == null)
    return Fail("usage: AbiMigrate --in <installed.dll> --out <migrated.dll> --game <game folder> --se-dir <target SE plugin folder> --plugin-version <a.b.c.d> [--sdk <ByzantineSdk.dll>] [--receipt <json>]");
// Writing a module re-encodes constants whose type is an SE enum, so Cecil must resolve the TARGET SE.
var resolver = new DefaultAssemblyResolver();
resolver.AddSearchDirectory(seDir);
foreach (var d in new[] { "Stronghold Crusader Definitive Edition_Data/Managed", "BepInEx/core" }) resolver.AddSearchDirectory(Path.Combine(gameDir, d));
if (sdkPath != null) resolver.AddSearchDirectory(Path.GetDirectoryName(sdkPath));
resolver.AddSearchDirectory(Path.GetDirectoryName(inPath));
if (string.Equals(inPath, outPath, StringComparison.OrdinalIgnoreCase)) return Fail("--out must differ from --in");
if (!Version.TryParse(pluginVersion, out _)) return Fail("--plugin-version must parse as a System.Version");

using var targetSe = ModuleDefinition.ReadModule(Path.Combine(seDir, "SHCDESE.dll"), new ReaderParameters { InMemory = true });
var targetUnit = targetSe.GetType("SHCDESE.Interop.GameUnit") ?? throw new Exception("target SE has no SHCDESE.Interop.GameUnit");
string FieldType(string name) => targetUnit.Fields.SingleOrDefault(f => f.Name == name)?.FieldType.FullName;
// The rules are only valid for the layout they were written for: assert it on the target SE.
Require(FieldType("r_ControllableForPlayerId") == "System.UInt16", "target SE: r_ControllableForPlayerId is not UInt16");
Require(FieldType("N00000569") == null, "target SE still has N00000569");
Require(FieldType("r_IsKilledByProjectile") == "System.UInt16" && FieldType("N0000019A") == null, "target SE: unexpected +0x29C layout");
Require(FieldType("N00000206") == "System.UInt16" && FieldType("N00006A16") == "System.Byte" && FieldType("N00006A1A") == "System.Byte", "target SE: unexpected +0x44C layout");
RequireAdjacent("r_ControllableForPlayerId", "r_GlobalId");
RequireAdjacent("r_IsKilledByProjectile", "r_InterestingTodo4MaybeRandomPathing");
RequireAdjacent("N00000206", "N00006A16"); RequireAdjacent("N00006A16", "N00006A1A");

ModuleDefinition sdk = null;
HashSet<string> sdkTypes = null;
if (sdkPath != null)
{
    sdk = ModuleDefinition.ReadModule(sdkPath, new ReaderParameters { InMemory = true });
    sdkTypes = sdk.Types.Where(t => t.IsPublic && t.Namespace == "ByzantineSdk").Select(t => t.Name).ToHashSet();
}
var seTypes = targetSe.Types.Select(t => t.FullName).ToHashSet();

var module = ModuleDefinition.ReadModule(inPath, new ReaderParameters { InMemory = true, ReadSymbols = false, AssemblyResolver = resolver });
var seRef = module.AssemblyReferences.SingleOrDefault(r => r.Name == "SHCDESE") ?? throw new Exception("input does not reference SHCDESE");
var receipt = new Dictionary<string, object>
{
    ["tool"] = "AbiMigrate/1",
    ["createdAtUtc"] = DateTime.UtcNow.ToString("o"),
    ["input"] = new { path = inPath, sha256 = Sha(inPath), assembly = module.Assembly.Name.FullName },
    ["targetSe"] = new { dir = seDir, version = targetSe.Assembly.Name.Version.ToString(), sha256 = Sha(Path.Combine(seDir, "SHCDESE.dll")) },
    ["seReferenceVersionBefore"] = seRef.Version.ToString(),
};
var sites = new List<object>();
var counts = new Dictionary<string, int>();
void Count(string rule, MethodDefinition m) { counts[rule] = counts.GetValueOrDefault(rule) + 1; sites.Add(new { rule, method = m.FullName }); }

// T1: retarget missing fork-only API types to the SDK.
var retargeted = new List<string>();
if (sdk != null)
{
    AssemblyNameReference sdkRef = null;
    foreach (var tr in module.GetTypeReferences().Where(t => t.DeclaringType == null && t.Scope is AssemblyNameReference a && a.Name == "SHCDESE").ToList())
    {
        if (seTypes.Contains(tr.FullName)) continue;
        if (tr.Namespace != "SHCDESE.API" || !sdkTypes.Contains(tr.Name))
            throw new Exception("type missing from target SE and not provided by the SDK: " + tr.FullName);
        sdkRef ??= AddSdkReference();
        retargeted.Add(tr.FullName);
        tr.Namespace = "ByzantineSdk";
        tr.Scope = sdkRef;
    }
    if (sdkRef != null) AddSdkDependency();
}
else
{
    foreach (var tr in module.GetTypeReferences().Where(t => t.DeclaringType == null && t.Scope is AssemblyNameReference a && a.Name == "SHCDESE"))
        if (!seTypes.Contains(tr.FullName)) throw new Exception("type missing from target SE (pass --sdk): " + tr.FullName);
}
receipt["retargetedTypes"] = retargeted;

var unitRef = module.GetTypeReferences().SingleOrDefault(t => t.FullName == "SHCDESE.Interop.GameUnit" && t.Scope is AssemblyNameReference a && a.Name == "SHCDESE");
FieldReference NewField(string name, TypeReference type) => new FieldReference(name, type, unitRef);
var removed = new HashSet<string> { "r_ControllableForPlayerId", "N00000569", "N0000019A", "N00000206" };

foreach (var type in module.GetTypes())
    foreach (var method in type.Methods.Where(m => m.HasBody))
    {
        var body = method.Body;
        bool touches = body.Instructions.Any(ins => ins.Operand is FieldReference f && IsUnitField(f) && removed.Contains(f.Name));
        if (!touches) continue;
        body.SimplifyMacros();
        var il = body.GetILProcessor();
        var targets = BranchTargets(body);
        foreach (var ins in body.Instructions.ToList())
        {
            if (ins.Operand is not FieldReference f || !IsUnitField(f) || !removed.Contains(f.Name)) continue;
            var key = (ins.OpCode.Code, f.Name, f.FieldType.FullName);
            switch (key)
            {
                case (Code.Ldfld, "r_ControllableForPlayerId", "System.Byte"):
                    ins.Operand = NewField("r_ControllableForPlayerId", module.TypeSystem.UInt16);
                    il.InsertAfter(ins, il.Create(OpCodes.Conv_U1));
                    Count("R1", method); break;
                case (Code.Ldfld, "N00000569", "System.Byte"):
                    ins.Operand = NewField("r_ControllableForPlayerId", module.TypeSystem.UInt16);
                    var r2a = il.Create(OpCodes.Ldc_I4, 8); var r2b = il.Create(OpCodes.Shr_Un); var r2c = il.Create(OpCodes.Conv_U1);
                    il.InsertAfter(ins, r2a); il.InsertAfter(r2a, r2b); il.InsertAfter(r2b, r2c);
                    Count("R2", method); break;
                case (Code.Ldfld, "N0000019A", "System.UInt32"):
                    if (ins.Next?.OpCode.Code != Code.Conv_U2) throw new Exception("R3 needs conv.u2 after the read (full 32-bit use) in " + method.FullName);
                    ins.Operand = NewField("r_IsKilledByProjectile", module.TypeSystem.UInt16);
                    Count("R3", method); break;
                case (Code.Ldfld, "N00000206", "System.UInt32"):
                {
                    var producer = ins.Previous;
                    if (producer == null || !IsPureLoad(producer) || targets.Contains(ins))
                        throw new Exception("R4 needs a single ldloc/ldarg producer directly before the read in " + method.FullName);
                    ins.Operand = NewField("N00000206", module.TypeSystem.UInt16);
                    var seq = new List<Instruction>
                    {
                        Clone(il, producer), il.Create(OpCodes.Ldfld, NewField("N00006A16", module.TypeSystem.Byte)), il.Create(OpCodes.Ldc_I4, 16), il.Create(OpCodes.Shl), il.Create(OpCodes.Or),
                        Clone(il, producer), il.Create(OpCodes.Ldfld, NewField("N00006A1A", module.TypeSystem.Byte)), il.Create(OpCodes.Ldc_I4, 24), il.Create(OpCodes.Shl), il.Create(OpCodes.Or),
                    };
                    var at = ins; foreach (var s in seq) { il.InsertAfter(at, s); at = s; }
                    Count("R4", method); break;
                }
                case (Code.Ldflda, "r_ControllableForPlayerId", "System.Byte"):
                    ins.Operand = NewField("r_ControllableForPlayerId", module.TypeSystem.UInt16);
                    Count("R5", method); break;
                default:
                    throw new Exception($"unsupported use {ins.OpCode} {f.FieldType.FullName} GameUnit::{f.Name} in {method.FullName}");
            }
        }
        body.OptimizeMacros();
    }

// V1: plugin version.
var pluginAttrs = module.Types.SelectMany(t => t.CustomAttributes.Where(a => a.AttributeType.FullName == "BepInEx.BepInPlugin").Select(a => (t, a))).ToList();
Require(pluginAttrs.Count == 1, "expected exactly one [BepInPlugin] type, found " + pluginAttrs.Count);
var (pluginType, pluginAttr) = pluginAttrs[0];
string oldVersion = (string)pluginAttr.ConstructorArguments[2].Value;
Require(Version.Parse(pluginVersion) > Version.Parse(oldVersion), $"--plugin-version {pluginVersion} must be greater than {oldVersion}");
pluginAttr.ConstructorArguments[2] = new CustomAttributeArgument(pluginAttr.ConstructorArguments[2].Type, pluginVersion);
receipt["pluginGuid"] = (string)pluginAttr.ConstructorArguments[0].Value;
receipt["pluginVersion"] = new { before = oldVersion, after = pluginVersion };

// A1: SE reference version documents the ABI the IL now binds to.
seRef.Version = targetSe.Assembly.Name.Version;
receipt["seReferenceVersionAfter"] = seRef.Version.ToString();
receipt["ruleCounts"] = counts;
receipt["sites"] = sites;

Directory.CreateDirectory(Path.GetDirectoryName(outPath));
// Write to a temporary name first so a failed write never leaves a partial DLL under the output name.
var partial = outPath + ".partial";
module.Write(partial);
File.Move(partial, outPath, true);
receipt["output"] = new { path = outPath, sha256 = Sha(outPath) };
if (receiptPath != null) File.WriteAllText(receiptPath, JsonSerializer.Serialize(receipt, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine($"MIGRATED {Path.GetFileName(inPath)} {oldVersion} -> {pluginVersion}: " +
    string.Join(", ", counts.OrderBy(k => k.Key).Select(k => $"{k.Key}={k.Value}")) +
    (retargeted.Count > 0 ? $", T1={retargeted.Count} types" : "") + $"; output {Sha(outPath)[..16]}");
return 0;

bool IsUnitField(FieldReference f) => f.DeclaringType.FullName == "SHCDESE.Interop.GameUnit" && Env.ScopeIs(f.DeclaringType, "SHCDESE");

void RequireAdjacent(string a, string b)
{
    var fields = targetUnit.Fields.Where(f => !f.IsStatic).ToList();
    int ia = fields.FindIndex(f => f.Name == a);
    Require(ia >= 0 && ia + 1 < fields.Count && fields[ia + 1].Name == b, $"target SE: {a} is not directly followed by {b}");
}

AssemblyNameReference AddSdkReference()
{
    var r = new AssemblyNameReference(sdk.Assembly.Name.Name, sdk.Assembly.Name.Version);
    module.AssemblyReferences.Add(r);
    return r;
}

void AddSdkDependency()
{
    var sdkGuid = sdk.Types.SelectMany(t => t.CustomAttributes).Single(a => a.AttributeType.FullName == "BepInEx.BepInPlugin").ConstructorArguments[0].Value as string;
    var plugin = module.Types.Single(t => t.CustomAttributes.Any(a => a.AttributeType.FullName == "BepInEx.BepInPlugin"));
    var existing = plugin.CustomAttributes.FirstOrDefault(a => a.AttributeType.FullName == "BepInEx.BepInDependency")
        ?? throw new Exception("plugin has no [BepInDependency] whose constructor can be reused");
    var attr = new CustomAttribute(existing.Constructor);
    attr.ConstructorArguments.Add(new CustomAttributeArgument(module.TypeSystem.String, sdkGuid));
    if (existing.Constructor.Parameters.Count == 2)
        attr.ConstructorArguments.Add(new CustomAttributeArgument(existing.Constructor.Parameters[1].ParameterType, 1)); // HardDependency
    else Require(existing.Constructor.Parameters.Count == 1, "unexpected BepInDependency constructor");
    plugin.CustomAttributes.Add(attr);
    receipt["addedDependency"] = sdkGuid;
}

static HashSet<Instruction> BranchTargets(MethodBody body)
{
    var set = new HashSet<Instruction>();
    foreach (var i in body.Instructions)
    {
        if (i.Operand is Instruction t) set.Add(t);
        if (i.Operand is Instruction[] ts) foreach (var x in ts) set.Add(x);
    }
    foreach (var h in body.ExceptionHandlers) { set.Add(h.TryStart); set.Add(h.TryEnd); set.Add(h.HandlerStart); set.Add(h.HandlerEnd); if (h.FilterStart != null) set.Add(h.FilterStart); }
    return set;
}

static bool IsPureLoad(Instruction i) => i.OpCode.Code is Code.Ldloc or Code.Ldarg;

static Instruction Clone(ILProcessor il, Instruction i) => i.Operand switch
{
    VariableDefinition v => il.Create(i.OpCode, v),
    ParameterDefinition p => il.Create(i.OpCode, p),
    _ => throw new Exception("cannot clone " + i),
};

static void Require(bool ok, string message) { if (!ok) throw new Exception(message); }
static string Sha(string p) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p)));
static int Fail(string m) { Console.Error.WriteLine("AbiMigrate: " + m); return 1; }

static class Env
{
    public static bool ScopeIs(TypeReference t, string assembly)
    {
        while (t.DeclaringType != null) t = t.DeclaringType;
        return t.Scope is AssemblyNameReference a && a.Name == assembly;
    }
}
