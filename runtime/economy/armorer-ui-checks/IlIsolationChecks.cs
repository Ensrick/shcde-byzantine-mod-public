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

// Stage B2b JIT isolation, checked in the built plugin IL: only the shared-path types may name an
// APIShared type (in a base type, interface, field, signature, local or IL operand). Every other type
// may reach the shared path only through MediumSharedBoot methods whose signatures are APIShared-free,
// so a private process on APIShared 0.73.4 (or none) never JITs or loads an APIShared type.
internal static class IlIsolationChecks
{
    private static readonly string[] SharedTypes = { "MediumSharedStore", "ApiSharedMediumStorage", "IMediumStorageApi", "MediumSharedBoot" };
    private static int checks;
    private static void Check(bool value, string name) { if (!value) throw new Exception(name); checks++; }

    internal static void Run(string dll)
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
        Check(violations.Count == 0, "APIShared reached outside the shared path: " + string.Join("; ", violations.Take(12)));
        Check(sharedMentions > 20, "scanner sees the shared path's APIShared references (" + sharedMentions + ")");
        Check(bootCalls >= 2, "private path reaches the shared path only through MediumSharedBoot (" + bootCalls + " calls)");
        Check(scan.ApiSharedReferences >= 1, "plugin references APIShared");
        Console.WriteLine($"Medium JIT isolation checks passed: {checks}. {privateTypes} types name no APIShared type; " +
            $"{sharedMentions} APIShared references confined to {string.Join("/", SharedTypes)}; {bootCalls} boot calls ({Path.GetFileName(dll)}).");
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
