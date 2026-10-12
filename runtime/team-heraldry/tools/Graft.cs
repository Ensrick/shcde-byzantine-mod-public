using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Security.Cryptography;
using System.Text.Json;

if (args.Length != 6) throw new Exception("Graft baseline helper candidate version scope.json provider(Preview|Units|Icon)");
using var baseline = ModuleDefinition.ReadModule(args[0]);
using var helper = ModuleDefinition.ReadModule(args[1]);
using var candidate = ModuleDefinition.ReadModule(args[0]);
string provider = args[5];
string loader = provider switch { "Preview" => "ByzantinePreview.PreviewArtLoader", "Units" => "ByzantineUnits.UnitArtLoader", "Icon" => "ByzantineIconBearer.AttackArt", _ => throw new Exception("Unknown provider") };
string textureMethod = provider == "Icon" ? "Texture" : "LoadTexture";
string captureName = provider == "Preview" ? "CaptureFile" : "CaptureBytes";
string setterType = provider switch { "Preview" => "ByzantinePreview.SpriteSwap", "Units" => "ByzantineUnits.UnitSprites", _ => "ByzantineIconBearer.Plugin" };
var helperType = Types(helper).Single(t => t.FullName == "ByzantineTeamHeraldry.SpriteArtwork");
var capture = candidate.ImportReference(helperType.Methods.Single(m => m.Name == captureName));
var resolve = candidate.ImportReference(helperType.Methods.Single(m => m.Name == "Resolve"));
var normalize = candidate.ImportReference(helperType.Methods.Single(m => m.Name == "Normal"));
var prune = candidate.ImportReference(helperType.Methods.Single(m => m.Name == "Prune"));
var standing = candidate.ImportReference(Types(helper).Single(t=>t.FullName=="ByzantineTeamHeraldry.StandingPreview").Methods.Single(m=>m.Name=="Apply"));
var allowed = new HashSet<string>();
int captured = 0, assignments = 0, scaleInputs = 0, cleanupReturns = 0;
int deathObservations = 0;
int standingAssignments = 0;
int standingScaleFollowups = 0;
int standingLoaderContexts=0;
if(provider=="Units")
{
    var method=Types(candidate).Single(t=>t.FullName==loader).Methods.Single(m=>m.Name=="Load");
    Check(method.Parameters.Count==3 && method.Parameters[0].ParameterType.FullName=="System.String","Exact unit atlas-load context contract changed");
    var context=candidate.ImportReference(Types(helper).Single(t=>t.FullName=="ByzantineTeamHeraldry.StandingPreview").Methods.Single(m=>m.Name=="SetContext"));
    Insert(method,method.Body.Instructions[0],[Instruction.Create(OpCodes.Ldarg,method.Parameters[0]),Instruction.Create(OpCodes.Call,context)]);
    allowed.Add(method.FullName);standingLoaderContexts++;
}
var tex = Types(candidate).Single(t => t.FullName == loader).Methods.Single(m => m.Name == textureMethod);
if (tex.Parameters[0].ParameterType.FullName != (provider == "Preview" ? "System.String" : "System.Byte[]")) throw new Exception("Atlas loader input changed");
foreach (var ret in tex.Body.Instructions.Where(i => i.OpCode.Code == Code.Ret).ToArray())
{
    Insert(tex, ret, [Instruction.Create(OpCodes.Ldarg, tex.Parameters[0]), Instruction.Create(OpCodes.Call, capture)]);
    captured++;
}
allowed.Add(tex.FullName);
foreach (var m in Types(candidate).Single(t => t.FullName == setterType).Methods.Where(m => m.HasBody))
{
    if (provider == "Icon")
        foreach (var scale in m.Body.Instructions.Where(i => i.Operand is MethodReference r && r.FullName == "UnityEngine.Sprite ByzantineIconBearer.SpriteScale::Frame(UnityEngine.Sprite)").ToArray())
        {
            Insert(m, scale, [Instruction.Create(OpCodes.Call, normalize)]);
            scaleInputs++; allowed.Add(m.FullName);
        }
    foreach (var set in m.Body.Instructions.Where(i => i.Operand is MethodReference r && r.FullName == "System.Void UnityEngine.SpriteRenderer::set_sprite(UnityEngine.Sprite)").ToArray())
    {
        var setter = (MethodReference)set.Operand;
        var color = new MethodReference("get_color", resolve.Parameters[0].ParameterType, setter.DeclaringType) { HasThis = true };
        var temp = new VariableDefinition(setter.Parameters[0].ParameterType);
        m.Body.Variables.Add(temp); m.Body.InitLocals = true;
        Insert(m, set, [Instruction.Create(OpCodes.Stloc, temp), Instruction.Create(OpCodes.Dup), Instruction.Create(OpCodes.Callvirt, color), Instruction.Create(OpCodes.Ldloc, temp), Instruction.Create(OpCodes.Call, resolve)]);
        if(provider=="Icon")
        {
            // The controller scales idle sprites without resetting their material.
            // Reapply the matching standing frame/mask after that existing size step.
            var renderer=new VariableDefinition(standing.Parameters[0].ParameterType);
            m.Body.Variables.Add(renderer);
            Insert(m,set,[Instruction.Create(OpCodes.Stloc,temp),Instruction.Create(OpCodes.Dup),Instruction.Create(OpCodes.Stloc,renderer),Instruction.Create(OpCodes.Ldloc,temp)]);
            Insert(m,set.Next,[Instruction.Create(OpCodes.Ldloc,renderer),Instruction.Create(OpCodes.Call,standing)]);
            standingScaleFollowups++;
        }
        assignments++; allowed.Add(m.FullName);
    }
    foreach (var set in m.Body.Instructions.Where(i => i.Operand is MethodReference r && r.Name=="set_sharedMaterial" && r.DeclaringType.FullName=="UnityEngine.Renderer").ToArray())
    {
        var setter=(MethodReference)set.Operand;
        var mat=new VariableDefinition(setter.Parameters[0].ParameterType);
        var renderer=new VariableDefinition(setter.DeclaringType);
        m.Body.Variables.Add(mat);m.Body.Variables.Add(renderer);m.Body.InitLocals=true;
        Insert(m,set,[Instruction.Create(OpCodes.Stloc,mat),Instruction.Create(OpCodes.Dup),Instruction.Create(OpCodes.Stloc,renderer),Instruction.Create(OpCodes.Ldloc,mat)]);
        Insert(m,set.Next,[Instruction.Create(OpCodes.Ldloc,renderer),Instruction.Create(OpCodes.Castclass,standing.Parameters[0].ParameterType),Instruction.Create(OpCodes.Call,standing)]);
        standingAssignments++;allowed.Add(m.FullName);
    }
}
if (captured != 1 || assignments != (provider == "Preview" ? 4 : 3)) throw new Exception($"Production route coverage changed: {captured} loader returns/{assignments} body assignments");
Check(scaleInputs == (provider == "Icon" ? 3 : 0), "Icon size-adapter coverage changed");
Check(standingScaleFollowups==(provider=="Icon"?3:0),"Icon idle scale/final artwork coverage changed");
Check(standingAssignments==(provider=="Preview"?3:provider=="Units"?2:1),$"Final standing sprite/material route coverage changed {provider}: {standingAssignments} material writes/{assignments} sprite writes");
if (provider == "Units")
{
    var observer = candidate.ImportReference(Types(helper).Single(t => t.FullName == "ByzantineTeamHeraldry.SentinelDeathDiagnostics").Methods.Single(m => m.Name == "Observe"));
    var paint = Types(candidate).Single(t => t.FullName == setterType).Methods.Single(m => m.Name == "SetBodySpriteHook");
    foreach (var set in paint.Body.Instructions.Where(i => i.Operand is MethodReference r && r.FullName == "System.Void UnityEngine.Renderer::set_sharedMaterial(UnityEngine.Material)").ToArray())
    {
        Check(paint.Parameters.Count == 7 && paint.Parameters[2].ParameterType.FullName == "System.Int32", "Death observer caller contract changed");
        Insert(paint, set.Next, [Instruction.Create(OpCodes.Ldarg,paint.Parameters[0]), Instruction.Create(OpCodes.Ldarg,paint.Parameters[2]), Instruction.Create(OpCodes.Ldarg,paint.Parameters[5]), Instruction.Create(OpCodes.Ldarg,paint.Parameters[6]), Instruction.Create(OpCodes.Call,observer)]);
        deathObservations++; allowed.Add(paint.FullName);
    }
    Check(deathObservations == 1, "Death final-assignment observation coverage changed");
}
// Actual Preview/Units atlas owners persist for the process and have no Dispose.
// Do not invent a lifecycle contract from a stale source or type name.
if(provider=="Icon")
{
    var dispose=Types(candidate).Single(t=>t.FullName=="ByzantineIconBearer.AttackArt").Methods.Single(m=>m.Name=="Dispose");
    foreach(var ret in dispose.Body.Instructions.Where(i=>i.OpCode.Code==Code.Ret).ToArray())
    {Insert(dispose,ret,[Instruction.Create(OpCodes.Call,prune)]);cleanupReturns++;}
    allowed.Add(dispose.FullName);
}
Check(cleanupReturns == (provider=="Icon"?1:0), "Atlas disposal coverage changed");
var version = Version.Parse(args[3]); candidate.Assembly.Name.Version = version;
foreach (var a in Types(candidate).SelectMany(t => t.CustomAttributes).Where(a => a.AttributeType.FullName == "BepInEx.BepInPlugin"))
    a.ConstructorArguments[2] = new CustomAttributeArgument(candidate.TypeSystem.String, args[3]);
foreach (var a in candidate.Assembly.CustomAttributes.Where(a => a.AttributeType.FullName is "System.Reflection.AssemblyFileVersionAttribute" or "System.Reflection.AssemblyInformationalVersionAttribute"))
    a.ConstructorArguments[0] = new CustomAttributeArgument(candidate.TypeSystem.String, args[3]);
foreach (var m in Types(candidate).SelectMany(t => t.Methods).Where(m => m.HasBody && allowed.Contains(m.FullName)))
    foreach (var i in m.Body.Instructions)
        if (i.OpCode.OperandType == OperandType.ShortInlineBrTarget)
            i.OpCode = typeof(OpCodes).GetFields().Select(f => (OpCode)f.GetValue(null)).Single(o => o.Name == i.OpCode.Name[..^2]);
Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(args[2]))!); candidate.Write(args[2]);
using var read = ModuleDefinition.ReadModule(args[2]);
var before = Types(baseline).ToDictionary(t => t.FullName);
var after = Types(read).ToDictionary(t => t.FullName);
Check(before.Keys.Order().SequenceEqual(after.Keys.Order()), "Type set changed");
int preserved = 0; var changed = new List<string>();
foreach (var (name, t) in before)
{
    var n = after[name];
    Check(t.Attributes == n.Attributes && t.ClassSize == n.ClassSize && t.PackingSize == n.PackingSize, "Type layout changed " + name);
    Check(t.Fields.Select(f => f.FullName + ":" + f.Attributes + ":" + f.Offset + ":" + f.Constant).SequenceEqual(n.Fields.Select(f => f.FullName + ":" + f.Attributes + ":" + f.Offset + ":" + f.Constant)), "Fields changed " + name);
    Check(t.Methods.Count == n.Methods.Count, "Methods added/removed " + name);
    foreach (var m in t.Methods)
    {
        var next = n.Methods.Single(a => a.FullName == m.FullName);
        Check(m.Attributes == next.Attributes && m.ImplAttributes == next.ImplAttributes, "Method metadata changed " + m.FullName);
        if (Body(m) != Body(next)) { Check(allowed.Contains(m.FullName), "Foreign method changed " + m.FullName); changed.Add(m.FullName); }
        else preserved++;
    }
}
Check(changed.Order().SequenceEqual(allowed.Order()), "Missing production injection");
Check(baseline.AssemblyReferences.Select(r => r.FullName).SequenceEqual(read.AssemblyReferences.Where(r => r.Name != "ByzantineTeamHeraldry").Select(r => r.FullName)), "Foreign dependency reference changed");
Check(read.AssemblyReferences.Count(r => r.Name == "ByzantineTeamHeraldry") == 1, "Helper reference missing");
Check(baseline.Resources.Select(r => r.Name + ":" + r.Attributes).SequenceEqual(read.Resources.Select(r => r.Name + ":" + r.Attributes)), "Resources changed");
foreach (var r in baseline.Resources.OfType<EmbeddedResource>()) Check(r.GetResourceData().SequenceEqual(((EmbeddedResource)read.Resources.Single(a => a.Name == r.Name)).GetResourceData()), "Resource bytes changed");
foreach (var m in Types(read).SelectMany(t => t.Methods).Where(m => m.HasBody && allowed.Contains(m.FullName)))
    foreach (var i in m.Body.Instructions.Where(i => i.Operand is Instruction))
        Check(m.Body.Instructions.Contains((Instruction)i.Operand), "Invalid branch target");
File.WriteAllText(args[4], JsonSerializer.Serialize(new { passed = true, provider, version = args[3], capturedLoaderReturns = captured, standingLoaderContexts, resolvedBodyAssignments = assignments, standingAssignments, standingScaleFollowups, normalizedScaleInputs = scaleInputs, cleanupReturns, deathObservations, preservedMethods = preserved, changed, baselineSHA256 = Hash(args[0]), candidateSHA256 = Hash(args[2]), helperSHA256 = Hash(args[1]), nativeHooksAdded = false, nativeWritesAdded = false }, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine($"SCOPE PASS {provider}: {preserved} methods preserved, {captured} atlas loader, {assignments} sprite assignments");

static string Hash(string p) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))).ToLowerInvariant();
static void Check(bool condition, string reason) { if (!condition) throw new Exception(reason); }
static IEnumerable<TypeDefinition> Types(ModuleDefinition m) => m.Types.SelectMany(Walk);
static IEnumerable<TypeDefinition> Walk(TypeDefinition t) => new[] { t }.Concat(t.NestedTypes.SelectMany(Walk));
static void Insert(MethodDefinition method, Instruction target, Instruction[] prefix)
{
    var il = method.Body.GetILProcessor();
    foreach (var i in prefix) il.InsertBefore(target, i);
    foreach (var i in method.Body.Instructions)
    {
        if (i.Operand == target) i.Operand = prefix[0];
        else if (i.Operand is Instruction[] branches)
            for (int j = 0; j < branches.Length; j++) if (branches[j] == target) branches[j] = prefix[0];
    }
    foreach (var h in method.Body.ExceptionHandlers)
    {
        if (h.TryStart == target) h.TryStart = prefix[0]; if (h.TryEnd == target) h.TryEnd = prefix[0];
        if (h.HandlerStart == target) h.HandlerStart = prefix[0]; if (h.HandlerEnd == target) h.HandlerEnd = prefix[0];
        if (h.FilterStart == target) h.FilterStart = prefix[0];
    }
}
static string Body(MethodDefinition m)
{
    if (!m.HasBody) return "none";
    string Operand(object o) => o switch { Instruction i => "@" + m.Body.Instructions.IndexOf(i), Instruction[] a => string.Join(",", a.Select(Operand)), VariableDefinition v => "v" + v.Index, ParameterDefinition p => "p" + p.Index, _ => o?.ToString() ?? "" };
    return m.Body.InitLocals + "|" + string.Join(";", m.Body.Variables.Select(v => v.VariableType.FullName)) + "|" + string.Join(";", m.Body.Instructions.Select(i => i.OpCode.Name + ":" + Operand(i.Operand))) + "|" + string.Join(";", m.Body.ExceptionHandlers.Select(h => h.HandlerType + ":" + Operand(h.TryStart) + ":" + Operand(h.TryEnd) + ":" + Operand(h.HandlerStart) + ":" + Operand(h.HandlerEnd) + ":" + h.CatchType));
}
