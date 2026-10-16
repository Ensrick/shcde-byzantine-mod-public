using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Mono.Cecil;

namespace ParityGate;

sealed class MatchedEntry
{
    public string Member { get; set; }
    public string Kind { get; set; }
    public string Class { get; set; }
    public string Reason { get; set; }
    public string ReviewedDiffSha256 { get; set; }
}

sealed class AllowEntry
{
    public string Member { get; set; }
    public string Kind { get; set; }
    public string Class { get; set; }
    public string Reason { get; set; }
    public string ReviewedDiffSha256 { get; set; }
    public int Matched { get; set; }
}

sealed class VersionChange
{
    public string From { get; set; }
    public string To { get; set; }
}

// A dependency the candidate is built against in another release (A7): the referenced assembly's name and the
// exact reference versions, e.g. SHCDESE 2.12.0.0 -> 2.14.1.0 when an installed plugin built before the Script
// Extender update is rebuilt from source against the installed one.
sealed class DependencyChange
{
    public string Name { get; set; }
    public string From { get; set; }
    public string To { get; set; }
}

// What the class checks may look at besides the difference itself.
sealed class CheckContext
{
    public Side Baseline, Candidate;
    public bool KeepNops;
}

// parity-allowlist.json (README "Allowlist format"):
//   { "schema": "paritygate-allowlist/2", "plugin": "<assembly name>", "baselineSha256": "<optional, 64 hex>",
//     "versions": [ { "from": "0.1.66", "to": "0.1.67" } ],
//     "dependencyVersions": [ { "name": "SHCDESE", "from": "2.12.0.0", "to": "2.14.1.0" } ],
//     "entries": [ { "member": "<exact key>", "kind": "<exact difference kind>", "class": "A1".."A7", "reason": "...",
//                    "reviewedDiffSha256": "<A3 only, optional>" } ] }
// One entry covers exactly one difference (member + kind). There are no wildcards. An entry excuses its
// difference only when the difference has the shape its class allows (machine-checked); otherwise the
// difference is CLASS-MISMATCH (a failure), or NEEDS-REVIEW for an A3 entry the machine cannot verify.
sealed class Allowlist
{
    public const string Schema = "paritygate-allowlist/2";
    public static readonly string[] Classes = { "A1", "A2", "A3", "A4", "A5", "A6", "A7" };
    public const string HopliteAssembly = "ByzantineHopliteBalance";
    public const string StatProfileCctor = "M:System.Void ByzantineStats.StatProfile::.cctor()";
    public string Path, Sha256, Plugin, BaselineSha256;
    public List<AllowEntry> Entries = new();
    public List<VersionChange> Versions = new();
    public List<DependencyChange> DependencyVersions = new();
    readonly Dictionary<(string, string), AllowEntry> byKey = new();
    Regex substitution;
    Dictionary<string, string> substitutionMap = new(StringComparer.Ordinal);

    static readonly Regex VersionCore = new(@"^[0-9]+(\.[0-9]+){1,3}$", RegexOptions.CultureInvariant);
    static readonly Regex ReferenceVersion = new(@"^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$", RegexOptions.CultureInvariant);
    static readonly Regex ReferenceLine = new(@"^version=(?<v>[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+) (?<rest>culture=.*)$", RegexOptions.CultureInvariant);
    static readonly Regex CarrierValue = new(@"^(?<core>[0-9]+(\.[0-9]+){1,3})(\+[0-9a-f]{7,64})?$", RegexOptions.CultureInvariant);
    public static readonly Regex Sha256Hex = new("^[0-9a-f]{64}$", RegexOptions.CultureInvariant);
    static readonly Regex WildcardStar = new(@"(?<![A-Za-z0-9_>\]*`])\*", RegexOptions.CultureInvariant);

    public static Allowlist Empty() => new();

    public static Allowlist Load(string path)
    {
        var al = new Allowlist { Path = System.IO.Path.GetFullPath(path) };
        var bytes = File.ReadAllBytes(path);
        al.Sha256 = Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
        using var doc = JsonDocument.Parse(bytes, new JsonDocumentOptions { CommentHandling = JsonCommentHandling.Disallow });
        var root = doc.RootElement;
        if (root.ValueKind != JsonValueKind.Object) throw new FormatException("allowlist root must be an object");
        foreach (var p in root.EnumerateObject())
            if (p.Name is not ("schema" or "plugin" or "baselineSha256" or "notes" or "versions" or "dependencyVersions" or "entries"))
                throw new FormatException("allowlist: unknown top-level property '" + p.Name + "'");
        if (!root.TryGetProperty("schema", out var schema) || schema.ValueKind != JsonValueKind.String || schema.GetString() != Schema)
            throw new FormatException("allowlist: \"schema\" must be \"" + Schema + "\"");
        al.Plugin = Str(root, "plugin", "allowlist");
        if (root.TryGetProperty("baselineSha256", out var pin))
        {
            al.BaselineSha256 = pin.ValueKind == JsonValueKind.String ? pin.GetString() : null;
            if (al.BaselineSha256 == null || !Sha256Hex.IsMatch(al.BaselineSha256))
                throw new FormatException("allowlist: \"baselineSha256\" must be the full SHA-256, 64 lowercase hex digits");
        }
        if (root.TryGetProperty("versions", out var versions))
        {
            if (versions.ValueKind != JsonValueKind.Array) throw new FormatException("allowlist: \"versions\" must be an array");
            int vi = 0;
            foreach (var v in versions.EnumerateArray())
            {
                string where = "allowlist versions[" + vi++ + "]";
                if (v.ValueKind != JsonValueKind.Object) throw new FormatException(where + ": must be an object");
                foreach (var p in v.EnumerateObject())
                    if (p.Name is not ("from" or "to")) throw new FormatException(where + ": unknown property '" + p.Name + "' (only from, to)");
                string from = Str(v, "from", where), to = Str(v, "to", where);
                if (!VersionCore.IsMatch(from) || !VersionCore.IsMatch(to))
                    throw new FormatException(where + ": from and to must be plain versions (2 to 4 numeric parts), got '" + from + "' -> '" + to + "'");
                if (Core(from) == Core(to)) throw new FormatException(where + ": from and to are the same version");
                if (al.Versions.Any(x => Core(x.From) == Core(from))) throw new FormatException(where + ": duplicate from " + from);
                al.Versions.Add(new VersionChange { From = from, To = to });
            }
        }
        if (root.TryGetProperty("dependencyVersions", out var deps))
        {
            if (deps.ValueKind != JsonValueKind.Array) throw new FormatException("allowlist: \"dependencyVersions\" must be an array");
            int di = 0;
            foreach (var v in deps.EnumerateArray())
            {
                string where = "allowlist dependencyVersions[" + di++ + "]";
                if (v.ValueKind != JsonValueKind.Object) throw new FormatException(where + ": must be an object");
                foreach (var p in v.EnumerateObject())
                    if (p.Name is not ("name" or "from" or "to")) throw new FormatException(where + ": unknown property '" + p.Name + "' (only name, from, to)");
                string name = Str(v, "name", where), from = Str(v, "from", where), to = Str(v, "to", where);
                if (!ReferenceVersion.IsMatch(from) || !ReferenceVersion.IsMatch(to))
                    throw new FormatException(where + ": from and to must be full assembly reference versions (4 numeric parts), got '" + from + "' -> '" + to + "'");
                if (from == to) throw new FormatException(where + ": from and to are the same version");
                if (al.DependencyVersions.Any(x => x.Name == name)) throw new FormatException(where + ": duplicate name " + name);
                al.DependencyVersions.Add(new DependencyChange { Name = name, From = from, To = to });
            }
        }
        if (!root.TryGetProperty("entries", out var entries) || entries.ValueKind != JsonValueKind.Array)
            throw new FormatException("allowlist: \"entries\" array is required");
        int i = 0;
        foreach (var e in entries.EnumerateArray())
        {
            string where = "allowlist entry " + i++;
            if (e.ValueKind != JsonValueKind.Object) throw new FormatException(where + ": must be an object");
            foreach (var p in e.EnumerateObject())
                if (p.Name is not ("member" or "kind" or "class" or "reason" or "reviewedDiffSha256"))
                    throw new FormatException(where + ": unknown property '" + p.Name + "' (only member, kind, class, reason, reviewedDiffSha256)");
            string member = Str(e, "member", where), kind = Str(e, "kind", where), cls = Str(e, "class", where), reason = Str(e, "reason", where);
            if (!Classes.Contains(cls)) throw new FormatException(where + ": class must be one of " + string.Join(", ", Classes));
            // Keys are matched exactly, so "*" never acts as a wildcard; it is still rejected where it can only
            // mean one. A "*" right after a type name is a pointer type (SHCDESE.Interop.GameUnit*) and is kept.
            if (WildcardStar.IsMatch(member) || kind.Contains('*')) throw new FormatException(where + ": wildcards are not allowed (" + member + ")");
            if (!Regex.IsMatch(member, "^[TMFPEASRX]:")) throw new FormatException(where + ": member must be a report member key (T:, M:, F:, P:, E:, A:, S:, R:, X:)");
            string reviewed = null;
            if (e.TryGetProperty("reviewedDiffSha256", out var rv))
            {
                if (cls != "A3") throw new FormatException(where + ": reviewedDiffSha256 is allowed only on A3 entries");
                reviewed = rv.ValueKind == JsonValueKind.String ? rv.GetString() : null;
                if (reviewed == null || !Sha256Hex.IsMatch(reviewed)) throw new FormatException(where + ": reviewedDiffSha256 must be 64 lowercase hex digits");
            }
            if (al.byKey.ContainsKey((member, kind))) throw new FormatException(where + ": duplicate entry for " + member + " / " + kind + " (one entry per difference)");
            var entry = new AllowEntry { Member = member, Kind = kind, Class = cls, Reason = reason, ReviewedDiffSha256 = reviewed };
            al.Entries.Add(entry);
            al.byKey[(member, kind)] = entry;
        }
        al.BuildSubstitution();
        return al;
    }

    static string Str(JsonElement e, string name, string where)
    {
        if (!e.TryGetProperty(name, out var v) || v.ValueKind != JsonValueKind.String || string.IsNullOrWhiteSpace(v.GetString()))
            throw new FormatException(where + ": \"" + name + "\" must be a non-empty string");
        return v.GetString();
    }

    // "0.1.66.0" and "0.1.66" are the same version; "+<revision>" is not part of it.
    static string Core(string v)
    {
        var parts = v.Split('.');
        return parts.Length == 4 && parts[3] == "0" ? string.Join(".", parts.Take(3)) : v;
    }

    void BuildSubstitution()
    {
        if (Versions.Count == 0) return;
        foreach (var v in Versions) substitutionMap[v.From] = v.To;
        var alt = string.Join("|", Versions.Select(v => v.From).OrderByDescending(x => x.Length).Select(Regex.Escape));
        // A version token: not part of a longer number or word, but a "v" prefix ("v1.2.3") is allowed.
        substitution = new Regex(@"(?<![0-9A-UW-Za-uw-z.])(?:" + alt + @")(?![0-9A-Za-z])", RegexOptions.CultureInvariant);
    }

    // Applies the declared version changes to a text. Returns the number of replacements.
    int Substitute(string s, out string result)
    {
        int n = 0;
        if (substitution == null) { result = s; return 0; }
        result = substitution.Replace(s, m => { n++; return substitutionMap[m.Value]; });
        return n;
    }

    public static string DiffSha256(Difference d)
    {
        var text = "baseline:\n" + string.Join("\n", d.BaselineFull) + "\ncandidate:\n" + string.Join("\n", d.CandidateFull);
        return Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text))).ToLowerInvariant();
    }

    public void Apply(List<Difference> diffs, CheckContext ctx)
    {
        foreach (var d in diffs)
        {
            if (!byKey.TryGetValue((d.Member, d.Kind), out var entry))
            {
                d.Status = "UNEXPLAINED";
                d.Allowlist = "UNEXPLAINED";
                continue;
            }
            entry.Matched++;
            d.Allowlist = new MatchedEntry { Member = entry.Member, Kind = entry.Kind, Class = entry.Class, Reason = entry.Reason, ReviewedDiffSha256 = entry.ReviewedDiffSha256 };
            d.MatchedClass = entry.Class;
            var verdict = Check(entry, d, diffs, ctx);
            d.Status = verdict.Status;
            d.ClassCheck = verdict.Message;
            d.HumanReviewed = verdict.HumanReviewed;
        }
    }

    readonly record struct Verdict(string Status, string Message, bool HumanReviewed = false);

    static Verdict Ok(string m) => new("ALLOWED", m);
    static Verdict No(string m) => new("CLASS-MISMATCH", m);

    Verdict Check(AllowEntry entry, Difference d, List<Difference> all, CheckContext ctx)
    {
        try
        {
            switch (entry.Class)
            {
                case "A1": return CheckA1(d, all);
                case "A2": return CheckA2(d);
                case "A3": return CheckA3(entry, d);
                case "A4": return CheckA4(d, ctx);
                case "A5": return CheckA5(d, all, ctx);
                case "A6": return CheckA6(d, ctx);
                case "A7": return CheckA7(d);
            }
            return No("unknown class " + entry.Class);
        }
        catch (Exception e)
        {
            return No(entry.Class + ": shape check failed: " + e.GetType().Name + ": " + e.Message);
        }
    }

    // ------------------------------------------------------------------ A1: version strings
    // Only known version carriers may change, and only between versions declared in "versions":
    // the assembly identity version, AssemblyVersion/FileVersion/InformationalVersion (a "+<hex revision>"
    // suffix may change freely), the third argument of [BepInPlugin], and, in a member named by the entry,
    // string literals (ldstr) and the constant of a field, by exact substitution of the declared versions.
    Verdict CheckA1(Difference d, List<Difference> all)
    {
        switch (d.Kind)
        {
            case "assembly-identity":
            {
                var a = d.BaselineFull.Where(x => !x.StartsWith("version: ", StringComparison.Ordinal)).ToList();
                var b = d.CandidateFull.Where(x => !x.StartsWith("version: ", StringComparison.Ordinal)).ToList();
                if (!a.SequenceEqual(b, StringComparer.Ordinal)) return No("A1: assembly identity differs beyond its version (name, culture, key or flags)");
                string va = d.BaselineFull.First(x => x.StartsWith("version: ", StringComparison.Ordinal))[9..];
                string vb = d.CandidateFull.First(x => x.StartsWith("version: ", StringComparison.Ordinal))[9..];
                var why = CarrierChange(va, vb);
                return why == null ? Ok("A1 verified: assembly version " + va + " -> " + vb + " is a declared version change") : No("A1: assembly version: " + why);
            }
            case "custom-attribute":
            {
                var ca = d.BaselineFull.Select(Carrier).ToList();
                var cb = d.CandidateFull.Select(Carrier).ToList();
                if (ca.Count != cb.Count || !ca.Select(x => x.masked).SequenceEqual(cb.Select(x => x.masked), StringComparer.Ordinal))
                    return No("A1: custom attributes differ beyond the version arguments of version attributes and [BepInPlugin] (only those may change)");
                var changed = new List<string>();
                for (int i = 0; i < ca.Count; i++)
                {
                    if (ca[i].value == cb[i].value) continue;
                    var why = CarrierChange(ca[i].value, cb[i].value);
                    if (why != null) return No("A1: " + ca[i].name + ": " + why);
                    changed.Add(ca[i].name + " " + ca[i].value + " -> " + cb[i].value);
                }
                return Ok("A1 verified: " + string.Join("; ", changed));
            }
            case "method-body":
            case "field-metadata":
            {
                if (substitution == null) return No("A1: no version changes are declared in the allowlist (\"versions\")");
                string prefix = d.Kind == "method-body" ? "ldstr " : "constant: ";
                int n = 0;
                var t = d.BaselineFull.Select(x =>
                {
                    if (!x.StartsWith(prefix, StringComparison.Ordinal)) return x;
                    n += Substitute(x, out var y);
                    return y;
                }).ToList();
                if (!t.SequenceEqual(d.CandidateFull, StringComparer.Ordinal))
                    return No("A1: still differs after substituting the declared versions in " + (d.Kind == "method-body" ? "string literals" : "the constant") + " (nothing else may change)");
                return n > 0 ? Ok("A1 verified: " + n + " declared version substitution(s)") : No("A1: no declared version occurs");
            }
            case "string-literal-added":
            case "string-literal-removed":
            {
                if (substitution == null) return No("A1: no version changes are declared in the allowlist (\"versions\")");
                bool removed = d.Kind == "string-literal-removed";
                string lit = (removed ? d.BaselineFull : d.CandidateFull)[0];
                if (removed)
                {
                    if (Substitute(lit, out var mapped) == 0) return No("A1: the literal contains no declared old version");
                    bool found = all.Any(x => x.Kind == "string-literal-added" && x.CandidateFull[0] == mapped);
                    return found ? Ok("A1 verified: becomes " + mapped) : No("A1: no added literal equals this one with the declared versions substituted");
                }
                var match = all.FirstOrDefault(x => x.Kind == "string-literal-removed" && Substitute(x.BaselineFull[0], out var m2) > 0 && m2 == lit);
                return match != null ? Ok("A1 verified: was " + match.BaselineFull[0]) : No("A1: no removed literal becomes this one by the declared version substitution");
            }
        }
        return No("A1 does not cover kind " + d.Kind);
    }

    static readonly Regex VersionAttr = new(
        @"^\[instance \[[^\]]+\]System\.Void \[[^\]]+\]System\.Reflection\.(?<n>AssemblyFileVersionAttribute|AssemblyInformationalVersionAttribute|AssemblyVersionAttribute)::\.ctor\(\[[^\]]+\]System\.String\)\(\[[^\]]+\]System\.String (?<v>""(?:[^""\\]|\\.)*"")\)\]$",
        RegexOptions.CultureInvariant);
    static readonly Regex BepInPluginAttr = new(
        @"^\[instance \[[^\]]+\]System\.Void \[BepInEx\]BepInEx\.BepInPlugin::\.ctor\(\[[^\]]+\]System\.String,\[[^\]]+\]System\.String,\[[^\]]+\]System\.String\)\((?<g>\[[^\]]+\]System\.String ""(?:[^""\\]|\\.)*"", \[[^\]]+\]System\.String ""(?:[^""\\]|\\.)*""), \[[^\]]+\]System\.String (?<v>""(?:[^""\\]|\\.)*"")\)\]$",
        RegexOptions.CultureInvariant);

    // An attribute line with its version argument masked, the carrier's name and the raw value.
    static (string masked, string name, string value) Carrier(string line)
    {
        var m = VersionAttr.Match(line);
        if (!m.Success) m = BepInPluginAttr.Match(line);
        if (!m.Success) return (line, null, null);
        var v = m.Groups["v"];
        string name = m.Groups["n"].Success ? m.Groups["n"].Value : "BepInPlugin version";
        string raw = v.Value.Substring(1, v.Value.Length - 2);
        return (line.Substring(0, v.Index) + "<version>" + line.Substring(v.Index + v.Length), name, raw);
    }

    // null when old -> new is an allowed version-carrier change.
    string CarrierChange(string oldValue, string newValue)
    {
        var a = CarrierValue.Match(oldValue);
        var b = CarrierValue.Match(newValue);
        if (!a.Success || !b.Success) return "'" + oldValue + "' -> '" + newValue + "' is not a plain version (digits and dots, optional +<hex revision>)";
        string ca = Core(a.Groups["core"].Value), cb = Core(b.Groups["core"].Value);
        if (ca == cb) return null;
        if (Versions.Any(v => Core(v.From) == ca && Core(v.To) == cb)) return null;
        return "version change " + ca + " -> " + cb + " is not declared in the allowlist \"versions\"";
    }

    // ------------------------------------------------------------------ A7: dependency reference version
    // An assembly reference whose version alone changed, by a pair declared in "dependencyVersions" for that
    // assembly name: culture, public key token and flags stay equal. What the plugin's IL calls in the dependency
    // is still compared member by member; A7 does not show that the plugin links against the new release (G2,
    // AbiCheck, does).
    Verdict CheckA7(Difference d)
    {
        if (d.Kind != "assembly-reference-changed") return No("A7 covers only a changed assembly reference (kind assembly-reference-changed), not " + d.Kind);
        string name = d.Member.StartsWith("R:", StringComparison.Ordinal) ? d.Member[2..] : null;
        var a = ReferenceLine.Match(d.BaselineFull.Single());
        var b = ReferenceLine.Match(d.CandidateFull.Single());
        if (name == null || !a.Success || !b.Success) return No("A7: not an assembly reference line");
        if (a.Groups["rest"].Value != b.Groups["rest"].Value) return No("A7: the reference differs beyond its version (culture, public key token or flags)");
        string from = a.Groups["v"].Value, to = b.Groups["v"].Value;
        return DependencyVersions.Any(x => x.Name == name && x.From == from && x.To == to)
            ? Ok("A7 verified: " + name + " reference " + from + " -> " + to + " is a declared dependency version change")
            : No("A7: " + name + " reference " + from + " -> " + to + " is not declared in the allowlist \"dependencyVersions\"");
    }

    // ------------------------------------------------------------------ A2: public -> internal
    static Verdict CheckA2(Difference d)
    {
        if (d.Kind != "type-attributes") return No("A2 covers only type visibility (kind type-attributes), not " + d.Kind);
        var a = Enum.Parse<TypeAttributes>(d.BaselineFull[0].Substring("attributes: ".Length));
        var b = Enum.Parse<TypeAttributes>(d.CandidateFull[0].Substring("attributes: ".Length));
        var vm = TypeAttributes.VisibilityMask;
        if ((a & ~vm) != (b & ~vm)) return No("A2: attributes other than visibility differ");
        var va = a & vm;
        var vb = b & vm;
        bool ok = va == TypeAttributes.Public && vb == TypeAttributes.NotPublic
            || va == TypeAttributes.NestedPublic && vb == TypeAttributes.NestedAssembly;
        return ok ? Ok("A2 verified: " + va + " -> " + vb) : No("A2: only public -> internal is allowed (" + va + " -> " + vb + ")");
    }

    // ------------------------------------------------------------------ A3: owner expressions
    // Machine-checked: the bodies are equal once AbiMigrate's R1/R2 owner reads and the plain C# reads
    // are written the same way: a conv.u1 directly after "ldfld uint16 GameUnit::r_ControllableForPlayerId"
    // (R1) or after its ">> 8" (R2) is removed, and that shift's shr.un is written shr (equal for a
    // zero-extended 16-bit value). Removing the R1 conv.u1 assumes the owner's high byte is 0
    // (PLAN.md risk 6). Anything else under A3 is NEEDS-REVIEW, unless the entry pins the exact
    // difference a person reviewed (reviewedDiffSha256).
    const string OwnerLoad = "ldfld [mscorlib]System.UInt16 [SHCDESE]SHCDESE.Interop.GameUnit::r_ControllableForPlayerId";

    static (List<string> lines, int r1, int r2) OwnerCanon(List<string> lines)
    {
        var o = new List<string>(lines.Count);
        int r1 = 0, r2 = 0;
        foreach (var line in lines)
        {
            string p1 = o.Count > 0 ? o[^1] : null, p2 = o.Count > 1 ? o[^2] : null, p3 = o.Count > 2 ? o[^3] : null;
            if (line == "conv.u1" && p1 == OwnerLoad) { r1++; continue; }
            if (line == "conv.u1" && p1 == "shr" && p2 == "ldc.i4 8" && p3 == OwnerLoad) { r2++; continue; }
            if (line == "shr.un" && p1 == "ldc.i4 8" && p2 == OwnerLoad) { o.Add("shr"); r2++; continue; }
            o.Add(line);
        }
        return (o, r1, r2);
    }

    static Verdict CheckA3(AllowEntry entry, Difference d)
    {
        if (d.Kind != "method-body") return No("A3 covers only method bodies, not " + d.Kind);
        var a = OwnerCanon(d.BaselineFull);
        var b = OwnerCanon(d.CandidateFull);
        if (a.lines.SequenceEqual(b.lines, StringComparer.Ordinal))
            return Ok("A3 verified: equal after the R1/R2 owner-read rewrite (baseline " + a.r1 + " R1 + " + a.r2 + " R2 sites, candidate "
                + b.r1 + " R1 + " + b.r2 + " R2 sites); a removed R1 conv.u1 assumes the owner high byte is 0");
        string sha = DiffSha256(d);
        if (entry.ReviewedDiffSha256 == sha)
            return new Verdict("ALLOWED", "A3 human-reviewed: not machine-verifiable; the entry pins exactly this difference (diffSha256 " + sha + ")", true);
        return new Verdict("NEEDS-REVIEW", "A3: not an R1/R2 owner-read rewrite, so not machine-verified. A person must review the diff and pin it with "
            + "\"reviewedDiffSha256\": \"" + sha + "\"" + (entry.ReviewedDiffSha256 != null ? " (the pinned " + entry.ReviewedDiffSha256 + " is a different difference)" : ""));
    }

    // ------------------------------------------------------------------ A4: W1
    // Only ByzantineHopliteBalance, only ByzantineStats.StatProfile..cctor, the same instructions, and every
    // differing instruction is the same ldc.* opcode whose value goes straight into a numeric (not enum,
    // not bool) parameter of the StatProfile constructor or of a ValueTuple of numbers (melee overrides).
    // Array sizes, element indexes, carrier enums, keys and strings may not change.
    Verdict CheckA4(Difference d, CheckContext ctx)
    {
        if (d.Kind != "method-body") return No("A4 covers only method bodies, not " + d.Kind);
        if (Plugin != HopliteAssembly || ctx.Baseline.Module.Assembly?.Name.Name != HopliteAssembly || ctx.Candidate.Module.Assembly?.Name.Name != HopliteAssembly)
            return No("A4 (W1) applies only to " + HopliteAssembly + " (allowlist plugin and both assemblies)");
        if (d.Member != StatProfileCctor) return No("A4 (W1) covers only " + StatProfileCctor);
        if (d.BaselineFull.Count != d.CandidateFull.Count) return No("A4: the instruction count differs (rows added or removed)");
        var ma = d.BaselineDef as MethodDefinition;
        var mb = d.CandidateDef as MethodDefinition;
        if (ma == null || mb == null) return No("A4: method definitions unavailable");
        var la = d.BaselineLineInstr;
        var lb = d.CandidateLineInstr;
        var sa = StackShape.Build(ma, ctx.Baseline.Canon, ctx.KeepNops, relax: false);
        var sb = StackShape.Build(mb, ctx.Candidate.Canon, ctx.KeepNops, relax: false);
        if (sa.Error != null || sb.Error != null) return No("A4: cannot build the expression form: " + (sa.Error ?? sb.Error));
        int changed = 0;
        for (int i = 0; i < d.BaselineFull.Count; i++)
        {
            string x = d.BaselineFull[i], y = d.CandidateFull[i];
            if (x == y) continue;
            string ox = x.Split(' ')[0], oy = y.Split(' ')[0];
            if (!ox.StartsWith("ldc.", StringComparison.Ordinal) || ox != oy) return No("A4: non-constant instruction differs: '" + x + "' vs '" + y + "'");
            foreach (var (shape, lines, label) in new[] { (sa, la, "baseline"), (sb, lb, "candidate") })
            {
                int ix = lines[i];
                if (ix < 0 || !shape.Consumers.TryGetValue(ix, out var consumers) || consumers.Count == 0)
                    return No("A4: cannot find what consumes '" + x + "' (" + label + ")");
                foreach (var (consumer, pos) in consumers)
                {
                    var why = StatArgument(shape.Kept[consumer], pos);
                    if (why != null) return No("A4: '" + x + "' -> '" + y + "': " + why);
                }
            }
            changed++;
        }
        return Ok("A4 verified: " + changed + " numeric StatProfile constant(s) changed, nothing else");
    }

    static readonly HashSet<MetadataType> Numeric = new()
    {
        MetadataType.SByte, MetadataType.Byte, MetadataType.Int16, MetadataType.UInt16, MetadataType.Int32, MetadataType.UInt32,
        MetadataType.Int64, MetadataType.UInt64, MetadataType.Single, MetadataType.Double,
    };

    static string StatArgument(Mono.Cecil.Cil.Instruction consumer, int pos)
    {
        if (consumer.OpCode.Code != Mono.Cecil.Cil.Code.Newobj || consumer.Operand is not MethodReference ctor)
            return "it feeds " + consumer.OpCode.Name + ", not a StatProfile or ValueTuple constructor argument";
        var decl = ctor.DeclaringType;
        var p = ctor.Parameters[pos].ParameterType;
        if (decl.FullName == "ByzantineStats.StatProfile")
        {
            if (!Numeric.Contains(p.MetadataType))
                return "StatProfile constructor parameter " + pos + " (" + ctor.Parameters[pos].Name + ") is " + p.FullName + ", not a numeric stat";
            return null;
        }
        if (decl is GenericInstanceType git && git.ElementType.FullName == "System.ValueTuple`2")
        {
            if (p is GenericParameter gp) p = git.GenericArguments[gp.Position];
            if (!Numeric.Contains(p.MetadataType)) return "ValueTuple element " + pos + " is " + p.FullName + ", not a number";
            return null;
        }
        return "it feeds the constructor of " + decl.FullName + ", not StatProfile or ValueTuple`2";
    }

    // ------------------------------------------------------------------ A5: IL-injector leftovers
    // Three shapes a source build cannot reproduce and that no code can observe except by reflection:
    //   - a compiler-support attribute class an injector copied under "<ns>.CompilerMetadata" (removed or
    //     added), when nothing outside that namespace references it;
    //   - [CompilerGenerated] present on one side only on a property accessor whose body is equal;
    //   - InitOnly present on one side only on an instance auto-property backing field.
    static readonly HashSet<string> SupportAttributes = new(StringComparer.Ordinal)
    {
        "EmbeddedAttribute", "RefSafetyRulesAttribute", "NullableAttribute", "NullableContextAttribute", "NullablePublicOnlyAttribute",
        "IsReadOnlyAttribute", "IsByRefLikeAttribute", "IsUnmanagedAttribute", "ScopedRefAttribute",
    };
    static readonly Regex CompilerGeneratedLine = new(@"^\[instance \[[^\]]+\]System\.Void \[[^\]]+\]System\.Runtime\.CompilerServices\.CompilerGeneratedAttribute::\.ctor\(\)\(\)\]$", RegexOptions.CultureInvariant);

    static Verdict CheckA5(Difference d, List<Difference> all, CheckContext ctx)
    {
        switch (d.Kind)
        {
            case "type-added":
            case "type-removed":
            {
                var t = (d.BaselineDef ?? d.CandidateDef) as TypeDefinition;
                var side = d.BaselineDef != null ? ctx.Baseline : ctx.Candidate;
                if (t == null) return No("A5: type definition unavailable");
                if (t.DeclaringType != null || !t.Namespace.EndsWith(".CompilerMetadata", StringComparison.Ordinal) || !SupportAttributes.Contains(t.Name))
                    return No("A5: only compiler-support attribute classes in a *.CompilerMetadata namespace (" + string.Join(", ", SupportAttributes) + ")");
                if (t.BaseType?.FullName != "System.Attribute") return No("A5: " + t.FullName + " is not an attribute class");
                var user = References.FirstOutsideUser(side.Module, t, t.Namespace);
                return user == null ? Ok("A5 verified: unreferenced injected compiler-support type " + t.FullName)
                    : No("A5: " + t.FullName + " is referenced by " + user);
            }
            case "custom-attribute":
            {
                if (d.BaselineDef is not MethodDefinition m || !(m.IsGetter || m.IsSetter)) return No("A5: [CompilerGenerated] is allowed to differ only on a property accessor");
                if (all.Any(x => x.Member == d.Member && x.Kind == "method-body")) return No("A5: the accessor body differs too");
                var a = d.BaselineFull.Where(x => !CompilerGeneratedLine.IsMatch(x)).ToList();
                var b = d.CandidateFull.Where(x => !CompilerGeneratedLine.IsMatch(x)).ToList();
                int na = d.BaselineFull.Count - a.Count, nb = d.CandidateFull.Count - b.Count;
                if (!a.SequenceEqual(b, StringComparer.Ordinal) || na + nb != 1) return No("A5: the attributes differ beyond one [CompilerGenerated]");
                return Ok("A5 verified: [CompilerGenerated] only " + (na == 1 ? "in the baseline" : "in the candidate") + " on an accessor with an equal body");
            }
            case "field-metadata":
            {
                if (d.BaselineDef is not FieldDefinition f || f.IsStatic || !Regex.IsMatch(f.Name, @"^<[^>]+>k__BackingField$"))
                    return No("A5: InitOnly may differ only on an instance auto-property backing field");
                var a = d.BaselineFull.Where(x => !x.StartsWith("attributes: ", StringComparison.Ordinal)).ToList();
                var b = d.CandidateFull.Where(x => !x.StartsWith("attributes: ", StringComparison.Ordinal)).ToList();
                if (!a.SequenceEqual(b, StringComparer.Ordinal)) return No("A5: the field differs beyond its attributes");
                var fa = Enum.Parse<FieldAttributes>(d.BaselineFull.First(x => x.StartsWith("attributes: ", StringComparison.Ordinal))[12..]);
                var fb = Enum.Parse<FieldAttributes>(d.CandidateFull.First(x => x.StartsWith("attributes: ", StringComparison.Ordinal))[12..]);
                if ((fa ^ fb) != FieldAttributes.InitOnly) return No("A5: the field attributes differ beyond InitOnly (" + fa + " vs " + fb + ")");
                return Ok("A5 verified: InitOnly only " + ((fa & FieldAttributes.InitOnly) != 0 ? "in the baseline" : "in the candidate") + " on " + f.Name);
            }
        }
        return No("A5 does not cover kind " + d.Kind);
    }

    // ------------------------------------------------------------------ A6: stack shapes left by IL patches
    static Verdict CheckA6(Difference d, CheckContext ctx)
    {
        if (d.Kind != "method-body") return No("A6 covers only method bodies, not " + d.Kind);
        if (d.BaselineDef is not MethodDefinition ma || d.CandidateDef is not MethodDefinition mb) return No("A6: method definitions unavailable");
        var sa = StackShape.Build(ma, ctx.Baseline.Canon, ctx.KeepNops, relax: true);
        var sb = StackShape.Build(mb, ctx.Candidate.Canon, ctx.KeepNops, relax: true);
        if (sa.Error != null) return No("A6: cannot normalize the baseline body: " + sa.Error);
        if (sb.Error != null) return No("A6: cannot normalize the candidate body: " + sb.Error);
        var la = sa.Lines();
        var lb = sb.Lines();
        d.ShapeNotes = sa.Notes.Select(n => "baseline: " + n).Concat(sb.Notes.Select(n => "candidate: " + n)).ToList();
        if (la.SequenceEqual(lb, StringComparer.Ordinal))
            return Ok("A6 verified: equal after stack-shape normalization (" + d.ShapeNotes.Count + " rule application(s), listed in shapeNotes)");
        var h = TextDiff.Unified(la, lb, context: 2, maxLines: 30);
        d.ShapeDiff = h.Unified;
        return No("A6: the bodies still differ after stack-shape normalization (see shapeDiff)");
    }
}

// Reference scan for A5: who in a module uses a type, outside an excluded namespace.
static class References
{
    public static string FirstOutsideUser(ModuleDefinition mod, TypeDefinition target, string excludedNamespace)
    {
        bool Hit(TypeReference t)
        {
            while (t is TypeSpecification ts)
            {
                if (ts is GenericInstanceType git && git.GenericArguments.Any(Hit)) return true;
                if (ts is IModifierType mt && Hit(mt.ModifierType)) return true;
                t = ts.ElementType;
            }
            if (t == null || t is GenericParameter) return false;
            return t.FullName == target.FullName && (t.Scope == mod || t is TypeDefinition || t.Scope?.Name == mod.Assembly?.Name.Name || t.Scope?.Name == mod.Name);
        }
        string Attrs(ICustomAttributeProvider p, string where)
        {
            foreach (var a in p.CustomAttributes)
                if (Hit(a.AttributeType)) return "a custom attribute on " + where;
            return null;
        }
        string r = Attrs(mod.Assembly, "the assembly") ?? Attrs(mod, "the module");
        if (r != null) return r;
        foreach (var t in mod.GetTypes())
        {
            var ns = t;
            while (ns.DeclaringType != null) ns = ns.DeclaringType;
            if (ns.Namespace == excludedNamespace) continue;
            string where = t.FullName;
            if ((r = Attrs(t, where)) != null) return r;
            if (t.BaseType != null && Hit(t.BaseType)) return "the base type of " + where;
            foreach (var i in t.Interfaces) if (Hit(i.InterfaceType) || Attrs(i, where) != null) return "an interface of " + where;
            foreach (var gp in t.GenericParameters) if (Attrs(gp, where) != null || gp.Constraints.Any(c => Hit(c.ConstraintType))) return "a generic parameter of " + where;
            foreach (var f in t.Fields) if (Hit(f.FieldType) || (r = Attrs(f, where + "::" + f.Name)) != null) return r ?? "the field " + where + "::" + f.Name;
            foreach (var p in t.Properties) if (Hit(p.PropertyType) || (r = Attrs(p, where + "::" + p.Name)) != null) return r ?? "the property " + where + "::" + p.Name;
            foreach (var e in t.Events) if (Hit(e.EventType) || (r = Attrs(e, where + "::" + e.Name)) != null) return r ?? "the event " + where + "::" + e.Name;
            foreach (var m in t.Methods)
            {
                string mw = where + "::" + m.Name;
                if ((r = Attrs(m, mw)) != null || (r = Attrs(m.MethodReturnType, mw + " return")) != null) return r;
                if (Hit(m.ReturnType)) return "the return type of " + mw;
                foreach (var p in m.Parameters) if (Hit(p.ParameterType) || (r = Attrs(p, mw + " parameter " + p.Name)) != null) return r ?? "a parameter of " + mw;
                foreach (var gp in m.GenericParameters) if (Attrs(gp, mw) != null || gp.Constraints.Any(c => Hit(c.ConstraintType))) return "a generic parameter of " + mw;
                if (!m.HasBody) continue;
                foreach (var v in m.Body.Variables) if (Hit(v.VariableType)) return "a local of " + mw;
                foreach (var ins in m.Body.Instructions)
                {
                    switch (ins.Operand)
                    {
                        case TypeReference tr when Hit(tr): return "IL in " + mw;
                        case MethodReference mr when Hit(mr.DeclaringType) || Hit(mr.ReturnType) || mr.Parameters.Any(p => Hit(p.ParameterType)): return "IL in " + mw;
                        case FieldReference fr when Hit(fr.DeclaringType) || Hit(fr.FieldType): return "IL in " + mw;
                    }
                }
                foreach (var h in m.Body.ExceptionHandlers) if (h.CatchType != null && Hit(h.CatchType)) return "a catch clause of " + mw;
            }
        }
        return null;
    }
}
