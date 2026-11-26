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

        // The actual MountedHybrid owned-entry helper compares 32 live bytes. A hook at +20 or
        // +31 is a conflict; +32 is adjacent. Image hashes and call-only classifiers own no such span.
        Add("LiveEntry20", 1, new[] { "Install:Guard.Check(rva) [0x1FEC,+32)" }, "strict live check includes byte +20", fx => fx.LiveCall(0x1FEC));
        Add("LiveEntry31", 1, new[] { "Install:Guard.Check(rva) [0x1FE1,+32)" }, "strict live check includes its final byte +31", fx => fx.LiveCall(0x1FE1));
        Add("LiveEntryEnd", 1, Array.Empty<string>(), "byte +32 is outside the strict live span", fx => fx.LiveCall(0x1FE0));
        Add("RenamedLiveEntry", 1, new[] { "Install:Guard.OwnedEntry(rva) [0x1FEC,+32)" }, "proof follows the whole body, not the method name", fx => fx.LiveCall(0x1FEC, "OwnedEntry"));
        Add("NamedCheckOnly", 1, Array.Empty<string>(), "a method named Check without a live comparison stays16", fx => fx.LiveCall(0x1FEC, variant: "name-only"));
        Add("ImageOnly64", 1, Array.Empty<string>(), "a64-byte image hash does not own live bytes", fx =>
        {
            var image = fx.Helper("RequireImageBytes", true, ("image", fx.M.TypeSystem.Object), ("rva", fx.M.TypeSystem.Int32), ("length", fx.M.TypeSystem.Int32));
            fx.Il.Emit(OpCodes.Ldnull); fx.Il.Emit(OpCodes.Ldc_I4, 0x1FEC); fx.Il.Emit(OpCodes.Ldc_I4, 64); fx.Il.Emit(OpCodes.Call, image);
        });
        Add("CallOnly32", 1, Array.Empty<string>(), "copying32 bytes to a call-only classifier is not strict ownership", fx => fx.LiveCall(0x1FEC, "RequireCallable", "call-only"));
        Add("FakeFrameworkOwner", 1, Array.Empty<string>(), "a plugin-local same-name Marshal.Copy is not the framework primitive", fx => fx.LiveCall(0x1FEC, variant: "fake-owner"));
        Add("ShortLiveCopy", 1, Array.Empty<string>(), "a16-byte copy cannot prove a32-byte pristine span", fx => fx.LiveCall(0x1FEC, variant: "short-copy"));
        Add("ReversedLiveCompare", 1, Array.Empty<string>(), "throwing on equality is not a mismatch guard", fx => fx.LiveCall(0x1FEC, variant: "reversed"));
        Add("SkippedLiveLoop", 1, Array.Empty<string>(), "a loop that bypasses comparisons cannot prove ownership", fx => fx.LiveCall(0x1FEC, variant: "skipped-loop"));
        Add("ShiftedLiveImage", 1, Array.Empty<string>(), "comparison against another image offset is not the same span", fx => fx.LiveCall(0x1FEC, variant: "shifted-image"));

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

        CheckNativeImageMapping(abicheck, work, pass, fail);
    }

    // Exercise the compiled production NativeImage in the existing native-sites
    // suite. Reflection crosses this executable's internal boundary only; the
    // observable contract is exact ordered RVA hits and executable membership.
    // A small dense oracle is the predecessor's Array.Copy algorithm, independent
    // of the sparse implementation. Large virtual images use explicit expectations
    // and an allocation bound, avoiding a second SizeOfImage-sized test buffer.
    static void CheckNativeImageMapping(string abicheck, string work, Action<string> pass, Action<string> fail)
    {
        var assembly = System.Reflection.Assembly.LoadFrom(Path.GetFullPath(abicheck));
        var type = assembly.GetType("NativeImage", throwOnError: true);
        var load = type.GetMethod("Load");
        var find = type.GetMethod("Find");
        var isCode = type.GetMethod("IsCode");
        const uint exec = 0x60000020, data = 0xC0000040;
        var cases = new[]
        {
            new ImageCase("RawPadding", 0x3000,
                new[] { new ImageSection(0x1000, 0x20, 0x30, 0x400, exec) },
                new[] { (0x400, new byte[] { 0x10, 0x20, 0x30, 0x40 }), (0x41F, new byte[] { 0xFE, 0xDE, 0xAD, 0xBE, 0xEF }) },
                new[] { "10 20 30 40", "FE 00 00 00", "DE AD BE EF", "?? ?? 30 40", "00 00 00 00", "?? ?? ?? ??" },
                new long[] { 0xFFF, 0x1000, 0x102F, 0x1030 }),
            new ImageCase("ZeroFill", 0x3000,
                new[] { new ImageSection(0x1000, 0x30, 0x20, 0x400, exec) },
                new[] { (0x41C, new byte[] { 0xDE, 0xAD, 0xBE, 0xEF }) },
                new[] { "DE AD BE EF", "BE EF 00 00", "?? EF ? 00", "00 00 00 00" },
                new long[] { 0x101F, 0x1020, 0x102F, 0x1030 }),
            new ImageCase("ZeroVirtualSize", 0x3000,
                new[] { new ImageSection(0x1000, 0, 0x10, 0x400, exec) },
                new[] { (0x40C, new byte[] { 0x12, 0x34, 0x56, 0x78 }) },
                new[] { "12 34 56 78", "34 56 78 00", "?? ?? 56 78" },
                new long[] { 0x1000, 0x100F, 0x1010 }),
            new ImageCase("AdjacentCode", 0x3000,
                new[] { new ImageSection(0x1000, 0x10, 0x10, 0x400, exec), new ImageSection(0x1010, 0x10, 0x10, 0x420, exec) },
                new[] { (0x40C, new byte[] { 0x11, 0x22, 0xAA, 0xBB }), (0x420, new byte[] { 0xCC, 0xDD, 0x33, 0x44 }) },
                new[] { "11 22 AA BB", "AA BB CC DD", "CC DD 33 44", "?? ?? 33 44" },
                new long[] { 0xFFF, 0x1000, 0x1010, 0x101F, 0x1020 }),
            new ImageCase("LaterDataOverwrite", 0x3000,
                new[] { new ImageSection(0x1000, 0x20, 0x20, 0x400, exec), new ImageSection(0x1004, 4, 4, 0x440, data) },
                new[] { (0x404, new byte[] { 0x11, 0x22, 0x33, 0x44 }), (0x440, new byte[] { 0x99, 0x88, 0x77, 0x66 }) },
                new[] { "11 22 33 44", "99 88 77 66", "CC CC 99 88", "77 66 CC CC" },
                new long[] { 0x1003, 0x1004, 0x1008, 0x1020 }),
            new ImageCase("LaterVirtualTailRetainsEarlierBytes", 0x3000,
                new[] { new ImageSection(0x1000, 0x30, 0x30, 0x400, exec), new ImageSection(0x1010, 0x20, 4, 0x460, data) },
                new[] { (0x418, new byte[] { 0x12, 0x34, 0x56, 0x78 }), (0x460, new byte[] { 0x99, 0x88, 0x77, 0x66 }) },
                new[] { "12 34 56 78", "99 88 77 66", "66 CC CC CC", "00 00 00 00", "?? 34 ? 78" },
                new long[] { 0x1000, 0x1010, 0x1018, 0x102F, 0x1030 }),
            new ImageCase("ReversedRvaSectionOrder", 0x3000,
                new[] { new ImageSection(0x2000, 0x10, 0x10, 0x400, exec), new ImageSection(0x1000, 0x10, 0x10, 0x440, exec) },
                new[] { (0x408, new byte[] { 0x12, 0x34, 0x56, 0x78 }), (0x448, new byte[] { 0x12, 0x34, 0x56, 0x78 }) },
                new[] { "12 34 56 78", "?? 34 ? 78", "CC CC CC CC" },
                new long[] { 0xFFF, 0x1000, 0x1010, 0x1FFF, 0x2000, 0x2010 }),
            new ImageCase("CodeOverlapDuplicates", 0x3000,
                new[] { new ImageSection(0x1000, 0x20, 0x20, 0x400, exec), new ImageSection(0x1004, 0x10, 0x10, 0x440, exec) },
                new[] { (0x444, new byte[] { 0x12, 0x34, 0x56, 0x78 }) },
                new[] { "12 34 56 78", "?? 34 ? 78", "CC CC CC CC" },
                new long[] { 0x1000, 0x1013, 0x1014, 0x101F, 0x1020 }),
            new ImageCase("ImageEndClipsPadding", 0x1010,
                new[] { new ImageSection(0x1000, 0x10, 0x20, 0x400, exec) },
                new[] { (0x40C, new byte[] { 0x12, 0x34, 0x56, 0x78 }) },
                new[] { "12 34 56 78", "34 56 78 00", "00 00 00 00" },
                new long[] { 0x100F, 0x1010, 0x101F, 0x1020 }),
            new ImageCase("CodeGap", 0x4000,
                new[] { new ImageSection(0x1000, 0x10, 0x10, 0x400, exec), new ImageSection(0x2000, 0x10, 0x10, 0x440, exec) },
                Array.Empty<(int, byte[])>(), new[] { "00 00 00 00", "CC CC CC CC", "? CC CC ?" },
                new long[] { 0x100F, 0x1010, 0x1FFF, 0x2000, 0x2010 }),
        };

        foreach (var c in cases)
        {
            try
            {
                var bytes = ImagePe(c.Size, c.Sections, c.Writes);
                var path = Path.Combine(work, "image-" + c.Name + ".dll");
                File.WriteAllBytes(path, bytes);
                var image = load.Invoke(null, new object[] { path });
                var dense = DenseImage(bytes, c.Size, c.Sections);
                bool matches = true;
                foreach (var pattern in c.Patterns)
                {
                    var expected = DenseFind(dense, c.Sections, pattern);
                    var actual = (List<int>)find.Invoke(image, new object[] { pattern });
                    if (!actual.SequenceEqual(expected))
                    {
                        fail($"NativeImage {c.Name}: {pattern} hits [{string.Join(",", actual.Select(x => x.ToString("X")))}] != dense [{string.Join(",", expected.Select(x => x.ToString("X")))}]");
                        matches = false;
                    }
                }
                foreach (long rva in c.Membership)
                {
                    bool expected = c.Sections.Any(s => (s.Flags & 0x20000000) != 0 && rva >= s.Va && rva < s.Va + Math.Max(s.VirtualSize, s.RawSize));
                    if ((bool)isCode.Invoke(image, new object[] { rva }) != expected)
                    { fail($"NativeImage {c.Name}: IsCode(0x{rva:X}) != {expected}"); matches = false; }
                }
                if (matches) pass($"NativeImage {c.Name}: exact ordered pattern RVAs and IsCode match the predecessor's dense mapping");
            }
            catch (Exception e) { fail($"NativeImage {c.Name}: {e.GetBaseException().GetType().Name}: {e.GetBaseException().Message}"); }
        }

        // 32 MiB virtual-only BSS is deliberately much larger than this tiny file.
        // This catches SizeOfImage allocation without consuming the real image's
        // 137 MiB in the fixture. The executable-zero variant also has to skip
        // a sparse zero region without treating its nonzero anchor as a match.
        foreach (bool executableBss in new[] { false, true })
        {
            string name = executableBss ? "SparseExecutableZero" : "SparseBss";
            try
            {
                var sections = new[] { new ImageSection(0x1000, 0x20, 0x20, 0x400, exec),
                    new ImageSection(0x2000, 0x2000000 - 0x2000, 0, 0, executableBss ? exec : data) };
                var bytes = ImagePe(0x2000000, sections, new[] { (0x408, new byte[] { 0x12, 0x34, 0x56, 0x78 }) });
                string path = Path.Combine(work, "image-" + name + ".dll");
                File.WriteAllBytes(path, bytes);
                long before = GC.GetAllocatedBytesForCurrentThread();
                var image = load.Invoke(null, new object[] { path });
                long allocated = GC.GetAllocatedBytesForCurrentThread() - before;
                var hits = (List<int>)find.Invoke(image, new object[] { "12 34 ?? 78" });
                bool membership = (bool)isCode.Invoke(image, new object[] { 0x1FFFFFFL });
                if (allocated < 1024 * 1024 && hits.SequenceEqual(new[] { 0x1008 }) && membership == executableBss)
                    pass($"NativeImage {name}: exact RVA 0x1008, virtual membership {membership}, Load allocated {allocated} bytes (<1 MiB), 32 MiB virtual image");
                else fail($"NativeImage {name}: Load allocated {allocated} bytes, hits [{string.Join(",", hits)}], IsCode {membership}");
            }
            catch (Exception e) { fail($"NativeImage {name}: {e.GetBaseException().GetType().Name}: {e.GetBaseException().Message}"); }
        }
    }

    sealed record ImageSection(int Va, int VirtualSize, int RawSize, int Raw, uint Flags);
    sealed record ImageCase(string Name, int Size, ImageSection[] Sections, (int Offset, byte[] Bytes)[] Writes, string[] Patterns, long[] Membership);

    static byte[] ImagePe(int size, ImageSection[] sections, (int Offset, byte[] Bytes)[] writes)
    {
        var b = new byte[Math.Max(0x400, sections.Max(s => s.Raw + s.RawSize))];
        b[0] = (byte)'M'; b[1] = (byte)'Z';
        const int pe = 0x80, opt = pe + 24, optSize = 0xF0;
        BitConverter.GetBytes(pe).CopyTo(b, 0x3C);
        b[pe] = (byte)'P'; b[pe + 1] = (byte)'E';
        BitConverter.GetBytes((ushort)0x8664).CopyTo(b, pe + 4);
        BitConverter.GetBytes((ushort)sections.Length).CopyTo(b, pe + 6);
        BitConverter.GetBytes((ushort)optSize).CopyTo(b, pe + 20);
        BitConverter.GetBytes((ushort)0x20B).CopyTo(b, opt);
        BitConverter.GetBytes(size).CopyTo(b, opt + 56);
        for (int i = 0; i < sections.Length; i++)
        {
            var s = sections[i]; int at = opt + optSize + i * 40;
            BitConverter.GetBytes(s.VirtualSize).CopyTo(b, at + 8);
            BitConverter.GetBytes(s.Va).CopyTo(b, at + 12);
            BitConverter.GetBytes(s.RawSize).CopyTo(b, at + 16);
            BitConverter.GetBytes(s.Raw).CopyTo(b, at + 20);
            BitConverter.GetBytes(s.Flags).CopyTo(b, at + 36);
            if (s.RawSize > 0) Array.Fill(b, (byte)0xCC, s.Raw, s.RawSize);
        }
        foreach (var (offset, value) in writes) value.CopyTo(b, offset);
        return b;
    }

    static byte[] DenseImage(byte[] file, int size, ImageSection[] sections)
    {
        var bytes = new byte[size];
        foreach (var s in sections)
            Array.Copy(file, s.Raw, bytes, s.Va, Math.Min(s.RawSize, s.VirtualSize == 0 ? s.RawSize : s.VirtualSize));
        return bytes;
    }

    static List<int> DenseFind(byte[] image, ImageSection[] sections, string pattern)
    {
        var bytes = pattern.Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(s => s.Contains('?') ? -1 : Convert.ToInt32(s, 16)).ToArray();
        var hits = new List<int>();
        int first = Array.FindIndex(bytes, x => x >= 0);
        if (first < 0) return hits;
        foreach (var s in sections.Where(s => (s.Flags & 0x20000000) != 0))
        {
            int end = Math.Min(image.Length, s.Va + Math.Max(s.VirtualSize, s.RawSize)) - bytes.Length;
            for (int at = s.Va; at <= end; at++)
            {
                if (image[at + first] != bytes[first]) continue;
                bool ok = true;
                for (int k = 0; k < bytes.Length && ok; k++) ok = bytes[k] < 0 || image[at + k] == bytes[k];
                if (ok) hits.Add(at);
            }
        }
        return hits;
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
        // A Cecil fixture of the complete release IL of HybridController.Check. Its framework
        // declarations below are linkable stubs only: these native-memory methods are never executed.
        public void LiveCall(int rva, string name = "Check", string variant = "strict")
        {
            var core = M.TypeSystem.CoreLibrary;
            var spanType = new TypeReference("System", "ReadOnlySpan`1", M, core, true);
            spanType.GenericParameters.Add(new GenericParameter("T", spanType));
            var span = new GenericInstanceType(spanType); span.GenericArguments.Add(M.TypeSystem.Byte);
            var check = Method(Guard, name, M.TypeSystem.Void, true, ("module", M.TypeSystem.IntPtr), ("image", span), ("rva", M.TypeSystem.Int32), ("hash", M.TypeSystem.String));
            var il = check.Body.GetILProcessor();
            MethodReference Ref(string type, string member, TypeReference result, bool self, params TypeReference[] ps)
            {
                int dot = type.LastIndexOf('.');
                var owner = new TypeReference(type[..dot], type[(dot + 1)..], M, core, type is "System.IntPtr" or "System.Int32");
                var method = new MethodReference(member, result, owner) { HasThis = self };
                foreach (var p in ps) method.Parameters.Add(new ParameterDefinition(p));
                return method;
            }
            if (variant == "name-only") il.Emit(OpCodes.Ret);
            else
            {
                var native = new TypeDefinition("ByzantineUnits", "NativeGuard", TypeAttributes.Public | TypeAttributes.Class, M.TypeSystem.Object); M.Types.Add(native);
                var image = Method(native, "RequireImageBytes", M.TypeSystem.Void, true, ("image", span), ("rva", M.TypeSystem.Int32), ("length", M.TypeSystem.Int32), ("hash", M.TypeSystem.String), ("what", M.TypeSystem.String));
                image.Body.GetILProcessor().Emit(OpCodes.Ret);
                var array = new ArrayType(M.TypeSystem.Byte);
                check.Body.Variables.Add(new VariableDefinition(array)); check.Body.Variables.Add(new VariableDefinition(M.TypeSystem.Int32));
                il.Emit(OpCodes.Ldarg_1); il.Emit(OpCodes.Ldarg_2); il.Emit(OpCodes.Ldc_I4_S, (sbyte)64); il.Emit(OpCodes.Ldarg_3); il.Emit(OpCodes.Ldstr, "mounted hybrid dependency"); il.Emit(OpCodes.Call, image);
                il.Emit(OpCodes.Ldc_I4_S, (sbyte)32); il.Emit(OpCodes.Newarr, M.TypeSystem.Byte); il.Emit(OpCodes.Stloc_0);
                il.Emit(OpCodes.Ldarg_0); il.Emit(OpCodes.Ldarg_2); il.Emit(OpCodes.Call, Ref("System.IntPtr", "op_Addition", M.TypeSystem.IntPtr, false, M.TypeSystem.IntPtr, M.TypeSystem.Int32));
                il.Emit(OpCodes.Ldloc_0); il.Emit(OpCodes.Ldc_I4_0); il.Emit(OpCodes.Ldc_I4_S, (sbyte)(variant == "short-copy" ? 16 : 32));
                MethodReference copy = Ref("System.Runtime.InteropServices.Marshal", "Copy", M.TypeSystem.Void, false, M.TypeSystem.IntPtr, array, M.TypeSystem.Int32, M.TypeSystem.Int32);
                if (variant == "fake-owner")
                {
                    var fake = new TypeDefinition("System.Runtime.InteropServices", "Marshal", TypeAttributes.Public | TypeAttributes.Class, M.TypeSystem.Object); M.Types.Add(fake);
                    copy = Method(fake, "Copy", M.TypeSystem.Void, true, ("source", M.TypeSystem.IntPtr), ("destination", array), ("startIndex", M.TypeSystem.Int32), ("length", M.TypeSystem.Int32));
                    ((MethodDefinition)copy).Body.GetILProcessor().Emit(OpCodes.Ret);
                }
                il.Emit(OpCodes.Call, copy);
                if (variant == "call-only")
                {
                    var classify = Helper("ClassifyCallable", true, ("live", array)); il.Emit(OpCodes.Ldloc_0); il.Emit(OpCodes.Call, classify); il.Emit(OpCodes.Ret);
                }
                else
                {
                    var loop = Instruction.Create(OpCodes.Ldloc_0); var increment = Instruction.Create(OpCodes.Ldloc_1);
                    var test = Instruction.Create(OpCodes.Ldloc_1); var ret = Instruction.Create(OpCodes.Ret);
                    il.Emit(OpCodes.Ldc_I4_0); il.Emit(OpCodes.Stloc_1); il.Emit(OpCodes.Br_S, test);
                    il.Append(loop); il.Emit(OpCodes.Ldloc_1); il.Emit(OpCodes.Ldelem_U1); il.Emit(OpCodes.Ldarga_S, check.Parameters[1]);
                    il.Emit(variant == "shifted-image" ? OpCodes.Ldc_I4_0 : OpCodes.Ldarg_2); il.Emit(OpCodes.Ldloc_1); il.Emit(OpCodes.Add);
                    var spanParameter = spanType.GenericParameters[0];
                    var item = new MethodReference("get_Item", new RequiredModifierType(new TypeReference("System.Runtime.InteropServices", "InAttribute", M, core), new ByReferenceType(spanParameter)), span) { HasThis = true };
                    item.Parameters.Add(new ParameterDefinition(M.TypeSystem.Int32)); il.Emit(OpCodes.Call, item); il.Emit(OpCodes.Ldind_U1);
                    il.Emit(variant == "reversed" ? OpCodes.Bne_Un_S : OpCodes.Beq_S, increment);
                    il.Emit(OpCodes.Ldstr, "Mounted hybrid conflict at RVA "); il.Emit(OpCodes.Ldarga_S, check.Parameters[2]); il.Emit(OpCodes.Ldstr, "X");
                    il.Emit(OpCodes.Call, Ref("System.Int32", "ToString", M.TypeSystem.String, true, M.TypeSystem.String)); il.Emit(OpCodes.Ldstr, "; existing detour retained.");
                    il.Emit(OpCodes.Call, Ref("System.String", "Concat", M.TypeSystem.String, false, M.TypeSystem.String, M.TypeSystem.String, M.TypeSystem.String));
                    il.Emit(OpCodes.Newobj, Ref("System.InvalidOperationException", ".ctor", M.TypeSystem.Void, true, M.TypeSystem.String)); il.Emit(OpCodes.Throw);
                    il.Append(increment); il.Emit(OpCodes.Ldc_I4_1); il.Emit(OpCodes.Add); il.Emit(OpCodes.Stloc_1);
                    il.Append(test); il.Emit(OpCodes.Ldloc_0); il.Emit(OpCodes.Ldlen); il.Emit(OpCodes.Conv_I4); il.Emit(OpCodes.Blt_S, variant == "skipped-loop" ? ret : loop); il.Append(ret);
                }
            }
            var value = new VariableDefinition(span); Install.Body.Variables.Add(value);
            Il.Emit(OpCodes.Ldloca, value); Il.Emit(OpCodes.Initobj, span);
            Il.Emit(OpCodes.Ldc_I4_0); Il.Emit(OpCodes.Conv_I); Il.Emit(OpCodes.Ldloc, value);
            Il.Emit(OpCodes.Ldc_I4, rva); Il.Emit(OpCodes.Ldstr, "fixture hash"); Il.Emit(OpCodes.Call, check);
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
        foreach (var n in new[] { "Void", "Boolean", "Byte", "Int32", "UInt32", "Int64", "UInt64", "IntPtr", "UIntPtr" })
            m.Types.Add(new TypeDefinition("System", n, TypeAttributes.Public | TypeAttributes.Sealed | TypeAttributes.SequentialLayout, vt));
        var str = new TypeDefinition("System", "String", TypeAttributes.Public | TypeAttributes.Sealed | TypeAttributes.Class, obj); m.Types.Add(str);
        // A newly constructed core module has no metadata reader. Primitive references from an
        // ordinary fixture module preserve ECMA primitive signature codes, unlike TypeDefinitions.
        var primitive = NewAssembly("FixturePrimitiveReferences").MainModule.TypeSystem;
        var voidType = primitive.Void; var byteType = primitive.Byte;
        var integerType = primitive.Int32; var stringType = primitive.String; var pointerType = primitive.IntPtr;
        var intptr = m.Types.Single(t => t.Name == "IntPtr");
        var int32 = m.Types.Single(t => t.Name == "Int32");
        var add = Method(intptr, "op_Addition", pointerType, true, ("value", pointerType), ("offset", integerType));
        add.Body.GetILProcessor().Emit(OpCodes.Ldc_I4_0); add.Body.GetILProcessor().Emit(OpCodes.Conv_I); add.Body.GetILProcessor().Emit(OpCodes.Ret);
        var format = Method(int32, "ToString", stringType, false, ("format", stringType)); format.Body.GetILProcessor().Emit(OpCodes.Ldnull); format.Body.GetILProcessor().Emit(OpCodes.Ret);
        var concat = Method(str, "Concat", stringType, true, ("a", stringType), ("b", stringType), ("c", stringType)); concat.Body.GetILProcessor().Emit(OpCodes.Ldnull); concat.Body.GetILProcessor().Emit(OpCodes.Ret);
        var exception = new TypeDefinition("System", "InvalidOperationException", TypeAttributes.Public | TypeAttributes.Class, obj); m.Types.Add(exception);
        var ctor = Method(exception, ".ctor", voidType, false, ("message", stringType)); ctor.Body.GetILProcessor().Emit(OpCodes.Ret);
        var marshal = new TypeDefinition("System.Runtime.InteropServices", "Marshal", TypeAttributes.Public | TypeAttributes.Class, obj); m.Types.Add(marshal);
        var copy = Method(marshal, "Copy", voidType, true, ("source", pointerType), ("destination", new ArrayType(byteType)), ("startIndex", integerType), ("length", integerType)); copy.Body.GetILProcessor().Emit(OpCodes.Ret);
        var attr = new TypeDefinition("System.Runtime.InteropServices", "InAttribute", TypeAttributes.Public | TypeAttributes.Class, obj); m.Types.Add(attr);
        var span = new TypeDefinition("System", "ReadOnlySpan`1", TypeAttributes.Public | TypeAttributes.Sealed | TypeAttributes.SequentialLayout, vt); m.Types.Add(span);
        var parameter = new GenericParameter("T", span); span.GenericParameters.Add(parameter);
        var item = Method(span, "get_Item", new RequiredModifierType(attr, new ByReferenceType(parameter)), false, ("index", integerType)); item.Body.GetILProcessor().Emit(OpCodes.Ldc_I4_0); item.Body.GetILProcessor().Emit(OpCodes.Conv_U); item.Body.GetILProcessor().Emit(OpCodes.Ret);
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
