// ParityGate: proves that two builds of one plugin are behaviourally the same assembly, statically.
// Gate G1 of the source re-baseline (docs/issues/rebaseline-20261012/PLAN.md section 2): a from-source
// build (candidate) against the exact installed or intermediate IL-patched DLL (baseline).
//
//   ParityGate --baseline <dll> --candidate <dll> [--allowlist <json>] [--refs <dir>...] --out <report.json>
//              [--decompile-diff <dir>] [--ilspycmd <exe>] [--keep-nops]
//              [--baseline-sha256 <hex>] [--candidate-sha256 <hex>]
//
// Exit 0 = PASS (every difference matched an allowlist entry whose shape was machine-verified, or an A3
// entry pinned to the exact difference a person reviewed), 2 = FAIL, 3 = REVIEW (an A3 entry the machine
// cannot verify and nobody has pinned), 1 = usage, input or analysis error. See README.md.
using System.Security.Cryptography;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Serialization;
using Mono.Cecil;
using ParityGate;

return Cli.Run(args);

static class Cli
{
    public const string ToolVersion = "ParityGate/2";

    sealed class Options
    {
        public string Baseline, Candidate, Allowlist, Out, DecompileDiff, Ilspycmd, BaselineSha, CandidateSha, InventoryJson;
        public List<string> Refs = new();
        public bool KeepNops;
    }

    static void Usage(string error)
    {
        if (error != null) Console.Error.WriteLine("error: " + error);
        Console.Error.WriteLine("usage: ParityGate --baseline <dll> --candidate <dll> [--allowlist <json>] [--refs <dir>...] --out <report.json>");
        Console.Error.WriteLine("                  [--decompile-diff <dir>] [--ilspycmd <exe>] [--keep-nops] [--baseline-sha256 <hex>] [--candidate-sha256 <hex>]");
    }

    static Options Parse(string[] args)
    {
        var o = new Options();
        for (int i = 0; i < args.Length; i++)
        {
            string a = args[i];
            string Next()
            {
                if (i + 1 >= args.Length || args[i + 1].StartsWith("--", StringComparison.Ordinal)) throw new ArgumentException(a + " needs a value");
                return args[++i];
            }
            switch (a)
            {
                case "--baseline": o.Baseline = Next(); break;
                case "--candidate": o.Candidate = Next(); break;
                case "--allowlist": o.Allowlist = Next(); break;
                case "--out": o.Out = Next(); break;
                case "--inventory-json": o.InventoryJson = Next(); break;
                case "--decompile-diff": o.DecompileDiff = Next(); break;
                case "--ilspycmd": o.Ilspycmd = Next(); break;
                case "--baseline-sha256": o.BaselineSha = Pin(a, Next()); break;
                case "--candidate-sha256": o.CandidateSha = Pin(a, Next()); break;
                case "--keep-nops": o.KeepNops = true; break;
                case "--refs":
                    o.Refs.Add(Next());
                    while (i + 1 < args.Length && !args[i + 1].StartsWith("--", StringComparison.Ordinal)) o.Refs.Add(args[++i]);
                    break;
                case "-h":
                case "--help":
                    return null;
                default: throw new ArgumentException("unknown argument " + a);
            }
        }
        if (o.Baseline == null || o.Candidate == null || o.Out == null) throw new ArgumentException("--baseline, --candidate and --out are required");
        return o;
    }

    // A pin is the full SHA-256: 64 hex digits. A prefix (or an empty string) would pin nothing.
    static string Pin(string option, string value)
    {
        var v = value.Trim().ToLowerInvariant();
        if (!Allowlist.Sha256Hex.IsMatch(v)) throw new ArgumentException(option + " must be the full SHA-256 (64 hex digits), got '" + value + "'");
        return v;
    }

    public static int Run(string[] args)
    {
        Options o;
        try
        {
            o = Parse(args);
            if (o == null) { Usage(null); return 1; }
        }
        catch (ArgumentException e) { Usage(e.Message); return 1; }

        var report = new Report { Tool = ToolVersion, GeneratedAtUtc = DateTime.UtcNow.ToString("o"), Verdict = "ERROR" };
        int exit = 1;
        try
        {
            exit = Execute(o, report);
        }
        catch (Exception e)
        {
            report.Verdict = "ERROR";
            report.Error = e.GetType().Name + ": " + e.Message;
            Console.Error.WriteLine("ParityGate ERROR: " + report.Error);
            exit = 1;
        }
        try { Write(o.Out, report); }
        catch (Exception e) { Console.Error.WriteLine("cannot write report: " + e.Message); return 1; }
        return exit;
    }

    static int Execute(Options o, Report report)
    {
        foreach (var (label, path) in new[] { ("baseline", o.Baseline), ("candidate", o.Candidate) })
            if (!File.Exists(path)) throw new FileNotFoundException(label + " not found: " + path);
        foreach (var d in o.Refs) if (!Directory.Exists(d)) throw new DirectoryNotFoundException("--refs folder not found: " + d);
        report.Baseline = Describe(o.Baseline);
        report.Candidate = Describe(o.Candidate);
        if (o.BaselineSha != null && report.Baseline.Sha256 != o.BaselineSha)
            throw new InvalidDataException("baseline SHA-256 " + report.Baseline.Sha256 + " does not match --baseline-sha256 " + o.BaselineSha);
        if (o.CandidateSha != null && report.Candidate.Sha256 != o.CandidateSha)
            throw new InvalidDataException("candidate SHA-256 " + report.Candidate.Sha256 + " does not match --candidate-sha256 " + o.CandidateSha);

        var allow = o.Allowlist != null ? Allowlist.Load(o.Allowlist) : Allowlist.Empty();
        if (o.Allowlist != null)
        {
            report.Allowlist = new AllowlistInfo
            {
                Path = allow.Path, Sha256 = allow.Sha256, Plugin = allow.Plugin, BaselineSha256 = allow.BaselineSha256, Entries = allow.Entries.Count,
                Versions = allow.Versions.Select(v => v.From + " -> " + v.To).ToList(),
            };
            if (allow.BaselineSha256 != null && report.Baseline.Sha256 != allow.BaselineSha256)
                throw new InvalidDataException("allowlist is pinned to baseline " + allow.BaselineSha256 + " but the baseline is " + report.Baseline.Sha256);
        }

        var resolver = new DefaultAssemblyResolver();
        foreach (var d in resolver.GetSearchDirectories()) resolver.RemoveSearchDirectory(d);
        var searchDirs = o.Refs.Select(Path.GetFullPath)
            .Concat(new[] { Path.GetDirectoryName(Path.GetFullPath(o.Baseline)), Path.GetDirectoryName(Path.GetFullPath(o.Candidate)) })
            .Distinct(StringComparer.OrdinalIgnoreCase).ToList();
        foreach (var d in searchDirs) resolver.AddSearchDirectory(d);
        report.Options = new OptionsInfo { Refs = o.Refs.Select(Path.GetFullPath).ToList(), KeepNops = o.KeepNops };
        var rp = new ReaderParameters { AssemblyResolver = resolver, InMemory = true, ReadSymbols = false };
        using var ma = ModuleDefinition.ReadModule(o.Baseline, rp);
        using var mb = ModuleDefinition.ReadModule(o.Candidate, rp);
        report.Baseline.Assembly = ma.Assembly?.Name.FullName;
        report.Candidate.Assembly = mb.Assembly?.Name.FullName;
        if (o.Allowlist != null)
            foreach (var (label, m) in new[] { ("baseline", ma), ("candidate", mb) })
                if (m.Assembly?.Name.Name != allow.Plugin)
                    throw new InvalidDataException("allowlist plugin '" + allow.Plugin + "' does not match the " + label + " assembly '" + m.Assembly?.Name.Name + "'");
        report.Baseline.Compiler = CompilerInfo.Read(o.Baseline);
        report.Candidate.Compiler = CompilerInfo.Read(o.Candidate);
        report.Host = new HostInfo { Runtime = Environment.Version.ToString(), DotnetSdk = DotnetSdk() };

        var a = new Side("baseline", o.Baseline, ma);
        var b = new Side("candidate", o.Candidate, mb);
        var naming = new Naming(a, b, o.KeepNops);
        naming.Run();
        var warnings = new List<string>();
        var ia = Inventory.Build(a, o.KeepNops, warnings);
        var ib = Inventory.Build(b, o.KeepNops, warnings);
        if (ia.Characteristics != ib.Characteristics)
            warnings.Add("PE DllCharacteristics differ (" + ia.Characteristics + " vs " + ib.Characteristics + "); not a CLI semantic, not gated");
        var diffs = Comparer.Run(ia, ib);
        allow.Apply(diffs, new CheckContext { Baseline = a, Candidate = b, KeepNops = o.KeepNops });

        report.Differences = diffs;
        report.UnusedAllowlistEntries = allow.Entries.Where(e => e.Matched == 0)
            .Select(e => new UnusedEntry { Member = e.Member, Kind = e.Kind, Class = e.Class, Reason = e.Reason }).ToList();
        foreach (var u in report.UnusedAllowlistEntries) warnings.Add("unused allowlist entry: " + u.Member + " / " + u.Kind + " (" + u.Class + ")");
        report.Warnings = warnings;
        report.Stats = new Stats
        {
            BaselineTypes = ia.Types.Count, CandidateTypes = ib.Types.Count,
            BaselineTypeDefs = a.AllTypes.Count, CandidateTypeDefs = b.AllTypes.Count,
            BaselineMethods = ia.MethodCount, CandidateMethods = ib.MethodCount,
            BaselineBodies = ia.BodyCount, CandidateBodies = ib.BodyCount,
            GeneratedPairedByContent = naming.PairedByContent, GeneratedPairedByOrder = naming.PairedByOrder,
            GeneratedOnlyBaseline = naming.OnlyBaseline, GeneratedOnlyCandidate = naming.OnlyCandidate,
            BaselineLiterals = ia.Literals.Count, CandidateLiterals = ib.Literals.Count,
            TypeDefOrderIdentical = ia.TypeOrder.Distinct().Where(ib.Types.ContainsKey).SequenceEqual(ib.TypeOrder.Distinct().Where(ia.Types.ContainsKey)),
        };
        report.GeneratedRenames = naming.Renames;
        report.Counts = new Counts
        {
            Differences = diffs.Count,
            ByStatus = Count(diffs.Select(d => d.Status)),
            ByClass = Count(diffs.Select(d => d.Status == "ALLOWED" ? d.MatchedClass : d.Status)),
            ByKind = Count(diffs.Select(d => d.Kind)),
        };
        report.UnexplainedMembers = diffs.Where(d => d.Status is "UNEXPLAINED" or "CLASS-MISMATCH").Select(d => d.Member).Distinct().OrderBy(x => x, StringComparer.Ordinal).ToList();
        report.NeedsReview = diffs.Where(d => d.Status == "NEEDS-REVIEW").Select(d => new ReviewItem { Member = d.Member, Kind = d.Kind, DiffSha256 = d.DiffSha256 }).ToList();
        report.HumanReviewed = diffs.Where(d => d.HumanReviewed).Select(d => new ReviewItem { Member = d.Member, Kind = d.Kind, DiffSha256 = d.DiffSha256 }).ToList();
        report.Verdict = report.UnexplainedMembers.Count > 0 ? "FAIL" : report.NeedsReview.Count > 0 ? "REVIEW" : "PASS";
        if (o.InventoryJson != null)
        {
            if (string.Equals(Path.GetFullPath(o.InventoryJson), Path.GetFullPath(o.Out), StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException("--inventory-json and --out must be different files");
            InventoryJson.Write(o.InventoryJson, report.Tool, report.Baseline, report.Candidate,
                                report.Normalization, o.KeepNops, ia, ib);
        }

        if (o.DecompileDiff != null)
        {
            // Informational only: whatever happens here never changes the verdict.
            try
            {
                var ilspy = Decompile.FindIlspy(o.Ilspycmd);
                if (ilspy == null) report.DecompileDiff = new Decompile.Result { Error = "ilspycmd not found (PATH, ~/.dotnet/tools, --ilspycmd)" };
                else report.DecompileDiff = Decompile.Run(ilspy, o.Baseline, o.Candidate, o.DecompileDiff, report.Options.Refs);
            }
            catch (Exception e)
            {
                report.DecompileDiff = new Decompile.Result { Error = e.GetType().Name + ": " + e.Message };
            }
            if (report.DecompileDiff.Error != null) warnings.Add("decompile-diff: " + report.DecompileDiff.Error);
        }

        Console.WriteLine($"ParityGate {report.Verdict}: {diffs.Count} difference(s), {report.UnexplainedMembers.Count} unexplained member(s), "
            + $"{report.NeedsReview.Count} needing review, {report.HumanReviewed.Count} human-reviewed; "
            + $"baseline {report.Baseline.Sha256[..8]} candidate {report.Candidate.Sha256[..8]}");
        foreach (var kv in report.Counts.ByClass) Console.WriteLine($"  {kv.Key}: {kv.Value}");
        foreach (var m in report.UnexplainedMembers.Take(50)) Console.WriteLine("  UNEXPLAINED " + m);
        if (report.UnexplainedMembers.Count > 50) Console.WriteLine($"  ... {report.UnexplainedMembers.Count - 50} more in the report");
        foreach (var r in report.NeedsReview) Console.WriteLine("  NEEDS-REVIEW " + r.Member + " (diffSha256 " + r.DiffSha256 + ")");
        foreach (var r in report.HumanReviewed) Console.WriteLine("  HUMAN-REVIEWED " + r.Member + " (diffSha256 " + r.DiffSha256 + ")");
        foreach (var w in warnings) Console.WriteLine("  warning: " + w);
        return report.Verdict switch { "PASS" => 0, "REVIEW" => 3, _ => 2 };
    }

    // The SDK the gate host would build with (informational; the candidate's own compiler is read from its PDB).
    static string DotnetSdk()
    {
        try
        {
            var psi = new System.Diagnostics.ProcessStartInfo("dotnet", "--version") { UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true };
            using var p = System.Diagnostics.Process.Start(psi);
            var output = p.StandardOutput.ReadToEndAsync();
            var error = p.StandardError.ReadToEndAsync();
            if (!p.WaitForExit(20000)) { try { p.Kill(); } catch { } return "timeout"; }
            return output.Result.Trim();
        }
        catch (Exception e) { return "unavailable (" + e.GetType().Name + ")"; }
    }

    static SortedDictionary<string, int> Count(IEnumerable<string> keys)
    {
        var d = new SortedDictionary<string, int>(StringComparer.Ordinal);
        foreach (var k in keys) d[k] = d.TryGetValue(k, out int n) ? n + 1 : 1;
        return d;
    }

    static FileInfoJson Describe(string path) => new()
    {
        Path = Path.GetFullPath(path),
        Sha256 = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path))).ToLowerInvariant(),
        Size = new FileInfo(path).Length,
    };

    static void Write(string path, Report report)
    {
        var full = Path.GetFullPath(path);
        Directory.CreateDirectory(Path.GetDirectoryName(full));
        var json = JsonSerializer.Serialize(report, new JsonSerializerOptions
        {
            WriteIndented = true,
            Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
            DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
            PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        });
        File.WriteAllText(full, json + "\n", new System.Text.UTF8Encoding(false));
    }
}

sealed class Report
{
    public string Tool { get; set; }
    public string GeneratedAtUtc { get; set; }
    public string Verdict { get; set; }
    public string Error { get; set; }
    public FileInfoJson Baseline { get; set; }
    public FileInfoJson Candidate { get; set; }
    public AllowlistInfo Allowlist { get; set; }
    public OptionsInfo Options { get; set; }
    public List<string> Normalization { get; set; } = new()
    {
        "short/long opcode forms unified (Mono.Cecil SimplifyMacros)",
        "nop dropped unless --keep-nops; branch/handler targets on a nop move to the next instruction",
        "branch targets, switch tables and handler boundaries as labels numbered by target rank (each target carries a label line)",
        "locals renumbered by first use; never-used locals and .initlocals without used locals not compared",
        "metadata tokens as full names with assembly scope",
        "compiler-generated types/methods/cache fields named by owner method + content pairing, not by ordinal",
        "<*PrivateImplementationDetails> classes merged and their RVA data fields named by content",
        "custom attributes and interface implementations compared in metadata order; type, method and auto-layout field order not compared",
        "signature encodings (CLASS vs VALUETYPE) of external types compared per type",
        "max stack, MVID, PE timestamps and debug directory not compared",
        "constants, string literals, call/field/type targets, parameter indexes and exception clauses compared exactly",
    };
    public Counts Counts { get; set; }
    public List<string> UnexplainedMembers { get; set; }
    public List<Difference> Differences { get; set; }
    public List<UnusedEntry> UnusedAllowlistEntries { get; set; }
    public List<string> Warnings { get; set; }
    public Stats Stats { get; set; }
    public List<Naming.Rename> GeneratedRenames { get; set; }
    public Decompile.Result DecompileDiff { get; set; }
    public List<ReviewItem> NeedsReview { get; set; }
    public List<ReviewItem> HumanReviewed { get; set; }
    public HostInfo Host { get; set; }
}

sealed class ReviewItem
{
    public string Member { get; set; }
    public string Kind { get; set; }
    public string DiffSha256 { get; set; }
}

sealed class HostInfo
{
    public string Runtime { get; set; }
    public string DotnetSdk { get; set; }
}

sealed class FileInfoJson
{
    public string Path { get; set; }
    public string Sha256 { get; set; }
    public long Size { get; set; }
    public string Assembly { get; set; }
    public SortedDictionary<string, string> Compiler { get; set; }
}

sealed class AllowlistInfo
{
    public string Path { get; set; }
    public string Sha256 { get; set; }
    public string Plugin { get; set; }
    public string BaselineSha256 { get; set; }
    public int Entries { get; set; }
    public List<string> Versions { get; set; }
}

sealed class OptionsInfo
{
    public List<string> Refs { get; set; }
    public bool KeepNops { get; set; }
}

sealed class Counts
{
    public int Differences { get; set; }
    public SortedDictionary<string, int> ByStatus { get; set; }
    public SortedDictionary<string, int> ByClass { get; set; }
    public SortedDictionary<string, int> ByKind { get; set; }
}

sealed class UnusedEntry
{
    public string Member { get; set; }
    public string Kind { get; set; }
    public string Class { get; set; }
    public string Reason { get; set; }
}

sealed class Stats
{
    public int BaselineTypes { get; set; }      // canonical types (the PrivateImplementationDetails classes of one side count once)
    public int CandidateTypes { get; set; }
    public int BaselineTypeDefs { get; set; }   // raw TypeDef rows, nested types included
    public int CandidateTypeDefs { get; set; }
    public int BaselineMethods { get; set; }
    public int CandidateMethods { get; set; }
    public int BaselineBodies { get; set; }
    public int CandidateBodies { get; set; }
    public int BaselineLiterals { get; set; }
    public int CandidateLiterals { get; set; }
    public int GeneratedPairedByContent { get; set; }
    public int GeneratedPairedByOrder { get; set; }
    public int GeneratedOnlyBaseline { get; set; }
    public int GeneratedOnlyCandidate { get; set; }
    public bool TypeDefOrderIdentical { get; set; }
}
