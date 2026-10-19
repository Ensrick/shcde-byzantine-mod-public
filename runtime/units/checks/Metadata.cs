using System;
using System.Collections.Generic;
using System.Collections.Immutable;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using System.Reflection.Metadata;
using System.Reflection.Metadata.Ecma335;
using System.Reflection.PortableExecutable;

/// <summary>
/// A metadata reader over one assembly file, with type lookup, readable signatures, enum constants
/// and a small IL walker. Adapted from ByzantinePreview's committed checks/Program.cs.
/// </summary>
internal sealed class Md : IDisposable
{
    private static readonly Dictionary<short, OpCode> opCodes = typeof(OpCodes)
        .GetFields(BindingFlags.Public | BindingFlags.Static)
        .Select(f => (OpCode)f.GetValue(null)).ToDictionary(o => o.Value);
    private readonly FileStream stream;
    private readonly PEReader pe;

    public Md(string path)
    {
        Path = path;
        stream = File.OpenRead(path);
        pe = new PEReader(stream);
        Reader = pe.GetMetadataReader();
    }

    public string Path { get; }
    public MetadataReader Reader { get; }

    public TypeDefinition FindType(string ns, string name)
    {
        if (TryFindType(ns, name, out TypeDefinition type)) return type;
        throw new InvalidOperationException($"{System.IO.Path.GetFileName(Path)}: type {ns}.{name} not found");
    }

    /// <summary>Finds ns.Name, or a nested "Outer/Inner" name.</summary>
    public bool TryFindType(string ns, string name, out TypeDefinition type)
    {
        foreach (TypeDefinitionHandle h in Reader.TypeDefinitions)
        {
            TypeDefinition candidate = Reader.GetTypeDefinition(h);
            if (FullName(candidate) == (ns.Length == 0 ? name : ns + "." + name))
            {
                type = candidate;
                return true;
            }
        }
        type = default;
        return false;
    }

    /// <summary>Follows [TypeForwardedTo] entries (UnityEngine.dll forwards to its modules).</summary>
    public bool TryFindTypeFollowingForwards(string ns, string name, Dictionary<string, Md> loaded,
        out Md owner, out TypeDefinition type)
    {
        owner = this;
        if (TryFindType(ns, name, out type)) return true;
        foreach (ExportedTypeHandle h in Reader.ExportedTypes)
        {
            ExportedType exported = Reader.GetExportedType(h);
            if (Reader.GetString(exported.Name) != name || Reader.GetString(exported.Namespace) != ns) continue;
            if (exported.Implementation.Kind != HandleKind.AssemblyReference) continue;
            string target = Reader.GetString(Reader.GetAssemblyReference((AssemblyReferenceHandle)exported.Implementation).Name);
            string file = System.IO.Path.Combine(System.IO.Path.GetDirectoryName(Path)!, target + ".dll");
            if (!loaded.TryGetValue(target, out Md next))
            {
                if (!File.Exists(file)) return false;
                next = new Md(file);
                loaded[target] = next;
            }
            return next.TryFindTypeFollowingForwards(ns, name, loaded, out owner, out type);
        }
        return false;
    }

    public string FullName(TypeDefinition type)
    {
        string name = Reader.GetString(type.Name);
        if (!type.GetDeclaringType().IsNil) return FullName(Reader.GetTypeDefinition(type.GetDeclaringType())) + "/" + name;
        string ns = Reader.GetString(type.Namespace);
        return ns.Length == 0 ? name : ns + "." + name;
    }

    /// <summary>Name to value of every constant field of an enum type.</summary>
    public Dictionary<string, long> EnumValues(string ns, string name)
    {
        var values = new Dictionary<string, long>(StringComparer.Ordinal);
        foreach (FieldDefinitionHandle h in FindType(ns, name).GetFields())
        {
            FieldDefinition field = Reader.GetFieldDefinition(h);
            ConstantHandle constant = field.GetDefaultValue();
            if (!constant.IsNil) values[Reader.GetString(field.Name)] = ConstantValue(constant);
        }
        return values;
    }

    public bool HasField(TypeDefinition type, string name, bool isStatic) =>
        type.GetFields().Select(h => Reader.GetFieldDefinition(h)).Any(f => Reader.GetString(f.Name) == name &&
            ((f.Attributes & FieldAttributes.Static) != 0) == isStatic);

    public string FieldSignature(FieldDefinition field) => field.DecodeSignature(new Names(this), null);

    public string Signature(MethodDefinition method)
    {
        MethodSignature<string> s = method.DecodeSignature(new Names(this), null);
        return $"{s.ReturnType}({string.Join(",", s.ParameterTypes)})";
    }

    public string ReferenceSignature(MemberReference member)
    {
        MethodSignature<string> s = member.DecodeMethodSignature(new Names(this), null);
        return $"{s.ReturnType}({string.Join(",", s.ParameterTypes)})";
    }

    public long ConstantValue(ConstantHandle handle)
    {
        Constant constant = Reader.GetConstant(handle);
        BlobReader blob = Reader.GetBlobReader(constant.Value);
        return constant.TypeCode switch
        {
            ConstantTypeCode.Byte => blob.ReadByte(),
            ConstantTypeCode.SByte => blob.ReadSByte(),
            ConstantTypeCode.Int16 => blob.ReadInt16(),
            ConstantTypeCode.UInt16 => blob.ReadUInt16(),
            ConstantTypeCode.Int32 => blob.ReadInt32(),
            ConstantTypeCode.UInt32 => blob.ReadUInt32(),
            ConstantTypeCode.Int64 => blob.ReadInt64(),
            _ => long.MinValue,
        };
    }

    /// <summary>
    /// Every call to a method named <paramref name="callee"/> inside the methods of one type, with the
    /// int and string constants pushed since the previous call, in order. Enough to read
    /// spriteLoader's addGMFile(maxSlot, "name", GM, ...) registrations straight from the game's IL.
    /// </summary>
    public List<List<object>> CallArguments(TypeDefinition type, string callee)
    {
        var calls = new List<List<object>>();
        // Coroutines and lambdas compile into nested types, so walk those too.
        foreach (TypeDefinitionHandle nested in type.GetNestedTypes())
            calls.AddRange(CallArguments(Reader.GetTypeDefinition(nested), callee));
        foreach (MethodDefinitionHandle mh in type.GetMethods())
        {
            MethodDefinition method = Reader.GetMethodDefinition(mh);
            if (method.RelativeVirtualAddress == 0) continue;
            byte[] il = pe.GetMethodBody(method.RelativeVirtualAddress).GetILBytes();
            var pushed = new List<object>();
            int at = 0;
            while (at < il.Length)
            {
                short value = il[at] == 0xFE ? (short)(0xFE00 | il[at + 1]) : il[at];
                at += il[at] == 0xFE ? 2 : 1;
                if (!opCodes.TryGetValue(value, out OpCode op)) throw new InvalidDataException($"unknown IL opcode 0x{value:X}");
                int operand = op.OperandType switch
                {
                    OperandType.InlineNone => 0,
                    OperandType.ShortInlineBrTarget or OperandType.ShortInlineI or OperandType.ShortInlineVar => 1,
                    OperandType.InlineVar => 2,
                    OperandType.InlineI8 or OperandType.InlineR => 8,
                    OperandType.InlineSwitch => 4 + 4 * BitConverter.ToInt32(il, at),
                    _ => 4,
                };
                if (op == OpCodes.Ldc_I4) pushed.Add(BitConverter.ToInt32(il, at));
                else if (op == OpCodes.Ldc_I4_S) pushed.Add((int)(sbyte)il[at]);
                else if (op.Value >= OpCodes.Ldc_I4_M1.Value && op.Value <= OpCodes.Ldc_I4_8.Value)
                    pushed.Add(op.Value - OpCodes.Ldc_I4_0.Value);
                else if (op == OpCodes.Ldstr)
                    pushed.Add(Reader.GetUserString(MetadataTokens.UserStringHandle(BitConverter.ToInt32(il, at) & 0xFFFFFF)));
                else if (op == OpCodes.Call || op == OpCodes.Callvirt)
                {
                    EntityHandle token = MetadataTokens.EntityHandle(BitConverter.ToInt32(il, at));
                    string name = token.Kind switch
                    {
                        HandleKind.MethodDefinition => Reader.GetString(Reader.GetMethodDefinition((MethodDefinitionHandle)token).Name),
                        HandleKind.MemberReference => Reader.GetString(Reader.GetMemberReference((MemberReferenceHandle)token).Name),
                        _ => "",
                    };
                    if (name == callee) calls.Add(pushed);
                    pushed = new List<object>();
                }
                at += operand;
            }
        }
        return calls;
    }

    public string DescribeAttribute(CustomAttribute attribute)
    {
        string type = attribute.Constructor.Kind switch
        {
            HandleKind.MemberReference => TypeName(Reader.GetMemberReference((MemberReferenceHandle)attribute.Constructor).Parent),
            HandleKind.MethodDefinition => FullName(Reader.GetTypeDefinition(Reader.GetMethodDefinition((MethodDefinitionHandle)attribute.Constructor).GetDeclaringType())),
            _ => "?",
        };
        try
        {
            CustomAttributeValue<string> value = attribute.DecodeValue(new Names(this));
            return $"{(type.EndsWith("Attribute", StringComparison.Ordinal) ? type[..^9] : type)}({string.Join("|", value.FixedArguments.Select(a => a.Value?.ToString()))})";
        }
        catch (Exception)
        {
            return type;
        }
    }

    private string TypeName(EntityHandle handle) => handle.Kind switch
    {
        HandleKind.TypeReference => TypeReferenceName((TypeReferenceHandle)handle),
        HandleKind.TypeDefinition => FullName(Reader.GetTypeDefinition((TypeDefinitionHandle)handle)),
        _ => "?",
    };

    internal string TypeReferenceName(TypeReferenceHandle handle)
    {
        TypeReference reference = Reader.GetTypeReference(handle);
        string name = Reader.GetString(reference.Name);
        if (reference.ResolutionScope.Kind == HandleKind.TypeReference)
            return TypeReferenceName((TypeReferenceHandle)reference.ResolutionScope) + "/" + name;
        string ns = Reader.GetString(reference.Namespace);
        return ns.Length == 0 ? name : ns + "." + name;
    }

    public void Dispose()
    {
        pe.Dispose();
        stream.Dispose();
    }

    /// <summary>Readable type names for signature and attribute decoding.</summary>
    private sealed class Names : ISignatureTypeProvider<string, object>, ICustomAttributeTypeProvider<string>
    {
        private readonly Md md;
        public Names(Md md) => this.md = md;

        public string GetPrimitiveType(PrimitiveTypeCode code) => code switch
        {
            PrimitiveTypeCode.Void => "void",
            PrimitiveTypeCode.Boolean => "bool",
            PrimitiveTypeCode.Int32 => "int",
            PrimitiveTypeCode.Int64 => "long",
            PrimitiveTypeCode.Single => "float",
            PrimitiveTypeCode.Double => "double",
            PrimitiveTypeCode.String => "string",
            PrimitiveTypeCode.Object => "object",
            _ => code.ToString(),
        };
        public string GetTypeFromDefinition(MetadataReader reader, TypeDefinitionHandle handle, byte rawTypeKind) =>
            md.FullName(reader.GetTypeDefinition(handle));
        public string GetTypeFromReference(MetadataReader reader, TypeReferenceHandle handle, byte rawTypeKind) =>
            md.TypeReferenceName(handle);
        public string GetTypeFromSpecification(MetadataReader reader, object context, TypeSpecificationHandle handle, byte rawTypeKind) =>
            reader.GetTypeSpecification(handle).DecodeSignature(this, context);
        public string GetSZArrayType(string element) => element + "[]";
        public string GetArrayType(string element, ArrayShape shape) => element + "[" + new string(',', shape.Rank - 1) + "]";
        public string GetByReferenceType(string element) => element + "&";
        public string GetPointerType(string element) => element + "*";
        public string GetPinnedType(string element) => element;
        public string GetModifiedType(string modifier, string unmodified, bool isRequired) => unmodified;
        public string GetGenericInstantiation(string generic, ImmutableArray<string> arguments) =>
            generic + "<" + string.Join(",", arguments) + ">";
        public string GetGenericTypeParameter(object context, int index) => "!" + index;
        public string GetGenericMethodParameter(object context, int index) => "!!" + index;
        public string GetFunctionPointerType(MethodSignature<string> signature) => "fnptr";
        public string GetSystemType() => "System.Type";
        public bool IsSystemType(string type) => type == "System.Type";
        public string GetTypeFromSerializedName(string name) => name;
        public PrimitiveTypeCode GetUnderlyingEnumType(string type) => PrimitiveTypeCode.Int32;
    }
}
