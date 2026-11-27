// BindingChecks --cat <ByzantineCataphractTest.dll> --old <ByzantineUnits 0.1.77> --new <ByzantineUnits 0.1.77.1>
//               --unqualified <any other ByzantineUnits build> --game <game folder> [--also <another accepted Units DLL>]
//   Part 1: Mono.Cecil. Every ByzantineUnits type/member the CataphractTest DLL references, and every member its
//           UnitsBridge binds by name, must have the identical definition in old and new (signature, attributes,
//           normalized IL, locals, handlers; whole shape for the small types it reads).
//   Part 2: runs this program again in a child process per case, where the actual CataphractTest UnitsBridge
//           constructor is invoked by reflection with the installed file pin (0.1.77): 0.1.77 and 0.1.77.1 must pass,
//           any other Units build must be refused, and a changed file pin must not unlock 0.1.77.1.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class Program
{
    private static int pass, fail;
    private static void Check(bool ok, string what) { if (ok) pass++; else { fail++; Console.WriteLine("FAIL " + what); } }
    private static string Sha(string path) { using (var s = SHA256.Create()) return BitConverter.ToString(s.ComputeHash(File.ReadAllBytes(path))).Replace("-", "").ToLowerInvariant(); }

    private static int Main(string[] args)
    {
        var a = new Dictionary<string, string>();
        for (int i = 0; i + 1 < args.Length; i += 2) a[args[i]] = args[i + 1];
        if (a.ContainsKey("--bridge-units")) return Bridge(a["--cat"], a["--bridge-units"], a["--bridge-pin"], a["--game"], a.ContainsKey("--expect-refusal"));
        string cat = a["--cat"], oldUnits = a["--old"], newUnits = a["--new"], other = a["--unqualified"], game = a["--game"];
        string also = a.ContainsKey("--also") ? a["--also"] : null;
        Console.WriteLine($"CataphractTest {Sha(cat)}; Units old {Sha(oldUnits)}; new {Sha(newUnits)}");

        var resolver = new DefaultAssemblyResolver();
        foreach (string d in new[] { Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Managed"), Path.Combine(game, "BepInEx", "core"), Path.Combine(game, "BepInEx", "plugins", "000shcdese") })
            resolver.AddSearchDirectory(d);
        var p = new ReaderParameters { AssemblyResolver = resolver, InMemory = true };
        ModuleDefinition catModule = ModuleDefinition.ReadModule(cat, p), oldModule = ModuleDefinition.ReadModule(oldUnits, p), newModule = ModuleDefinition.ReadModule(newUnits, p);

        // Compile-time references into ByzantineUnits.
        var typeRefs = catModule.GetTypeReferences().Where(t => Scope(t) == "ByzantineUnits").Select(t => t.FullName).Distinct().OrderBy(x => x).ToList();
        var memberRefs = catModule.GetMemberReferences().Where(m => Scope(m.DeclaringType) == "ByzantineUnits").ToList();
        Console.WriteLine($"compile-time references into ByzantineUnits: {typeRefs.Count} types ({string.Join(", ", typeRefs)}), {memberRefs.Count} members");
        foreach (MemberReference m in memberRefs)
        {
            string old = Describe(Resolve(oldModule, m)), now = Describe(Resolve(newModule, m));
            Check(old != null && old == now, "compile-time member unchanged: " + m.FullName);
        }
        foreach (string t in typeRefs)
            Check(Shape(oldModule.GetType(t)) is string s && s == Shape(newModule.GetType(t)), "referenced type shape unchanged: " + t);

        // Members UnitsBridge binds by name (runtime/cataphract-test/src/UnitsBridge.cs at 23010213).
        TypeDefinition sprites(ModuleDefinition m) => m.GetType("ByzantineUnits.UnitSprites");
        TypeDefinition route(ModuleDefinition m) => m.GetType("ByzantineUnits.UnitPlacement");
        var bound = new List<(string Name, Func<ModuleDefinition, IMemberDefinition> Find)>
        {
            ("UnitSprites.placement", m => sprites(m).Fields.Single(f => f.Name == "placement")),
            ("UnitSprites.bindings", m => sprites(m).Fields.Single(f => f.Name == "bindings")),
            ("UnitSprites.cheerActive", m => sprites(m).Fields.Single(f => f.Name == "cheerActive")),
            ("UnitSprites.IsEditorCursor", m => sprites(m).Methods.Single(x => x.Name == "IsEditorCursor")),
            ("UnitPlacement.TryReadTag", m => route(m).Methods.Single(x => x.Name == "TryReadTag")),
            ("UnitPlacement.CataphractAppearanceFor", m => route(m).Methods.Single(x => x.Name == "CataphractAppearanceFor")),
            ("UnitPlacement.ArmedVariant", m => route(m).Properties.Single(x => x.Name == "ArmedVariant").GetMethod),
        };
        foreach (var b in bound) Check(Describe(b.Find(oldModule)) is string s && s == Describe(b.Find(newModule)), "bound member unchanged: " + b.Name);
        Check(Shape(oldModule.GetType("ByzantineUnits.UnitVariant")) is string sv && sv == Shape(newModule.GetType("ByzantineUnits.UnitVariant")),
            "bound type shape unchanged: ByzantineUnits.UnitVariant");
        // UnitSprites/Binding: UnitsBridge reads only its UnitId and Chimp fields from instances Units creates, so those two
        // fields and the type's own attributes must be identical; members Units adds for its own use are listed, not refused.
        {
            TypeDefinition oldBinding = oldModule.GetType("ByzantineUnits.UnitSprites/Binding"), newBinding = newModule.GetType("ByzantineUnits.UnitSprites/Binding");
            Check(oldBinding != null && newBinding != null && oldBinding.Attributes == newBinding.Attributes &&
                  oldBinding.BaseType?.FullName == newBinding.BaseType?.FullName, "bound type unchanged: ByzantineUnits.UnitSprites/Binding (kind, attributes, base)");
            foreach (string field in new[] { "UnitId", "Chimp" })
                Check(Describe(oldBinding?.Fields.FirstOrDefault(x => x.Name == field)) is string bf && bf == Describe(newBinding?.Fields.FirstOrDefault(x => x.Name == field)),
                    "bound field unchanged: UnitSprites/Binding." + field);
            var oldMembers = new HashSet<string>(oldBinding.Fields.Select(x => Describe(x)).Concat(oldBinding.Methods.Select(x => N(x.FullName))));
            var removed = oldBinding.Fields.Where(x => !newBinding.Fields.Any(y => Describe(y) == Describe(x))).Select(x => x.Name).ToList();
            var addedFields = newBinding.Fields.Where(x => !oldMembers.Contains(Describe(x))).Select(x => x.Name).ToList();
            Console.WriteLine("UnitSprites/Binding: fields added for Units' own use: " + (addedFields.Count == 0 ? "none" : string.Join(", ", addedFields)) +
                "; removed or changed: " + (removed.Count == 0 ? "none" : string.Join(", ", removed)));
        }
        TypeReference appearance = route(newModule).Methods.Single(x => x.Name == "CataphractAppearanceFor").ReturnType;
        Check(Shape(oldModule.GetType(appearance.FullName)) is string sa && sa == Shape(newModule.GetType(appearance.FullName)), "bound type shape unchanged: " + appearance.FullName);
        TypeReference weapon = newModule.GetType(appearance.FullName).Fields.Single(f => f.Name == "Weapon").FieldType;
        Check(Shape(oldModule.GetType(weapon.FullName)) is string sw && sw == Shape(newModule.GetType(weapon.FullName)), "bound type shape unchanged: " + weapon.FullName);
        // Binding instances are created and updated by these methods; their bodies must be unchanged too.
        foreach (MethodDefinition writer in sprites(oldModule).Methods.Concat(sprites(oldModule).NestedTypes.SelectMany(n => n.Methods))
            .Where(x => x.HasBody && x.Body.Instructions.Any(i => i.Operand is FieldReference f && f.DeclaringType.Name == "Binding" && (f.Name == "UnitId" || f.Name == "Chimp") && (i.OpCode == OpCodes.Stfld))))
        {
            MethodDefinition twin = Twin(newModule, writer);
            Check(twin != null && Describe(writer) == Describe(twin), "Binding writer unchanged: " + writer.FullName);
        }

        // Every method whose body differs, so a reviewer sees the full set this binding does not touch.
        var changed = oldModule.Types.SelectMany(All).Where(x => x.HasBody).Select(x => (x, Twin(newModule, x))).Where(t => t.Item2 == null || Describe(t.Item1) != Describe(t.Item2)).Select(t => N(t.Item1.FullName)).ToList();
        var added = newModule.Types.SelectMany(All).Where(x => Twin(oldModule, x) == null).Select(x => x.FullName).ToList();
        Console.WriteLine($"Units methods changed: {changed.Count}; added: {added.Count}");
        foreach (string c in changed) Console.WriteLine("  changed " + c);
        foreach (string c in added) Console.WriteLine("  added " + c);
        var boundNames = new HashSet<string>(bound.Select(b => b.Find(oldModule) is MethodDefinition md ? N(md.FullName) : null).Where(x => x != null));
        Check(!changed.Any(boundNames.Contains), "no bound method is among the changed ones");

        // Part 2: the actual bridge, one child process per Units DLL.
        string self = Assembly.GetExecutingAssembly().Location;
        string pin = Sha(oldUnits), zero = new string('0', 64);
        Check(Sha(other) != pin && Sha(other) != Sha(newUnits), "unqualified control is a different Units build");
        Check(Child(self, cat, newUnits, pin, game, false) == 0, "installed pin (0.1.77): actual UnitsBridge accepts Units 0.1.77.1");
        Check(Child(self, cat, oldUnits, pin, game, false) == 0, "installed pin (0.1.77): actual UnitsBridge accepts Units 0.1.77 (rollback)");
        Check(Child(self, cat, other, pin, game, true) == 0, "installed pin (0.1.77): actual UnitsBridge refuses any other Units build");
        Check(Child(self, cat, newUnits, zero, game, true) == 0, "changed pin: 0.1.77.1 is not accepted without the 0.1.77 pin");
        Check(Child(self, cat, oldUnits, zero, game, true) == 0, "changed pin: 0.1.77 is refused");
        if (also != null)
        {
            Check(Child(self, cat, also, pin, game, false) == 0, "installed pin (0.1.77): actual UnitsBridge also accepts " + Path.GetFileName(Path.GetDirectoryName(also)));
            Check(Child(self, cat, also, zero, game, true) == 0, "changed pin: " + Path.GetFileName(Path.GetDirectoryName(also)) + " is not accepted without the 0.1.77 pin");
        }
        Console.WriteLine($"{(fail == 0 ? "PASS" : "FAIL")} {pass} checks passed, {fail} failed");
        return fail == 0 ? 0 : 1;
    }

    // Compiler-generated lambda and cache names carry an ordinal that shifts when unrelated members are added
    // (<Install>b__40_3 becomes <Install>b__48_3); compare them by their stable suffix only.
    private static readonly System.Text.RegularExpressions.Regex Ordinal =
        new System.Text.RegularExpressions.Regex(@"(b__|9__|<>c__DisplayClass)\d+_(\d+)");
    private static string N(string name) => name == null ? null : Ordinal.Replace(name, "$1#_$2");

    private static string Scope(TypeReference t)
    {
        while (t != null && t.DeclaringType != null) t = t.DeclaringType;
        return t?.Scope is AssemblyNameReference n ? n.Name : t?.Scope is ModuleDefinition m ? m.Assembly.Name.Name : t?.Scope?.Name;
    }

    private static IEnumerable<MethodDefinition> All(TypeDefinition t) => t.Methods.Concat(t.NestedTypes.SelectMany(All));
    private static IEnumerable<TypeDefinition> Nested(TypeDefinition t) => new[] { t }.Concat(t.NestedTypes.SelectMany(Nested));

    private static MethodDefinition Twin(ModuleDefinition other, MethodDefinition m)
    {
        TypeDefinition type = other.GetType(m.DeclaringType.FullName);
        TypeDefinition type2 = type ?? other.Types.SelectMany(Nested).FirstOrDefault(x => N(x.FullName) == N(m.DeclaringType.FullName));
        return type2?.Methods.FirstOrDefault(x => N(x.FullName) == N(m.FullName));
    }

    private static IMemberDefinition Resolve(ModuleDefinition module, MemberReference reference)
    {
        TypeDefinition type = module.GetType(reference.DeclaringType.FullName);
        if (type == null) return null;
        if (reference is FieldReference f) return type.Fields.FirstOrDefault(x => x.Name == f.Name && x.FieldType.FullName == f.FieldType.FullName);
        if (reference is MethodReference r) return type.Methods.FirstOrDefault(x => x.Name == r.Name && x.FullName == r.GetElementMethod().FullName.Replace("ByzantineUnits.", "ByzantineUnits.")) ??
            type.Methods.FirstOrDefault(x => x.Name == r.Name && x.Parameters.Count == r.Parameters.Count &&
                x.ReturnType.FullName == r.ReturnType.FullName && x.Parameters.Select(q => q.ParameterType.FullName).SequenceEqual(r.Parameters.Select(q => q.ParameterType.FullName)));
        return null;
    }

    private static string Describe(IMemberDefinition member)
    {
        switch (member)
        {
            case null: return null;
            case FieldDefinition f: return N($"F {f.FullName} {f.Attributes} {(f.HasConstant ? f.Constant : "")}");
            case MethodDefinition m:
                var text = new List<string> { N($"M {m.FullName} {m.Attributes} {m.ImplAttributes}") };
                if (m.HasBody)
                {
                    text.Add("locals " + string.Join(",", m.Body.Variables.Select(v => v.VariableType.FullName)) + " init " + m.Body.InitLocals + " stack " + m.Body.MaxStackSize);
                    var index = m.Body.Instructions.Select((ins, k) => (ins, k)).ToDictionary(t => t.ins, t => t.k);
                    foreach (Instruction ins in m.Body.Instructions)
                        text.Add(ins.OpCode.Name + " " + Operand(ins.Operand, index));
                    foreach (ExceptionHandler h in m.Body.ExceptionHandlers)
                        text.Add($"eh {h.HandlerType} {index[h.TryStart]} {Pos(h.TryEnd, index)} {index[h.HandlerStart]} {Pos(h.HandlerEnd, index)} {h.CatchType?.FullName}");
                }
                return string.Join("\n", text);
            default: return member.FullName;
        }
    }

    private static string Pos(Instruction i, Dictionary<Instruction, int> index) => i == null ? "end" : index[i].ToString();

    private static string Operand(object operand, Dictionary<Instruction, int> index)
    {
        switch (operand)
        {
            case null: return "";
            case Instruction target: return "@" + index[target];
            case Instruction[] targets: return string.Join(",", targets.Select(t => "@" + index[t]));
            case MemberReference member: return N(member.FullName);
            case VariableDefinition v: return "v" + v.Index;
            case ParameterDefinition q: return "p" + q.Index;
            default: return Convert.ToString(operand, System.Globalization.CultureInfo.InvariantCulture);
        }
    }

    private static string Shape(TypeDefinition t)
    {
        if (t == null) return null;
        var lines = new List<string> { $"T {t.FullName} {t.Attributes} base {t.BaseType?.FullName}" };
        lines.AddRange(t.Fields.Select(f => Describe(f)));
        lines.AddRange(t.Properties.Select(q => $"P {q.FullName}"));
        lines.AddRange(t.Methods.Select(m => Describe(m)));
        lines.AddRange(t.NestedTypes.Select(Shape));
        return string.Join("\n", lines);
    }

    private static int Child(string self, string cat, string units, string pin, string game, bool expectRefusal)
    {
        var info = new ProcessStartInfo(self) { UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true,
            Arguments = $"--cat \"{cat}\" --bridge-units \"{units}\" --bridge-pin {pin} --game \"{game}\"" + (expectRefusal ? " --expect-refusal yes" : "") };
        using (Process child = Process.Start(info))
        {
            string output = child.StandardOutput.ReadToEnd() + child.StandardError.ReadToEnd();
            child.WaitForExit();
            Console.Write(string.Join("", output.Split('\n').Where(l => l.Trim().Length > 0).Select(l => "  [bridge] " + l.TrimEnd() + "\n")));
            return child.ExitCode;
        }
    }

    // Child process: the actual CataphractTest UnitsBridge constructor against one real Units DLL.
    private static int Bridge(string cat, string units, string pin, string game, bool expectRefusal)
    {
        var dirs = new[] { Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Managed"), Path.Combine(game, "BepInEx", "core"), Path.Combine(game, "BepInEx", "plugins", "000shcdese") };
        AppDomain.CurrentDomain.AssemblyResolve += (_, e) =>
        {
            string name = new AssemblyName(e.Name).Name;
            if (name == "ByzantineUnits") return Assembly.LoadFrom(units);
            foreach (string d in dirs) { string path = Path.Combine(d, name + ".dll"); if (File.Exists(path)) return Assembly.LoadFrom(path); }
            return null;
        };
        Assembly catAssembly = Assembly.LoadFrom(cat);
        Type bridge = catAssembly.GetType("ByzantineCataphractTest.UnitsBridge", true);
        ConstructorInfo ctor = bridge.GetConstructor(BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public, null, new[] { typeof(string) }, null);
        try
        {
            ctor.Invoke(new object[] { pin });
            string loaded = AppDomain.CurrentDomain.GetAssemblies().First(x => x.GetName().Name == "ByzantineUnits").Location;
            Console.WriteLine($"constructed against {Path.GetFileName(Path.GetDirectoryName(loaded))}/{Path.GetFileName(loaded)} ({Sha(loaded).Substring(0, 8)}) with pin {pin.Substring(0, 8)}: contract accepted");
            return expectRefusal ? 1 : 0;
        }
        catch (TargetInvocationException ex)
        {
            Console.WriteLine($"refused with pin {pin.Substring(0, 8)}: {ex.InnerException?.GetType().Name}: {ex.InnerException?.Message}");
            return expectRefusal && ex.InnerException is InvalidDataException && ex.InnerException.Message.Contains("installed Units hash changed") ? 0 : 1;
        }
    }
}
