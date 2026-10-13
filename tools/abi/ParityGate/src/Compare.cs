using System.Text.Json.Serialization;

namespace ParityGate;

sealed class Difference
{
    public string Member { get; set; }
    public string Kind { get; set; }
    public string Detail { get; set; }
    public string Status { get; set; } = "UNEXPLAINED"; // ALLOWED, UNEXPLAINED, CLASS-MISMATCH, NEEDS-REVIEW
    public object Allowlist { get; set; } = "UNEXPLAINED"; // the matched entry {member, kind, class, reason}, or "UNEXPLAINED"
    public string ClassCheck { get; set; }
    public bool HumanReviewed { get; set; }
    public string DiffSha256 { get; set; }               // method bodies: what an A3 "reviewedDiffSha256" pins
    public List<string> Baseline { get; set; }
    public List<string> Candidate { get; set; }
    public string Diff { get; set; }
    public List<string> ShapeNotes { get; set; }         // A6: which stack-shape rules applied
    public string ShapeDiff { get; set; }                // A6: what still differs after normalization

    [JsonIgnore] public string MatchedClass;

    // Full texts for the allowlist class checks (never truncated, not written to the report).
    [JsonIgnore] public List<string> BaselineFull = new();
    [JsonIgnore] public List<string> CandidateFull = new();
    [JsonIgnore] public List<int> BaselineLineInstr, CandidateLineInstr;
    // The Cecil definitions behind the member, for shape checks (A4, A5, A6).
    [JsonIgnore] public object BaselineDef, CandidateDef;
}

// Compares two inventories. Every difference is one Difference; nothing is filtered here. Version
// strings, visibility and constants are only excused later, by explicit allowlist entries.
static class Comparer
{
    const int SnippetLines = 40;

    public static List<Difference> Run(Inventory a, Inventory b)
    {
        var diffs = new List<Difference>();
        Text(diffs, "A:assembly", "assembly-identity", Lines(a.AssemblyDesc), Lines(b.AssemblyDesc), "assembly name, version, culture or key differ");
        Text(diffs, "A:assembly", "custom-attribute", a.AssemblyAttrs, b.AssemblyAttrs, "assembly-level custom attributes differ");
        Text(diffs, "A:module", "module-metadata", Lines(a.ModuleDesc), Lines(b.ModuleDesc), "module kind, runtime, architecture, flags or entry point differ");
        Text(diffs, "A:module", "custom-attribute", a.ModuleAttrs, b.ModuleAttrs, "module-level custom attributes differ");
        Keyed(diffs, "R:", "assembly-reference", a.References, b.References);
        Keyed(diffs, "R:module ", "module-reference", a.ModuleReferences, b.ModuleReferences);
        Keyed(diffs, "R:exported ", "exported-type", a.ExportedTypes, b.ExportedTypes);
        Keyed(diffs, "X:", "resource", a.Resources, b.Resources);
        // How each external type is encoded in signatures (CLASS or VALUETYPE). Only types both sides
        // reference are compared; a type on one side only already shows in the member signatures.
        foreach (var k in a.TypeRefKinds.Keys.Intersect(b.TypeRefKinds.Keys, StringComparer.Ordinal).OrderBy(x => x, StringComparer.Ordinal))
        {
            string va = a.TypeRefKinds[k], vb = b.TypeRefKinds[k];
            if (va == vb) continue;
            diffs.Add(new Difference
            {
                Member = "A:typeref " + k,
                Kind = "type-reference-encoding",
                Detail = "signatures encode this type as " + va + " in the baseline and as " + vb + " in the candidate; a member reference with the wrong encoding does not bind",
                Baseline = new List<string> { va }, Candidate = new List<string> { vb },
                BaselineFull = new List<string> { va }, CandidateFull = new List<string> { vb },
            });
        }

        foreach (var key in a.Types.Keys.Union(b.Types.Keys).OrderBy(k => k, StringComparer.Ordinal))
        {
            a.Types.TryGetValue(key, out var ta);
            b.Types.TryGetValue(key, out var tb);
            if (ta == null || tb == null)
            {
                var present = ta ?? tb;
                var outline = present.Desc.Concat(present.Attrs).Concat(present.Members.Keys).ToList();
                var d = new Difference
                {
                    Member = key,
                    Kind = ta == null ? "type-added" : "type-removed",
                    Detail = (ta == null ? "only in candidate" : "only in baseline") + " (" + present.Members.Count + " members)",
                    BaselineDef = ta?.Def,
                    CandidateDef = tb?.Def,
                };
                if (ta == null) { d.CandidateFull = outline; d.Candidate = Cap(outline); }
                else { d.BaselineFull = outline; d.Baseline = Cap(outline); }
                diffs.Add(d);
                continue;
            }
            var attrLine = new Func<List<string>, List<string>>(l => l.Where(x => x.StartsWith("attributes: ", StringComparison.Ordinal)).ToList());
            var restLines = new Func<List<string>, List<string>>(l => l.Where(x => !x.StartsWith("attributes: ", StringComparison.Ordinal)).ToList());
            Text(diffs, key, "type-attributes", attrLine(ta.Desc), attrLine(tb.Desc), "type attributes (visibility, layout, sealed, ...) differ", defA: ta.Def, defB: tb.Def);
            Text(diffs, key, "type-shape", restLines(ta.Desc), restLines(tb.Desc), "base type, interfaces (in order), generic parameters or layout differ", defA: ta.Def, defB: tb.Def);
            Text(diffs, key, "custom-attribute", ta.Attrs, tb.Attrs, "type custom attributes differ (compared in metadata order)", defA: ta.Def, defB: tb.Def);
            foreach (var mk in ta.Members.Keys.Union(tb.Members.Keys).OrderBy(k => k, StringComparer.Ordinal))
            {
                ta.Members.TryGetValue(mk, out var ma);
                tb.Members.TryGetValue(mk, out var mb);
                if (ma == null || mb == null)
                {
                    var present = ma ?? mb;
                    var lines = present.Desc.Concat(present.Attrs).Concat(present.Body?.Display ?? new List<string>()).ToList();
                    var d = new Difference
                    {
                        Member = mk,
                        Kind = present.Kind + (ma == null ? "-added" : "-removed"),
                        Detail = ma == null ? "only in candidate" : "only in baseline",
                        BaselineDef = ma?.Def,
                        CandidateDef = mb?.Def,
                    };
                    if (ma == null) { d.CandidateFull = lines; d.Candidate = Cap(lines); }
                    else { d.BaselineFull = lines; d.Baseline = Cap(lines); }
                    diffs.Add(d);
                    continue;
                }
                Text(diffs, mk, ma.Kind + "-metadata", ma.Desc, mb.Desc, ma.Kind + " signature, attributes, parameters or constant differ", defA: ma.Def, defB: mb.Def);
                Text(diffs, mk, "custom-attribute", ma.Attrs, mb.Attrs, ma.Kind + " custom attributes differ (compared in metadata order)", defA: ma.Def, defB: mb.Def);
                if (ma.Body != null && mb.Body != null)
                {
                    var d = Text(diffs, mk, "method-body", ma.Body.Lines, mb.Body.Lines, "normalized IL differs", ma.Body.Display, mb.Body.Display, ma.Def, mb.Def);
                    if (d != null)
                    {
                        d.BaselineLineInstr = ma.Body.LineInstr;
                        d.CandidateLineInstr = mb.Body.LineInstr;
                        d.DiffSha256 = Allowlist.DiffSha256(d);
                    }
                }
            }
        }

        foreach (var lit in a.Literals.Keys.Except(b.Literals.Keys, StringComparer.Ordinal).OrderBy(x => x, StringComparer.Ordinal))
            diffs.Add(Literal(lit, a.Literals[lit], removed: true));
        foreach (var lit in b.Literals.Keys.Except(a.Literals.Keys, StringComparer.Ordinal).OrderBy(x => x, StringComparer.Ordinal))
            diffs.Add(Literal(lit, b.Literals[lit], removed: false));
        return diffs;
    }

    static Difference Literal(string lit, SortedSet<string> users, bool removed)
    {
        var lines = new List<string> { lit };
        lines.AddRange(users.Select(u => "used by " + u));
        var shown = new List<string> { Renderer.Quote(lit) };
        shown.AddRange(users.Select(u => "used by " + u));
        var d = new Difference
        {
            Member = "S:" + Renderer.Quote(lit),
            Kind = removed ? "string-literal-removed" : "string-literal-added",
            Detail = (removed ? "literal only in baseline" : "literal only in candidate") + ", used by " + users.Count + " method(s)",
        };
        if (removed) { d.BaselineFull = lines; d.Baseline = Cap(shown); }
        else { d.CandidateFull = lines; d.Candidate = Cap(shown); }
        return d;
    }

    static void Keyed(List<Difference> diffs, string prefix, string kind, SortedDictionary<string, string> a, SortedDictionary<string, string> b)
    {
        foreach (var k in a.Keys.Union(b.Keys).OrderBy(x => x, StringComparer.Ordinal))
        {
            a.TryGetValue(k, out var va);
            b.TryGetValue(k, out var vb);
            if (va == vb) continue;
            var d = new Difference
            {
                Member = prefix + k,
                Kind = va == null ? kind + "-added" : vb == null ? kind + "-removed" : kind + "-changed",
                Detail = va == null ? "only in candidate" : vb == null ? "only in baseline" : "differs",
            };
            if (va != null) { d.BaselineFull = new List<string> { va }; d.Baseline = d.BaselineFull; }
            if (vb != null) { d.CandidateFull = new List<string> { vb }; d.Candidate = d.CandidateFull; }
            diffs.Add(d);
        }
    }

    static Difference Text(List<Difference> diffs, string member, string kind, List<string> a, List<string> b, string detail,
        List<string> displayA = null, List<string> displayB = null, object defA = null, object defB = null)
    {
        if (a.SequenceEqual(b, StringComparer.Ordinal)) return null;
        var h = TextDiff.Unified(a, b, displayA, displayB);
        var d = new Difference
        {
            Member = member,
            Kind = kind,
            Detail = detail + " (" + h.Deleted + " line(s) only in baseline, " + h.Inserted + " only in candidate)",
            Baseline = Cap(h.BaselineLines),
            Candidate = Cap(h.CandidateLines),
            Diff = h.Unified,
            BaselineFull = a,
            CandidateFull = b,
            BaselineDef = defA,
            CandidateDef = defB,
        };
        diffs.Add(d);
        return d;
    }

    static List<string> Lines(string s) => s.Split('\n').ToList();

    static List<string> Cap(List<string> lines)
    {
        if (lines.Count <= SnippetLines) return lines;
        var r = lines.Take(SnippetLines).ToList();
        r.Add("... (" + (lines.Count - SnippetLines) + " more lines)");
        return r;
    }
}
