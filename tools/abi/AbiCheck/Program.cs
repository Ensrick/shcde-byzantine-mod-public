// AbiCheck: offline binary-compatibility (link) audit of BepInEx plugins against the Script
// Extender and game assemblies they will load next to.
//
// Why it exists (incident 2026-10-08, docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md): the official
// SE 2.14.0 bundle replaced a 2.12 fork build. SE 2.14 retyped GameUnit.r_ControllableForPlayerId
// (byte -> UInt16), renamed GameUnit.N0000019A and lacked the fork-only Garrison API types. Mono
// binds every field and method reference by name AND signature when it JIT-compiles a method, so
// each plugin method touching those members threw MissingFieldException / TypeLoadException at its
// first call: units placed from the editor stayed stock, voices and art were never attached.
//
// This tool performs the same binding Mono performs, without starting the game:
//   * every TypeRef, FieldRef (name + field type) and MethodRef (name, arity, return and parameter
//     types) of every target assembly is resolved against the exact assembly set the game would
//     load (game Managed folder, BepInEx core, the SE folder or a candidate SE folder, the other
//     plugins), simple-name binding like Mono for non-strong-named assemblies;
//   * every unresolved reference is reported with the plugin methods that use it;
//   * with --baseline-se-dir it also reports SE interop struct fields our plugins use whose
//     native offset, size or type changed between the two SE builds (links fine, reads other bytes);
//   * with --core-dir it binds against a candidate BepInEx core folder (BepInEx update gate).
// An assembly whose analysis throws is reported as ERROR (ANALYSIS-FAILED) and counts as a failure.
// Exit code 0 = every target links; 2 = at least one ERROR; 1 = usage or I/O failure.
using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

var opt = Options.Parse(args);
if (opt == null) return 1;

var env = new Env(opt);
var report = new Report
{
    Tool = "AbiCheck/1",
    CheckedAtUtc = DateTime.UtcNow.ToString("o"),
    GamePath = opt.Game,
    SeDir = env.SeDir,
    SeVersion = env.SeVersion,
    SeSha256 = env.SeSha256,
    BaselineSeDir = opt.BaselineSeDir,
};

var targets = env.Targets();
if (targets.Count == 0) { Console.Error.WriteLine("No target assemblies found."); return 1; }

ModuleDefinition baselineSe = null;
if (opt.BaselineSeDir != null)
{
    var p = Path.Combine(opt.BaselineSeDir, "SHCDESE.dll");
    if (!File.Exists(p)) { Console.Error.WriteLine("Baseline SE has no SHCDESE.dll: " + p); return 1; }
    baselineSe = ModuleDefinition.ReadModule(p, new ReaderParameters { InMemory = true });
    report.BaselineSeVersion = baselineSe.Assembly.Name.Version.ToString();
}

foreach (var path in targets)
{
    var pr = new PluginReport { Path = Env.Rel(opt.Game, path), Sha256 = Env.Sha(path) };
    report.Plugins.Add(pr);
    ModuleDefinition module;
    try
    {
        module = ModuleDefinition.ReadModule(path, new ReaderParameters { AssemblyResolver = env.Resolver, InMemory = true });
    }
    catch (BadImageFormatException) { pr.Status = "SKIPPED-NATIVE"; continue; }
    catch (Exception e) { pr.Status = "ERROR"; pr.Errors.Add(new Problem("UNREADABLE", e.GetType().Name + ": " + e.Message, null)); continue; }

    pr.Assembly = module.Assembly.Name.Name + " " + module.Assembly.Name.Version;
    try
    {
        var uses = UsageIndex.Build(module);

        foreach (var ar in module.AssemblyReferences)
        {
            var found = env.Find(ar.Name);
            var refInfo = new AsmRef { Name = ar.Name, Version = ar.Version.ToString() };
            if (found == null)
            {
                if (Env.IsFrameworkFacade(ar.Name)) { refInfo.Resolved = "(runtime facade)"; }
                else
                {
                    refInfo.Resolved = null;
                    pr.Errors.Add(new Problem("MISSING-ASSEMBLY", ar.FullName, null));
                }
            }
            else
            {
                refInfo.Resolved = Env.Rel(opt.Game, found.Value.path);
                refInfo.ResolvedVersion = found.Value.version;
                if (found.Value.version != ar.Version.ToString()) refInfo.Note = "version differs (simple-name binding)";
            }
            pr.References.Add(refInfo);
        }

        foreach (var tr in module.GetTypeReferences())
        {
            if (tr.Scope is ModuleReference) continue;
            if (pr.Errors.Any(e => e.Kind == "MISSING-ASSEMBLY" && tr.Scope is AssemblyNameReference an && e.Member.StartsWith(an.Name + ","))) continue;
            TypeDefinition td = null; string why = null;
            try { td = tr.Resolve(); } catch (Exception e) { why = e.GetType().Name + ": " + e.Message; }
            if (td == null)
                pr.Errors.Add(new Problem("MISSING-TYPE", "[" + tr.Scope?.Name + "]" + tr.FullName + (why != null ? " (" + why + ")" : ""), uses.For(tr)));
        }

        foreach (var mr in module.GetMemberReferences())
        {
            if (mr.DeclaringType is ArrayType) continue; // runtime-provided array accessors
            var scope = Env.ScopeName(mr.DeclaringType);
            if (pr.Errors.Any(e => e.Kind == "MISSING-ASSEMBLY" && e.Member.StartsWith(scope + ","))) continue;
            IMemberDefinition def = null; string why = null;
            try { def = mr is FieldReference fr ? fr.Resolve() : mr is MethodReference mref ? mref.Resolve() : null; }
            catch (Exception e) { why = e.GetType().Name + ": " + e.Message; }
            if (def != null) { if (mr is FieldReference f2 && baselineSe != null) LayoutDrift(f2, (FieldDefinition)def, baselineSe, pr, uses); continue; }
            var kind = mr is FieldReference ? "MISSING-FIELD" : "MISSING-METHOD";
            pr.Errors.Add(new Problem(kind, "[" + scope + "]" + mr.FullName + Hint(mr) + (why != null ? " (" + why + ")" : ""), uses.For(mr)));
        }

        foreach (var t in module.GetTypes())
            foreach (var m in t.Methods.Where(m => m.IsPInvokeImpl && m.PInvokeInfo?.Module != null))
            {
                var lib = m.PInvokeInfo.Module.Name;
                if (!env.NativeExists(lib, path)) pr.Warnings.Add(new Problem("PINVOKE-LIBRARY-NOT-FOUND", lib + " for " + m.FullName, null));
            }

        pr.Status = pr.Errors.Count > 0 ? "BROKEN" : pr.Warnings.Count > 0 ? "OK-WITH-WARNINGS" : "OK";
    }
    catch (Exception e)
    {
        // Never let one assembly stop the audit of the others: report it, and count it as a failure.
        pr.Status = "ERROR";
        pr.Errors.Add(new Problem("ANALYSIS-FAILED", e.GetType().Name + ": " + e.Message + " at " + e.StackTrace?.Split('\n').FirstOrDefault()?.Trim(), null));
    }
    finally { module.Dispose(); }
}

// ---- native hook coexistence (--native): our plugins' native sites versus the SE's own hooks ----
var nativeDll = Path.Combine(opt.Game, "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll");
if (opt.Native && !File.Exists(nativeDll))
    Console.WriteLine("NATIVE CHECK SKIPPED: no CrusaderDE.dll at " + nativeDll + " (not a game installation).");
else if (opt.Native)
{
    var dll = nativeDll;
    var image = NativeImage.Load(dll);
    report.NativeDll = Env.Rel(opt.Game, dll); report.NativeSha256 = Env.Sha(dll);
    var current = SeHookMap.Build(Path.Combine(env.SeDir, "SHCDESE.dll"), image);
    var baseline = opt.BaselineSeDir != null ? SeHookMap.Build(Path.Combine(opt.BaselineSeDir, "SHCDESE.dll"), image) : null;
    report.SeHookPatterns = current.PatternCount; report.SeHookMatches = current.Matches.Count;
    foreach (var pr in report.Plugins.Where(p => p.Status is not ("SKIPPED-NATIVE" or "ERROR")))
    {
        var path = Path.IsPathRooted(pr.Path) ? pr.Path : Path.Combine(opt.Game, pr.Path);
        List<NativeSites.Site> sites;
        try { sites = NativeSites.Extract(path, image, env.Resolver); }
        catch (Exception e)
        {
            // Same rule as the link check: an assembly whose analysis throws fails, and the run continues.
            pr.Errors.Add(new Problem("NATIVE-ANALYSIS-FAILED", e.GetType().Name + ": " + e.Message, null));
            pr.Status = "BROKEN";
            continue;
        }
        pr.NativeSites = sites.Count;
        foreach (var site in sites)
        {
            var now = current.Overlaps(site.Rva, site.Length);
            if (now.Count == 0) continue;
            bool isNew = baseline != null && baseline.Overlaps(site.Rva, site.Length).Count == 0;
            var msg = $"{site.Name} [0x{site.Rva:X},+{site.Length}) overlaps the SE hook pattern at 0x{now[0].Rva:X} (+{now[0].Length})" +
                      (baseline == null ? "" : isNew ? ": NEW with this SE" : ": present with the baseline SE too");
            if (isNew) pr.Errors.Add(new Problem("NATIVE-SITE-NEW-CONFLICT", msg, null));
            else pr.Warnings.Add(new Problem("NATIVE-SITE-SHARED", msg, null));
        }
        pr.Status = pr.Errors.Count > 0 ? "BROKEN" : pr.Warnings.Count > 0 ? "OK-WITH-WARNINGS" : "OK";
    }
    Console.WriteLine($"Native: {report.SeHookPatterns} SE byte patterns, {report.SeHookMatches} located in CrusaderDE.dll ({report.NativeSha256[..12]}); " +
                      $"{report.Plugins.Sum(p => p.NativeSites)} plugin native sites checked" + (baseline != null ? $" against SE {report.SeVersion} and baseline {report.BaselineSeVersion}." : "."));
}

report.Summary = new Summary
{
    Targets = report.Plugins.Count(p => p.Status != "SKIPPED-NATIVE"),
    Broken = report.Plugins.Count(p => p.Status is "BROKEN" or "ERROR"),
    Errors = report.Plugins.Sum(p => p.Errors.Count),
    Warnings = report.Plugins.Sum(p => p.Warnings.Count),
};

Console.WriteLine($"AbiCheck: SE {report.SeVersion} ({report.SeSha256[..12]}) from {Env.Rel(opt.Game, env.SeDir)}" + (baselineSe != null ? $"; baseline SE {report.BaselineSeVersion}" : "") +
                  (opt.CoreDir != null ? $"; BepInEx core from {env.CoreDir} ({env.Find("BepInEx")?.version})" : ""));
foreach (var p in report.Plugins.Where(p => p.Status != "SKIPPED-NATIVE"))
{
    Console.WriteLine($"{p.Status,-17} {p.Path}  [{p.Assembly}]  errors={p.Errors.Count} warnings={p.Warnings.Count}");
    if (!opt.Quiet)
    {
        foreach (var e in p.Errors) PrintProblem("  ERROR", e);
        foreach (var w in p.Warnings) PrintProblem("  WARN ", w);
    }
}
Console.WriteLine(report.Summary.Broken == 0
    ? $"PASS: {report.Summary.Targets} assemblies link against SE {report.SeVersion}; {report.Summary.Warnings} warnings."
    : $"FAIL: {report.Summary.Broken} of {report.Summary.Targets} assemblies have {report.Summary.Errors} unresolved references against SE {report.SeVersion}.");

if (opt.Json != null)
{
    Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(opt.Json)));
    File.WriteAllText(opt.Json, JsonSerializer.Serialize(report, new JsonSerializerOptions { WriteIndented = true }));
}
return report.Summary.Broken == 0 ? 0 : 2;

static void PrintProblem(string label, Problem p)
{
    Console.WriteLine($"{label} {p.Kind}: {p.Member}");
    if (p.UsedBy != null)
        foreach (var u in p.UsedBy.Take(6)) Console.WriteLine($"           used by {u}");
    if (p.UsedBy != null && p.UsedBy.Count > 6) Console.WriteLine($"           ... and {p.UsedBy.Count - 6} more methods");
}

// When a member does not resolve, say what the target type has under that name instead.
static string Hint(MemberReference mr)
{
    try
    {
        var t = mr.DeclaringType.Resolve();
        if (t == null) return " [declaring type missing]";
        if (mr is FieldReference)
        {
            var f = t.Fields.FirstOrDefault(x => x.Name == mr.Name);
            return f != null ? $" [now: {f.FieldType.FullName} {f.Name}]" : " [no field with this name]";
        }
        var ms = t.Methods.Where(x => x.Name == mr.Name).Select(x => x.FullName).ToList();
        return ms.Count > 0 ? " [now: " + string.Join(" | ", ms) + "]" : " [no method with this name]";
    }
    catch { return ""; }
}

// A field our plugin reads that still links can still move: report offset/size/type changes of SE
// interop struct fields between the baseline SE and the current SE.
static void LayoutDrift(FieldReference used, FieldDefinition now, ModuleDefinition baselineSe, PluginReport pr, UsageIndex uses)
{
    var nowType = now.DeclaringType;
    if (nowType.Module.Assembly.Name.Name != "SHCDESE" || !nowType.IsValueType || nowType.IsEnum) return;
    var oldType = baselineSe.GetType(nowType.FullName.Replace('/', '+')) ?? baselineSe.GetTypes().FirstOrDefault(t => t.FullName == nowType.FullName);
    if (oldType == null) return;
    var nowLayout = Layout.Of(nowType); var oldLayout = Layout.Of(oldType);
    if (nowLayout == null || oldLayout == null) return;
    if (!nowLayout.TryGetValue(now.Name, out var n)) return;
    if (!oldLayout.TryGetValue(now.Name, out var o))
    {
        pr.Warnings.Add(new Problem("LAYOUT-NEW-FIELD", $"{nowType.FullName}::{now.Name} not present in baseline SE (now +0x{n.Offset:X} {n.Type})", uses.For(used)));
        return;
    }
    if (o.Offset != n.Offset || o.Size != n.Size || o.Type != n.Type)
        pr.Warnings.Add(new Problem("LAYOUT-DRIFT", $"{nowType.FullName}::{now.Name} was +0x{o.Offset:X} {o.Type} ({o.Size} B), now +0x{n.Offset:X} {n.Type} ({n.Size} B)", uses.For(used)));
}

sealed class Options
{
    public string Game, SeDir, BaselineSeDir, CoreDir, Json;
    public bool Native;
    public List<string> Plugins = new(), Only = new(), Env = new();
    public bool Quiet;

    public static Options Parse(string[] a)
    {
        var o = new Options();
        for (int i = 0; i < a.Length; i++)
        {
            string Next() => i + 1 < a.Length ? a[++i] : throw new ArgumentException("missing value for " + a[i]);
            switch (a[i])
            {
                case "--game": o.Game = Path.GetFullPath(Next()); break;
                case "--se-dir": o.SeDir = Path.GetFullPath(Next()); break;
                case "--core-dir": o.CoreDir = Path.GetFullPath(Next()); break;
                case "--baseline-se-dir": o.BaselineSeDir = Path.GetFullPath(Next()); break;
                case "--plugin": o.Plugins.Add(Path.GetFullPath(Next())); break;
                case "--only": o.Only.Add(Next()); break;
                case "--env": o.Env.Add(Path.GetFullPath(Next())); break;
                case "--json": o.Json = Next(); break;
                case "--quiet": o.Quiet = true; break;
                case "--native": o.Native = true; break;
                default: Usage("unknown argument " + a[i]); return null;
            }
        }
        if (o.Game == null || !Directory.Exists(o.Game)) { Usage("--game <Stronghold Crusader Definitive Edition folder> is required"); return null; }
        return o;
    }

    static void Usage(string why)
    {
        Console.Error.WriteLine("AbiCheck: " + why);
        Console.Error.WriteLine("usage: AbiCheck --game <dir> [--se-dir <candidate SE plugin folder>] [--baseline-se-dir <old SE plugin folder>]");
        Console.Error.WriteLine("                [--core-dir <candidate BepInEx core folder>]");
        Console.Error.WriteLine("                [--plugin <dll or folder>]... [--only <substring>]... [--env <dll or folder>]... [--json <report.json>] [--quiet]");
        Console.Error.WriteLine("--env adds assemblies that will be installed alongside (for example a new SDK plugin) to the binding set.");
        Console.Error.WriteLine("Default targets: every managed DLL under BepInEx/plugins except the SE folder.");
    }
}

sealed class Env
{
    public readonly Options Opt;
    public readonly string SeDir, SeVersion, SeSha256, CoreDir;
    public readonly Resolver Resolver;
    readonly Dictionary<string, (string path, string version)> index = new(StringComparer.OrdinalIgnoreCase);
    readonly string installedSeDir, managedDir, pluginsDir;

    public Env(Options o)
    {
        Opt = o;
        managedDir = Path.Combine(o.Game, "Stronghold Crusader Definitive Edition_Data", "Managed");
        pluginsDir = Path.Combine(o.Game, "BepInEx", "plugins");
        installedSeDir = Path.Combine(pluginsDir, "000shcdese");
        SeDir = o.SeDir ?? installedSeDir;
        var se = Path.Combine(SeDir, "SHCDESE.dll");
        if (!File.Exists(se)) throw new FileNotFoundException("SHCDESE.dll not found in SE folder", se);
        SeSha256 = Sha(se);
        // Precedence mirrors what the running game sees first: the runtime's class libraries, then
        // BepInEx core, then the SE bundle (candidate replaces installed), then the other plugins.
        Add(managedDir, false);
        CoreDir = o.CoreDir ?? Path.Combine(o.Game, "BepInEx", "core");
        if (o.CoreDir != null && !File.Exists(Path.Combine(CoreDir, "BepInEx.dll")))
            throw new FileNotFoundException("BepInEx.dll not found in the candidate core folder", Path.Combine(CoreDir, "BepInEx.dll"));
        Add(CoreDir, false);
        Add(SeDir, true);
        foreach (var e in o.Env) { if (File.Exists(e)) AddFile(e); else Add(e, true); }
        foreach (var dir in Directory.GetDirectories(pluginsDir))
            if (!SameDir(dir, installedSeDir)) Add(dir, true);
        foreach (var f in Directory.GetFiles(pluginsDir, "*.dll")) AddFile(f);
        Add(Path.Combine(o.Game, "BepInEx", "patchers"), true);
        SeVersion = index.TryGetValue("SHCDESE", out var v) ? v.version : "?";
        Resolver = new Resolver(this);
    }

    static bool SameDir(string a, string b) => string.Equals(Path.GetFullPath(a).TrimEnd('\\', '/'), Path.GetFullPath(b).TrimEnd('\\', '/'), StringComparison.OrdinalIgnoreCase);

    void Add(string dir, bool recursive)
    {
        if (!Directory.Exists(dir)) return;
        foreach (var f in Directory.GetFiles(dir, "*.dll", recursive ? SearchOption.AllDirectories : SearchOption.TopDirectoryOnly))
        {
            if (f.Contains(Path.DirectorySeparatorChar + "ARM64" + Path.DirectorySeparatorChar)) continue;
            AddFile(f);
        }
    }

    void AddFile(string f)
    {
        var name = Path.GetFileNameWithoutExtension(f);
        if (index.ContainsKey(name)) return;
        try
        {
            using var m = ModuleDefinition.ReadModule(f, new ReaderParameters { InMemory = true });
            index[m.Assembly.Name.Name] = (f, m.Assembly.Name.Version.ToString());
        }
        catch { /* native or unreadable: not a managed binding target */ }
    }

    public (string path, string version)? Find(string simpleName) => index.TryGetValue(simpleName, out var v) ? v : null;

    public List<string> Targets()
    {
        var list = new List<string>();
        IEnumerable<string> From(string p) => File.Exists(p) ? new[] { p } : Directory.Exists(p) ? Directory.GetFiles(p, "*.dll", SearchOption.AllDirectories) : Array.Empty<string>();
        if (Opt.Plugins.Count > 0) list.AddRange(Opt.Plugins.SelectMany(From));
        else
        {
            foreach (var dir in Directory.GetDirectories(pluginsDir))
                if (!SameDir(dir, installedSeDir)) list.AddRange(Directory.GetFiles(dir, "*.dll", SearchOption.AllDirectories));
            list.AddRange(Directory.GetFiles(pluginsDir, "*.dll"));
        }
        list = list.Where(p => !p.Contains(Path.DirectorySeparatorChar + "ARM64" + Path.DirectorySeparatorChar)).Distinct(StringComparer.OrdinalIgnoreCase).ToList();
        if (Opt.Only.Count > 0) list = list.Where(p => Opt.Only.Any(s => p.Contains(s, StringComparison.OrdinalIgnoreCase))).ToList();
        // Only assemblies that are plugins or that plugins ship: skip copies of SE-bundled libraries.
        return list.OrderBy(p => p, StringComparer.OrdinalIgnoreCase).ToList();
    }

    public bool NativeExists(string lib, string pluginPath)
    {
        var name = lib.EndsWith(".dll", StringComparison.OrdinalIgnoreCase) ? lib : lib + ".dll";
        var dirs = new[] { Path.GetDirectoryName(pluginPath), Opt.Game, SeDir, Path.Combine(SeDir, "x86_64"), Environment.SystemDirectory,
                           Path.Combine(Opt.Game, "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64"), Path.Combine(Opt.Game, "MonoBleedingEdge", "EmbedRuntime") };
        if (lib is "__Internal" or "kernel32" or "user32" or "ntdll" or "msvcrt") return true;
        return dirs.Any(d => d != null && File.Exists(Path.Combine(d, name)));
    }

    public static bool IsFrameworkFacade(string name) => name is "netstandard" or "mscorlib" || name.StartsWith("System.");

    public static string ScopeName(TypeReference t)
    {
        while (t is TypeSpecification ts && ts.ElementType != null) t = ts.ElementType;
        while (t.DeclaringType != null && t.Scope == null) t = t.DeclaringType;
        return t.Scope is AssemblyNameReference a ? a.Name : t.Scope?.Name;
    }

    public static string Rel(string root, string p)
    {
        try { var r = Path.GetRelativePath(root, p); return r.StartsWith("..") ? p : r.Replace('\\', '/'); } catch { return p; }
    }

    public static string Sha(string p) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p)));
}

sealed class Resolver : IAssemblyResolver
{
    readonly Env env;
    readonly Dictionary<string, AssemblyDefinition> cache = new(StringComparer.OrdinalIgnoreCase);
    public Resolver(Env e) { env = e; }
    public AssemblyDefinition Resolve(AssemblyNameReference name) => Resolve(name, new ReaderParameters());
    public AssemblyDefinition Resolve(AssemblyNameReference name, ReaderParameters parameters)
    {
        if (cache.TryGetValue(name.Name, out var a)) return a;
        var found = env.Find(name.Name);
        if (found == null) throw new AssemblyResolutionException(name);
        a = AssemblyDefinition.ReadAssembly(found.Value.path, new ReaderParameters { AssemblyResolver = this, InMemory = true });
        cache[name.Name] = a;
        return a;
    }
    public void Dispose() { foreach (var a in cache.Values) a.Dispose(); cache.Clear(); }
}

// Which plugin methods use a given reference (for actionable reports).
sealed class UsageIndex
{
    readonly Dictionary<string, SortedSet<string>> map = new();
    public static UsageIndex Build(ModuleDefinition module)
    {
        var u = new UsageIndex();
        foreach (var t in module.GetTypes())
            foreach (var m in t.Methods)
            {
                var name = t.FullName + "::" + m.Name;
                if (m.HasBody)
                {
                    foreach (var i in m.Body.Instructions)
                        if (i.Operand is MemberReference r) u.Add(Key(r), name);
                    foreach (var v in m.Body.Variables) u.Add(Key(v.VariableType), name + " (local)");
                }
                foreach (var p in m.Parameters) u.Add(Key(p.ParameterType), name + " (parameter)");
                u.Add(Key(m.ReturnType), name + " (return)");
            }
        foreach (var t in module.GetTypes())
        {
            foreach (var f in t.Fields) u.Add(Key(f.FieldType), t.FullName + "::" + f.Name + " (field)");
            if (t.BaseType != null) u.Add(Key(t.BaseType), t.FullName + " (base type)");
        }
        return u;
    }
    static string Key(MemberReference r)
    {
        while (true)
        {
            if (r is MethodSpecification ms) { r = ms.ElementMethod; continue; }
            // A function pointer type (C# delegate*) is a TypeSpecification without an element type.
            if (r is TypeSpecification ts && ts.ElementType != null) { r = ts.ElementType; continue; }
            break;
        }
        if (r is MethodReference mr && mr.DeclaringType is GenericInstanceType git)
            return mr.Name + "@" + git.ElementType.FullName;
        if (r is FieldReference fr && fr.DeclaringType is GenericInstanceType gft)
            return fr.Name + "@" + gft.ElementType.FullName;
        return r.FullName;
    }
    void Add(string key, string user) { if (!map.TryGetValue(key, out var s)) map[key] = s = new SortedSet<string>(); s.Add(user); }
    public List<string> For(MemberReference r) => map.TryGetValue(Key(r), out var s) ? s.ToList() : new List<string>();
}

// Native layout of a sequential/explicit value type, as the runtime lays it out.
static class Layout
{
    public sealed record F(int Offset, int Size, string Type);

    public static Dictionary<string, F> Of(TypeDefinition t)
    {
        try
        {
            var result = new Dictionary<string, F>();
            int offset = 0;
            int pack = t.PackingSize > 0 ? t.PackingSize : 8;
            foreach (var f in t.Fields.Where(f => !f.IsStatic))
            {
                var (size, align) = SizeAlign(f.FieldType);
                if (t.IsExplicitLayout) offset = f.Offset;
                else
                {
                    int a = Math.Min(pack, align);
                    if (a > 1 && offset % a != 0) offset += a - offset % a;
                }
                result[f.Name] = new F(offset, size, f.FieldType.FullName);
                if (!t.IsExplicitLayout) offset += size;
            }
            return result;
        }
        catch { return null; }
    }

    static (int size, int align) SizeAlign(TypeReference t)
    {
        if (t.IsPointer || t.IsFunctionPointer || t.IsByReference) return (8, 8);
        switch (t.MetadataType)
        {
            case MetadataType.Boolean: case MetadataType.Byte: case MetadataType.SByte: return (1, 1);
            case MetadataType.Char: case MetadataType.Int16: case MetadataType.UInt16: return (2, 2);
            case MetadataType.Int32: case MetadataType.UInt32: case MetadataType.Single: return (4, 4);
            case MetadataType.Int64: case MetadataType.UInt64: case MetadataType.Double: return (8, 8);
            case MetadataType.IntPtr: case MetadataType.UIntPtr: return (8, 8);
        }
        var d = t.Resolve() ?? throw new InvalidOperationException("unresolved " + t.FullName);
        if (d.IsEnum) return SizeAlign(d.Fields.Single(f => f.Name == "value__").FieldType);
        if (!d.IsValueType) return (8, 8); // object reference
        if (d.ClassSize > 0 && !d.Fields.Any(f => !f.IsStatic && f.Name != "FixedElementField")) return (d.ClassSize, 1);
        if (d.ClassSize > 0) return (d.ClassSize, FirstAlign(d));
        var inner = Of(d) ?? throw new InvalidOperationException("layout " + d.FullName);
        int size = inner.Count == 0 ? 1 : inner.Values.Max(v => v.Offset + v.Size);
        return (size, d.PackingSize > 0 ? Math.Min(d.PackingSize, FirstAlign(d)) : FirstAlign(d));
    }

    static int FirstAlign(TypeDefinition d)
    {
        var f = d.Fields.FirstOrDefault(x => !x.IsStatic);
        return f == null ? 1 : SizeAlign(f.FieldType).align;
    }
}

sealed class Report
{
    public string Tool { get; set; }
    public string CheckedAtUtc { get; set; }
    public string GamePath { get; set; }
    public string SeDir { get; set; }
    public string SeVersion { get; set; }
    public string SeSha256 { get; set; }
    public string BaselineSeDir { get; set; }
    public string BaselineSeVersion { get; set; }
    public string NativeDll { get; set; }
    public string NativeSha256 { get; set; }
    public int SeHookPatterns { get; set; }
    public int SeHookMatches { get; set; }
    public Summary Summary { get; set; }
    public List<PluginReport> Plugins { get; set; } = new();
}

sealed class Summary
{
    public int Targets { get; set; }
    public int Broken { get; set; }
    public int Errors { get; set; }
    public int Warnings { get; set; }
}

sealed class PluginReport
{
    public string Path { get; set; }
    public string Sha256 { get; set; }
    public string Assembly { get; set; }
    public string Status { get; set; }
    public int NativeSites { get; set; }
    public List<AsmRef> References { get; set; } = new();
    public List<Problem> Errors { get; set; } = new();
    public List<Problem> Warnings { get; set; } = new();
}

sealed class AsmRef
{
    public string Name { get; set; }
    public string Version { get; set; }
    public string Resolved { get; set; }
    public string ResolvedVersion { get; set; }
    public string Note { get; set; }
}

sealed class Problem
{
    public Problem() { }
    public Problem(string kind, string member, List<string> usedBy) { Kind = kind; Member = member; UsedBy = usedBy; }
    public string Kind { get; set; }
    public string Member { get; set; }
    public List<string> UsedBy { get; set; }
}

// Sparse PE view of CrusaderDE.dll. Only raw file bytes are retained: SizeOfImage
// includes virtual/BSS ranges and must never determine our allocation size.
sealed class NativeImage
{
    byte[] file;
    int imageSize;
    readonly List<Slice> mapped = new();
    readonly record struct Slice(int Va, int Length, int Raw);
    public List<(int Va, int Size)> Code = new();

    public static NativeImage Load(string path)
    {
        var b = File.ReadAllBytes(path);
        int pe = BitConverter.ToInt32(b, 0x3C), sections = BitConverter.ToUInt16(b, pe + 6), optSize = BitConverter.ToUInt16(b, pe + 20), opt = pe + 24;
        int size = BitConverter.ToInt32(b, opt + 56);
        if (size < 0) throw new BadImageFormatException("Negative PE image size.");
        var img = new NativeImage { file = b, imageSize = size };
        for (int i = 0; i < sections; i++)
        {
            int o = opt + optSize + i * 40;
            int vsz = BitConverter.ToInt32(b, o + 8), va = BitConverter.ToInt32(b, o + 12), rsz = BitConverter.ToInt32(b, o + 16), raw = BitConverter.ToInt32(b, o + 20);
            uint flags = BitConverter.ToUInt32(b, o + 36);
            int n = Math.Min(rsz, vsz == 0 ? rsz : vsz);
            // The previous Array.Copy rejected these inputs; retain fail-closed
            // bounds without allocating the sparse destination just to check them.
            if (vsz < 0 || rsz < 0 || raw < 0 || va < 0 ||
                (long)raw + n > b.Length || (long)va + n > size)
                throw new BadImageFormatException("PE section raw/virtual copy is out of bounds.");
            if (n > 0) img.Map(new Slice(va, n, raw));
            if ((flags & 0x20000000) != 0) img.Code.Add((va, Math.Max(vsz, rsz)));
        }
        return img;
    }

    // Reproduce section-table Array.Copy ordering, including a later non-code
    // section overwriting bytes in a code range. Slices are disjoint and sorted;
    // uncovered RVAs still read as zero, just as in the old zeroed image array.
    void Map(Slice incoming)
    {
        int end = incoming.Va + incoming.Length;
        var next = new List<Slice>(mapped.Count + 2);
        foreach (var old in mapped)
        {
            int oldEnd = old.Va + old.Length;
            if (oldEnd <= incoming.Va || old.Va >= end) { next.Add(old); continue; }
            if (old.Va < incoming.Va) next.Add(new Slice(old.Va, incoming.Va - old.Va, old.Raw));
            if (oldEnd > end) next.Add(new Slice(end, oldEnd - end, old.Raw + end - old.Va));
        }
        next.Add(incoming);
        next.Sort(static (a, b) => a.Va.CompareTo(b.Va));
        mapped.Clear();
        mapped.AddRange(next);
    }

    byte ReadByte(int rva)
    {
        int lo = 0, hi = mapped.Count - 1;
        while (lo <= hi)
        {
            int mid = lo + (hi - lo) / 2;
            var span = mapped[mid];
            if (rva < span.Va) hi = mid - 1;
            else if (rva - span.Va >= span.Length) lo = mid + 1;
            else return file[span.Raw + rva - span.Va];
        }
        return 0;
    }

    public bool IsCode(long rva) => Code.Any(c => rva >= c.Va && rva < c.Va + c.Size);

    // Byte pattern "48 8B ?? 05" (? or ?? = any byte) -> every match in each
    // executable section. Search the first fixed byte in backed slices, skipping
    // sparse zero ranges only when that byte is nonzero. Verification can cross
    // raw/zero/section-copy boundaries, but never the current code range's end.
    // Dense zero matches still produce every hit; result size is not sampled/capped.
    public List<int> Find(string pattern)
    {
        var tokens = pattern.Split(' ', StringSplitOptions.RemoveEmptyEntries);
        var bytes = new int[tokens.Length];
        for (int i = 0; i < tokens.Length; i++) bytes[i] = tokens[i].Contains('?') ? -1 : Convert.ToInt32(tokens[i], 16);
        var hits = new List<int>();
        int first = Array.FindIndex(bytes, x => x >= 0);
        if (first < 0) return hits;

        void Check(int anchor)
        {
            int start = anchor - first;
            for (int k = 0; k < bytes.Length; k++)
                if (bytes[k] >= 0 && ReadByte(start + k) != bytes[k]) return;
            hits.Add(start);
        }
        void Zeros(int from, int to)
        {
            if (bytes[first] != 0) return;
            for (int anchor = from; anchor < to; anchor++) Check(anchor);
        }

        foreach (var (va, size) in Code)
        {
            int end = Math.Min(imageSize, va + size) - bytes.Length;
            if (end < va) continue;
            int cursor = va + first, limit = end + first + 1;
            foreach (var span in mapped)
            {
                int spanEnd = span.Va + span.Length;
                if (spanEnd <= cursor) continue;
                if (span.Va > cursor)
                {
                    int gapEnd = Math.Min(limit, span.Va);
                    Zeros(cursor, gapEnd);
                    cursor = gapEnd;
                }
                if (cursor >= limit) break;
                int to = Math.Min(limit, spanEnd);
                while (cursor < to)
                {
                    int hit = file.AsSpan(span.Raw + cursor - span.Va, to - cursor).IndexOf((byte)bytes[first]);
                    if (hit < 0) { cursor = to; break; }
                    cursor += hit;
                    Check(cursor);
                    cursor++;
                }
            }
            Zeros(cursor, limit);
        }
        return hits;
    }
}

// Every hex byte pattern string inside an assembly, located in CrusaderDE.dll.
sealed class SeHookMap
{
    public int PatternCount;
    public List<(int Rva, int Length, string Pattern)> Matches = new();
    static readonly System.Text.RegularExpressions.Regex Hex = new(@"^(?:[0-9A-Fa-f]{2}|\?\??)(?: (?:[0-9A-Fa-f]{2}|\?\??)){3,}$");
    public static bool IsPattern(string s) => s != null && Hex.IsMatch(s);
    public static IEnumerable<string> Patterns(ModuleDefinition m) =>
        m.GetTypes().SelectMany(t => t.Methods).Where(x => x.HasBody).SelectMany(x => x.Body.Instructions)
         .Where(i => i.OpCode.Code == Code.Ldstr && IsPattern(i.Operand as string)).Select(i => (string)i.Operand)
         .Concat(m.GetTypes().SelectMany(t => t.Fields).Where(f => f.HasConstant && IsPattern(f.Constant as string)).Select(f => (string)f.Constant))
         .Distinct();
    public static SeHookMap Build(string seDll, NativeImage image)
    {
        using var m = ModuleDefinition.ReadModule(seDll, new ReaderParameters { InMemory = true });
        var map = new SeHookMap();
        foreach (var p in Patterns(m))
        {
            map.PatternCount++;
            int len = p.Split(' ', StringSplitOptions.RemoveEmptyEntries).Length;
            foreach (var rva in image.Find(p)) map.Matches.Add((rva, Math.Max(len, 14), p));
        }
        return map;
    }
    public List<(int Rva, int Length, string Pattern)> Overlaps(long rva, int length) =>
        Matches.Where(x => x.Rva < rva + length && x.Rva + x.Length > rva).ToList();
}

// Native code sites a plugin hooks or requires untouched, kept only when they point into code:
//   * constants named *Rva*;
//   * RVA arguments of calls: HookTarget.FromRva(ulong rva, int offset), whose hook lands on
//     rva + offset (SE 2.14.1 RedBird.X64 HookCommitPipeline.ResolveAll and ApplyOffset), and every
//     parameter whose name ends in the word "rva" (rva, baseRva), which covers the plugins' own guards
//     such as NativeGuard.RequireImageBytes(expected, int rva, ...);
//   * byte patterns it scans for.
// An argument counts only when its value provably comes from constants (see ConstantArgument). Before
// FWP-ABI-01 (2026-10-11) only the instruction right before the FromRva call was read, which for the
// two-argument FromRva is the offset: the 22 `ldc.i4 <rva>; conv.i8; ldc.i4.0; call FromRva` sites of
// the installed plugins were missed (ByzantineArmorerUI 0.2.5 showed 0 native sites).
static class NativeSites
{
    public sealed record Site(string Name, long Rva, int Length);
    public static List<Site> Extract(string path, NativeImage image, IAssemblyResolver resolver = null)
    {
        var sites = new List<Site>();
        using var m = ModuleDefinition.ReadModule(path, new ReaderParameters { InMemory = true, AssemblyResolver = resolver });
        foreach (var t in m.GetTypes())
        {
            foreach (var f in t.Fields.Where(f => f.HasConstant && f.Name.Contains("Rva", StringComparison.OrdinalIgnoreCase)))
            {
                long v = f.Constant switch { int i => i, uint u => u, long l => l, ulong ul => (long)ul, _ => -1 };
                if (v > 0 && image.IsCode(v)) sites.Add(new Site(t.Name + "." + f.Name, v, 16));
            }
            foreach (var md in t.Methods.Where(x => x.HasBody))
            {
                var ins = md.Body.Instructions;
                HashSet<Instruction> joins = null;
                for (int i = 0; i < ins.Count; i++)
                {
                    if (ins[i].OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj && ins[i].Operand is MethodReference callee)
                        foreach (var (name, rva, length) in RvaArguments(md.Body, i, callee, ref joins))
                            if (image.IsCode(rva)) sites.Add(new Site(t.Name + "." + md.Name + ":" + name, rva, length));
                    if (ins[i].OpCode.Code == Code.Ldstr && SeHookMap.IsPattern(ins[i].Operand as string))
                    {
                        var s = (string)ins[i].Operand;
                        foreach (var rva in image.Find(s)) sites.Add(new Site(t.Name + "." + md.Name + ":pattern", rva, s.Split(' ').Length));
                    }
                }
            }
            foreach (var f in t.Fields.Where(f => f.HasConstant && SeHookMap.IsPattern(f.Constant as string)))
            {
                var s = (string)f.Constant;
                foreach (var rva in image.Find(s)) sites.Add(new Site(t.Name + "." + f.Name + ":pattern", rva, s.Split(' ').Length));
            }
        }
        return sites.DistinctBy(x => (x.Rva, x.Length)).ToList();
    }

    // Constant RVA calls, with a proven owned-live length or the existing inferred16-byte window.
    static List<(string Name, long Rva, int Length)> RvaArguments(MethodBody body, int at, MethodReference callee, ref HashSet<Instruction> joins)
    {
        var found = new List<(string, long, int)>();
        if (!callee.Parameters.Any(p => IsInteger(p.ParameterType))) return found;
        MethodDefinition def;
        try { def = callee.Resolve(); } catch (AssemblyResolutionException) { return found; } // the link check reports it
        if (def == null || def.Parameters.Count != callee.Parameters.Count) return found;
        bool hookTarget = callee.Name == "FromRva" && callee.DeclaringType.Name == "HookTarget";
        int offsetArg = hookTarget ? def.Parameters.ToList().FindIndex(p => p.Name == "offset" && IsInteger(p.ParameterType)) : -1;
        for (int k = 0; k < def.Parameters.Count; k++)
        {
            if (!IsRvaName(def.Parameters[k].Name) || !IsInteger(callee.Parameters[k].ParameterType)) continue;
            joins ??= Joins(body);
            var rva = ConstantArgument(body, at, callee, k, joins);
            if (rva is not > 0) continue;
            long offset = 0;
            if (offsetArg >= 0)
            {
                var o = ConstantArgument(body, at, callee, offsetArg, joins);
                if (o == null) continue; // the hooked address is not provable
                offset = o.Value;
            }
            var name = callee.Name == "FromRva" ? "FromRva" : callee.DeclaringType.Name + "." + callee.Name + "(" + def.Parameters[k].Name + ")";
            found.Add((offset == 0 ? name : $"{name}(+{offset})", rva.Value + offset,
                hookTarget ? 16 : OwnedLiveEntryLength(def, k)));
        }
        return found;
    }

    // Recognize the complete release-IL contract used by HybridController.Check, not its name.
    // Its 64-byte image hash is not live ownership: only the copied bytes, each compared with
    // image[rva+i] and throwing on inequality, require a pristine live span. Call-only classifiers,
    // image guards and unsupported bodies keep the existing conservative 16-byte annotation.
    static int OwnedLiveEntryLength(MethodDefinition method, int rvaParameter)
    {
        const string Span = "System.ReadOnlySpan`1<System.Byte>";
        if (!method.IsStatic || method.HasGenericParameters || !method.HasBody || rvaParameter != 2 ||
            method.ReturnType.FullName != "System.Void" || method.Parameters.Count != 4 ||
            !method.Parameters.Select(p => p.ParameterType.FullName).SequenceEqual(new[] { "System.IntPtr", Span, "System.Int32", "System.String" })) return 16;
        var body = method.Body;
        if (body.ExceptionHandlers.Count != 0 || body.Variables.Count != 2 ||
            body.Variables[0].VariableType.FullName != "System.Byte[]" || body.Variables[1].VariableType.FullName != "System.Int32") return 16;
        // Framework names alone are not proof: a plugin-local Marshal.Copy may be a no-op.
        if (method.Module.TypeSystem.CoreLibrary is not AssemblyNameReference core ||
            core.Name is not ("mscorlib" or "System.Private.CoreLib" or "System.Runtime")) return 16;
        bool FrameworkOwner(TypeReference type) => type.GetElementType().Scope is AssemblyNameReference scope &&
            (scope.FullName == core.FullName || (type.GetElementType().FullName == "System.ReadOnlySpan`1" &&
                scope.Name == "System.Memory" && Convert.ToHexString(scope.PublicKeyToken) == "CC7B13FFCD2DDD51"));
        if (!method.Parameters.All(p => FrameworkOwner(p.ParameterType)) ||
            !FrameworkOwner(body.Variables[0].VariableType) || !FrameworkOwner(body.Variables[1].VariableType)) return 16;
        // Whole body, including branch destinations: a matching copy/compare subsequence is insufficient.
        var ins = body.Instructions;
        Code Normalize(Code c) => c switch { Code.Ldc_I4_S => Code.Ldc_I4, Code.Ldarga_S => Code.Ldarga,
            Code.Br_S => Code.Br, Code.Beq_S => Code.Beq, Code.Blt_S => Code.Blt, _ => c };
        Code[] shape = {
            Code.Ldarg_1, Code.Ldarg_2, Code.Ldc_I4, Code.Ldarg_3, Code.Ldstr, Code.Call,
            Code.Ldc_I4, Code.Newarr, Code.Stloc_0, Code.Ldarg_0, Code.Ldarg_2, Code.Call,
            Code.Ldloc_0, Code.Ldc_I4_0, Code.Ldc_I4, Code.Call, Code.Ldc_I4_0, Code.Stloc_1, Code.Br,
            Code.Ldloc_0, Code.Ldloc_1, Code.Ldelem_U1, Code.Ldarga, Code.Ldarg_2, Code.Ldloc_1, Code.Add, Code.Call, Code.Ldind_U1, Code.Beq,
            Code.Ldstr, Code.Ldarga, Code.Ldstr, Code.Call, Code.Ldstr, Code.Call, Code.Newobj, Code.Throw,
            Code.Ldloc_1, Code.Ldc_I4_1, Code.Add, Code.Stloc_1, Code.Ldloc_1, Code.Ldloc_0, Code.Ldlen, Code.Conv_I4, Code.Blt, Code.Ret };
        if (!ins.Select(i => Normalize(i.OpCode.Code)).SequenceEqual(shape)) return 16;
        int Constant(int at) => Convert.ToInt32(ins[at].Operand);
        bool Call(int at, string type, string name, string result, params string[] parameters) =>
            ins[at].Operand is MethodReference m && m.DeclaringType.FullName == type && m.Name == name &&
            (at == 5 || FrameworkOwner(m.DeclaringType)) &&
            (at != 26 || m.DeclaringType.Scope.ToString() == method.Parameters[1].ParameterType.Scope.ToString()) &&
            m.HasThis == (at is 26 or 32 or 35) && !m.ExplicitThis && !m.HasGenericParameters &&
            m.ReturnType.FullName == result && m.Parameters.Select(p => p.ParameterType.FullName).SequenceEqual(parameters);
        if (Constant(2) != 64 || Constant(6) != 32 || Constant(14) != 32 ||
            ins[7].Operand is not TypeReference element || element.FullName != "System.Byte" || !FrameworkOwner(element) ||
            ins[22].Operand != method.Parameters[1] || ins[30].Operand != method.Parameters[2] ||
            ins[18].Operand != ins[41] || ins[28].Operand != ins[37] || ins[45].Operand != ins[19] ||
            !Call(5, "ByzantineUnits.NativeGuard", "RequireImageBytes", "System.Void", Span, "System.Int32", "System.Int32", "System.String", "System.String") ||
            !Call(11, "System.IntPtr", "op_Addition", "System.IntPtr", "System.IntPtr", "System.Int32") ||
            !Call(15, "System.Runtime.InteropServices.Marshal", "Copy", "System.Void", "System.IntPtr", "System.Byte[]", "System.Int32", "System.Int32") ||
            !Call(26, Span, "get_Item", "!0& modreq(System.Runtime.InteropServices.InAttribute)", "System.Int32") ||
            !Call(32, "System.Int32", "ToString", "System.String", "System.String") ||
            !Call(34, "System.String", "Concat", "System.String", "System.String", "System.String", "System.String") ||
            !Call(35, "System.InvalidOperationException", ".ctor", "System.Void", "System.String")) return 16;
        return 32;
    }

    static bool IsInteger(TypeReference t) => t.MetadataType is MetadataType.Int32 or MetadataType.UInt32 or MetadataType.Int64 or MetadataType.UInt64 or MetadataType.IntPtr or MetadataType.UIntPtr;

    // The parameter name's last word is "rva": rva, baseRva, entry_rva, SiteRVA; not rvaCount or server.
    static readonly System.Text.RegularExpressions.Regex Words = new(@"[A-Z]+(?![a-z])|[A-Z]?[a-z0-9]+");
    public static bool IsRvaName(string name)
    {
        var w = Words.Matches(name ?? "");
        return w.Count > 0 && w[^1].Value.Equals("rva", StringComparison.OrdinalIgnoreCase);
    }

    // Instructions where control flow can join (branch and switch targets, handler boundaries): a value
    // that crosses one may come from another path.
    static HashSet<Instruction> Joins(MethodBody body)
    {
        var j = new HashSet<Instruction>();
        foreach (var x in body.Instructions)
        {
            if (x.Operand is Instruction t) j.Add(t);
            if (x.Operand is Instruction[] ts) foreach (var y in ts) j.Add(y);
        }
        foreach (var h in body.ExceptionHandlers)
            foreach (var y in new[] { h.TryStart, h.TryEnd, h.HandlerStart, h.HandlerEnd, h.FilterStart }) if (y != null) j.Add(y);
        return j;
    }

    // The value of argument k of the call at body.Instructions[at], as the callee receives it, when it is
    // provably constant: walking the evaluation stack back from the call finds the instruction that
    // pushed it, and that value and its operands come from a straight-line run (no join, no branch) of
    // ldc.i4/ldc.i8 and integer conv.* only. Anything else (locals, parameters, fields, arithmetic,
    // calls, dup) gives null: no site rather than a guessed one.
    public static long? ConstantArgument(MethodBody body, int at, MethodReference callee, int k, HashSet<Instruction> joins)
    {
        var ins = body.Instructions;
        int self = callee.HasThis && !callee.ExplicitThis && ins[at].OpCode.Code != Code.Newobj ? 1 : 0;
        int above = callee.Parameters.Count + self - 1 - (self + k); // stack slots above our argument at the call
        int j = at - 1;
        while (true)
        {
            if (j < 0 || joins.Contains(ins[j + 1])) return null;
            var (pop, push) = StackEffect(ins[j]);
            if (pop < 0 || push < 0 || ins[j].OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw) return null;
            if (above < push) break;
            above += pop - push;
            j--;
        }
        if (StackEffect(ins[j]).Push != 1) return null; // dup and other multi-push producers are not followed
        int start = j, owed = StackEffect(ins[j]).Pop;
        while (owed > 0)
        {
            if (joins.Contains(ins[start]) || --start < 0) return null;
            var (pop, push) = StackEffect(ins[start]);
            if (pop < 0 || push < 0 || ins[start].OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw) return null;
            owed += pop - push;
        }
        if (owed < 0) return null;
        var stack = new Stack<(long Bits, bool Wide)>();
        for (int x = start; x <= j; x++)
        {
            var i = ins[x];
            switch (i.OpCode.Code)
            {
                case Code.Ldc_I4_M1: stack.Push((-1, false)); break;
                case Code.Ldc_I4_0: case Code.Ldc_I4_1: case Code.Ldc_I4_2: case Code.Ldc_I4_3: case Code.Ldc_I4_4:
                case Code.Ldc_I4_5: case Code.Ldc_I4_6: case Code.Ldc_I4_7: case Code.Ldc_I4_8:
                    stack.Push((i.OpCode.Code - Code.Ldc_I4_0, false)); break;
                case Code.Ldc_I4_S: stack.Push(((sbyte)i.Operand, false)); break;
                case Code.Ldc_I4: stack.Push(((int)i.Operand, false)); break;
                case Code.Ldc_I8: stack.Push(((long)i.Operand, true)); break;
                case Code.Conv_I8: case Code.Conv_I: // native int: the game is x64
                    { if (stack.Count == 0) return null; var a = stack.Pop(); stack.Push((a.Wide ? a.Bits : (int)a.Bits, true)); break; }
                case Code.Conv_U8: case Code.Conv_U:
                    { if (stack.Count == 0) return null; var a = stack.Pop(); stack.Push((a.Wide ? a.Bits : (uint)(int)a.Bits, true)); break; }
                case Code.Conv_I4: case Code.Conv_U4:
                    { if (stack.Count == 0) return null; var a = stack.Pop(); stack.Push(((int)a.Bits, false)); break; }
                case Code.Nop: break;
                default: return null;
            }
        }
        if (stack.Count != 1) return null;
        var (bits, wide) = stack.Pop();
        return callee.Parameters[k].ParameterType.MetadataType switch
        {
            MetadataType.UInt32 => (long)(uint)(int)bits,
            MetadataType.Int32 => (long)(int)bits,
            _ => wide ? bits : (long)(int)bits,
        };
    }

    // Evaluation stack effect (values popped, values pushed); (-1, -1) when it cannot be stated.
    static (int Pop, int Push) StackEffect(Instruction x)
    {
        var op = x.OpCode;
        if (op.Code is Code.Ret or Code.Calli or Code.Jmp) return (-1, -1);
        int pop = op.StackBehaviourPop switch
        {
            StackBehaviour.Pop0 => 0,
            StackBehaviour.Pop1 or StackBehaviour.Popi or StackBehaviour.Popref => 1,
            StackBehaviour.Pop1_pop1 or StackBehaviour.Popi_pop1 or StackBehaviour.Popi_popi or StackBehaviour.Popi_popi8 or StackBehaviour.Popi_popr4
                or StackBehaviour.Popi_popr8 or StackBehaviour.Popref_pop1 or StackBehaviour.Popref_popi => 2,
            StackBehaviour.Popi_popi_popi or StackBehaviour.Popref_popi_popi or StackBehaviour.Popref_popi_popi8 or StackBehaviour.Popref_popi_popr4
                or StackBehaviour.Popref_popi_popr8 or StackBehaviour.Popref_popi_popref => 3,
            StackBehaviour.Varpop when x.Operand is MethodReference m => m.Parameters.Count + (m.HasThis && !m.ExplicitThis && op.Code != Code.Newobj ? 1 : 0),
            _ => -1,
        };
        int push = op.StackBehaviourPush switch
        {
            StackBehaviour.Push0 => 0,
            StackBehaviour.Push1_push1 => 2,
            StackBehaviour.Push1 or StackBehaviour.Pushi or StackBehaviour.Pushi8 or StackBehaviour.Pushr4 or StackBehaviour.Pushr8 or StackBehaviour.Pushref => 1,
            StackBehaviour.Varpush when x.Operand is MethodReference m => op.Code == Code.Newobj || !IsVoid(m.ReturnType) ? 1 : 0,
            _ => -1,
        };
        return (pop, push);
    }

    // void, also behind custom modifiers: an init-only setter returns `void modreq(IsExternalInit)`,
    // which Cecil reports as MetadataType.RequiredModifier, and it pushes nothing.
    static bool IsVoid(TypeReference t)
    {
        while (t is IModifierType mt) t = mt.ElementType;
        return t.MetadataType == MetadataType.Void;
    }
}
