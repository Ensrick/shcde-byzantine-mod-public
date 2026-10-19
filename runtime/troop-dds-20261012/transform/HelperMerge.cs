using Mono.Cecil;
using Mono.Cecil.Cil;

internal sealed class HelperMerge : IDisposable
{
    private readonly ModuleDefinition target;
    private readonly ModuleDefinition source;
    private readonly Dictionary<TypeDefinition, TypeDefinition> types = new();
    private readonly Dictionary<TypeDefinition, TypeDefinition> copies = new();
    private readonly HashSet<TypeDefinition> reused = new();
    private readonly Dictionary<MethodDefinition, MethodDefinition> methods = new();
    private readonly Dictionary<FieldDefinition, FieldDefinition> fields = new();
    private readonly Dictionary<GenericParameter, GenericParameter> generics = new();
    private readonly Dictionary<string, TypeDefinition> original;
    private readonly (AssemblyNameReference Reference,Version Version,string Culture,byte[] PublicKeyToken,AssemblyAttributes Attributes)[] sourceReferences;
    public HelperMerge(ModuleDefinition target, ModuleDefinition source)
    {
        this.target=target;this.source=source;original=Program.Types(target.Types).ToDictionary(t=>t.FullName);
        sourceReferences=source.AssemblyReferences.Select(r=>(r,r.Version,r.Culture,r.PublicKeyToken.ToArray(),r.Attributes)).ToArray();
    }
    public void Dispose()
    {
        // Existing import normalization is temporary for the complete Apply,
        // including templates. The exact compiled source is reused by Verify
        // and refusal controls; never leave its AssemblyRef identity changed.
        Program.Require(source.AssemblyReferences.SequenceEqual(sourceReferences.Select(r=>r.Reference)),"Helper source reference inventory changed during merge");
        foreach(var saved in sourceReferences)
        {
            Program.Require(!target.AssemblyReferences.Any(r=>ReferenceEquals(r,saved.Reference)),"Imported target must not share mutable helper source references");
            saved.Reference.Version=saved.Version;saved.Reference.Culture=saved.Culture;saved.Reference.PublicKeyToken=saved.PublicKeyToken;saved.Reference.Attributes=saved.Attributes;
        }
    }

    public void Copy()
    {
        ValidateTimeCapability(source);
        ValidateArtGuard(source);
        var natives = Program.Types(source.Types).SelectMany(t => t.Methods).Where(m => m.HasPInvokeInfo).ToArray();
        if (natives.Length > 0) ValidateCrypto(source);
        Program.Require(source.ModuleReferences.All(r => r.Name == "bcrypt.dll"), "Only reviewed Windows crypto native imports permitted");
        foreach (var native in source.ModuleReferences)
            if (!target.ModuleReferences.Any(r => r.Name == native.Name)) target.ModuleReferences.Add(new ModuleReference(native.Name));
        foreach (var reference in source.AssemblyReferences.Where(r => r.Name != target.Assembly.Name.Name))
        {
            Program.Require(target.AssemblyReferences.Any(r => r.Name == reference.Name), "Helper introduces a managed dependency: " + reference.FullName);
            var identity = target.AssemblyReferences.SingleOrDefault(r => r.Name == reference.Name);
            Program.Require(identity != null, "Helper introduces dependency: " + reference.FullName);
            reference.Version = identity.Version; reference.Culture = identity.Culture; reference.PublicKeyToken = identity.PublicKeyToken; reference.Attributes = identity.Attributes;
        }
        foreach (var type in source.Types.Where(t => t.Name != "<Module>" && t.Namespace != "ByzantineTroopDdsTemplates"))
        {
            Program.Require(type.Namespace is "ByzantineStartupHash" or "ByzantineTroopDds" || type.Name == "<PrivateImplementationDetails>" || type.FullName is "Microsoft.CodeAnalysis.EmbeddedAttribute" or "System.Runtime.CompilerServices.RefSafetyRulesAttribute", "Unexpected compiled type: " + type.FullName);
            Declare(type, null);
        }
        foreach (var pair in copies)
        {
            var s = pair.Key; var c = pair.Value; c.BaseType = Type(s.BaseType);
            foreach (var f in s.Fields) { var copy = new FieldDefinition(f.Name, f.Attributes, Type(f.FieldType)) { Offset = f.Offset, InitialValue = f.InitialValue }; if (f.HasConstant) copy.Constant = f.Constant; Program.Require(!f.HasMarshalInfo, "Helper field marshal unsupported"); c.Fields.Add(copy); fields.Add(f, reused.Contains(s) ? original[c.FullName].Fields.Single(x => x.Name == f.Name) : copy); }
            foreach (var m in s.Methods)
            {
                Program.Require(!m.HasSecurityDeclarations, "Injected security declaration forbidden");
                var copy = new MethodDefinition(m.Name, m.Attributes, target.TypeSystem.Void) { ImplAttributes = m.ImplAttributes, CallingConvention = m.CallingConvention, HasThis = m.HasThis, ExplicitThis = m.ExplicitThis, SemanticsAttributes = m.SemanticsAttributes };
                c.Methods.Add(copy); methods.Add(m, reused.Contains(s) ? original[c.FullName].Methods.Single(x => x.Name == m.Name && x.Parameters.Select(p => p.ParameterType.FullName).SequenceEqual(m.Parameters.Select(p => p.ParameterType.FullName))) : copy); DeclareGenerics(m, copy); copy.ReturnType = Type(m.ReturnType);
                if (m.HasPInvokeInfo) {
                    var native = m.PInvokeInfo;
                    Program.Require(native.Module.Name == "bcrypt.dll" && (native.Attributes & PInvokeAttributes.CallConvMask) == PInvokeAttributes.CallConvWinapi && new[] { "BCryptOpenAlgorithmProvider", "BCryptGetProperty", "BCryptCreateHash", "BCryptHashData", "BCryptFinishHash", "BCryptDestroyHash", "BCryptCloseAlgorithmProvider" }.Contains(native.EntryPoint), "Unapproved native import: " + native.Module.Name + ":" + native.EntryPoint);
                    var library = target.ModuleReferences.Single(r => r.Name == "bcrypt.dll"); copy.PInvokeInfo = new PInvokeInfo(native.Attributes, native.EntryPoint, library);
                }
                foreach (var p in m.Parameters) copy.Parameters.Add(Parameter(p));
                copy.MethodReturnType.Attributes = m.MethodReturnType.Attributes; if (m.MethodReturnType.HasConstant) copy.MethodReturnType.Constant = m.MethodReturnType.Constant;
                Program.Require(!m.MethodReturnType.HasMarshalInfo, "Helper return marshal unsupported");
            }
        }
        foreach (var pair in copies)
        {
            var s = pair.Key; var c = pair.Value; Attributes(s.CustomAttributes, c.CustomAttributes); Constraints(s.GenericParameters);
            foreach (var i in s.Interfaces) { var copy = new InterfaceImplementation(Type(i.InterfaceType)); Attributes(i.CustomAttributes, copy.CustomAttributes); c.Interfaces.Add(copy); }
            foreach (var f in s.Fields) Attributes(f.CustomAttributes, c.Fields.Single(x => x.Name == f.Name).CustomAttributes);
            foreach (var p in s.Properties)
            {
                var copy = new PropertyDefinition(p.Name, p.Attributes, Type(p.PropertyType)) { GetMethod = p.GetMethod == null ? null : methods[p.GetMethod], SetMethod = p.SetMethod == null ? null : methods[p.SetMethod] };
                if (p.HasConstant) copy.Constant = p.Constant; foreach (var parameter in p.Parameters) copy.Parameters.Add(Parameter(parameter)); foreach (var m in p.OtherMethods) copy.OtherMethods.Add(methods[m]); Attributes(p.CustomAttributes, copy.CustomAttributes); c.Properties.Add(copy);
            }
            foreach (var e in s.Events)
            {
                var copy = new EventDefinition(e.Name, e.Attributes, Type(e.EventType)) { AddMethod = e.AddMethod == null ? null : methods[e.AddMethod], RemoveMethod = e.RemoveMethod == null ? null : methods[e.RemoveMethod], InvokeMethod = e.InvokeMethod == null ? null : methods[e.InvokeMethod] };
                foreach (var m in e.OtherMethods) copy.OtherMethods.Add(methods[m]); Attributes(e.CustomAttributes, copy.CustomAttributes); c.Events.Add(copy);
            }
        }
        foreach (var pair in copies.SelectMany(p => p.Key.Methods.Select(m => new KeyValuePair<MethodDefinition, MethodDefinition>(m, p.Value.Methods.Single(x => x.Name == m.Name && x.Parameters.Select(q => q.ParameterType.FullName).SequenceEqual(m.Parameters.Select(q => q.ParameterType.FullName)))))))
        {
            var s = pair.Key; var c = pair.Value; Attributes(s.CustomAttributes, c.CustomAttributes); Attributes(s.MethodReturnType.CustomAttributes, c.MethodReturnType.CustomAttributes); Constraints(s.GenericParameters);
            for (int i = 0; i < s.Parameters.Count; i++) Attributes(s.Parameters[i].CustomAttributes, c.Parameters[i].CustomAttributes);
            foreach (var o in s.Overrides) c.Overrides.Add(Method(o));
            if (!s.HasBody) continue;
            c.Body = new MethodBody(c) { InitLocals = s.Body.InitLocals, MaxStackSize = s.Body.MaxStackSize };
            var vars = new Dictionary<VariableDefinition, VariableDefinition>(); foreach (var v in s.Body.Variables) { var copy = new VariableDefinition(Type(v.VariableType)); c.Body.Variables.Add(copy); vars.Add(v, copy); }
            var instructions = s.Body.Instructions.ToDictionary(i => i, _ => Instruction.Create(OpCodes.Nop));
            foreach (var i in s.Body.Instructions) { var copy = instructions[i]; copy.OpCode = i.OpCode; copy.Operand = Operand(i.Operand, c, instructions, vars); c.Body.Instructions.Add(copy); }
            Instruction At(Instruction i) => i == null ? null : instructions[i];
            foreach (var e in s.Body.ExceptionHandlers) c.Body.ExceptionHandlers.Add(new ExceptionHandler(e.HandlerType) { CatchType = Type(e.CatchType), TryStart = At(e.TryStart), TryEnd = At(e.TryEnd), HandlerStart = At(e.HandlerStart), HandlerEnd = At(e.HandlerEnd), FilterStart = At(e.FilterStart) });
        }
        foreach (var s in reused)
        {
            var expected = copies[s]; var actual = types[s];
            Program.Require(Metadata.TypeSig(expected) == Metadata.TypeSig(actual), "Reused helper type metadata differs: " + actual.FullName);
            foreach (var m in expected.Methods)
            {
                var a = actual.Methods.Single(x => x.FullName == m.FullName);
                Program.Require(Metadata.MethodSig(m) == Metadata.MethodSig(a) && Metadata.Body(m) == Metadata.Body(a), "Reused helper source differs: " + a.FullName);
            }
        }
        // Injection must not grant access to original private members.
        foreach (var method in copies.Where(p => !reused.Contains(p.Key)).SelectMany(p => p.Value.Methods).Where(m => m.HasBody)) foreach (var instruction in method.Body.Instructions)
        {
            if (instruction.Operand is MethodReference mr && mr.DeclaringType.Scope == target && original.ContainsKey(mr.DeclaringType.FullName))
            {
                var actual = original[mr.DeclaringType.FullName].Methods.Single(m => m.FullName == mr.FullName);
                Program.Require(actual.IsPublic || actual.IsAssembly || actual.IsFamilyOrAssembly, "Illegal original private/protected method access: " + actual.FullName);
            }
            if (instruction.Operand is FieldReference fr && fr.DeclaringType.Scope == target && original.ContainsKey(fr.DeclaringType.FullName))
            {
                var actual = original[fr.DeclaringType.FullName].Fields.Single(f => f.FullName == fr.FullName);
                Program.Require(actual.IsPublic || actual.IsAssembly || actual.IsFamilyOrAssembly, "Illegal original private/protected field access: " + actual.FullName);
            }
        }
    }

    internal static void ValidateArtGuard(ModuleDefinition source)
    {
        var guard=Program.Types(source.Types).SingleOrDefault(t=>t.FullName=="ByzantineTroopDds.ArtScopeGuard");
        if(guard==null)return;
        // Exact scalar-only accounting exception. No arbitrary guard state,
        // initialization, retained resources, dependency or callable surface.
        Program.Require(guard.IsNotPublic&&guard.IsAbstract&&guard.IsSealed&&!guard.HasNestedTypes&&!guard.HasInterfaces&&!guard.HasEvents,"Compiled art guard type contract differs");
        Program.Require(guard.Fields.Count==2&&guard.Fields.Select(f=>f.Name).OrderBy(n=>n,StringComparer.Ordinal).SequenceEqual(new[]{"faults","unreported"})&&guard.Fields.All(f=>f.FieldType.FullName=="System.Int64"&&f.Attributes==(FieldAttributes.Private|FieldAttributes.Static)&&!f.HasConstant&&!f.HasMarshalInfo&&!f.HasCustomAttributes&&(f.InitialValue==null||f.InitialValue.Length==0)&&f.Offset==-1),"Only the two reviewed private static Int64 guard counters permitted");
        string[] publicSignatures={
            "ByzantineTroopDds.ArtOperation ByzantineTroopDds.ArtScopeGuard::Begin(System.String,System.String)",
            "ByzantineTroopDds.ArtOperation ByzantineTroopDds.ArtScopeGuard::BeginOriginalContext(System.String,System.String)",
            "System.Void ByzantineTroopDds.ArtScopeGuard::Complete(ByzantineTroopDds.ArtOperation,System.Int64,System.Int64)",
            "System.Void ByzantineTroopDds.ArtScopeGuard::Fail(ByzantineTroopDds.ArtOperation,System.Exception)",
            "System.Void ByzantineTroopDds.ArtScopeGuard::Dispose(ByzantineTroopDds.ArtOperation)",
            "System.Void ByzantineTroopDds.ArtScopeGuard::Summary(System.String)",
            "System.Void ByzantineTroopDds.ArtScopeGuard::BootstrapOwner(BepInEx.BaseUnityPlugin,System.Boolean)",
            "System.Void ByzantineTroopDds.ArtScopeGuard::Bootstrap(System.Boolean)",
            "System.Int64 ByzantineTroopDds.ArtScopeGuard::Bytes(System.Byte[])",
            "System.Int64 ByzantineTroopDds.ArtScopeGuard::StreamBytes(System.IO.Stream)",
            "System.Int64 ByzantineTroopDds.ArtScopeGuard::DiagnosticPayloadBytes(UnityEngine.Texture2D)",
            "System.Byte[] ByzantineTroopDds.ArtScopeGuard::ReadAll(System.String)",
            "System.Byte[] ByzantineTroopDds.ArtScopeGuard::ReadPrefix(System.String)",
            "System.String ByzantineTroopDds.ArtScopeGuard::HashStream(System.IO.Stream,System.String,System.Int64)",
            "System.Int64 ByzantineTroopDds.ArtScopeGuard::get_GuardFaults()",
            "System.Int64 ByzantineTroopDds.ArtScopeGuard::get_GuardUnreported()"
        };
        string[] privateSignatures={"System.Void ByzantineTroopDds.ArtScopeGuard::RecordFault(System.String,System.Exception)"};
        Program.Require(guard.Methods.Count==publicSignatures.Length+privateSignatures.Length&&publicSignatures.All(s=>guard.Methods.Count(m=>m.FullName==s&&m.IsPublic)==1)&&privateSignatures.All(s=>guard.Methods.Count(m=>m.FullName==s&&m.IsPrivate)==1),"Exact reviewed art guard methods/access differ");
        Program.Require(guard.Methods.All(m=>m.IsStatic&&m.HasBody&&!m.HasThis&&!m.ExplicitThis&&!m.HasGenericParameters&&!m.HasPInvokeInfo&&!m.HasSecurityDeclarations&&m.Name!=".cctor"),"Art guard may not initialize state or declare instance/native/generic methods");
        Program.Require(guard.Properties.Count==2&&guard.Properties.Select(p=>p.Name).OrderBy(n=>n,StringComparer.Ordinal).SequenceEqual(new[]{"GuardFaults","GuardUnreported"}),"Exact two scalar guard properties required");
        foreach(var property in guard.Properties)
        {
            var getter=guard.Methods.Single(m=>m.Name=="get_"+property.Name);
            Program.Require(property.PropertyType.FullName=="System.Int64"&&property.Attributes==PropertyAttributes.None&&!property.HasConstant&&!property.HasParameters&&!property.HasOtherMethods&&!property.HasCustomAttributes&&property.GetMethod==getter&&property.SetMethod==null&&getter.IsGetter,"Guard scalar properties must remain public static getter-only");
            var instructions=getter.Body.Instructions;
            Program.Require(instructions.Count==3&&instructions[0].OpCode==OpCodes.Ldsflda&&instructions[0].Operand==guard.Fields.Single(f=>f.Name==(property.Name=="GuardFaults"?"faults":"unreported"))&&instructions[1].OpCode==OpCodes.Call&&instructions[1].Operand is MethodReference read&&read.FullName=="System.Int64 System.Threading.Interlocked::Read(System.Int64&)"&&instructions[2].OpCode==OpCodes.Ret,"Guard scalar getter must only atomically read its declared counter");
        }
        // RecordFault is the terminal emitter: it may use only direct ArtEvidence
        // calls, never invoke itself or another guard wrapper recursively.
        var fault=guard.Methods.Single(m=>m.Name=="RecordFault");
        Program.Require(!fault.Body.Instructions.Any(i=>i.Operand is MethodReference m&&m.DeclaringType.FullName==guard.FullName),"Recursive/wrapped guard-fault reporting forbidden");
        var context=guard.Methods.Single(m=>m.Name=="BeginOriginalContext");
        var calls=context.Body.Instructions.Where(i=>i.Operand is MethodReference).ToArray();
        string[] expectedCalls={"System.Void ByzantineTroopDds.ArtEvidence::ObserveOriginalArtContext()","ByzantineTroopDds.ArtOperation ByzantineTroopDds.ArtEvidence::Begin(System.String,System.String)","System.Void ByzantineTroopDds.ArtScopeGuard::RecordFault(System.String,System.Exception)"};
        Program.Require(calls.Length==expectedCalls.Length&&calls.Select(i=>((MethodReference)i.Operand).FullName).SequenceEqual(expectedCalls)&&calls.All(i=>i.OpCode==OpCodes.Call),"Original-context guard must directly observe then Begin with the existing terminal fault path");
        Program.Require(context.Body.ExceptionHandlers.Count==1&&context.Body.ExceptionHandlers[0].HandlerType==ExceptionHandlerType.Catch&&context.Body.ExceptionHandlers[0].CatchType.FullName=="System.Exception","Original-context guard requires one bounded Exception catch");
        var handler=context.Body.ExceptionHandlers[0];var body=context.Body.Instructions;
        int At(Instruction i)=>i==null?body.Count:body.IndexOf(i);
        Program.Require(At(handler.TryStart)<=At(calls[0])&&At(calls[0])<At(calls[1])&&At(calls[1])<At(handler.TryEnd)&&At(handler.HandlerStart)<=At(calls[2])&&At(calls[2])<At(handler.HandlerEnd),"Original-context observation and fault handling must stay in their declared try/catch");
        Program.Require(context.Body.Variables.Count==2&&context.Body.Variables.Select(v=>v.VariableType.FullName).OrderBy(v=>v,StringComparer.Ordinal).SequenceEqual(new[]{"ByzantineTroopDds.ArtOperation","System.Exception"})&&body.Where(i=>i.OpCode==OpCodes.Ldstr).Select(i=>(string)i.Operand).SequenceEqual(new[]{"begin-original-context"})&&!body.Any(i=>i.Operand is FieldReference||i.OpCode==OpCodes.Newobj||i.OpCode==OpCodes.Jmp||i.OpCode==OpCodes.Callvirt),"Original-context guard cannot retain state, allocate, dispatch by stage or bypass its direct calls");
        Program.Require(!body.Any(i=>i.Operand is Instruction jump&&At(jump)<=At(i)),"Original-context guard cannot retry or loop");
        foreach(var method in guard.Methods.Where(m=>m!=context))
            Program.Require(!method.Body.Instructions.Any(i=>i.Operand is MethodReference m&&(m.FullName==expectedCalls[0]||m.DeclaringType.FullName is "ByzantineTroopDds.ArtTimeCapability" or "ByzantineTroopDds.RuntimeArtTimeMetadata")),"Generic/fault guard paths cannot observe or initialize time");
    }

    internal static void ValidateTimeCapability(ModuleDefinition source)
    {
        // Exact current 2.14.2 type fingerprints read independently from all five prepared helpers
        // Constructor-resolution successor readback: dds-followups-20261018-1/time/integration/TIME_SHAPE_READBACK.json.
        // The three other type shapes remain byte-exact; the reflected SE contracts are unchanged.
        // This names the sole private-field reflection exception; it never grants a generic bypass.
        var contracts=new Dictionary<string,string>(StringComparer.Ordinal){
            ["ByzantineTroopDds.IArtTimeMetadata"]="5528de3bcb31bfa54c1afb782bc4fa9e4757f68381738d3b50802f13355aa6c0",
            ["ByzantineTroopDds.ArtTimeCapability"]="320ee21b0dc61a1bb77dca163329234bc2ee1c79555aaefa7c218d3c0e694ecc",
            ["ByzantineTroopDds.ArtTimeCapability/<>c__DisplayClass4_0"]="59f2bd52ebe7c0a4eb3dbd8fe433e9d42877a7a4a6cd774719fdfe69a998847a",
            ["ByzantineTroopDds.RuntimeArtTimeMetadata"]="902dd0f28906cc620091afe0b0bb7610b225ad22f2e4f8e1daa935acc2a9a863",
        };
        var types=Program.Types(source.Types).Where(t=>t.FullName.StartsWith("ByzantineTroopDds.IArtTimeMetadata",StringComparison.Ordinal)||t.FullName.StartsWith("ByzantineTroopDds.ArtTimeCapability",StringComparison.Ordinal)||t.FullName.StartsWith("ByzantineTroopDds.RuntimeArtTimeMetadata",StringComparison.Ordinal)).ToArray();
        Program.Require(types.Length==contracts.Count&&types.All(t=>contracts.ContainsKey(t.FullName)),"Exact four named time capability types required");
        string Hash(string value)=>Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(value))).ToLowerInvariant();
        foreach(var type in types)
        {
            string shape=Metadata.TypeSig(type)+"\n"+string.Join("\n",type.Methods.Select(m=>Metadata.MethodSig(m)+"\n"+Metadata.Body(m)));
            Program.Require(Hash(shape)==contracts[type.FullName],"Reviewed time type metadata/IL contract differs: "+type.FullName);
        }
        foreach(var method in Program.Types(source.Types).SelectMany(t=>t.Methods).Where(m=>m.HasBody))
            foreach(var instruction in method.Body.Instructions.Where(i=>i.Operand is MethodReference))
            {
                var call=(MethodReference)instruction.Operand;
                Program.Require(!(call.DeclaringType.Namespace=="System.Reflection"&&call.Name=="Invoke"),"Reflection invocation is never permitted in art helpers");
                if((call.DeclaringType.FullName=="System.Type"&&call.Name=="GetField")||(call.DeclaringType.FullName=="System.Reflection.FieldInfo"&&call.Name=="GetValue"))
                    Program.Require(method.DeclaringType.FullName=="ByzantineTroopDds.RuntimeArtTimeMetadata","Private reflection is limited to the exact reviewed RuntimeArtTimeMetadata type");
                Program.Require(call.DeclaringType.FullName!="SHCDESE.API.GameTimeManagerAPI"||call.Name!="get_Instance","Art helpers must not call the creating time Instance getter");
            }
    }

    public void ReplaceBody(MethodDefinition destination, string templateFullName)
    {
        var s = Program.Types(source.Types).SelectMany(t => t.Methods).Single(m => m.FullName == templateFullName);
        Program.Require(s.DeclaringType.Namespace == "ByzantineTroopDdsTemplates" && s.IsStatic && s.HasBody && !s.HasGenericParameters, "Only pinned static body templates permitted");
        var expectedParameters = (destination.HasThis ? new[] { destination.DeclaringType.FullName } : Array.Empty<string>()).Concat(destination.Parameters.Select(p => p.ParameterType.FullName));
        Program.Require(s.ReturnType.FullName == destination.ReturnType.FullName && s.Parameters.Select(p => p.ParameterType.FullName).SequenceEqual(expectedParameters), "Body template signature differs: " + destination.FullName);
        destination.Body = new MethodBody(destination) { InitLocals = s.Body.InitLocals, MaxStackSize = s.Body.MaxStackSize };
        var vars = new Dictionary<VariableDefinition, VariableDefinition>();
        foreach (var v in s.Body.Variables) { var copy = new VariableDefinition(Type(v.VariableType)); destination.Body.Variables.Add(copy); vars.Add(v, copy); }
        var instructions = s.Body.Instructions.ToDictionary(i => i, _ => Instruction.Create(OpCodes.Nop));
        foreach (var i in s.Body.Instructions)
        {
            var copy = instructions[i]; copy.OpCode = i.OpCode;
            copy.Operand = i.Operand is ParameterDefinition p ? destination.HasThis && p.Index == 0 ? destination.Body.ThisParameter : destination.Parameters[p.Index - (destination.HasThis ? 1 : 0)] : Operand(i.Operand, destination, instructions, vars);
            destination.Body.Instructions.Add(copy);
        }
        Instruction At(Instruction i) => i == null ? null : instructions[i];
        foreach (var e in s.Body.ExceptionHandlers) destination.Body.ExceptionHandlers.Add(new ExceptionHandler(e.HandlerType) { CatchType = Type(e.CatchType), TryStart = At(e.TryStart), TryEnd = At(e.TryEnd), HandlerStart = At(e.HandlerStart), HandlerEnd = At(e.HandlerEnd), FilterStart = At(e.FilterStart) });
    }

    private static void ValidateCrypto(ModuleDefinition module)
    {
        var contracts = new[] {
            new NativeContract("BCryptOpenAlgorithmProvider", "System.IntPtr&,System.String,System.String,System.UInt32", "Out,None,None,None", true),
            new NativeContract("BCryptGetProperty", "System.IntPtr,System.String,System.UInt32&,System.UInt32,System.UInt32&,System.UInt32", "None,None,Out,None,Out,None", true),
            new NativeContract("BCryptCreateHash", "System.IntPtr,System.IntPtr&,System.IntPtr,System.UInt32,System.IntPtr,System.UInt32,System.UInt32", "None,Out,None,None,None,None,None", false),
            new NativeContract("BCryptHashData", "System.IntPtr,System.IntPtr,System.UInt32,System.UInt32", "None,None,None,None", false),
            new NativeContract("BCryptFinishHash", "System.IntPtr,System.Byte[],System.UInt32,System.UInt32", "None,Out,None,None", false),
            new NativeContract("BCryptDestroyHash", "System.IntPtr", "None", false),
            new NativeContract("BCryptCloseAlgorithmProvider", "System.IntPtr,System.UInt32", "None,None", false)
        };
        var natives = Program.Types(module.Types).SelectMany(t => t.Methods).Where(m => m.HasPInvokeInfo).ToArray();
        Program.Require(natives.Length == contracts.Length, "Exact seven Windows crypto imports required");
        foreach (var contract in contracts)
        {
            var m = natives.Single(n => n.Name == contract.Name); var native = m.PInvokeInfo;
            Program.Require(m.DeclaringType.FullName == "ByzantineStartupHash.WindowsCng" && m.ReturnType.FullName == "System.Int32" && string.Join(",", m.Parameters.Select(p => p.ParameterType.FullName)) == contract.Parameters, "Windows crypto signature differs: " + contract.Name);
            Program.Require(m.Attributes == (MethodAttributes.Private | MethodAttributes.Static | MethodAttributes.HideBySig | MethodAttributes.PInvokeImpl) && m.ImplAttributes == MethodImplAttributes.PreserveSig && m.CallingConvention == MethodCallingConvention.Default && !m.HasThis && !m.ExplicitThis && !m.HasBody, "Windows crypto method flags differ: " + contract.Name);
            var expectedFlags = PInvokeAttributes.CallConvWinapi | (contract.Unicode ? PInvokeAttributes.CharSetUnicode : PInvokeAttributes.CharSetNotSpec);
            Program.Require(native.Module.Name == "bcrypt.dll" && native.EntryPoint == contract.Name && native.Attributes == expectedFlags, "Windows crypto import flags differ: " + contract.Name);
            Program.Require(string.Join(",", m.Parameters.Select(p => p.Attributes.ToString())) == contract.ParameterAttributes && m.Parameters.All(p => !p.HasMarshalInfo && !p.HasConstant && !p.HasCustomAttributes) && m.MethodReturnType.Attributes == ParameterAttributes.None && !m.MethodReturnType.HasMarshalInfo && !m.MethodReturnType.HasConstant && !m.MethodReturnType.HasCustomAttributes, "Windows crypto marshaling contract differs: " + contract.Name);
        }
    }
    private sealed record NativeContract(string Name, string Parameters, string ParameterAttributes, bool Unicode);

    private void Declare(TypeDefinition s, TypeDefinition parent)
    {
        Program.Require(!s.HasSecurityDeclarations, "Injected security declaration forbidden");
        string ns = s.FullName is "Microsoft.CodeAnalysis.EmbeddedAttribute" or "System.Runtime.CompilerServices.RefSafetyRulesAttribute" ? "ByzantineStartupHash.CompilerMetadata" : s.Namespace;
        var c = new TypeDefinition(ns, s.Name == "<PrivateImplementationDetails>" ? "<ByzantineStartupHash.PrivateImplementationDetails>" : s.Name, s.Attributes) { PackingSize = s.PackingSize, ClassSize = s.ClassSize };
        // Attach nested expected copies to their expected parent before collision lookup;
        // their Cecil FullName otherwise omits the declaring type.
        if(parent!=null)parent.NestedTypes.Add(c);
        if (original.TryGetValue(c.FullName, out var existing))
        {
            Program.Require(c.FullName.StartsWith("ByzantineStartupHash.", StringComparison.Ordinal) || c.FullName.StartsWith("<ByzantineStartupHash.PrivateImplementationDetails>", StringComparison.Ordinal), "DDS helper type collision: " + c.FullName);
            // The pinned Preview/Units originals expose these two reviewed crypto types.
            // Preserve that existing visibility in the expected clone; final full metadata/IL equality remains mandatory.
            if (s.FullName is "ByzantineStartupHash.FastHash" or "ByzantineStartupHash.WindowsSha256" && s.IsNotPublic && existing.IsPublic)
                c.Attributes = (c.Attributes & ~TypeAttributes.VisibilityMask) | TypeAttributes.Public;
            types.Add(s, existing); copies.Add(s, c); reused.Add(s);
        }
        else
        {
            if (parent == null) target.Types.Add(c);
            types.Add(s, c); copies.Add(s, c);
        }
        DeclareGenerics(s, c);
        foreach (var nested in s.NestedTypes) Declare(nested, c);
    }
    private void DeclareGenerics(IGenericParameterProvider s, IGenericParameterProvider c) { foreach (var p in s.GenericParameters) { var copy = new GenericParameter(p.Name, c) { Attributes = p.Attributes }; c.GenericParameters.Add(copy); generics.Add(p, copy); } }
    private void Constraints(IEnumerable<GenericParameter> ps) { foreach (var p in ps) { var c = generics[p]; Attributes(p.CustomAttributes, c.CustomAttributes); foreach (var v in p.Constraints) { var copy = new GenericParameterConstraint(Type(v.ConstraintType)); Attributes(v.CustomAttributes, copy.CustomAttributes); c.Constraints.Add(copy); } } }
    private ParameterDefinition Parameter(ParameterDefinition p) { Program.Require(!p.HasMarshalInfo, "Helper parameter marshal unsupported"); var copy = new ParameterDefinition(p.Name, p.Attributes, Type(p.ParameterType)); if (p.HasConstant) copy.Constant = p.Constant; return copy; }
    private bool Own(TypeReference t) => t.Scope == source || t.Scope.Name == source.Assembly.Name.Name || t.Scope.Name == source.Name;
    private bool Self(TypeReference t) => t.Scope.Name == target.Assembly.Name.Name || t.Scope.Name == target.Name;

    private TypeReference Type(TypeReference t)
    {
        if (t == null) return null;
        if (t is GenericParameter p)
        {
            if (generics.TryGetValue(p, out var copy)) return copy;
            if (p.Owner is TypeReference owner) return Type(owner).GenericParameters[p.Position];
            if (p.Owner is MethodReference method) return Method(method).GenericParameters[p.Position];
            throw new InvalidDataException("Unmapped generic parameter");
        }
        if (t is GenericInstanceType gi) { var copy = new GenericInstanceType(Type(gi.ElementType)); foreach (var a in gi.GenericArguments) copy.GenericArguments.Add(Type(a)); return copy; }
        if (t is ArrayType array) { var copy = new ArrayType(Type(array.ElementType), array.Rank); for (int i = 0; i < array.Dimensions.Count; i++) copy.Dimensions[i] = array.Dimensions[i]; return copy; }
        if (t is ByReferenceType by) return new ByReferenceType(Type(by.ElementType));
        if (t is PointerType ptr) return new PointerType(Type(ptr.ElementType));
        if (t is PinnedType pin) return new PinnedType(Type(pin.ElementType));
        if (t is SentinelType sentinel) return new SentinelType(Type(sentinel.ElementType));
        if (t is OptionalModifierType opt) return new OptionalModifierType(Type(opt.ModifierType), Type(opt.ElementType));
        if (t is RequiredModifierType req) return new RequiredModifierType(Type(req.ModifierType), Type(req.ElementType));
        if (t is FunctionPointerType fn) { var copy = new FunctionPointerType { HasThis = fn.HasThis, ExplicitThis = fn.ExplicitThis, CallingConvention = fn.CallingConvention, ReturnType = Type(fn.ReturnType) }; foreach (var p2 in fn.Parameters) copy.Parameters.Add(Parameter(p2)); return copy; }
        if (Own(t)) return types.Single(pair => pair.Key.FullName == t.FullName).Value;
        if (Self(t)) return original[t.FullName];
        return target.ImportReference(t);
    }
    private MethodReference Method(MethodReference m)
    {
        if (m is GenericInstanceMethod gi) { var copy = new GenericInstanceMethod(Method(gi.ElementMethod)); foreach (var a in gi.GenericArguments) copy.GenericArguments.Add(Type(a)); return copy; }
        if (m.DeclaringType is not TypeSpecification)
        {
            if (Own(m.DeclaringType)) return methods.Single(pair => pair.Key.FullName == m.FullName).Value;
            if (Self(m.DeclaringType)) return original[m.DeclaringType.FullName].Methods.Single(x => MethodShape(x) == MethodShape(m));
        }
        var reference = new MethodReference(m.Name, target.TypeSystem.Void, Type(m.DeclaringType)) { HasThis = m.HasThis, ExplicitThis = m.ExplicitThis, CallingConvention = m.CallingConvention };
        var temp = new List<GenericParameter>(); foreach (var p in m.GenericParameters) { if (generics.ContainsKey(p)) continue; var copy = new GenericParameter(p.Name, reference) { Attributes = p.Attributes }; reference.GenericParameters.Add(copy); generics.Add(p, copy); temp.Add(p); }
        reference.ReturnType = Type(m.ReturnType); foreach (var p in m.Parameters) reference.Parameters.Add(Parameter(p)); foreach (var p in temp) generics.Remove(p); return reference;
    }
    private static string TypeShape(TypeReference t)=>t switch
    {
        GenericParameter p=>(p.Type==GenericParameterType.Method?"!!":"!")+p.Position,
        GenericInstanceType g=>g.ElementType.FullName+"<"+string.Join(",",g.GenericArguments.Select(TypeShape))+">",
        ByReferenceType b=>TypeShape(b.ElementType)+"&",
        ArrayType a=>TypeShape(a.ElementType)+"["+new string(',',a.Rank-1)+"]",
        _=>t.FullName
    };
    private static string MethodShape(MethodReference m)=>m.Name+":"+m.GenericParameters.Count+":"+m.HasThis+":"+m.ExplicitThis+":"+m.CallingConvention+":"+TypeShape(m.ReturnType)+":"+string.Join(",",m.Parameters.Select(p=>TypeShape(p.ParameterType)));
    private FieldReference Field(FieldReference f)
    {
        if (f.DeclaringType is not TypeSpecification)
        {
            if (Own(f.DeclaringType)) return fields.Single(pair => pair.Key.FullName == f.FullName).Value;
            if (Self(f.DeclaringType)) return original[f.DeclaringType.FullName].Fields.Single(x => x.FullName == f.FullName);
        }
        return new FieldReference(f.Name, Type(f.FieldType), Type(f.DeclaringType));
    }
    private CallSite Site(CallSite s) { var copy = new CallSite(Type(s.ReturnType)) { CallingConvention = s.CallingConvention, HasThis = s.HasThis, ExplicitThis = s.ExplicitThis }; foreach (var p in s.Parameters) copy.Parameters.Add(Parameter(p)); return copy; }
    private object Operand(object o, MethodDefinition m, Dictionary<Instruction, Instruction> ins, Dictionary<VariableDefinition, VariableDefinition> vars) => o switch { null => null, Instruction i => ins[i], Instruction[] a => a.Select(i => ins[i]).ToArray(), VariableDefinition v => vars[v], ParameterDefinition p => p.Index < 0 ? m.Body.ThisParameter : m.Parameters[p.Index], TypeReference t => Type(t), MethodReference method => Method(method), FieldReference f => Field(f), CallSite s => Site(s), _ => o };
    private CustomAttributeArgument Argument(CustomAttributeArgument a) => new(Type(a.Type), a.Value switch { TypeReference t => Type(t), CustomAttributeArgument[] values => values.Select(Argument).ToArray(), CustomAttributeArgument value => Argument(value), _ => a.Value });
    private void Attributes(IEnumerable<CustomAttribute> sourceAttributes, Mono.Collections.Generic.Collection<CustomAttribute> targetAttributes)
    {
        foreach (var a in sourceAttributes) { var copy = new CustomAttribute(Method(a.Constructor)); foreach (var v in a.ConstructorArguments) copy.ConstructorArguments.Add(Argument(v)); foreach (var f in a.Fields) copy.Fields.Add(new CustomAttributeNamedArgument(f.Name, Argument(f.Argument))); foreach (var p in a.Properties) copy.Properties.Add(new CustomAttributeNamedArgument(p.Name, Argument(p.Argument))); targetAttributes.Add(copy); }
    }
}
