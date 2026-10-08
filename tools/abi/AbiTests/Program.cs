// AbiTests: regression and proof harness for tools/abi (incident 2026-10-08, SE 2.14 ABI break).
//
//   semantic  --old-se <dir> --new-se <dir>
//       Loads both SHCDESE builds side by side (separate AssemblyLoadContexts) and executes, on the
//       real GameUnit struct definitions, every original field read our plugins used against SE 2.12
//       and the AbiMigrate replacement template against SE 2.14, over 200,000 random unit records
//       plus edge patterns. Every pair must return the same value; addresses must match for R5.
//   mutation  --original <dll> --migrated <dll> --game <dir> --verifier <AbiMigrateVerify.dll>
//       The unmodified migrated DLL must PASS AbiMigrateVerify; ten deliberately corrupted copies
//       (one per class of defect) must each FAIL. Proves the verifier is sensitive, not vacuous.
//   control   --game <dir> --old-se <dir> --abicheck <AbiCheck.dll> --plugin <dll>
//       AbiCheck must report the given pre-migration plugin as linking against the old SE (exit 0)
//       and as broken against the installed SE (exit 2): the RED/GREEN pair of the incident.
// Prints PASS/FAIL lines; exit 0 only when every case passes.
using System.Diagnostics;
using System.Reflection;
using System.Reflection.Emit;
using System.Runtime.InteropServices;
using System.Runtime.Loader;
using Mono.Cecil;
using Mono.Cecil.Cil;
using Mono.Cecil.Rocks;
using CecilOpCodes = Mono.Cecil.Cil.OpCodes;
using EmitOpCodes = System.Reflection.Emit.OpCodes;

var mode = args.Length > 0 ? args[0] : "";
var opt = new Dictionary<string, string>();
for (int i = 1; i + 1 < args.Length; i += 2) opt[args[i]] = args[i].EndsWith("-se") || args[i] is "--game" or "--original" or "--migrated" or "--verifier" or "--abicheck" or "--plugin" ? Path.GetFullPath(args[i + 1]) : args[i + 1];
int failures = 0, passes = 0;
void Pass(string m) { passes++; Console.WriteLine("PASS " + m); }
void Fail(string m) { failures++; Console.WriteLine("FAIL " + m); }

switch (mode)
{
    case "semantic": Semantic(opt["--old-se"], opt["--new-se"]); break;
    case "mutation": Mutation(opt["--original"], opt["--migrated"], opt["--game"], opt["--verifier"]); break;
    case "control": Control(opt["--game"], opt["--old-se"], opt["--abicheck"], opt["--plugin"]); break;
    default: Console.Error.WriteLine("usage: AbiTests semantic|mutation|control ..."); return 1;
}
Console.WriteLine(failures == 0 ? $"ALL {passes} CHECKS PASSED ({mode})" : $"{failures} FAILED, {passes} passed ({mode})");
return failures == 0 ? 0 : 2;

void Semantic(string oldDir, string newDir)
{
    var oldUnit = new SeContext("old", oldDir).LoadFromAssemblyPath(Path.Combine(oldDir, "SHCDESE.dll")).GetType("SHCDESE.Interop.GameUnit", true);
    var newUnit = new SeContext("new", newDir).LoadFromAssemblyPath(Path.Combine(newDir, "SHCDESE.dll")).GetType("SHCDESE.Interop.GameUnit", true);
    // Layout facts the rules depend on, measured from the JIT's own field addresses.
    void Offset(Type t, string f, int expected, string label)
    {
        int got = FieldOffset(t, f);
        if (got == expected) Pass($"{label} offset {t.Assembly.GetName().Version} {f} = 0x{got:X}"); else Fail($"{label} offset {f}: 0x{got:X} != 0x{expected:X}");
    }
    Offset(oldUnit, "r_ControllableForPlayerId", 0x92, "old"); Offset(oldUnit, "N00000569", 0x93, "old");
    Offset(oldUnit, "N0000019A", 0x29C, "old"); Offset(oldUnit, "N00000206", 0x44C, "old"); Offset(oldUnit, "r_GlobalId", 0x94, "old");
    Offset(newUnit, "r_ControllableForPlayerId", 0x92, "new"); Offset(newUnit, "r_IsKilledByProjectile", 0x29C, "new");
    Offset(newUnit, "r_InterestingTodo4MaybeRandomPathing", 0x29E, "new"); Offset(newUnit, "N00000206", 0x44C, "new");
    Offset(newUnit, "N00006A16", 0x44E, "new"); Offset(newUnit, "N00006A1A", 0x44F, "new"); Offset(newUnit, "r_GlobalId", 0x94, "new");
    int oldSize = Marshal.SizeOf(oldUnit), newSize = Marshal.SizeOf(newUnit);
    if (oldSize == 1168 && newSize == 1168) Pass("GameUnit size 1168 in both builds"); else Fail($"GameUnit size {oldSize}/{newSize}");

    var cases = new (string name, Func<IntPtr, uint> before, Func<IntPtr, uint> after)[]
    {
        ("R1 owner low byte", Read(oldUnit, il => { Ld(il, oldUnit, "r_ControllableForPlayerId"); }),
                              Read(newUnit, il => { Ld(il, newUnit, "r_ControllableForPlayerId"); il.Emit(EmitOpCodes.Conv_U1); })),
        ("R2 owner high byte", Read(oldUnit, il => { Ld(il, oldUnit, "N00000569"); }),
                               Read(newUnit, il => { Ld(il, newUnit, "r_ControllableForPlayerId"); il.Emit(EmitOpCodes.Ldc_I4_8); il.Emit(EmitOpCodes.Shr_Un); il.Emit(EmitOpCodes.Conv_U1); })),
        ("R1+R2 owner word as the plugins composed it", Read(oldUnit, il => { Ld(il, oldUnit, "r_ControllableForPlayerId"); il.Emit(EmitOpCodes.Ldarg_0); il.Emit(EmitOpCodes.Ldfld, oldUnit.GetField("N00000569")); il.Emit(EmitOpCodes.Ldc_I4_8); il.Emit(EmitOpCodes.Shl); il.Emit(EmitOpCodes.Or); }),
                               Read(newUnit, il => { Ld(il, newUnit, "r_ControllableForPlayerId"); })),
        ("R3 low word at +0x29C", Read(oldUnit, il => { Ld(il, oldUnit, "N0000019A"); il.Emit(EmitOpCodes.Conv_U2); }),
                                  Read(newUnit, il => { Ld(il, newUnit, "r_IsKilledByProjectile"); il.Emit(EmitOpCodes.Conv_U2); })),
        ("R4 full dword at +0x44C", Read(oldUnit, il => { Ld(il, oldUnit, "N00000206"); }),
                                    Read(newUnit, il => {
                                        Ld(il, newUnit, "N00000206");
                                        il.Emit(EmitOpCodes.Ldarg_0); il.Emit(EmitOpCodes.Ldfld, newUnit.GetField("N00006A16")); il.Emit(EmitOpCodes.Ldc_I4, 16); il.Emit(EmitOpCodes.Shl); il.Emit(EmitOpCodes.Or);
                                        il.Emit(EmitOpCodes.Ldarg_0); il.Emit(EmitOpCodes.Ldfld, newUnit.GetField("N00006A1A")); il.Emit(EmitOpCodes.Ldc_I4, 24); il.Emit(EmitOpCodes.Shl); il.Emit(EmitOpCodes.Or); })),
        ("R5 owner byte through the field address", Read(oldUnit, il => { il.Emit(EmitOpCodes.Ldarg_0); il.Emit(EmitOpCodes.Ldflda, oldUnit.GetField("r_ControllableForPlayerId")); il.Emit(EmitOpCodes.Ldind_U1); }),
                                                    Read(newUnit, il => { il.Emit(EmitOpCodes.Ldarg_0); il.Emit(EmitOpCodes.Ldflda, newUnit.GetField("r_ControllableForPlayerId")); il.Emit(EmitOpCodes.Ldind_U1); })),
        ("R5 field address", Read(oldUnit, il => { il.Emit(EmitOpCodes.Ldarg_0); il.Emit(EmitOpCodes.Ldflda, oldUnit.GetField("r_ControllableForPlayerId")); il.Emit(EmitOpCodes.Ldarg_0); il.Emit(EmitOpCodes.Sub); }),
                             Read(newUnit, il => { il.Emit(EmitOpCodes.Ldarg_0); il.Emit(EmitOpCodes.Ldflda, newUnit.GetField("r_ControllableForPlayerId")); il.Emit(EmitOpCodes.Ldarg_0); il.Emit(EmitOpCodes.Sub); })),
    };

    IntPtr buffer = Marshal.AllocHGlobal(1168);
    try
    {
        var rng = new Random(20261008);
        var bytes = new byte[1168];
        var patterns = new List<Action<byte[]>> { b => Array.Fill(b, (byte)0), b => Array.Fill(b, (byte)0xFF), b => { for (int i = 0; i < b.Length; i++) b[i] = (byte)(i % 2 == 0 ? 0xAA : 0x55); } };
        foreach (int at in new[] { 0x92, 0x93, 0x29C, 0x29D, 0x29E, 0x29F, 0x44C, 0x44D, 0x44E, 0x44F })
            for (int bit = 0; bit < 8; bit++) { int a = at, s = bit; patterns.Add(b => { Array.Fill(b, (byte)0); b[a] = (byte)(1 << s); }); }
        for (int n = 0; n < 200_000; n++) patterns.Add(b => rng.NextBytes(b));
        foreach (var c in cases)
        {
            long mismatches = 0; string first = null;
            foreach (var p in patterns)
            {
                p(bytes); Marshal.Copy(bytes, 0, buffer, bytes.Length);
                uint x = c.before(buffer), y = c.after(buffer);
                if (x != y) { mismatches++; first ??= $"0x{x:X} vs 0x{y:X}"; }
            }
            if (mismatches == 0) Pass($"{c.name}: identical over {patterns.Count} records");
            else Fail($"{c.name}: {mismatches} mismatches, first {first}");
        }
    }
    finally { Marshal.FreeHGlobal(buffer); }
}

static void Ld(ILGenerator il, Type unit, string field)
{
    il.Emit(EmitOpCodes.Ldarg_0);
    il.Emit(EmitOpCodes.Ldfld, unit.GetField(field) ?? throw new MissingFieldException(unit.FullName, field));
}

// Each probe reads from an unmanaged GameUnit record exactly as plugin IL does (ldfld on a pointer).
static Func<IntPtr, uint> Read(Type unit, Action<ILGenerator> body)
{
    var dm = new DynamicMethod("probe", typeof(uint), new[] { typeof(IntPtr) }, unit.Module, true);
    var il = dm.GetILGenerator();
    body(il);
    il.Emit(EmitOpCodes.Conv_U4);
    il.Emit(EmitOpCodes.Ret);
    return (Func<IntPtr, uint>)dm.CreateDelegate(typeof(Func<IntPtr, uint>));
}

static int FieldOffset(Type unit, string field)
{
    var dm = new DynamicMethod("offset", typeof(int), new[] { typeof(IntPtr) }, unit.Module, true);
    var il = dm.GetILGenerator();
    il.Emit(EmitOpCodes.Ldarg_0);
    il.Emit(EmitOpCodes.Ldflda, unit.GetField(field) ?? throw new MissingFieldException(unit.FullName, field));
    il.Emit(EmitOpCodes.Ldarg_0); il.Emit(EmitOpCodes.Sub); il.Emit(EmitOpCodes.Conv_I4); il.Emit(EmitOpCodes.Ret);
    var f = (Func<IntPtr, int>)dm.CreateDelegate(typeof(Func<IntPtr, int>));
    IntPtr p = Marshal.AllocHGlobal(4096);
    try { return f(p); } finally { Marshal.FreeHGlobal(p); }
}

void Mutation(string original, string migrated, string game, string verifier)
{
    var temp = Path.Combine(Path.GetTempPath(), "abitests-" + Guid.NewGuid().ToString("N")[..8]);
    Directory.CreateDirectory(temp);
    int Verify(string candidate)
    {
        var psi = new ProcessStartInfo("dotnet") { RedirectStandardOutput = true, RedirectStandardError = true, UseShellExecute = false };
        foreach (var a in new[] { verifier, original, candidate, game }) psi.ArgumentList.Add(a);
        using var p = Process.Start(psi);
        p.StandardOutput.ReadToEnd(); p.StandardError.ReadToEnd(); p.WaitForExit();
        return p.ExitCode;
    }
    if (Verify(migrated) == 0) Pass("unmodified migrated DLL verifies"); else Fail("unmodified migrated DLL does not verify");

    var resolver = new DefaultAssemblyResolver();
    foreach (var d in new[] { "Stronghold Crusader Definitive Edition_Data/Managed", "BepInEx/core", "BepInEx/plugins/000shcdese" }) resolver.AddSearchDirectory(Path.Combine(game, d));
    var mutants = new (string name, Func<ModuleDefinition, bool> apply)[]
    {
        ("R1 template missing conv.u1", m => RemoveAfter(m, i => IsField(i, "r_ControllableForPlayerId", "System.UInt16") && i.Next?.OpCode.Code == Code.Conv_U1)),
        ("R2 template shifts by 7", m => Patch(m, i => IsField(i, "r_ControllableForPlayerId", "System.UInt16") && IsLdc(i.Next, 8), i => SetLdc(i.Next, 7))),
        ("R3 reads the neighbouring word", m => Patch(m, i => IsField(i, "r_IsKilledByProjectile", "System.UInt16"), i => i.Operand = new FieldReference("r_InterestingTodo4MaybeRandomPathing", ((FieldReference)i.Operand).FieldType, ((FieldReference)i.Operand).DeclaringType))),
        ("unrelated string literal", m => Patch(m, i => i.OpCode.Code == Code.Ldstr, i => i.Operand = "MUTANT")),
        ("unrelated integer constant", m => Patch(m, i => i.OpCode.Code == Code.Ldc_I4_5, i => { i.OpCode = CecilOpCodes.Ldc_I4_6; })),
        ("branch retargeted", m => Patch(m, i => i.OpCode.FlowControl == Mono.Cecil.Cil.FlowControl.Cond_Branch && i.Operand is Instruction t && t.Next != null, i => i.Operand = ((Instruction)i.Operand).Next)),
        ("plugin GUID", m => { var a = m.Types.SelectMany(t => t.CustomAttributes).First(c => c.AttributeType.FullName == "BepInEx.BepInPlugin"); a.ConstructorArguments[0] = new CustomAttributeArgument(a.ConstructorArguments[0].Type, "mutant.guid"); return true; }),
        ("method made public", m => { var md = m.GetTypes().SelectMany(t => t.Methods).First(x => x.IsPrivate && !x.IsConstructor); md.IsPrivate = false; md.IsPublic = true; return true; }),
        ("extra type", m => { m.Types.Add(new TypeDefinition("Mutant", "Extra", Mono.Cecil.TypeAttributes.Public | Mono.Cecil.TypeAttributes.Class, m.TypeSystem.Object)); return true; }),
        ("exception handler catch type", m => { var h = m.GetTypes().SelectMany(t => t.Methods).Where(x => x.HasBody).SelectMany(x => x.Body.ExceptionHandlers).FirstOrDefault(x => x.HandlerType == ExceptionHandlerType.Catch); if (h == null) return false; h.CatchType = m.TypeSystem.Object; return true; }),
    };
    foreach (var (name, apply) in mutants)
    {
        var m = ModuleDefinition.ReadModule(migrated, new ReaderParameters { InMemory = true, AssemblyResolver = resolver });
        if (!apply(m)) { Console.WriteLine("SKIP mutant not applicable: " + name); m.Dispose(); continue; }
        var path = Path.Combine(temp, "mutant.dll");
        m.Write(path); m.Dispose();
        int code = Verify(path);
        if (code == 2) Pass("verifier rejects mutant: " + name); else Fail($"verifier exit {code} for mutant: {name}");
    }
}

static bool IsField(Instruction i, string name, string type) => i.Operand is FieldReference f && f.Name == name && f.FieldType.FullName == type && f.DeclaringType.Name == "GameUnit";
static bool IsLdc(Instruction i, int v) => i != null && ((i.OpCode.Code == Code.Ldc_I4_8 && v == 8) || (i.OpCode.Code is Code.Ldc_I4 or Code.Ldc_I4_S && Convert.ToInt32(i.Operand) == v));
static void SetLdc(Instruction i, int v) { i.OpCode = CecilOpCodes.Ldc_I4; i.Operand = v; }

static bool Patch(ModuleDefinition m, Func<Instruction, bool> match, Action<Instruction> change)
{
    foreach (var t in m.GetTypes()) foreach (var md in t.Methods.Where(x => x.HasBody))
    {
        var i = md.Body.Instructions.FirstOrDefault(match);
        if (i == null) continue;
        md.Body.SimplifyMacros(); change(i); md.Body.OptimizeMacros();
        return true;
    }
    return false;
}

static bool RemoveAfter(ModuleDefinition m, Func<Instruction, bool> match)
{
    foreach (var t in m.GetTypes()) foreach (var md in t.Methods.Where(x => x.HasBody))
    {
        var i = md.Body.Instructions.FirstOrDefault(match);
        if (i == null) continue;
        md.Body.SimplifyMacros(); md.Body.GetILProcessor().Remove(i.Next); md.Body.OptimizeMacros();
        return true;
    }
    return false;
}

void Control(string game, string oldSe, string abicheck, string plugin)
{
    int Run(params string[] a)
    {
        var psi = new ProcessStartInfo("dotnet") { RedirectStandardOutput = true, RedirectStandardError = true, UseShellExecute = false };
        psi.ArgumentList.Add(abicheck); foreach (var x in a) psi.ArgumentList.Add(x);
        using var p = Process.Start(psi); p.StandardOutput.ReadToEnd(); p.StandardError.ReadToEnd(); p.WaitForExit(); return p.ExitCode;
    }
    int green = Run("--game", game, "--se-dir", oldSe, "--plugin", plugin, "--quiet");
    int red = Run("--game", game, "--plugin", plugin, "--quiet");
    if (green == 0) Pass("AbiCheck GREEN against the old SE for " + Path.GetFileName(plugin)); else Fail($"AbiCheck exit {green} against the old SE");
    if (red == 2) Pass("AbiCheck RED against the installed SE for " + Path.GetFileName(plugin)); else Fail($"AbiCheck exit {red} against the installed SE (expected 2)");
}

sealed class SeContext : AssemblyLoadContext
{
    readonly string dir;
    public SeContext(string name, string dir) : base(name, isCollectible: false) { this.dir = dir; }
    protected override Assembly Load(AssemblyName name)
    {
        var p = Path.Combine(dir, name.Name + ".dll");
        return File.Exists(p) && name.Name != "mscorlib" && name.Name != "netstandard" && !name.Name.StartsWith("System") ? LoadFromAssemblyPath(p) : null;
    }
}
