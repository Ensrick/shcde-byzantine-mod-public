using Mono.Cecil;
using Mono.Cecil.Cil;

// F-07 graft: installed 0.1.67 + compiled FireSiphonerRange/FireSiphonerPlanner from the fixed source.
static class Fire
{
    const string RangeName = "ByzantineUnits.FireSiphonerRange", PlannerName = "ByzantineUnits.FireSiphonerPlanner";
    static bool Owned(string n) => n == RangeName || n == PlannerName || n.StartsWith(RangeName + "/") || n.StartsWith(PlannerName + "/");
    static void Check(bool ok, string why) { if (!ok) throw new Exception("REFUSED: " + why); }

    public static int Run(string[] args, Func<string, ModuleDefinition> load,
        Func<ModuleDefinition, ModuleDefinition, Func<string, bool>, List<(string, string)>, List<string>> diff,
        Func<MethodDefinition, string> method, Func<TypeDefinition, string> layout, Func<string, string> sha,
        Func<IEnumerable<TypeDefinition>, IEnumerable<TypeDefinition>> types)
    {
        string installedPath = args[1], donorPath = args[2], outPath = args[3], newVersion = args[6];
        var target = load(installedPath); var donor = load(donorPath);
        Check(target.GetType(PlannerName) == null, "installed assembly already has FireSiphonerPlanner");
        var tRange = target.GetType(RangeName); var dRange = donor.GetType(RangeName); var dPlanner = donor.GetType(PlannerName);
        Check(tRange != null && dRange != null && dPlanner != null, "missing Range/Planner");
        Check(tRange.NestedTypes.Any(n => n.Name == "PlanDelegate") && tRange.Fields.Any(f => f.Name == "planMove"), "installed Range is not the failed .57 lineage");
        Check(!dRange.NestedTypes.Any(n => n.Name == "PlanDelegate") && dRange.Fields.Any(f => f.Name == "planner"), "donor Range is not the F-07 fix");

        // 1. Type shells for the new planner (and its compiler closure).
        var created = new List<(TypeDefinition d, TypeDefinition t)>();
        void Shell(TypeDefinition d, TypeDefinition declaring)
        {
            Check(!d.HasGenericParameters, "generic type " + d.FullName);
            var t = new TypeDefinition(d.Namespace, d.Name, d.Attributes) { PackingSize = d.PackingSize, ClassSize = d.ClassSize };
            if (declaring == null) target.Types.Add(t); else declaring.NestedTypes.Add(t);
            created.Add((d, t));
            foreach (var n in d.NestedTypes) Shell(n, t);
        }
        Shell(dPlanner, null);
        var planDelegate = tRange.NestedTypes.Single(n => n.Name == "PlanDelegate");
        tRange.NestedTypes.Remove(planDelegate);
        var tTypes = types(target.Types).ToDictionary(t => t.FullName);

        // open: inside a member signature of an external generic type, where !0/!!0 stay positional.
        TypeReference T(TypeReference t, bool open = false)
        {
            switch (t)
            {
                case GenericInstanceType g: { var r = new GenericInstanceType(T(g.ElementType, open)); foreach (var x in g.GenericArguments) r.GenericArguments.Add(T(x, open)); return r; }
                case ArrayType a: return new ArrayType(T(a.ElementType, open), a.Rank);
                case ByReferenceType b: return new ByReferenceType(T(b.ElementType, open));
                case PointerType p: return new PointerType(T(p.ElementType, open));
                case PinnedType p: return new PinnedType(T(p.ElementType, open));
                case RequiredModifierType m: return new RequiredModifierType(T(m.ModifierType, open), T(m.ElementType, open));
                case OptionalModifierType m: return new OptionalModifierType(T(m.ModifierType, open), T(m.ElementType, open));
                case GenericParameter gp when open: return gp;
                case GenericParameter: throw new Exception("REFUSED: generic parameter " + t.FullName);
            }
            if (IsDonorLocal(t)) return tTypes.TryGetValue(t.FullName, out var found) ? found : throw new Exception("REFUSED: installed lacks " + t.FullName);
            return target.ImportReference(t);
        }
        bool IsDonorLocal(TypeReference t)
        {
            var root = t; while (root.DeclaringType != null) root = root.DeclaringType;
            return t is TypeDefinition || root.Scope is ModuleDefinition;
        }
        MethodReference M(MethodReference m)
        {
            if (m is GenericInstanceMethod gm) { var r = new GenericInstanceMethod(M(gm.ElementMethod)); foreach (var x in gm.GenericArguments) r.GenericArguments.Add(T(x)); return r; }
            var decl = m.DeclaringType; var elem = decl is GenericInstanceType gd ? gd.ElementType : decl;
            if (IsDonorLocal(elem))
            {
                Check(decl is not GenericInstanceType, "generic local declaring type " + decl.FullName);
                var full = m.Resolve()?.FullName ?? m.FullName;
                return tTypes[elem.FullName].Methods.SingleOrDefault(x => x.FullName == full) ?? throw new Exception("REFUSED: installed lacks method " + full);
            }
            // External generic instantiations (possibly over our own types): rebuild the reference with
            // the open signature and a mapped declaring instance, so no self assembly reference appears.
            if (decl is GenericInstanceType)
            {
                Check(!m.HasGenericParameters, "generic method on generic type " + m.FullName);
                var copy = new MethodReference(m.Name, T(m.ReturnType, true), T(decl))
                { HasThis = m.HasThis, ExplicitThis = m.ExplicitThis, CallingConvention = m.CallingConvention };
                foreach (var p in m.Parameters) copy.Parameters.Add(new ParameterDefinition(T(p.ParameterType, true)));
                return copy;
            }
            return target.ImportReference(m);
        }
        FieldReference F(FieldReference f)
        {
            var decl = f.DeclaringType; var elem = decl is GenericInstanceType gd ? gd.ElementType : decl;
            if (IsDonorLocal(elem))
            {
                Check(decl is not GenericInstanceType, "generic local field owner " + decl.FullName);
                return tTypes[elem.FullName].Fields.SingleOrDefault(x => x.Name == f.Name) ?? throw new Exception("REFUSED: installed lacks field " + f.FullName);
            }
            if (decl is GenericInstanceType) return new FieldReference(f.Name, T(f.FieldType, true), T(decl));
            return target.ImportReference(f);
        }
        CustomAttribute A(CustomAttribute a)
        {
            var c = new CustomAttribute(M(a.Constructor), a.GetBlob());
            return c;
        }
        FieldDefinition CopyField(FieldDefinition f)
        {
            var c = new FieldDefinition(f.Name, f.Attributes, T(f.FieldType));
            if (f.HasConstant) c.Constant = f.Constant;
            if (f.InitialValue != null && f.InitialValue.Length > 0) c.InitialValue = f.InitialValue;
            if (f.HasLayoutInfo) c.Offset = f.Offset;
            Check(!f.HasMarshalInfo, "field marshal info " + f.FullName);
            foreach (var a in f.CustomAttributes) c.CustomAttributes.Add(A(a));
            return c;
        }
        MethodDefinition CopySignature(MethodDefinition m, TypeDefinition into)
        {
            Check(!m.HasGenericParameters && !m.HasOverrides && !m.HasPInvokeInfo && !m.HasSecurityDeclarations, "unsupported method shape " + m.FullName);
            var c = new MethodDefinition(m.Name, m.Attributes, target.TypeSystem.Void) { ImplAttributes = m.ImplAttributes, SemanticsAttributes = m.SemanticsAttributes };
            into.Methods.Add(c);
            c.ReturnType = T(m.ReturnType);
            foreach (var p in m.Parameters)
            {
                var np = new ParameterDefinition(p.Name, p.Attributes, T(p.ParameterType));
                if (p.HasConstant) np.Constant = p.Constant;
                foreach (var a in p.CustomAttributes) np.CustomAttributes.Add(A(a));
                c.Parameters.Add(np);
            }
            return c;
        }
        void CopyBody(MethodDefinition src, MethodDefinition dst)
        {
            dst.Body = new Mono.Cecil.Cil.MethodBody(dst) { InitLocals = src.Body.InitLocals, MaxStackSize = src.Body.MaxStackSize };
            var body = dst.Body;
            foreach (var v in src.Body.Variables) body.Variables.Add(new VariableDefinition(T(v.VariableType)));
            var map = src.Body.Instructions.ToDictionary(i => i, i => Instruction.Create(OpCodes.Nop));
            foreach (var i in src.Body.Instructions)
            {
                var n = map[i]; n.OpCode = i.OpCode;
                n.Operand = i.Operand switch
                {
                    TypeReference t => T(t), MethodReference m => M(m), FieldReference f => F(f),
                    Instruction x => map[x], Instruction[] xs => xs.Select(x => map[x]).ToArray(),
                    VariableDefinition v => body.Variables[v.Index],
                    ParameterDefinition p => p.Index < 0 ? body.ThisParameter : dst.Parameters[p.Index],
                    CallSite => throw new Exception("REFUSED: calli"), _ => i.Operand,
                };
                body.Instructions.Add(n);
            }
            Instruction I(Instruction i) => i == null ? null : map[i];
            foreach (var e in src.Body.ExceptionHandlers)
                body.ExceptionHandlers.Add(new ExceptionHandler(e.HandlerType)
                {
                    CatchType = e.CatchType == null ? null : T(e.CatchType),
                    TryStart = I(e.TryStart), TryEnd = I(e.TryEnd), HandlerStart = I(e.HandlerStart), HandlerEnd = I(e.HandlerEnd), FilterStart = I(e.FilterStart),
                });
        }

        // 2. Members of the new types.
        foreach (var (d, t) in created)
        {
            t.BaseType = d.BaseType == null ? null : T(d.BaseType);
            foreach (var i in d.Interfaces) t.Interfaces.Add(new InterfaceImplementation(T(i.InterfaceType)));
            foreach (var a in d.CustomAttributes) t.CustomAttributes.Add(A(a));
            foreach (var f in d.Fields) t.Fields.Add(CopyField(f));
            foreach (var m in d.Methods) CopySignature(m, t);
            Check(!d.HasProperties && !d.HasEvents, "properties/events on " + d.FullName);
        }
        // 3. Range: fields in the fixed order, removed planMove; changed method bodies only.
        var oldFields = tRange.Fields.ToDictionary(f => f.Name);
        var ordered = new List<FieldDefinition>();
        foreach (var f in dRange.Fields)
        {
            if (oldFields.TryGetValue(f.Name, out var existing))
            {
                Check(existing.FieldType.FullName == f.FieldType.FullName && existing.Attributes == f.Attributes, "Range field changed shape: " + f.Name);
                ordered.Add(existing);
            }
            else ordered.Add(CopyField(f));
        }
        var removed = tRange.Fields.Where(f => !ordered.Contains(f)).Select(f => f.Name).ToList();
        Check(removed.SequenceEqual(new[] { "planMove" }), "unexpected Range field removals: " + string.Join(",", removed));
        tRange.Fields.Clear(); foreach (var f in ordered) tRange.Fields.Add(f);
        tTypes = types(target.Types).ToDictionary(t => t.FullName);
        Check(tRange.Methods.Select(m => m.FullName).Order().SequenceEqual(dRange.Methods.Select(m => m.FullName).Order()), "Range method set differs");
        var rangeChanged = new List<string>();
        foreach (var dm in dRange.Methods)
        {
            var tm = tRange.Methods.Single(m => m.FullName == dm.FullName);
            if (method(tm) == method(dm)) continue;
            CopyBody(dm, tm); rangeChanged.Add(dm.Name);
        }
        Check(rangeChanged.Order().SequenceEqual(new[] { ".ctor", "Acquire" }), "unexpected Range method changes: " + string.Join(",", rangeChanged));
        foreach (var (d, t) in created) foreach (var dm in d.Methods) if (dm.HasBody) CopyBody(dm, t.Methods.Single(m => m.FullName == dm.FullName));

        // 4. Version metadata and the version text the session gate reads.
        var plugin = types(target.Types).SelectMany(t => t.CustomAttributes).Single(a => a.AttributeType.FullName == "BepInEx.BepInPlugin");
        Check((string)plugin.ConstructorArguments[2].Value == "0.1.67", "installed BepInPlugin version is not 0.1.67");
        plugin.ConstructorArguments[2] = new CustomAttributeArgument(target.TypeSystem.String, newVersion);
        int literals = 0, constants = 0;
        var dTypes = types(donor.Types).ToDictionary(t => t.FullName);
        foreach (var t in types(target.Types).Where(t => !Owned(t.FullName) && dTypes.ContainsKey(t.FullName)))
        {
            var d = dTypes[t.FullName];
            foreach (var f in t.Fields.Where(f => f.HasConstant && f.Constant is string))
            {
                var df = d.Fields.SingleOrDefault(x => x.Name == f.Name);
                if (df != null && (string)df.Constant != (string)f.Constant && ((string)df.Constant).Contains(newVersion) &&
                    ((string)df.Constant).Replace(newVersion, "0.1.66") == (string)f.Constant) { f.Constant = df.Constant; constants++; }
            }
            foreach (var m in t.Methods.Where(m => m.HasBody))
            {
                var dm = d.Methods.SingleOrDefault(x => x.FullName == m.FullName);
                if (dm == null || method(m) != method(dm) || m.Body.Instructions.Count != dm.Body.Instructions.Count) continue;
                for (int k = 0; k < m.Body.Instructions.Count; k++)
                {
                    var a = m.Body.Instructions[k]; var b = dm.Body.Instructions[k];
                    if (a.OpCode.Code == Code.Ldstr && (string)a.Operand != (string)b.Operand)
                    {
                        Check(((string)b.Operand).Replace(newVersion, "0.1.66") == (string)a.Operand, "unexpected literal difference in " + m.FullName);
                        a.Operand = b.Operand; literals++;
                    }
                }
            }
        }
        target.Assembly.Name.Version = donor.Assembly.Name.Version;
        foreach (var name in new[] { "System.Reflection.AssemblyFileVersionAttribute", "System.Reflection.AssemblyInformationalVersionAttribute" })
        {
            var a = target.Assembly.CustomAttributes.Single(x => x.AttributeType.FullName == name);
            a.ConstructorArguments[0] = new CustomAttributeArgument(target.TypeSystem.String,
                name.Contains("File") ? newVersion + ".0" : newVersion);
        }
        // ImportReference of an external generic over one of our types can add a self assembly reference.
        var self = target.AssemblyReferences.Where(r => r.Name == target.Assembly.Name.Name).ToArray();
        foreach (var tr in target.GetTypeReferences())
        {
            TypeReference root = tr; while (root.DeclaringType != null) root = root.DeclaringType;
            if (self.Any(r => ReferenceEquals(root.Scope, r))) { Check(tTypes.ContainsKey(tr.FullName), "unknown self type " + tr.FullName); root.Scope = target; }
        }
        foreach (var r in self) target.AssemblyReferences.Remove(r);
        // No body may still reach the removed delegate/field.
        foreach (var m in types(target.Types).SelectMany(t => t.Methods).Where(m => m.HasBody))
            foreach (var i in m.Body.Instructions)
                Check(!(i.Operand is MemberReference mr && (mr.FullName.Contains("FireSiphonerRange/PlanDelegate") || mr.FullName.Contains("::planMove"))), "dangling reference in " + m.FullName);
        target.Write(outPath);
        Console.WriteLine($"GRAFTED planner types {created.Count}, Range methods {string.Join(",", rangeChanged)}, version literals {literals}, constants {constants}");

        // 5. Verify from disk: non-owned code identical to installed; owned code identical to the compiled fix.
        var outM = load(outPath); var installed = load(installedPath);
        var vsInstalled = diff(installed, outM, Owned, new());
        foreach (var l in vsInstalled) Console.WriteLine("installed->out " + l.Split('\n')[0]);
        Check(vsInstalled.All(l => l.StartsWith("ASSEMBLY")), "non-Fire differences from installed");
        string Refs(ModuleDefinition m) => string.Join(";", m.AssemblyReferences.Select(r => r.FullName).Order()) + "|" +
            string.Join(";", m.Resources.OfType<EmbeddedResource>().Select(r => r.Name + "=" + Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(r.GetResourceData())))) + "|" +
            string.Join(";", m.ModuleReferences.Select(r => r.Name).Order());
        Check(Refs(installed) == Refs(outM), "assembly references/resources/module references changed");
        var vsDonor = diff(donor, outM, n => !Owned(n), new());
        foreach (var l in vsDonor) Console.WriteLine("fix->out " + l.Split('\n')[0]);
        Check(vsDonor.All(l => l.StartsWith("ASSEMBLY")), "Fire types differ from the compiled fix");
        Check(outM.Assembly.Name.Version == donor.Assembly.Name.Version, "assembly version");
        Console.WriteLine($"PASS out={sha(outPath)} v{outM.Assembly.Name.Version}; non-Fire code identical to installed {sha(installedPath)[..16]}; Fire types identical to compiled fix {sha(donorPath)[..16]}");
        return 0;
    }
}
