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

// Stage B2b isolation, checked in the built IL. ByzantineArmorerUI.dll must not reference APIShared at all
// (no assembly reference, no shared-path type; the scanner below also checks every base type, interface,
// field, signature, local and IL operand), so AbiCheck and the in-game ABI guard pass on APIShared 0.73.4
// or none. The satellite ByzantineArmorerUI.SharedStorage.dll holds exactly the shared-path types and its
// two reflection entry points (MediumSharedBoot.WhenReady/Start) name no APIShared type.
internal static class IlIsolationChecks
{
    private static readonly string[] SharedTypes = { "MediumSharedStore", "ApiSharedMediumStorage", "IMediumStorageApi", "MediumSharedBoot" };
    private static int checks;
    private static void Check(bool value, string name) { if (!value) throw new Exception(name); checks++; }

    internal static void Run(string dll, string satellite)
    {
        MainAssembly(dll);
        if (satellite != null) Satellite(satellite);
        Console.WriteLine($"Medium assembly isolation checks passed: {checks}. {Path.GetFileName(dll)} references no APIShared assembly" +
            (satellite != null ? $"; {Path.GetFileName(satellite)} holds {string.Join("/", SharedTypes)} behind APIShared-free entry points." : "; satellite not checked."));
    }

    private static void MainAssembly(string dll)
    {
        using var stream = File.OpenRead(dll);
        using var pe = new PEReader(stream);
        MetadataReader md = pe.GetMetadataReader();
        var scan = new Scanner(md);
        var violations = new List<string>();
        int sharedMentions = 0, privateTypes = 0, bootCalls = 0;
        foreach (TypeDefinitionHandle handle in md.TypeDefinitions)
        {
            TypeDefinition type = md.GetTypeDefinition(handle);
            string name = scan.TypeName(handle);
            bool shared = scan.IsSharedDef(handle);
            int mentions = 0;
            void Note(string where) { if (shared) mentions++; else violations.Add(name + where); }
            if (!type.BaseType.IsNil && scan.Mentions(type.BaseType)) Note(" base");
            foreach (InterfaceImplementationHandle i in type.GetInterfaceImplementations())
                if (scan.Mentions(md.GetInterfaceImplementation(i).Interface)) Note(" interface");
            foreach (FieldDefinitionHandle f in type.GetFields())
                if (scan.SignatureMentions(md.GetFieldDefinition(f).Signature, true)) Note("." + md.GetString(md.GetFieldDefinition(f).Name) + " field");
            foreach (MethodDefinitionHandle m in type.GetMethods())
            {
                MethodDefinition method = md.GetMethodDefinition(m);
                string where = "." + md.GetString(method.Name);
                if (scan.SignatureMentions(method.Signature, false)) Note(where + " signature");
                if (method.RelativeVirtualAddress == 0) continue;
                MethodBodyBlock body = pe.GetMethodBody(method.RelativeVirtualAddress);
                if (!body.LocalSignature.IsNil && scan.SignatureMentions(md.GetStandaloneSignature(body.LocalSignature).Signature, false)) Note(where + " locals");
                foreach (EntityHandle token in Tokens(body.GetILReader()))
                {
                    if (scan.Mentions(token)) Note(where + " IL " + scan.Describe(token));
                    else if (!shared && scan.IsBootCall(token)) bootCalls++;
                }
            }
            if (shared) sharedMentions += mentions; else privateTypes++;
        }
        Check(violations.Count == 0, "APIShared reached from the main assembly: " + string.Join("; ", violations.Take(12)));
        Check(scan.ApiSharedReferences == 0, "the main assembly has no APIShared assembly reference");
        Check(sharedMentions == 0 && bootCalls == 0, "no shared-path type or direct boot call is compiled into the main assembly");
        Check(privateTypes > 40 && md.TypeDefinitions.Any(t => md.GetString(md.GetTypeDefinition(t).Name) == "SharedStorageAssembly"),
            "the main assembly carries the reflection loader");
    }

    private static void Satellite(string dll)
    {
        using var stream = File.OpenRead(dll);
        using var pe = new PEReader(stream);
        MetadataReader md = pe.GetMetadataReader();
        var scan = new Scanner(md);
        var references = md.AssemblyReferences.Select(a => md.GetString(md.GetAssemblyReference(a).Name)).ToList();
        Check(references.Contains("APIShared") && references.Contains("ByzantineArmorerUI"), "the satellite binds APIShared and the main assembly");
        var top = md.TypeDefinitions.Select(md.GetTypeDefinition).Where(t => t.GetDeclaringType().IsNil && md.GetString(t.Namespace) == "ByzantineArmorerUI")
            .Select(t => md.GetString(t.Name)).OrderBy(n => n).ToArray();
        Check(top.SequenceEqual(SharedTypes.OrderBy(n => n)), "the satellite holds exactly the shared-path types: " + string.Join(",", top));
        TypeDefinition boot = md.TypeDefinitions.Select(md.GetTypeDefinition).Single(t => md.GetString(t.Name) == "MediumSharedBoot");
        var entries = boot.GetMethods().Select(md.GetMethodDefinition).Where(m => md.GetString(m.Name) == "WhenReady" || md.GetString(m.Name) == "Start").ToList();
        Check(entries.Count == 2 && entries.All(m => !scan.SignatureMentions(m.Signature, false)), "the reflection entry points name no APIShared type");
    }

    private static readonly Dictionary<short, OperandType> Operands = typeof(OpCodes).GetFields(BindingFlags.Public | BindingFlags.Static)
        .Select(f => (OpCode)f.GetValue(null)).GroupBy(o => o.Value).ToDictionary(g => g.Key, g => g.First().OperandType);

    private static IEnumerable<EntityHandle> Tokens(BlobReader il)
    {
        var tokens = new List<EntityHandle>();
        while (il.RemainingBytes > 0)
        {
            short code = il.ReadByte();
            if (code == 0xFE) code = unchecked((short)(0xFE00 | il.ReadByte()));
            switch (Operands[code])
            {
                case OperandType.InlineNone: break;
                case OperandType.ShortInlineBrTarget: case OperandType.ShortInlineI: case OperandType.ShortInlineVar: il.ReadByte(); break;
                case OperandType.InlineVar: il.ReadInt16(); break;
                case OperandType.InlineI8: case OperandType.InlineR: il.ReadInt64(); break;
                case OperandType.ShortInlineR: case OperandType.InlineI: case OperandType.InlineBrTarget: case OperandType.InlineString: il.ReadInt32(); break;
                case OperandType.InlineSwitch: { int n = il.ReadInt32(); for (int i = 0; i < n; i++) il.ReadInt32(); break; }
                default: tokens.Add(MetadataTokens.EntityHandle(il.ReadInt32())); break; // Field/Method/Type/Tok/Sig
            }
        }
        return tokens;
    }

    private sealed class Scanner : ISignatureTypeProvider<bool, object>
    {
        private readonly MetadataReader md;
        private readonly HashSet<AssemblyReferenceHandle> foreign = new HashSet<AssemblyReferenceHandle>();
        internal int ApiSharedReferences => foreign.Count;
        internal Scanner(MetadataReader reader)
        {
            md = reader;
            foreach (AssemblyReferenceHandle a in md.AssemblyReferences)
                if (md.GetString(md.GetAssemblyReference(a).Name).StartsWith("APIShared", StringComparison.Ordinal)) foreign.Add(a);
        }
        internal string TypeName(TypeDefinitionHandle h)
        {
            TypeDefinition t = md.GetTypeDefinition(h);
            TypeDefinitionHandle outer = t.GetDeclaringType();
            return (outer.IsNil ? md.GetString(t.Namespace) + "." : TypeName(outer) + "/") + md.GetString(t.Name);
        }
        internal bool IsSharedDef(TypeDefinitionHandle h)
        {
            for (TypeDefinitionHandle cur = h; !cur.IsNil; cur = md.GetTypeDefinition(cur).GetDeclaringType())
            {
                TypeDefinition t = md.GetTypeDefinition(cur);
                if (t.GetDeclaringType().IsNil && md.GetString(t.Namespace) == "ByzantineArmorerUI" && SharedTypes.Contains(md.GetString(t.Name))) return true;
            }
            return false;
        }
        private bool IsBootDef(TypeDefinitionHandle h) => md.GetString(md.GetTypeDefinition(h).Name) == "MediumSharedBoot";
        private bool ForeignRef(TypeReferenceHandle h)
        {
            EntityHandle scope = md.GetTypeReference(h).ResolutionScope;
            if (scope.Kind == HandleKind.TypeReference) return ForeignRef((TypeReferenceHandle)scope);
            return scope.Kind == HandleKind.AssemblyReference && foreign.Contains((AssemblyReferenceHandle)scope);
        }
        // Does this token load or name an APIShared type or a shared-path type of this assembly? A method
        // of MediumSharedBoot is allowed when its own signature is APIShared-free (the boot entry points).
        internal bool Mentions(EntityHandle h)
        {
            switch (h.Kind)
            {
                case HandleKind.TypeReference: return ForeignRef((TypeReferenceHandle)h);
                case HandleKind.TypeDefinition: return IsSharedDef((TypeDefinitionHandle)h) && !IsBootDef((TypeDefinitionHandle)h);
                case HandleKind.TypeSpecification: return SpecMentions(md.GetTypeSpecification((TypeSpecificationHandle)h).Signature);
                case HandleKind.FieldDefinition:
                {
                    FieldDefinition f = md.GetFieldDefinition((FieldDefinitionHandle)h);
                    return IsSharedDef(f.GetDeclaringType()) || SignatureMentions(f.Signature, true);
                }
                case HandleKind.MethodDefinition:
                {
                    MethodDefinition m = md.GetMethodDefinition((MethodDefinitionHandle)h);
                    TypeDefinitionHandle owner = m.GetDeclaringType();
                    return (IsSharedDef(owner) && !IsBootDef(owner)) || SignatureMentions(m.Signature, false);
                }
                case HandleKind.MemberReference:
                {
                    MemberReference r = md.GetMemberReference((MemberReferenceHandle)h);
                    return (r.Parent.Kind != HandleKind.ModuleReference && Mentions(r.Parent)) ||
                        SignatureMentions(r.Signature, r.GetKind() == MemberReferenceKind.Field);
                }
                case HandleKind.MethodSpecification:
                {
                    MethodSpecification s = md.GetMethodSpecification((MethodSpecificationHandle)h);
                    return Mentions(s.Method) || s.DecodeSignature(this, null).Any(x => x);
                }
                case HandleKind.StandaloneSignature: return SignatureMentions(md.GetStandaloneSignature((StandaloneSignatureHandle)h).Signature, false);
                default: return false;
            }
        }
        internal bool IsBootCall(EntityHandle h) =>
            h.Kind == HandleKind.MethodDefinition && IsBootDef(md.GetMethodDefinition((MethodDefinitionHandle)h).GetDeclaringType());
        internal string Describe(EntityHandle h) => h.Kind + " 0x" + MetadataTokens.GetToken(h).ToString("X8");
        private bool SpecMentions(BlobHandle blob)
        {
            BlobReader r = md.GetBlobReader(blob);
            return new SignatureDecoder<bool, object>(this, md, null).DecodeType(ref r);
        }
        internal bool SignatureMentions(BlobHandle blob, bool field)
        {
            var decoder = new SignatureDecoder<bool, object>(this, md, null);
            BlobReader r = md.GetBlobReader(blob);
            SignatureHeader header = r.ReadSignatureHeader();
            r.Offset = 0;
            switch (header.Kind)
            {
                case SignatureKind.Field: return decoder.DecodeFieldSignature(ref r);
                case SignatureKind.LocalVariables: return decoder.DecodeLocalSignature(ref r).Any(x => x);
                case SignatureKind.MethodSpecification: return decoder.DecodeMethodSpecificationSignature(ref r).Any(x => x);
                default:
                    MethodSignature<bool> m = decoder.DecodeMethodSignature(ref r);
                    return m.ReturnType || m.ParameterTypes.Any(x => x);
            }
        }
        public bool GetPrimitiveType(PrimitiveTypeCode typeCode) => false;
        public bool GetTypeFromDefinition(MetadataReader reader, TypeDefinitionHandle handle, byte rawTypeKind) => IsSharedDef(handle) && !IsBootDef(handle);
        public bool GetTypeFromReference(MetadataReader reader, TypeReferenceHandle handle, byte rawTypeKind) => ForeignRef(handle);
        public bool GetTypeFromSpecification(MetadataReader reader, object context, TypeSpecificationHandle handle, byte rawTypeKind) =>
            SpecMentions(reader.GetTypeSpecification(handle).Signature);
        public bool GetSZArrayType(bool elementType) => elementType;
        public bool GetArrayType(bool elementType, ArrayShape shape) => elementType;
        public bool GetByReferenceType(bool elementType) => elementType;
        public bool GetPointerType(bool elementType) => elementType;
        public bool GetPinnedType(bool elementType) => elementType;
        public bool GetGenericInstantiation(bool genericType, ImmutableArray<bool> typeArguments) => genericType || typeArguments.Any(x => x);
        public bool GetGenericMethodParameter(object context, int index) => false;
        public bool GetGenericTypeParameter(object context, int index) => false;
        public bool GetModifiedType(bool modifier, bool unmodifiedType, bool isRequired) => modifier || unmodifiedType;
        public bool GetFunctionPointerType(MethodSignature<bool> signature) => signature.ReturnType || signature.ParameterTypes.Any(x => x);
    }
}
