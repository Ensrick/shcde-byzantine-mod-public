using Mono.Cecil;
using Mono.Cecil.Cil;

namespace ParityGate;

// One assembly under comparison, plus the canonical names Naming assigned to its compiler-generated
// types, methods and fields. Every other member keeps its metadata name.
sealed class Side
{
    public readonly string Label;
    public readonly string Path;
    public readonly ModuleDefinition Module;
    public readonly List<TypeDefinition> AllTypes = new();
    readonly Dictionary<TypeDefinition, string> typeShort = new();
    readonly Dictionary<MethodDefinition, string> methodShort = new();
    readonly Dictionary<FieldDefinition, string> fieldShort = new();
    public readonly Dictionary<TypeDefinition, string> ClosureOwner = new();
    public Renderer Masked, Canon, Key;

    public Side(string label, string path, ModuleDefinition module)
    {
        Label = label;
        Path = path;
        Module = module;
        foreach (var t in module.Types) Flatten(t);
        Masked = new Renderer(this, masked: true, scoped: true);
        Canon = new Renderer(this, masked: false, scoped: true);
        Key = new Renderer(this, masked: false, scoped: false);
        NamePrivateImplementationDetails();
        ComputeClosureOwners();
    }

    // "<PrivateImplementationDetails>" is Roslyn's private data class; IL injectors copy it under their
    // own name ("<ByzantineStartupHash.PrivateImplementationDetails>"). Its name is never bound to, its
    // RVA data fields are reached only through ldtoken/ldsflda, and Roslyn names each data field by the
    // SHA-256 of its bytes. Every such class is written as "<PrivateImplementationDetails>" and every
    // data field by its content, so the same data compares equal whatever class carries it (Inventory
    // merges the classes of one side).
    public static readonly System.Text.RegularExpressions.Regex PidName =
        new(@"^<([A-Za-z0-9_.]+\.)?PrivateImplementationDetails>$", System.Text.RegularExpressions.RegexOptions.CultureInvariant);

    public static bool IsPid(TypeDefinition t)
    {
        while (t.DeclaringType != null) t = t.DeclaringType;
        return string.IsNullOrEmpty(t.Namespace) && PidName.IsMatch(t.Name);
    }

    void NamePrivateImplementationDetails()
    {
        foreach (var t in Module.Types.Where(t => string.IsNullOrEmpty(t.Namespace) && PidName.IsMatch(t.Name)))
        {
            NameType(t, "<PrivateImplementationDetails>");
            foreach (var f in t.Fields.Where(f => f.InitialValue is { Length: > 0 }))
                NameField(f, "<data " + f.InitialValue.Length + " sha256=" + Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(f.InitialValue)) + ">");
        }
    }

    void Flatten(TypeDefinition t)
    {
        AllTypes.Add(t);
        foreach (var n in t.NestedTypes) Flatten(n);
    }

    public string TypeShortName(TypeDefinition t) => typeShort.TryGetValue(t, out var s) ? s : t.Name;
    public string MethodShortName(MethodDefinition m) => methodShort.TryGetValue(m, out var s) ? s : m.Name;
    public string FieldShortName(FieldDefinition f) => fieldShort.TryGetValue(f, out var s) ? s : f.Name;
    public void NameType(TypeDefinition t, string s) => typeShort[t] = s;
    public void NameMethod(MethodDefinition m, string s) => methodShort[m] = s;
    public void NameField(FieldDefinition f, string s) => fieldShort[f] = s;
    public bool HasMethodName(MethodDefinition m) => methodShort.ContainsKey(m);

    public enum TK { User, Keep, CacheClass, Closure, StateMachine, Anon, OtherGenerated }
    public enum MK { User, Lambda, LocalFunction, OtherGenerated }

    public static TK TypeKind(TypeDefinition t)
    {
        string n = t.Name;
        if (!Gen.IsGenerated(n)) return n.StartsWith("<", StringComparison.Ordinal) ? TK.Keep : TK.User;
        if (Gen.Closure.IsMatch(n)) return TK.Closure;
        if (Gen.CacheClass.IsMatch(n)) return TK.CacheClass;
        if (Gen.StateMachine.IsMatch(n)) return TK.StateMachine;
        if (Gen.AnonType.IsMatch(n)) return TK.Anon;
        return TK.OtherGenerated;
    }

    public static MK MethodKind(MethodDefinition m)
    {
        string n = m.Name;
        if (!Gen.IsGenerated(n)) return MK.User;
        if (Gen.LocalFunction.IsMatch(n)) return MK.LocalFunction;
        if (Gen.Lambda.IsMatch(n)) return MK.Lambda;
        return MK.OtherGenerated;
    }

    // The user method a generated method belongs to, from its own name ("<Start>b__26_3" -> Start).
    public static string ParsedOwner(MethodDefinition m)
    {
        var lf = Gen.LocalFunction.Match(m.Name);
        if (lf.Success) return lf.Groups["o"].Value;
        var l = Gen.Lambda.Match(m.Name);
        return l.Success ? l.Groups["o"].Value : null;
    }

    // Owner method name of a generated type. State machines carry it in their name; display classes
    // carry it in their lambdas' names, or else inherit it from the method that creates them (newobj);
    // "<>c" and anonymous types are shared ("").
    public string TypeOwner(TypeDefinition t)
    {
        switch (TypeKind(t))
        {
            case TK.StateMachine: return Gen.StateMachine.Match(t.Name).Groups["o"].Value;
            case TK.Closure: return ClosureOwner.TryGetValue(t, out var o) ? o : "?";
            case TK.CacheClass:
            case TK.Anon: return "";
            case TK.OtherGenerated:
                int close = t.Name.IndexOf('>');
                return close > 1 ? t.Name.Substring(1, close - 1) : "";
            default: return null;
        }
    }

    string MethodOwner(MethodDefinition m)
    {
        var parsed = ParsedOwner(m);
        if (parsed != null) return parsed;
        var decl = m.DeclaringType;
        var k = TypeKind(decl);
        if (k == TK.User || k == TK.Keep) return m.Name;
        if (k == TK.Closure) return ClosureOwner.TryGetValue(decl, out var o) ? o : null;
        return TypeOwner(decl);
    }

    void ComputeClosureOwners()
    {
        var closures = AllTypes.Where(t => TypeKind(t) == TK.Closure).ToList();
        if (closures.Count == 0) return;
        foreach (var c in closures)
        {
            var owners = c.Methods.Select(ParsedOwner).Where(o => o != null).Distinct().ToList();
            if (owners.Count == 1) ClosureOwner[c] = owners[0];
        }
        // Creators: methods that newobj a closure, or touch its fields (nested scopes).
        var creators = new Dictionary<TypeDefinition, List<MethodDefinition>>();
        var closureSet = closures.ToHashSet();
        foreach (var t in AllTypes)
            foreach (var m in t.Methods)
            {
                if (!m.HasBody) continue;
                foreach (var ins in m.Body.Instructions)
                {
                    TypeDefinition target = null;
                    if (ins.OpCode.Code == Code.Newobj && ins.Operand is MethodReference mr) target = Canon.Own(mr.DeclaringType.GetElementType());
                    else if (ins.Operand is FieldReference fr) target = Canon.Own(fr.DeclaringType.GetElementType());
                    if (target == null || target == t || !closureSet.Contains(target)) continue;
                    if (!creators.TryGetValue(target, out var list)) creators[target] = list = new List<MethodDefinition>();
                    if (!list.Contains(m)) list.Add(m);
                }
            }
        for (int pass = 0; pass < 8; pass++)
        {
            bool changed = false;
            foreach (var c in closures)
            {
                if (ClosureOwner.ContainsKey(c) || !creators.TryGetValue(c, out var list)) continue;
                var owners = list.Select(MethodOwner).Where(o => o != null).Distinct().ToList();
                if (owners.Count == 1) { ClosureOwner[c] = owners[0]; changed = true; }
            }
            if (!changed) break;
        }
    }
}

// Pairs the compiler-generated members of two assemblies and gives each pair the same canonical name.
// Pairing never uses generated names or ordinals: members are grouped by declaring type, kind and owner
// method, then matched by content (signature + normalized IL with generated names masked), and only
// what is left is matched in source order. Unmatched members get a side-specific name and therefore
// show up as added/removed.
sealed class Naming
{
    readonly Side a, b;
    readonly bool keepNops;
    public int PairedByContent, PairedByOrder, OnlyBaseline, OnlyCandidate;
    public readonly List<Rename> Renames = new();

    public sealed class Rename
    {
        public string Kind { get; set; }
        public string Canonical { get; set; }
        public string Baseline { get; set; }
        public string Candidate { get; set; }
        public string MatchedBy { get; set; }
    }

    public Naming(Side a, Side b, bool keepNops)
    {
        this.a = a;
        this.b = b;
        this.keepNops = keepNops;
    }

    public void Run()
    {
        PairTypeLists(a.Module.Types.ToList(), b.Module.Types.ToList(), "");
    }

    void PairTypeLists(List<TypeDefinition> la, List<TypeDefinition> lb, string declKey)
    {
        var pairs = new List<(TypeDefinition x, TypeDefinition y)>();
        // Non-generated types: by name.
        var userB = lb.Where(t => !Gen.IsGenerated(t.Name)).ToDictionary(t => t.Namespace + "." + t.Name);
        var seenB = new HashSet<TypeDefinition>();
        foreach (var x in la.Where(t => !Gen.IsGenerated(t.Name)))
        {
            if (userB.TryGetValue(x.Namespace + "." + x.Name, out var y)) { pairs.Add((x, y)); seenB.Add(y); }
            else pairs.Add((x, null));
        }
        foreach (var y in lb.Where(t => !Gen.IsGenerated(t.Name) && !seenB.Contains(t))) pairs.Add((null, y));

        // Generated types: group by kind + owner + arity, pair by content.
        var groupsA = la.Where(t => Gen.IsGenerated(t.Name)).GroupBy(t => TypeGroup(a, t)).ToDictionary(g => g.Key, g => g.ToList());
        var groupsB = lb.Where(t => Gen.IsGenerated(t.Name)).GroupBy(t => TypeGroup(b, t)).ToDictionary(g => g.Key, g => g.ToList());
        foreach (var key in groupsA.Keys.Union(groupsB.Keys).OrderBy(k => k, StringComparer.Ordinal))
        {
            var ga = groupsA.TryGetValue(key, out var x1) ? x1 : new List<TypeDefinition>();
            var gb = groupsB.TryGetValue(key, out var y1) ? y1 : new List<TypeDefinition>();
            var result = PairGroup(ga, gb, t => TypeContent(a, t), t => TypeContent(b, t));
            string stem = TypeStem(key, ga.Count > 0 ? ga[0] : gb[0]);
            string arity = Gen.Arity(ga.Count > 0 ? ga[0].Name : gb[0].Name);
            Assign(result, stem, arity, "type", (t, s) => a.NameType(t, s), (t, s) => b.NameType(t, s), t => t.Name, pairs);
        }
        foreach (var (x, y) in pairs) PairType(x, y);
    }

    void PairType(TypeDefinition x, TypeDefinition y)
    {
        PairTypeLists(x?.NestedTypes.ToList() ?? new List<TypeDefinition>(), y?.NestedTypes.ToList() ?? new List<TypeDefinition>(), "");
        // Generated methods.
        var ma = x == null ? new List<MethodDefinition>() : x.Methods.Where(m => Side.MethodKind(m) != Side.MK.User).ToList();
        var mb = y == null ? new List<MethodDefinition>() : y.Methods.Where(m => Side.MethodKind(m) != Side.MK.User).ToList();
        var groupsA = ma.GroupBy(MethodGroup).ToDictionary(g => g.Key, g => g.ToList());
        var groupsB = mb.GroupBy(MethodGroup).ToDictionary(g => g.Key, g => g.ToList());
        foreach (var key in groupsA.Keys.Union(groupsB.Keys).OrderBy(k => k, StringComparer.Ordinal))
        {
            var ga = groupsA.TryGetValue(key, out var x1) ? x1 : new List<MethodDefinition>();
            var gb = groupsB.TryGetValue(key, out var y1) ? y1 : new List<MethodDefinition>();
            var result = PairGroup(ga, gb, m => MethodContent(a, m), m => MethodContent(b, m));
            Assign(result, MethodStem(key), "", "method", (m, s) => a.NameMethod(m, s), (m, s) => b.NameMethod(m, s), m => m.Name, null);
        }
        if (x != null) NameCacheFields(a, x);
        if (y != null) NameCacheFields(b, y);
    }

    // "<>9__26_3" caches the delegate of "<Owner>b__26_3" in the same type: it takes the lambda's
    // canonical name. Every other generated field name is source-derived and kept.
    static void NameCacheFields(Side s, TypeDefinition t)
    {
        int orphan = 0;
        foreach (var f in t.Fields)
        {
            var m = Gen.CacheField.Match(f.Name);
            if (!m.Success) continue;
            string suffix = m.Groups["n"].Value;
            var target = t.Methods.FirstOrDefault(x => x.Name.EndsWith("b__" + suffix, StringComparison.Ordinal) || x.Name.EndsWith("|" + suffix, StringComparison.Ordinal));
            s.NameField(f, target != null ? "<>9__" + s.MethodShortName(target) : "<>9__orphan#" + orphan++);
        }
    }

    string TypeGroup(Side s, TypeDefinition t)
    {
        var k = Side.TypeKind(t);
        string owner = s.TypeOwner(t) ?? "";
        string extra = k == Side.TK.OtherGenerated ? Gen.Mask(t.Name) : "";
        return k + "|" + owner + "|" + Gen.Arity(t.Name) + "|" + extra;
    }

    static string TypeStem(string key, TypeDefinition sample)
    {
        var parts = key.Split('|');
        var k = Enum.Parse<Side.TK>(parts[0]);
        string owner = parts[1];
        return k switch
        {
            Side.TK.Closure => "<" + owner + ">c__DisplayClass#",
            Side.TK.StateMachine => "<" + owner + ">d#",
            Side.TK.CacheClass => "<>c#",
            Side.TK.Anon => "<>f__AnonymousType#",
            _ => StripArity(Gen.Mask(sample.Name)) + "#",
        };
    }

    static string StripArity(string n)
    {
        int i = n.LastIndexOf('`');
        return i < 0 ? n : n.Substring(0, i);
    }

    static string MethodGroup(MethodDefinition m)
    {
        var k = Side.MethodKind(m);
        return k switch
        {
            Side.MK.Lambda => "L|" + Side.ParsedOwner(m),
            Side.MK.LocalFunction => "F|" + Side.ParsedOwner(m) + "|" + Gen.LocalFunction.Match(m.Name).Groups["l"].Value,
            _ => "O|" + Gen.Mask(m.Name),
        };
    }

    static string MethodStem(string key)
    {
        var p = key.Split('|');
        return p[0] switch
        {
            "L" => "<" + p[1] + ">b#",
            "F" => "<" + p[1] + ">g__" + p[2] + "#",
            _ => p[1] + "#",
        };
    }

    string MethodContent(Side s, MethodDefinition m) =>
        s.Masked.Method(m) + "\n" + string.Join("\n", Il.Body(m, s.Masked, keepNops).Lines);

    string TypeContent(Side s, TypeDefinition t)
    {
        var r = s.Masked;
        var parts = new List<string> { Side.TypeKind(t).ToString(), Gen.Arity(t.Name), r.Type(t.BaseType) };
        parts.AddRange(t.Interfaces.Select(i => "impl " + r.Type(i.InterfaceType)).OrderBy(x => x, StringComparer.Ordinal));
        parts.AddRange(t.Fields.Select(f => "field " + r.Field(f)).OrderBy(x => x, StringComparer.Ordinal));
        parts.AddRange(t.Methods.Select(m => "method " + MethodContent(s, m)).OrderBy(x => x, StringComparer.Ordinal));
        parts.AddRange(t.NestedTypes.Select(n => "nested " + TypeContent(s, n)).OrderBy(x => x, StringComparer.Ordinal));
        return string.Join("\n", parts);
    }

    sealed class GroupResult<T>
    {
        public List<(T x, T y, string by)> Pairs = new();
        public List<T> OnlyA = new(), OnlyB = new();
    }

    GroupResult<T> PairGroup<T>(List<T> ga, List<T> gb, Func<T, string> keyA, Func<T, string> keyB) where T : MemberReference
    {
        ga = ga.OrderBy(t => Gen.Natural(t.Name), StringComparer.Ordinal).ToList();
        gb = gb.OrderBy(t => Gen.Natural(t.Name), StringComparer.Ordinal).ToList();
        var ka = ga.Select(keyA).ToList();
        var kb = gb.Select(keyB).ToList();
        var usedB = new bool[gb.Count];
        var matchA = new int[ga.Count];
        var how = new string[ga.Count];
        for (int i = 0; i < ga.Count; i++)
        {
            matchA[i] = -1;
            for (int j = 0; j < gb.Count; j++)
                if (!usedB[j] && kb[j] == ka[i]) { matchA[i] = j; usedB[j] = true; how[i] = "content"; break; }
        }
        // What content could not match is paired in source order, so a changed lambda shows as a
        // body difference rather than as one removal plus one addition.
        int nextB = 0;
        for (int i = 0; i < ga.Count; i++)
        {
            if (matchA[i] >= 0) continue;
            while (nextB < gb.Count && usedB[nextB]) nextB++;
            if (nextB >= gb.Count) break;
            matchA[i] = nextB;
            usedB[nextB] = true;
            how[i] = "order";
        }
        var r = new GroupResult<T>();
        for (int i = 0; i < ga.Count; i++)
        {
            if (matchA[i] >= 0) r.Pairs.Add((ga[i], gb[matchA[i]], how[i]));
            else r.OnlyA.Add(ga[i]);
        }
        for (int j = 0; j < gb.Count; j++) if (!usedB[j]) r.OnlyB.Add(gb[j]);
        return r;
    }

    void Assign<T>(GroupResult<T> r, string stem, string arity, string kind, Action<T, string> nameA, Action<T, string> nameB,
        Func<T, string> raw, List<(TypeDefinition, TypeDefinition)> typePairs) where T : class
    {
        int i = 0;
        foreach (var (x, y, by) in r.Pairs)
        {
            string name = stem + i++ + arity;
            nameA(x, name);
            nameB(y, name);
            if (by == "content") PairedByContent++; else PairedByOrder++;
            if (raw(x) != raw(y) || by != "content")
                Renames.Add(new Rename { Kind = kind, Canonical = name, Baseline = raw(x), Candidate = raw(y), MatchedBy = by });
            typePairs?.Add((x as TypeDefinition, y as TypeDefinition));
        }
        foreach (var x in r.OnlyA)
        {
            nameA(x, stem + i++ + arity);
            OnlyBaseline++;
            typePairs?.Add((x as TypeDefinition, null));
        }
        int k = 0;
        foreach (var y in r.OnlyB)
        {
            nameB(y, stem + "+" + k++ + arity);
            OnlyCandidate++;
            typePairs?.Add((null, y as TypeDefinition));
        }
    }
}
