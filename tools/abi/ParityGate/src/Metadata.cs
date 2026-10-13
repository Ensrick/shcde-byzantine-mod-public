using System.Collections.Immutable;
using System.Reflection.Metadata;
using System.Reflection.Metadata.Ecma335;
using System.Reflection.PortableExecutable;
using System.Text;

namespace ParityGate;

// Raw signature encodings, read with System.Reflection.Metadata. Mono.Cecil shares one TypeReference
// object per TypeRef row and marks it a value type as soon as any signature encodes it as VALUETYPE,
// so a CLASS-encoded reference elsewhere (which cannot bind) is invisible through Cecil. Here every
// signature blob is decoded and, for each external type, the set of encodings used is recorded.
static class SigKinds
{
    public static SortedDictionary<string, string> Read(string path)
    {
        var kinds = new Dictionary<string, SortedSet<string>>(StringComparer.Ordinal);
        using var fs = File.OpenRead(path);
        using var pe = new PEReader(fs);
        var md = pe.GetMetadataReader();
        var p = new Provider(md, kinds);
        foreach (var h in md.MemberReferences)
        {
            var m = md.GetMemberReference(h);
            if (m.GetKind() == MemberReferenceKind.Method) m.DecodeMethodSignature(p, null);
            else m.DecodeFieldSignature(p, null);
        }
        foreach (var h in md.MethodDefinitions) md.GetMethodDefinition(h).DecodeSignature(p, null);
        foreach (var h in md.FieldDefinitions) md.GetFieldDefinition(h).DecodeSignature(p, null);
        foreach (var h in md.PropertyDefinitions) md.GetPropertyDefinition(h).DecodeSignature(p, null);
        for (int i = 1; i <= md.GetTableRowCount(TableIndex.TypeSpec); i++)
            md.GetTypeSpecification(MetadataTokens.TypeSpecificationHandle(i)).DecodeSignature(p, null);
        for (int i = 1; i <= md.GetTableRowCount(TableIndex.MethodSpec); i++)
            md.GetMethodSpecification(MetadataTokens.MethodSpecificationHandle(i)).DecodeSignature(p, null);
        for (int i = 1; i <= md.GetTableRowCount(TableIndex.StandAloneSig); i++)
        {
            var s = md.GetStandaloneSignature(MetadataTokens.StandaloneSignatureHandle(i));
            if (s.GetKind() == StandaloneSignatureKind.LocalVariables) s.DecodeLocalSignature(p, null);
            else s.DecodeMethodSignature(p, null);
        }
        var result = new SortedDictionary<string, string>(StringComparer.Ordinal);
        foreach (var (k, v) in kinds) result[k] = string.Join("+", v);
        return result;
    }

    sealed class Provider : ISignatureTypeProvider<string, object>
    {
        readonly MetadataReader md;
        readonly Dictionary<string, SortedSet<string>> kinds;

        public Provider(MetadataReader md, Dictionary<string, SortedSet<string>> kinds)
        {
            this.md = md;
            this.kinds = kinds;
        }

        string RefName(TypeReferenceHandle h)
        {
            var t = md.GetTypeReference(h);
            string name = (t.Namespace.IsNil ? "" : md.GetString(t.Namespace) + ".") + md.GetString(t.Name);
            var scope = t.ResolutionScope;
            switch (scope.Kind)
            {
                case HandleKind.TypeReference: return RefName((TypeReferenceHandle)scope) + "/" + md.GetString(t.Name);
                case HandleKind.AssemblyReference: return "[" + md.GetString(md.GetAssemblyReference((AssemblyReferenceHandle)scope).Name) + "]" + name;
                case HandleKind.ModuleReference: return "[module " + md.GetString(md.GetModuleReference((ModuleReferenceHandle)scope).Name) + "]" + name;
                default: return "[self]" + name;
            }
        }

        static string Kind(byte raw) => raw switch
        {
            (byte)SignatureTypeKind.ValueType => "valuetype",
            (byte)SignatureTypeKind.Class => "class",
            _ => "kind" + raw,
        };

        public string GetTypeFromReference(MetadataReader reader, TypeReferenceHandle handle, byte rawTypeKind)
        {
            string name = RefName(handle);
            if (!kinds.TryGetValue(name, out var set)) kinds[name] = set = new SortedSet<string>(StringComparer.Ordinal);
            set.Add(Kind(rawTypeKind));
            return name;
        }

        public string GetTypeFromDefinition(MetadataReader reader, TypeDefinitionHandle handle, byte rawTypeKind)
        {
            var t = reader.GetTypeDefinition(handle);
            return reader.GetString(t.Name);
        }

        public string GetTypeFromSpecification(MetadataReader reader, object genericContext, TypeSpecificationHandle handle, byte rawTypeKind) => "spec";
        public string GetPrimitiveType(PrimitiveTypeCode typeCode) => typeCode.ToString();
        public string GetSZArrayType(string elementType) => elementType + "[]";
        public string GetArrayType(string elementType, ArrayShape shape) => elementType + "[,]";
        public string GetByReferenceType(string elementType) => elementType + "&";
        public string GetPointerType(string elementType) => elementType + "*";
        public string GetPinnedType(string elementType) => elementType;
        public string GetGenericInstantiation(string genericType, ImmutableArray<string> typeArguments) => genericType + "<" + string.Join(",", typeArguments) + ">";
        public string GetGenericMethodParameter(object genericContext, int index) => "!!" + index;
        public string GetGenericTypeParameter(object genericContext, int index) => "!" + index;
        public string GetFunctionPointerType(MethodSignature<string> signature) => "fnptr";
        public string GetModifiedType(string modifier, string unmodifiedType, bool isRequired) => unmodifiedType;
    }
}

// Compiler identity of a build, from its portable PDB (embedded, or <name>.pdb next to the DLL):
// Roslyn records "compiler-version", "language-version" and the other compilation options there.
static class CompilerInfo
{
    static readonly Guid CompilationOptions = new("B5FEEC05-8CD0-4A83-96DA-466284BB4BD8");

    public static SortedDictionary<string, string> Read(string dllPath)
    {
        var result = new SortedDictionary<string, string>(StringComparer.Ordinal);
        try
        {
            using var fs = File.OpenRead(dllPath);
            using var pe = new PEReader(fs);
            MetadataReaderProvider provider = null;
            try
            {
                var embedded = pe.ReadDebugDirectory().FirstOrDefault(e => e.Type == DebugDirectoryEntryType.EmbeddedPortablePdb);
                if (embedded.DataSize > 0)
                {
                    provider = pe.ReadEmbeddedPortablePdbDebugDirectoryData(embedded);
                    result["pdb"] = "embedded";
                }
                else
                {
                    string side = Path.ChangeExtension(dllPath, ".pdb");
                    if (File.Exists(side))
                    {
                        var bytes = File.ReadAllBytes(side);
                        if (bytes.Length >= 4 && bytes[0] == (byte)'B' && bytes[1] == (byte)'S' && bytes[2] == (byte)'J' && bytes[3] == (byte)'B')
                        {
                            provider = MetadataReaderProvider.FromPortablePdbImage(ImmutableArray.Create(bytes));
                            result["pdb"] = side;
                        }
                        else result["pdb"] = side + " (not a portable PDB)";
                    }
                    else result["pdb"] = "none";
                }
                if (provider == null) return result;
                var pdb = provider.GetMetadataReader();
                foreach (var h in pdb.GetCustomDebugInformation(EntityHandle.ModuleDefinition))
                {
                    var cdi = pdb.GetCustomDebugInformation(h);
                    if (pdb.GetGuid(cdi.Kind) != CompilationOptions) continue;
                    var blob = pdb.GetBlobBytes(cdi.Value);
                    var parts = Encoding.UTF8.GetString(blob).Split('\0');
                    for (int i = 0; i + 1 < parts.Length; i += 2)
                        if (parts[i] is "compiler-version" or "language-version" or "language" or "runtime-version" or "optimization" or "define" or "source-file-count" or "portability-policy" or "checked" or "nullable" or "unsafe")
                            result[parts[i]] = parts[i + 1];
                }
            }
            finally { provider?.Dispose(); }
        }
        catch (Exception e) { result["error"] = e.GetType().Name + ": " + e.Message; }
        return result;
    }
}
