// native-sites (FWP-ABI-01, 2026-10-11): AbiCheck --native must find every RVA a plugin passes to a
// native hook or guard, in each IL shape the installed plugins use, and nothing that is not provably a
// constant RVA. Builds a synthetic game under a fresh work folder (never the real game):
//   CrusaderDE.dll   a minimal PE: .text at 0x1000-0x5000 (0xCC filler, one SE hook pattern at 0x2000),
//                    .data at 0x5000-0x6000;
//   Managed/mscorlib a synthetic core library (System.Object, value types, String);
//   000shcdese       SHCDESE.dll holding the hook pattern, RedBird.Abstractions.dll with
//                    HookTarget.FromRva(ulong rva, int offset) as SE 2.14.1 declares it;
//   NativeSitesFixture/Shape_*.dll  one plugin per shape.
// Then runs AbiCheck twice: plain --native (overlaps are shared-site warnings), and with a baseline SE
// that lacks the pattern (overlaps of found sites become NEW-conflict errors).
using System.Diagnostics;
using System.Text;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

static class NativeSitesFixture
{
    const string SePattern = "48 89 5C 24 08 57 48 83 EC 20 8B FA 48 8B D9"; // 15 bytes at RVA 0x2000

    sealed record Shape(string Name, int Sites, string[] Overlaps, string Why);

    public static void Run(string abicheck, string work, Action<string> pass, Action<string> fail)
    {
        work = Path.GetFullPath(work);
        if (Directory.Exists(work) || File.Exists(work)) { fail("use a fresh --work folder: " + work); return; }
        if (work.Contains("steamapps", StringComparison.OrdinalIgnoreCase)) { fail("refusing a work folder inside a Steam library: " + work); return; }
        var game = Path.Combine(work, "game");
        var data = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data");
        var managed = Path.Combine(data, "Managed");
        var native = Path.Combine(data, "Plugins", "x86_64");
        var se = Path.Combine(game, "BepInEx", "plugins", "000shcdese");
        var shapesDir = Path.Combine(game, "BepInEx", "plugins", "NativeSitesFixture");
        var baselineSe = Path.Combine(work, "baseline-se");
        foreach (var d in new[] { managed, native, se, shapesDir, baselineSe }) Directory.CreateDirectory(d);

        File.WriteAllBytes(Path.Combine(native, "CrusaderDE.dll"), Pe());
        var corlib = Corlib(); corlib.Write(Path.Combine(managed, "mscorlib.dll"));
        SeAssembly("2.14.1.0", SePattern).Write(Path.Combine(se, "SHCDESE.dll"));
        SeAssembly("2.12.0.0", null).Write(Path.Combine(baselineSe, "SHCDESE.dll"));
        var redBird = NewAssembly("RedBird.Abstractions");
        var rb = redBird.MainModule;
        var hookTarget = new TypeDefinition("RedBird.Abstractions.Hooks", "HookTarget", TypeAttributes.Public | TypeAttributes.Class, rb.TypeSystem.Object);
        rb.Types.Add(hookTarget);
        var fromRva = Method(hookTarget, "FromRva", hookTarget, true, ("rva", rb.TypeSystem.UInt64), ("offset", rb.TypeSystem.Int32));
        fromRva.Body.GetILProcessor().Emit(OpCodes.Ldnull);
        fromRva.Body.GetILProcessor().Emit(OpCodes.Ret);
        redBird.Write(Path.Combine(se, "RedBird.Abstractions.dll"));

        var shapes = new List<Shape>();
        void Add(string name, int sites, string[] overlaps, string why, Action<Fx> body)
        {
            var fx = new Fx(name, fromRva);
            body(fx);
            fx.Il.Emit(OpCodes.Ret);
            fx.Assembly.Write(Path.Combine(shapesDir, "Shape_" + name + ".dll"));
            shapes.Add(new Shape(name, sites, overlaps, why));
        }

        // ---- shapes the installed plugins use (survey of the live install, 2026-10-11) ----
        // ByzantineArmorerUI 0.2.5 MediumEconomy/MediumRackRoute, also naval, units, combat audio,
        // landscape themes (22 calls): `ldc.i4 <rva>; conv.i8; ldc.i4.0; call FromRva`, under other
        // values already on the stack. One site overlaps the SE pattern, one is elsewhere in code.
        Add("ArmorerFromRva", 2, new[] { "Install:FromRva [0x2004,+16)" }, "ldc.i4; conv.i8; ldc.i4.0; call FromRva(uint64,int32)", fx =>
        {
            fx.Il.Emit(OpCodes.Ldarg_0); fx.Il.Emit(OpCodes.Ldarg_1);
            fx.Il.Emit(OpCodes.Ldc_I4, 0x2004); fx.Il.Emit(OpCodes.Conv_I8); fx.Il.Emit(OpCodes.Ldc_I4_0); fx.Il.Emit(OpCodes.Call, fx.FromRva);
            fx.Il.Emit(OpCodes.Call, fx.Sink3());
            fx.Il.Emit(OpCodes.Ldc_I4, 0x3000); fx.Il.Emit(OpCodes.Conv_I8); fx.Il.Emit(OpCodes.Ldc_I4_0); fx.Il.Emit(OpCodes.Call, fx.FromRva);
            fx.Il.Emit(OpCodes.Pop);
        });
        // NativeGuard.RequireImageBytes(image, int rva, int length, hash, what) and the other guards
        // (about 80 calls in units, preview, sdk, naval, mounted hybrid, icon bearer, landscape themes):
        // `ldc.i4 <rva>` straight into an int parameter named rva. The length constant 0x2008 is in code
        // range and must not count: its parameter is not an RVA.
        Add("GuardRva", 1, new[] { "Install:Guard.RequireImageBytes(rva) [0x2000,+16)" }, "ldc.i4 into int rva of a plugin guard", fx =>
        {
            var guard = fx.Helper("RequireImageBytes", true, ("expected", fx.M.TypeSystem.Object), ("rva", fx.M.TypeSystem.Int32), ("length", fx.M.TypeSystem.Int32), ("what", fx.M.TypeSystem.String));
            fx.Il.Emit(OpCodes.Ldnull); fx.Il.Emit(OpCodes.Ldc_I4, 0x2000); fx.Il.Emit(OpCodes.Ldc_I4, 0x2008); fx.Il.Emit(OpCodes.Ldstr, "guard"); fx.Il.Emit(OpCodes.Call, guard);
        });
        // LivePatchPolicy.RequireOwnSpans(..., int baseRva, ...) in MountedHybrid 0.1.4.
        Add("BaseRva", 1, new[] { "Install:Guard.RequireOwnSpans(baseRva) [0x2000,+16)" }, "ldc.i4 into int baseRva", fx =>
        {
            var spans = fx.Helper("RequireOwnSpans", true, ("live", fx.M.TypeSystem.Object), ("baseRva", fx.M.TypeSystem.Int32));
            fx.Il.Emit(OpCodes.Ldnull); fx.Il.Emit(OpCodes.Ldc_I4, 0x2000); fx.Il.Emit(OpCodes.Call, spans);
        });
        // Existing site classes kept: a constant field named *Rva* and a scanned byte pattern.
        Add("ConstRva", 1, new[] { "Fixture.SiteRva [0x2000,+16)" }, "const int SiteRva", fx =>
        {
            fx.Type.Fields.Add(new FieldDefinition("SiteRva", FieldAttributes.Public | FieldAttributes.Static | FieldAttributes.Literal | FieldAttributes.HasDefault, fx.M.TypeSystem.Int32) { Constant = 0x2000 });
        });
        Add("Pattern", 1, new[] { "Install:pattern [0x2000,+15)" }, "ldstr byte pattern", fx =>
        {
            fx.Il.Emit(OpCodes.Ldstr, SePattern); fx.Il.Emit(OpCodes.Pop);
        });

        // ---- further constant shapes a compiler emits for the same calls ----
        Add("LegacyFromRva", 1, new[] { "Install:FromRva [0x2008,+16)" }, "ldc.i8 into a one-argument FromRva(uint64 rva)", fx =>
        {
            var legacy = fx.Helper("FromRva", true, ("rva", fx.M.TypeSystem.UInt64));
            fx.Il.Emit(OpCodes.Ldc_I8, 0x2008L); fx.Il.Emit(OpCodes.Call, legacy); fx.Il.Emit(OpCodes.Pop);
        });
        Add("FromRvaOffset", 1, new[] { "Install:FromRva(+16) [0x2000,+16)" }, "FromRva(0x1FF0, 16): the hook lands on rva + offset", fx =>
        {
            fx.Il.Emit(OpCodes.Ldc_I4, 0x1FF0); fx.Il.Emit(OpCodes.Conv_I8); fx.Il.Emit(OpCodes.Ldc_I4_S, (sbyte)16); fx.Il.Emit(OpCodes.Call, fx.FromRva); fx.Il.Emit(OpCodes.Pop);
        });
        Add("FromRvaUnsigned", 1, new[] { "Install:FromRva [0x2004,+16)" }, "ldc.i4; conv.u8", fx =>
        {
            fx.Il.Emit(OpCodes.Ldc_I4, 0x2004); fx.Il.Emit(OpCodes.Conv_U8); fx.Il.Emit(OpCodes.Ldc_I4_0); fx.Il.Emit(OpCodes.Call, fx.FromRva); fx.Il.Emit(OpCodes.Pop);
        });
        Add("InstanceGuard", 1, new[] { "Install:Guard.Check(rva) [0x2000,+16)" }, "callvirt instance Check(int rva): the receiver is not an argument", fx =>
        {
            var check = fx.Helper("Check", false, ("rva", fx.M.TypeSystem.Int32));
            fx.Il.Emit(OpCodes.Ldnull); fx.Il.Emit(OpCodes.Ldc_I4, 0x2000); fx.Il.Emit(OpCodes.Callvirt, check);
        });
        Add("CtorGuard", 1, new[] { "Install:Guard..ctor(rva) [0x2000,+16)" }, "newobj Guard(int rva)", fx =>
        {
            var ctor = fx.Ctor(("rva", fx.M.TypeSystem.Int32));
            fx.Il.Emit(OpCodes.Ldc_I4, 0x2000); fx.Il.Emit(OpCodes.Newobj, ctor); fx.Il.Emit(OpCodes.Pop);
        });
        // An object initializer with an init-only property after the RVA (`Check2(0x2000, new Holder { X = 5 })`):
        // the setter returns `void modreq(IsExternalInit)` and pushes nothing. Counting it as a push
        // (review of f287147f) put the walk one slot off and lost this site.
        Add("InitSetterAfterRva", 1, new[] { "Install:Guard.Check2(rva) [0x2000,+16)" }, "ldc.i4 rva, then new Holder { X = 5 } with an init-only setter", fx =>
        {
            var (holder, setX) = fx.InitHolder();
            var check = fx.Helper("Check2", true, ("rva", fx.M.TypeSystem.Int32), ("settings", fx.M.TypeSystem.Object));
            fx.Il.Emit(OpCodes.Ldc_I4, 0x2000); fx.Il.Emit(OpCodes.Newobj, holder); fx.Il.Emit(OpCodes.Dup); fx.Il.Emit(OpCodes.Ldc_I4_5);
            fx.Il.Emit(OpCodes.Callvirt, setX); fx.Il.Emit(OpCodes.Call, check);
        });

        // ---- not provable, so never a site (every constant below is in code and on the SE pattern) ----
        Add("OffsetIsNotRva", 0, Array.Empty<string>(), "FromRva(parameter, 0x2000): the old scanner read the offset as the RVA", fx =>
        {
            fx.Il.Emit(OpCodes.Ldarg_0); fx.Il.Emit(OpCodes.Pop);
            fx.Il.Emit(OpCodes.Ldarg_2); fx.Il.Emit(OpCodes.Conv_U8); fx.Il.Emit(OpCodes.Ldc_I4, 0x2000); fx.Il.Emit(OpCodes.Call, fx.FromRva); fx.Il.Emit(OpCodes.Pop);
        });
        Add("OffsetNotConstant", 0, Array.Empty<string>(), "FromRva(0x2000, parameter): the hooked address is unknown", fx =>
        {
            fx.Il.Emit(OpCodes.Ldc_I4, 0x2000); fx.Il.Emit(OpCodes.Conv_I8); fx.Il.Emit(OpCodes.Ldarg_2); fx.Il.Emit(OpCodes.Conv_I4); fx.Il.Emit(OpCodes.Call, fx.FromRva); fx.Il.Emit(OpCodes.Pop);
        });
        Add("Local", 0, Array.Empty<string>(), "RVA stored in a local first", fx =>
        {
            var v = new VariableDefinition(fx.M.TypeSystem.Int64); fx.Install.Body.Variables.Add(v);
            fx.Il.Emit(OpCodes.Ldc_I4, 0x2000); fx.Il.Emit(OpCodes.Conv_I8); fx.Il.Emit(OpCodes.Stloc, v);
            fx.Il.Emit(OpCodes.Ldloc, v); fx.Il.Emit(OpCodes.Ldc_I4_0); fx.Il.Emit(OpCodes.Call, fx.FromRva); fx.Il.Emit(OpCodes.Pop);
        });
        Add("Arithmetic", 0, Array.Empty<string>(), "rva computed as 0x1FF0 + 16", fx =>
        {
            var check = fx.Helper("Read", true, ("rva", fx.M.TypeSystem.Int32));
            fx.Il.Emit(OpCodes.Ldc_I4, 0x1FF0); fx.Il.Emit(OpCodes.Ldc_I4_S, (sbyte)16); fx.Il.Emit(OpCodes.Add); fx.Il.Emit(OpCodes.Call, check);
        });
        Add("BranchJoin", 0, Array.Empty<string>(), "rva chosen by a branch (cond ? 0x2000 : 0x2004)", fx =>
        {
            var other = Instruction.Create(OpCodes.Ldc_I4, 0x2004);
            var join = Instruction.Create(OpCodes.Conv_I8);
            fx.Il.Emit(OpCodes.Ldarg_2); fx.Il.Emit(OpCodes.Brtrue, other);
            fx.Il.Emit(OpCodes.Ldc_I4, 0x2000); fx.Il.Emit(OpCodes.Br, join);
            fx.Il.Append(other); fx.Il.Append(join);
            fx.Il.Emit(OpCodes.Ldc_I4_0); fx.Il.Emit(OpCodes.Call, fx.FromRva); fx.Il.Emit(OpCodes.Pop);
        });
        Add("Dup", 0, Array.Empty<string>(), "rva taken from dup", fx =>
        {
            var check = fx.Helper("Pair", true, ("first", fx.M.TypeSystem.Int32), ("rva", fx.M.TypeSystem.Int32));
            fx.Il.Emit(OpCodes.Ldc_I4, 0x2000); fx.Il.Emit(OpCodes.Dup); fx.Il.Emit(OpCodes.Call, check);
        });
        Add("NotAnRvaName", 0, Array.Empty<string>(), "parameters named rvaCount and count", fx =>
        {
            var a = fx.Helper("Count", true, ("rvaCount", fx.M.TypeSystem.Int32));
            var b = fx.Helper("Size", true, ("count", fx.M.TypeSystem.Int32));
            fx.Il.Emit(OpCodes.Ldc_I4, 0x2000); fx.Il.Emit(OpCodes.Call, a);
            fx.Il.Emit(OpCodes.Ldc_I4, 0x2000); fx.Il.Emit(OpCodes.Call, b);
        });
        Add("DataSection", 0, Array.Empty<string>(), "FromRva(0x5004): data, not code", fx =>
        {
            fx.Il.Emit(OpCodes.Ldc_I4, 0x5004); fx.Il.Emit(OpCodes.Conv_I8); fx.Il.Emit(OpCodes.Ldc_I4_0); fx.Il.Emit(OpCodes.Call, fx.FromRva); fx.Il.Emit(OpCodes.Pop);
        });
        // `Check3((int)c, 0x2000, new Holder { X = 5 })`: rva comes from a parameter. f287147f counted the
        // init-only setter (`void modreq(IsExternalInit)`) as a push and read the 0x2000 of argument b as
        // the RVA (a false SHARED warning; against a baseline SE a false NEW-conflict error).
        Add("InitSetter", 0, Array.Empty<string>(), "rva from a parameter, then a constant and an init-only setter", fx =>
        {
            var (holder, setX) = fx.InitHolder();
            var check = fx.Helper("Check3", true, ("rva", fx.M.TypeSystem.Int32), ("b", fx.M.TypeSystem.Int32), ("settings", fx.M.TypeSystem.Object));
            fx.Il.Emit(OpCodes.Ldarg_2); fx.Il.Emit(OpCodes.Conv_I4); fx.Il.Emit(OpCodes.Ldc_I4, 0x2000);
            fx.Il.Emit(OpCodes.Newobj, holder); fx.Il.Emit(OpCodes.Dup); fx.Il.Emit(OpCodes.Ldc_I4_5);
            fx.Il.Emit(OpCodes.Callvirt, setX); fx.Il.Emit(OpCodes.Call, check);
        });

        // ---- run 1: --native (no baseline): overlaps are shared-site warnings ----
        var (code1, out1, rep1) = AbiCheck(abicheck, game, work, "plain", null);
        if (code1 == 0) pass("AbiCheck --native exit 0 on the fixture (every shape links)"); else fail($"AbiCheck exit {code1} on the fixture:\n{out1}");
        int expected = shapes.Sum(s => s.Sites);
        if (out1.Contains($"; {expected} plugin native sites checked")) pass($"summary line: {expected} plugin native sites checked");
        else fail($"summary line does not say {expected} plugin native sites: " + out1.Split('\n').FirstOrDefault(l => l.StartsWith("Native:")));
        foreach (var s in shapes)
        {
            var p = Plugin(rep1, s.Name);
            if (p == null) { fail($"{s.Name}: not in the report"); continue; }
            int sites = p.Value.GetProperty("NativeSites").GetInt32();
            var warns = p.Value.GetProperty("Warnings").EnumerateArray().Select(w => w.GetProperty("Member").GetString()).ToList();
            var errs = p.Value.GetProperty("Errors").EnumerateArray().Select(w => w.GetProperty("Kind").GetString() + ": " + w.GetProperty("Member").GetString()).ToList();
            bool ok = sites == s.Sites && errs.Count == 0 && warns.Count == s.Overlaps.Length && s.Overlaps.All(o => warns.Any(w => w.Contains(o + " overlaps the SE hook pattern at 0x2000")));
            if (ok) pass($"{s.Name}: {sites} site(s), {warns.Count} SE overlap(s) ({s.Why})");
            else fail($"{s.Name}: {sites} sites (expected {s.Sites}); warnings [{string.Join(" | ", warns)}]; errors [{string.Join(" | ", errs)}] ({s.Why})");
        }

        // ---- run 2: baseline SE without the pattern: the same overlaps are NEW conflicts (errors) ----
        var (code2, out2, rep2) = AbiCheck(abicheck, game, work, "baseline", baselineSe);
        if (code2 == 2) pass("with a baseline SE lacking the hook, AbiCheck exits 2"); else fail($"baseline run exit {code2} (expected 2)");
        foreach (var s in shapes)
        {
            var p = Plugin(rep2, s.Name);
            if (p == null) { fail($"{s.Name}: not in the baseline report"); continue; }
            var errs = p.Value.GetProperty("Errors").EnumerateArray().Where(e => e.GetProperty("Kind").GetString() == "NATIVE-SITE-NEW-CONFLICT").Select(e => e.GetProperty("Member").GetString()).ToList();
            bool ok = errs.Count == s.Overlaps.Length && s.Overlaps.All(o => errs.Any(e => e.Contains(o) && e.EndsWith("NEW with this SE")));
            if (!ok) fail($"{s.Name}: baseline errors [{string.Join(" | ", errs)}], expected {s.Overlaps.Length}");
            else if (s.Overlaps.Length > 0) pass($"{s.Name}: NEW conflict reported as ERROR against the baseline SE");
        }
        if (shapes.Where(s => s.Overlaps.Length == 0).All(s => Plugin(rep2, s.Name)?.GetProperty("Status").GetString() == "OK"))
            pass("every non-site shape stays OK against the baseline SE (no false conflict)");
        else fail("a non-site shape was flagged against the baseline SE");
    }

    static JsonElement? Plugin(JsonDocument report, string shape)
    {
        foreach (var p in report.RootElement.GetProperty("Plugins").EnumerateArray())
            if (p.GetProperty("Path").GetString().EndsWith("/Shape_" + shape + ".dll")) return p;
        return null;
    }

    static (int Code, string Out, JsonDocument Report) AbiCheck(string abicheck, string game, string work, string name, string baseline)
    {
        var json = Path.Combine(work, name + ".json");
        var psi = new ProcessStartInfo("dotnet") { RedirectStandardOutput = true, RedirectStandardError = true, UseShellExecute = false };
        foreach (var a in new[] { abicheck, "--game", game, "--native", "--json", json }) psi.ArgumentList.Add(a);
        if (baseline != null) { psi.ArgumentList.Add("--baseline-se-dir"); psi.ArgumentList.Add(baseline); }
        using var p = Process.Start(psi);
        var stdout = p.StandardOutput.ReadToEndAsync(); var stderr = p.StandardError.ReadToEndAsync();
        p.WaitForExit();
        var text = stdout.Result + stderr.Result;
        File.WriteAllText(Path.Combine(work, name + ".txt"), text);
        return (p.ExitCode, text, File.Exists(json) ? JsonDocument.Parse(File.ReadAllText(json)) : JsonDocument.Parse("{\"Plugins\":[]}"));
    }

    // One plugin assembly: class Fixture with `static void Install(object a, object b, long c)` and helpers.
    sealed class Fx
    {
        public readonly AssemblyDefinition Assembly;
        public readonly ModuleDefinition M;
        public readonly TypeDefinition Type, Guard;
        public readonly MethodDefinition Install;
        public readonly MethodReference FromRva;
        public readonly ILProcessor Il;
        public Fx(string name, MethodDefinition fromRva)
        {
            Assembly = NewAssembly("Shape_" + name);
            M = Assembly.MainModule;
            Type = new TypeDefinition("", "Fixture", TypeAttributes.Public | TypeAttributes.Class | TypeAttributes.Abstract | TypeAttributes.Sealed, M.TypeSystem.Object);
            Guard = new TypeDefinition("", "Guard", TypeAttributes.Public | TypeAttributes.Class, M.TypeSystem.Object);
            M.Types.Add(Type); M.Types.Add(Guard);
            Install = Method(Type, "Install", M.TypeSystem.Void, true, ("a", M.TypeSystem.Object), ("b", M.TypeSystem.Object), ("c", M.TypeSystem.Int64));
            FromRva = M.ImportReference(fromRva);
            Il = Install.Body.GetILProcessor();
        }
        public MethodDefinition Helper(string name, bool isStatic, params (string, TypeReference)[] ps)
        {
            var m = Method(Guard, name, name == "FromRva" ? M.TypeSystem.Object : M.TypeSystem.Void, isStatic, ps);
            if (name == "FromRva") m.Body.GetILProcessor().Emit(OpCodes.Ldnull);
            m.Body.GetILProcessor().Emit(OpCodes.Ret);
            return m;
        }
        public MethodDefinition Ctor(params (string, TypeReference)[] ps)
        {
            var m = new MethodDefinition(".ctor", MethodAttributes.Public | MethodAttributes.HideBySig | MethodAttributes.SpecialName | MethodAttributes.RTSpecialName, M.TypeSystem.Void);
            foreach (var (n, t) in ps) m.Parameters.Add(new ParameterDefinition(n, ParameterAttributes.None, t));
            m.Body.GetILProcessor().Emit(OpCodes.Ret);
            Guard.Methods.Add(m);
            return m;
        }
        // class Holder { public int X { set => ...; } } with a C# 9 init-only setter: its return type is
        // `void modreq(System.Runtime.CompilerServices.IsExternalInit)`, the marker class declared in the
        // plugin itself as compilers require on frameworks without it.
        public (MethodDefinition Ctor, MethodDefinition SetX) InitHolder()
        {
            var marker = new TypeDefinition("System.Runtime.CompilerServices", "IsExternalInit", TypeAttributes.NotPublic | TypeAttributes.Class | TypeAttributes.Abstract | TypeAttributes.Sealed, M.TypeSystem.Object);
            var holder = new TypeDefinition("", "Holder", TypeAttributes.Public | TypeAttributes.Class, M.TypeSystem.Object);
            M.Types.Add(marker); M.Types.Add(holder);
            var ctor = new MethodDefinition(".ctor", MethodAttributes.Public | MethodAttributes.HideBySig | MethodAttributes.SpecialName | MethodAttributes.RTSpecialName, M.TypeSystem.Void);
            ctor.Body.GetILProcessor().Emit(OpCodes.Ret);
            holder.Methods.Add(ctor);
            var setX = new MethodDefinition("set_X", MethodAttributes.Public | MethodAttributes.HideBySig | MethodAttributes.SpecialName, new RequiredModifierType(marker, M.TypeSystem.Void));
            setX.Parameters.Add(new ParameterDefinition("value", ParameterAttributes.None, M.TypeSystem.Int32));
            setX.Body.GetILProcessor().Emit(OpCodes.Ret);
            holder.Methods.Add(setX);
            return (ctor, setX);
        }
        public MethodDefinition Sink3()
        {
            var existing = Guard.Methods.FirstOrDefault(x => x.Name == "Sink");
            if (existing != null) return existing;
            var hook = FromRva.ReturnType;
            var m = Method(Guard, "Sink", M.TypeSystem.Void, true, ("hooks", M.TypeSystem.Object), ("worker", M.TypeSystem.Object), ("target", hook));
            m.Body.GetILProcessor().Emit(OpCodes.Ret);
            return m;
        }
    }

    static MethodDefinition Method(TypeDefinition owner, string name, TypeReference ret, bool isStatic, params (string, TypeReference)[] ps)
    {
        var m = new MethodDefinition(name, MethodAttributes.Public | MethodAttributes.HideBySig | (isStatic ? MethodAttributes.Static : 0), ret);
        foreach (var (n, t) in ps) m.Parameters.Add(new ParameterDefinition(n, ParameterAttributes.None, t));
        owner.Methods.Add(m);
        return m;
    }

    // Every fixture assembly binds its core types to the synthetic mscorlib 4.0.0.0 (no public key).
    static AssemblyDefinition NewAssembly(string name)
    {
        var a = AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition(name, new Version(1, 0, 0, 0)), name, ModuleKind.Dll);
        a.MainModule.AssemblyReferences.Add(new AssemblyNameReference("mscorlib", new Version(4, 0, 0, 0)));
        return a;
    }

    static AssemblyDefinition SeAssembly(string version, string pattern)
    {
        var a = NewAssembly("SHCDESE");
        a.Name.Version = new Version(version);
        var m = a.MainModule;
        var t = new TypeDefinition("SHCDESE.Detours", "FixtureDetours", TypeAttributes.Public | TypeAttributes.Class, m.TypeSystem.Object);
        m.Types.Add(t);
        var md = Method(t, "Install", m.TypeSystem.Void, true);
        var il = md.Body.GetILProcessor();
        if (pattern != null) { il.Emit(OpCodes.Ldstr, pattern); il.Emit(OpCodes.Pop); }
        il.Emit(OpCodes.Ret);
        return a;
    }

    static AssemblyDefinition Corlib()
    {
        var a = AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("mscorlib", new Version(4, 0, 0, 0)), "mscorlib", ModuleKind.Dll);
        var m = a.MainModule;
        var obj = new TypeDefinition("System", "Object", TypeAttributes.Public | TypeAttributes.Class);
        m.Types.Add(obj);
        var vt = new TypeDefinition("System", "ValueType", TypeAttributes.Public | TypeAttributes.Class | TypeAttributes.Abstract, obj);
        m.Types.Add(vt);
        foreach (var n in new[] { "Void", "Boolean", "Int32", "UInt32", "Int64", "UInt64", "IntPtr", "UIntPtr" })
            m.Types.Add(new TypeDefinition("System", n, TypeAttributes.Public | TypeAttributes.Sealed | TypeAttributes.SequentialLayout, vt));
        m.Types.Add(new TypeDefinition("System", "String", TypeAttributes.Public | TypeAttributes.Sealed | TypeAttributes.Class, obj));
        return a;
    }

    // Minimal x64 PE: what AbiCheck's NativeImage reads (e_lfanew, section table, SizeOfImage).
    static byte[] Pe()
    {
        var b = new byte[0x5400];
        b[0] = (byte)'M'; b[1] = (byte)'Z';
        BitConverter.GetBytes(0x80).CopyTo(b, 0x3C);
        const int pe = 0x80, opt = pe + 24, optSize = 0xF0;
        b[pe] = (byte)'P'; b[pe + 1] = (byte)'E';
        BitConverter.GetBytes((ushort)0x8664).CopyTo(b, pe + 4);
        BitConverter.GetBytes((ushort)2).CopyTo(b, pe + 6);
        BitConverter.GetBytes((ushort)optSize).CopyTo(b, pe + 20);
        BitConverter.GetBytes((ushort)0x2022).CopyTo(b, pe + 22);
        BitConverter.GetBytes((ushort)0x20B).CopyTo(b, opt);
        BitConverter.GetBytes(0x7000).CopyTo(b, opt + 56);
        BitConverter.GetBytes(0x400).CopyTo(b, opt + 60);
        void Section(int i, string name, int va, int size, int raw, uint flags)
        {
            int o = opt + optSize + i * 40;
            Encoding.ASCII.GetBytes(name).CopyTo(b, o);
            BitConverter.GetBytes(size).CopyTo(b, o + 8); BitConverter.GetBytes(va).CopyTo(b, o + 12);
            BitConverter.GetBytes(size).CopyTo(b, o + 16); BitConverter.GetBytes(raw).CopyTo(b, o + 20);
            BitConverter.GetBytes(flags).CopyTo(b, o + 36);
        }
        Section(0, ".text", 0x1000, 0x4000, 0x400, 0x60000020);
        Section(1, ".data", 0x5000, 0x1000, 0x4400, 0xC0000040);
        for (int i = 0x400; i < 0x4400; i++) b[i] = 0xCC;
        SePattern.Split(' ').Select(h => Convert.ToByte(h, 16)).ToArray().CopyTo(b, 0x400 + 0x2000 - 0x1000);
        return b;
    }
}
