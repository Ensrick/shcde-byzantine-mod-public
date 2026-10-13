using System.Security.Cryptography;
using Mono.Cecil;

namespace ParityGate;

// Everything about one assembly that the gate compares, as text keyed by canonical member names.
sealed class Inventory
{
    public string AssemblyDesc = "";
    public List<string> AssemblyAttrs = new();
    public string ModuleDesc = "";
    public List<string> ModuleAttrs = new();
    public string Characteristics = "";
    public SortedDictionary<string, string> References = new(StringComparer.Ordinal);
    public SortedDictionary<string, string> ModuleReferences = new(StringComparer.Ordinal);
    public SortedDictionary<string, string> Resources = new(StringComparer.Ordinal);
    public SortedDictionary<string, string> ExportedTypes = new(StringComparer.Ordinal);   // type forwarders and exported types
    public SortedDictionary<string, string> TypeRefKinds = new(StringComparer.Ordinal);    // external type -> class/valuetype encodings
    public List<string> TypeOrder = new();                                                 // type keys in metadata (TypeDef) order
    public SortedDictionary<string, SortedSet<string>> Literals = new(StringComparer.Ordinal); // literal -> member keys using it
    public SortedDictionary<string, TypeEntry> Types = new(StringComparer.Ordinal);
    public int MethodCount, BodyCount;

    public sealed class TypeEntry
    {
        public string Key;
        public TypeDefinition Def;
        public List<string> Desc = new();
        public List<string> Attrs = new();
        public SortedDictionary<string, MemberEntry> Members = new(StringComparer.Ordinal);
    }

    public sealed class MemberEntry
    {
        public string Key;
        public string Kind; // method, field, property, event
        public object Def;  // the Cecil definition
        public List<string> Desc = new();
        public List<string> Attrs = new();
        public IlBody Body;
    }

    public static Inventory Build(Side s, bool keepNops, List<string> warnings)
    {
        var inv = new Inventory();
        try { inv.TypeRefKinds = SigKinds.Read(s.Path); }
        catch (Exception e) { warnings.Add(s.Label + ": signature encodings not read (" + e.GetType().Name + ": " + e.Message + ")"); }
        var r = s.Canon;
        var k = s.Key;
        var mod = s.Module;
        var asm = mod.Assembly;
        if (asm != null)
        {
            var n = asm.Name;
            inv.AssemblyDesc = string.Join("\n", new[]
            {
                "name: " + n.Name,
                "version: " + n.Version,
                "culture: " + (string.IsNullOrEmpty(n.Culture) ? "neutral" : n.Culture),
                "publickey: " + (n.HasPublicKey ? Convert.ToHexString(n.PublicKey) : "none"),
                "hashalgorithm: " + n.HashAlgorithm,
                "attributes: " + n.Attributes,
            });
            // Custom attributes in metadata order: compilers emit them in source order, and the order is what
            // GetCustomAttributes returns.
            inv.AssemblyAttrs = asm.CustomAttributes.Select(r.Attr)
                .Concat(asm.SecurityDeclarations.Select(r.Security)).ToList();
        }
        inv.ModuleDesc = string.Join("\n", new[]
        {
            "name: " + mod.Name,
            "kind: " + mod.Kind,
            "runtime: " + mod.RuntimeVersion,
            "architecture: " + mod.Architecture,
            "attributes: " + mod.Attributes,
            "entrypoint: " + (mod.EntryPoint == null ? "none" : r.Method(mod.EntryPoint)),
        });
        inv.Characteristics = mod.Characteristics.ToString();
        inv.ModuleAttrs = mod.CustomAttributes.Select(r.Attr).ToList();
        foreach (var a in mod.AssemblyReferences)
            inv.References[a.Name] = "version=" + a.Version + " culture=" + (string.IsNullOrEmpty(a.Culture) ? "neutral" : a.Culture)
                + " token=" + (a.PublicKeyToken is { Length: > 0 } t ? Convert.ToHexString(t) : "null")
                + " attributes=" + a.Attributes;
        foreach (var m in mod.ModuleReferences) inv.ModuleReferences[m.Name] = "module";
        foreach (var e in mod.ExportedTypes)
            inv.ExportedTypes[e.FullName] = "scope=" + (e.Scope?.Name ?? "?") + " attributes=" + e.Attributes
                + " declaring=" + (e.DeclaringType?.FullName ?? "none") + " forwarder=" + (e.IsForwarder ? "true" : "false");
        foreach (var res in mod.Resources)
        {
            string content = res switch
            {
                EmbeddedResource e => "embedded sha256=" + Convert.ToHexString(SHA256.HashData(e.GetResourceData())),
                LinkedResource l => "linked file=" + l.File,
                AssemblyLinkedResource al => "assembly-linked " + al.Assembly?.FullName,
                _ => res.ResourceType.ToString(),
            };
            inv.Resources[res.Name] = content + " attributes=" + res.Attributes;
        }

        foreach (var t in s.AllTypes)
        {
            var te = new TypeEntry { Key = "T:" + k.TypeFull(t), Def = t };
            inv.TypeOrder.Add(te.Key);
            te.Desc.Add("attributes: " + t.Attributes);
            te.Desc.Add("base: " + (t.BaseType == null ? "none" : r.Type(t.BaseType)));
            // Interface order is kept: it decides variant interface dispatch (C : I<A>, I<B> cast to I<object>).
            foreach (var i in t.Interfaces) te.Desc.Add("implements: " + r.Type(i.InterfaceType));
            foreach (var gp in t.GenericParameters) te.Desc.Add("generic: " + GenericParam(gp, r));
            if (t.PackingSize >= 0 || t.ClassSize >= 0) te.Desc.Add("layout: pack=" + t.PackingSize + " size=" + t.ClassSize);
            // Instance field order is memory layout for sequential types (every C# struct, and any type
            // marshalled to or read from native memory); explicit layout carries offsets per field.
            if (!t.IsAutoLayout)
                te.Desc.Add("field order: " + string.Join(", ", t.Fields.Where(f => !f.IsStatic).Select(f => k.FieldName(f) + " " + r.Type(f.FieldType))));
            te.Attrs.AddRange(t.CustomAttributes.Select(r.Attr));
            te.Attrs.AddRange(t.SecurityDeclarations.Select(r.Security));
            foreach (var i in t.Interfaces) te.Attrs.AddRange(i.CustomAttributes.Select(a => "implements " + r.Type(i.InterfaceType) + ": " + r.Attr(a)));
            foreach (var gp in t.GenericParameters) te.Attrs.AddRange(gp.CustomAttributes.Select(a => "generic !" + gp.Position + ": " + r.Attr(a)));

            foreach (var f in t.Fields)
            {
                var me = new MemberEntry { Key = "F:" + k.Field(f), Kind = "field" };
                me.Desc.Add("signature: " + r.Field(f));
                me.Desc.Add("attributes: " + f.Attributes);
                if (f.HasConstant) me.Desc.Add("constant: " + Renderer.Const(f.Constant));
                if (f.InitialValue is { Length: > 0 } iv) me.Desc.Add("data: " + iv.Length + " bytes sha256=" + Convert.ToHexString(SHA256.HashData(iv)));
                if (f.Offset >= 0) me.Desc.Add("offset: " + f.Offset);
                if (f.HasMarshalInfo) me.Desc.Add("marshal: " + r.Marshal(f.MarshalInfo));
                me.Attrs.AddRange(f.CustomAttributes.Select(r.Attr));
                me.Def = f;
                Add(te, me, warnings);
            }
            foreach (var m in t.Methods)
            {
                inv.MethodCount++;
                var me = new MemberEntry { Key = "M:" + k.Method(m), Kind = "method" };
                me.Desc.Add("signature: " + r.Method(m));
                me.Desc.Add("attributes: " + m.Attributes);
                me.Desc.Add("impl: " + m.ImplAttributes);
                me.Desc.Add("return: attributes=" + m.MethodReturnType.Attributes + (m.MethodReturnType.HasMarshalInfo ? " marshal=" + r.Marshal(m.MethodReturnType.MarshalInfo) : ""));
                foreach (var p in m.Parameters)
                    me.Desc.Add("param p" + p.Index + ": name=" + p.Name + " attributes=" + p.Attributes
                        + (p.HasConstant ? " default=" + Renderer.Const(p.Constant) : "")
                        + (p.HasMarshalInfo ? " marshal=" + r.Marshal(p.MarshalInfo) : ""));
                foreach (var gp in m.GenericParameters) me.Desc.Add("generic: " + GenericParam(gp, r));
                foreach (var o in m.Overrides.Select(o => "overrides: " + r.Method(o)).OrderBy(x => x, StringComparer.Ordinal)) me.Desc.Add(o);
                if (m.HasPInvokeInfo) me.Desc.Add("pinvoke: " + m.PInvokeInfo.Module?.Name + "!" + m.PInvokeInfo.EntryPoint + " " + m.PInvokeInfo.Attributes);
                me.Attrs.AddRange(m.CustomAttributes.Select(r.Attr));
                me.Attrs.AddRange(m.SecurityDeclarations.Select(r.Security));
                me.Attrs.AddRange(m.MethodReturnType.CustomAttributes.Select(a => "return: " + r.Attr(a)));
                foreach (var p in m.Parameters) me.Attrs.AddRange(p.CustomAttributes.Select(a => "param p" + p.Index + ": " + r.Attr(a)));
                foreach (var gp in m.GenericParameters) me.Attrs.AddRange(gp.CustomAttributes.Select(a => "generic !!" + gp.Position + ": " + r.Attr(a)));
                me.Def = m;
                me.Body = Il.Body(m, r, keepNops);
                if (m.HasBody) inv.BodyCount++;
                foreach (var lit in Il.Literals(m))
                {
                    if (!inv.Literals.TryGetValue(lit, out var users)) inv.Literals[lit] = users = new SortedSet<string>(StringComparer.Ordinal);
                    users.Add(me.Key);
                }
                Add(te, me, warnings);
            }
            foreach (var p in t.Properties)
            {
                var me = new MemberEntry { Key = "P:" + k.Property(p), Kind = "property" };
                me.Desc.Add("signature: " + r.Property(p));
                me.Desc.Add("attributes: " + p.Attributes);
                me.Desc.Add("get: " + (p.GetMethod == null ? "none" : k.Method(p.GetMethod)));
                me.Desc.Add("set: " + (p.SetMethod == null ? "none" : k.Method(p.SetMethod)));
                foreach (var o in p.OtherMethods) me.Desc.Add("other: " + k.Method(o));
                if (p.HasConstant) me.Desc.Add("constant: " + Renderer.Const(p.Constant));
                me.Attrs.AddRange(p.CustomAttributes.Select(r.Attr));
                me.Def = p;
                Add(te, me, warnings);
            }
            foreach (var e in t.Events)
            {
                var me = new MemberEntry { Key = "E:" + k.Event(e), Kind = "event" };
                me.Desc.Add("signature: " + r.Event(e));
                me.Desc.Add("attributes: " + e.Attributes);
                me.Desc.Add("add: " + (e.AddMethod == null ? "none" : k.Method(e.AddMethod)));
                me.Desc.Add("remove: " + (e.RemoveMethod == null ? "none" : k.Method(e.RemoveMethod)));
                me.Desc.Add("raise: " + (e.InvokeMethod == null ? "none" : k.Method(e.InvokeMethod)));
                foreach (var o in e.OtherMethods) me.Desc.Add("other: " + k.Method(o));
                me.Attrs.AddRange(e.CustomAttributes.Select(r.Attr));
                me.Def = e;
                Add(te, me, warnings);
            }
            if (inv.Types.TryGetValue(te.Key, out var first))
            {
                if (Side.IsPid(t)) MergePid(first, te, warnings);
                else warnings.Add(s.Label + ": duplicate canonical type key " + te.Key + " (second definition ignored)");
            }
            else inv.Types[te.Key] = te;
        }
        return inv;
    }

    // Two "<...PrivateImplementationDetails>" classes on one side (Roslyn's and an injector's copy) are one
    // class for the comparison: their lines and members are united, and a member present in both with the
    // same content counts once (data fields are named by content, so equal data is one member).
    static void MergePid(TypeEntry into, TypeEntry other, List<string> warnings)
    {
        foreach (var x in other.Desc) if (!into.Desc.Contains(x)) into.Desc.Add(x);
        foreach (var x in other.Attrs) if (!into.Attrs.Contains(x)) into.Attrs.Add(x);
        foreach (var (key, me) in other.Members)
        {
            if (into.Members.TryGetValue(key, out var have) && have.Desc.SequenceEqual(me.Desc) && have.Attrs.SequenceEqual(me.Attrs)
                && (have.Body == null) == (me.Body == null) && (have.Body == null || have.Body.Lines.SequenceEqual(me.Body.Lines)))
                continue;
            Add(into, me, warnings);
        }
    }

    static void Add(TypeEntry te, MemberEntry me, List<string> warnings)
    {
        if (te.Members.ContainsKey(me.Key))
        {
            // Two members that render to one key (IL allows overloads C# does not): keep both, suffixed.
            int n = 2;
            while (te.Members.ContainsKey(me.Key + " #" + n)) n++;
            warnings.Add("duplicate member key " + me.Key + " (stored as #" + n + ")");
            me.Key += " #" + n;
        }
        te.Members[me.Key] = me;
    }

    static string GenericParam(GenericParameter gp, Renderer r) =>
        (gp.Type == GenericParameterType.Method ? "!!" : "!") + gp.Position + " " + gp.Attributes
        + (gp.HasConstraints ? " : " + string.Join(", ", gp.Constraints.Select(c => r.Type(c.ConstraintType)).OrderBy(x => x, StringComparer.Ordinal)) : "");
}
