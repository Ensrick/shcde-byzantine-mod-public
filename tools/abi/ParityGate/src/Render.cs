using System.Globalization;
using System.Text;
using System.Text.RegularExpressions;
using Mono.Cecil;

namespace ParityGate;

// Renders metadata references as stable text, never as tokens or ordinals.
//
//   masked=false: compiler-generated members of this module are written with the canonical names
//                 Naming assigned (owner method + pairing index), so both assemblies print the same
//                 name for the same lambda, display class or state machine.
//   masked=true:  generated members are written with their raw names, every ordinal replaced by '#'.
//                 Used only for content keys (pairing), before canonical names exist.
//   scoped=true:  external types carry their resolution scope, "[mscorlib]System.Int32". Used for IL
//                 operands and descriptors, where moving a type to another assembly is a real change.
//   scoped=false: scope omitted. Used for member keys (readable allowlist entries).
sealed class Renderer
{
    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    readonly Side side;
    readonly bool masked;
    readonly bool scoped;

    public Renderer(Side side, bool masked, bool scoped)
    {
        this.side = side;
        this.masked = masked;
        this.scoped = scoped;
    }

    public Side Side => side;

    // The definition in this module that a type reference points at, or null when it is external.
    public TypeDefinition Own(TypeReference t)
    {
        if (t == null) return null;
        if (t is TypeDefinition d) return d.Module == side.Module ? d : null;
        if (t is TypeSpecification || t is GenericParameter) return null;
        bool self = t.Scope is ModuleDefinition md && md == side.Module
            || t.Scope is AssemblyNameReference an && side.Module.Assembly != null && an.Name == side.Module.Assembly.Name.Name;
        return self ? side.Module.GetType(t.FullName) : null;
    }

    public MethodDefinition OwnMethod(MethodReference m)
    {
        if (m is MethodDefinition d) return d.Module == side.Module ? d : null;
        if (m is GenericInstanceMethod) return null;
        var decl = Own(m.DeclaringType?.GetElementType());
        if (decl == null) return null;
        try { return m.Resolve(); } catch { return null; }
    }

    public FieldDefinition OwnField(FieldReference f)
    {
        if (f is FieldDefinition d) return d.Module == side.Module ? d : null;
        var decl = Own(f.DeclaringType?.GetElementType());
        if (decl == null) return null;
        try { return f.Resolve(); } catch { return null; }
    }

    public string Type(TypeReference t)
    {
        switch (t)
        {
            case null: return "null";
            case GenericParameter gp: return (gp.Type == GenericParameterType.Method ? "!!" : "!") + gp.Position.ToString(Inv);
            case ArrayType at:
                return Type(at.ElementType) + (at.IsVector ? "[]" : "[" + string.Join(",", at.Dimensions.Select(d => d.ToString())) + "]");
            case ByReferenceType br: return Type(br.ElementType) + "&";
            case PointerType pt: return Type(pt.ElementType) + "*";
            case PinnedType pn: return Type(pn.ElementType) + " pinned";
            case SentinelType st: return Type(st.ElementType) + " sentinel";
            case RequiredModifierType rm: return Type(rm.ElementType) + " modreq(" + Type(rm.ModifierType) + ")";
            case OptionalModifierType om: return Type(om.ElementType) + " modopt(" + Type(om.ModifierType) + ")";
            case GenericInstanceType git: return Type(git.ElementType) + "<" + string.Join(",", git.GenericArguments.Select(Type)) + ">";
            case FunctionPointerType fp:
                return "method " + fp.CallingConvention + " " + Type(fp.ReturnType) + " *(" + string.Join(",", fp.Parameters.Select(p => Type(p.ParameterType))) + ")";
        }
        var own = Own(t);
        if (own != null) return TypeFull(own);
        return (scoped ? "[" + ScopeName(t.Scope) + "]" : "") + t.FullName;
    }

    static string ScopeName(IMetadataScope s) => s switch
    {
        null => "?",
        AssemblyNameReference a => a.Name,
        ModuleDefinition m => m.Assembly != null ? m.Assembly.Name.Name : m.Name,
        ModuleReference r => "module " + r.Name,
        _ => s.Name,
    };

    public string TypeFull(TypeDefinition d)
    {
        string shortName = masked && !Side.IsPid(d) ? Gen.Mask(d.Name) : side.TypeShortName(d);
        if (d.DeclaringType != null) return TypeFull(d.DeclaringType) + "/" + shortName;
        return string.IsNullOrEmpty(d.Namespace) ? shortName : d.Namespace + "." + shortName;
    }

    public string MethodName(MethodReference m)
    {
        var def = OwnMethod(m);
        if (def != null) return masked ? Gen.Mask(def.Name) : side.MethodShortName(def);
        return m.Name;
    }

    public string FieldName(FieldReference f)
    {
        var def = OwnField(f);
        if (def != null) return masked && !Side.IsPid(def.DeclaringType) ? Gen.Mask(def.Name) : side.FieldShortName(def);
        return f.Name;
    }

    // Full method reference: "[instance ]Ret Decl::Name<arity>(P1,P2)". Generic instantiations append
    // "<A1,A2>" after the element method.
    public string Method(MethodReference m)
    {
        if (m is GenericInstanceMethod gim)
            return Method(gim.ElementMethod) + "<" + string.Join(",", gim.GenericArguments.Select(Type)) + ">";
        var sb = new StringBuilder();
        if (scoped && m.HasThis) sb.Append("instance ");
        if (m.ExplicitThis) sb.Append("explicit ");
        if (m.CallingConvention != MethodCallingConvention.Default && m.CallingConvention != MethodCallingConvention.Generic)
            sb.Append(m.CallingConvention.ToString().ToLowerInvariant()).Append(' ');
        sb.Append(Type(m.ReturnType)).Append(' ').Append(Type(m.DeclaringType)).Append("::").Append(MethodName(m));
        if (m.HasGenericParameters) sb.Append('<').Append(m.GenericParameters.Count.ToString(Inv)).Append('>');
        sb.Append('(').Append(string.Join(",", m.Parameters.Select(p => Type(p.ParameterType)))).Append(')');
        return sb.ToString();
    }

    public string Field(FieldReference f) => Type(f.FieldType) + " " + Type(f.DeclaringType) + "::" + FieldName(f);

    public string CallSite(CallSite cs) =>
        "callsite " + cs.CallingConvention + (cs.HasThis ? " instance" : "") + (cs.ExplicitThis ? " explicit" : "") + " " + Type(cs.ReturnType)
        + "(" + string.Join(",", cs.Parameters.Select(p => Type(p.ParameterType))) + ")";

    public string Property(PropertyDefinition p) =>
        Type(p.PropertyType) + " " + TypeFull(p.DeclaringType) + "::" + p.Name + "(" + string.Join(",", p.Parameters.Select(x => Type(x.ParameterType))) + ")";

    public string Event(EventDefinition e) => Type(e.EventType) + " " + TypeFull(e.DeclaringType) + "::" + e.Name;

    // Custom attributes are decoded to constructor + arguments. A blob that cannot be decoded (an enum
    // argument whose assembly is not on --refs) is compared as raw bytes instead, never as "no args".
    public string Attr(CustomAttribute ca)
    {
        string ctor = Method(ca.Constructor);
        try
        {
            var parts = new List<string>();
            int n = ca.ConstructorArguments.Count;
            if (!ca.IsResolved || n != ca.Constructor.Parameters.Count) throw new InvalidOperationException("unresolved");
            foreach (var a in ca.ConstructorArguments) parts.Add(Arg(a));
            foreach (var f in ca.Fields) parts.Add("field " + f.Name + "=" + Arg(f.Argument));
            foreach (var p in ca.Properties) parts.Add("property " + p.Name + "=" + Arg(p.Argument));
            return "[" + ctor + "(" + string.Join(", ", parts) + ")]";
        }
        catch (Exception)
        {
            byte[] blob;
            try { blob = ca.GetBlob(); } catch { blob = Array.Empty<byte>(); }
            return "[" + ctor + " blob=" + Convert.ToHexString(blob) + "]";
        }
    }

    public string Security(SecurityDeclaration sd)
    {
        try
        {
            if (!sd.HasSecurityAttributes) throw new InvalidOperationException("unresolved");
            return "security " + sd.Action + " " + string.Join(" ", sd.SecurityAttributes.Select(a =>
                Type(a.AttributeType) + "(" + string.Join(", ", a.Fields.Select(f => "field " + f.Name + "=" + Arg(f.Argument))
                    .Concat(a.Properties.Select(p => "property " + p.Name + "=" + Arg(p.Argument)))) + ")"));
        }
        catch (Exception)
        {
            byte[] blob;
            try { blob = sd.GetBlob(); } catch { blob = Array.Empty<byte>(); }
            return "security " + sd.Action + " blob=" + Convert.ToHexString(blob);
        }
    }

    string Arg(CustomAttributeArgument a)
    {
        string value = a.Value switch
        {
            null => "null",
            CustomAttributeArgument inner => "boxed " + Arg(inner),
            CustomAttributeArgument[] arr => "{" + string.Join(", ", arr.Select(Arg)) + "}",
            TypeReference t => "typeof(" + Type(t) + ")",
            _ => Const(a.Value),
        };
        return Type(a.Type) + " " + value;
    }

    // Full marshalling descriptor (FieldMarshal blob), not only the native type.
    public string Marshal(MarshalInfo mi) => mi switch
    {
        FixedSysStringMarshalInfo s => "ByValTStr size=" + s.Size.ToString(Inv),
        FixedArrayMarshalInfo a => "ByValArray size=" + a.Size.ToString(Inv) + " element=" + a.ElementType,
        ArrayMarshalInfo a => "LPArray element=" + a.ElementType + " sizeparam=" + a.SizeParameterIndex.ToString(Inv)
            + " size=" + a.Size.ToString(Inv) + " multiplier=" + a.SizeParameterMultiplier.ToString(Inv),
        SafeArrayMarshalInfo s => "SafeArray element=" + s.ElementType,
        CustomMarshalInfo c => "Custom guid=" + c.Guid.ToString("D") + " unmanaged=" + Quote(c.UnmanagedType ?? "")
            + " managed=" + (c.ManagedType == null ? "null" : Type(c.ManagedType)) + " cookie=" + Quote(c.Cookie ?? ""),
        null => "none",
        _ => mi.NativeType.ToString(),
    };

    public static string Const(object v) => v switch
    {
        null => "null",
        string s => Quote(s),
        float x => "float32(" + x.ToString("R", Inv) + " 0x" + BitConverter.SingleToInt32Bits(x).ToString("X8", Inv) + ")",
        double x => "float64(" + x.ToString("R", Inv) + " 0x" + BitConverter.DoubleToInt64Bits(x).ToString("X16", Inv) + ")",
        bool b => b ? "bool(true)" : "bool(false)",
        char c => "char(" + ((int)c).ToString(Inv) + ")",
        byte[] bytes => "bytes(" + Convert.ToHexString(bytes) + ")",
        IFormattable f => v.GetType().Name + "(" + f.ToString(null, Inv) + ")",
        _ => v.GetType().Name + "(" + v + ")",
    };

    // JSON-style quoting; every control or non-ASCII character is escaped so invisible differences show.
    public static string Quote(string s)
    {
        var sb = new StringBuilder(s.Length + 2);
        sb.Append('"');
        foreach (char c in s)
        {
            switch (c)
            {
                case '"': sb.Append("\\\""); break;
                case '\\': sb.Append("\\\\"); break;
                case '\n': sb.Append("\\n"); break;
                case '\r': sb.Append("\\r"); break;
                case '\t': sb.Append("\\t"); break;
                default:
                    if (c < 0x20 || c >= 0x7f) sb.Append("\\u").Append(((int)c).ToString("x4", Inv));
                    else sb.Append(c);
                    break;
            }
        }
        sb.Append('"');
        return sb.ToString();
    }
}

static class Gen
{
    // Names the C# compiler gives to members it generates. The digits are ordinals (member index in
    // the containing type, lambda index in the method), which change when unrelated source moves.
    public static readonly Regex Lambda = new(@"^<(?<o>.*)>b__[0-9_]+$", RegexOptions.CultureInvariant);
    public static readonly Regex LocalFunction = new(@"^<(?<o>.*)>g__(?<l>[^|]+)\|[0-9_]+$", RegexOptions.CultureInvariant);
    public static readonly Regex StateMachine = new(@"^<(?<o>.*)>d__[0-9]+(?<a>`[0-9]+)?$", RegexOptions.CultureInvariant);
    public static readonly Regex Closure = new(@"^<>c__DisplayClass[0-9_]+(?<a>`[0-9]+)?$", RegexOptions.CultureInvariant);
    public static readonly Regex CacheClass = new(@"^<>c(__[0-9]+)?(?<a>`[0-9]+)?$", RegexOptions.CultureInvariant);
    public static readonly Regex AnonType = new(@"^<>f__AnonymousType[0-9]+(?<a>`[0-9]+)?$", RegexOptions.CultureInvariant);
    public static readonly Regex CacheField = new(@"^<>9__(?<n>[0-9_]+)$", RegexOptions.CultureInvariant);
    static readonly Regex Digits = new(@"(?<!`)[0-9]+", RegexOptions.CultureInvariant);

    // A compiler-generated name is renamed only when it carries an ordinal. Names without one are
    // deterministic and kept: "<Module>", "<PrivateImplementationDetails>" (its data fields are named by
    // content hash), "<>c", "<P>k__BackingField", fixed buffers "<x>e__FixedBuffer", and helper types an
    // IL injector named itself (for example "<ByzantineStartupHash.PrivateImplementationDetails>").
    public static bool IsGenerated(string name) =>
        name.Length > 0 && name[0] == '<' && Digits.IsMatch(name) && !name.EndsWith(">e__FixedBuffer", StringComparison.Ordinal);

    public static string Mask(string name) =>
        IsGenerated(name) || name.StartsWith("CS$<>", StringComparison.Ordinal) ? Digits.Replace(name, "#") : name;

    // Sort key that orders "b__2" before "b__10" (approximates source order inside one owner).
    public static string Natural(string name) => Regex.Replace(name, "[0-9]+", m => m.Value.PadLeft(10, '0'));

    public static string Arity(string name)
    {
        int i = name.LastIndexOf('`');
        return i < 0 ? "" : name.Substring(i);
    }
}
