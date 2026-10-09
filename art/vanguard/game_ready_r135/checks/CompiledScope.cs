using Mono.Cecil;
using System.Text.Json;
using System.Text.RegularExpressions;
var before=ModuleDefinition.ReadModule(args[0]);var after=ModuleDefinition.ReadModule(args[1]);
IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> ts)=>ts.SelectMany(t=>new[]{t}.Concat(Types(t.NestedTypes)));
string Norm(object v)=>Regex.Replace((v?.ToString()??"null").Replace("0.1.60","RELEASE").Replace("0.1.65","RELEASE"),@"b__\d+_(\d+)","b__STABLE_$1");
string Body(MethodDefinition m)=>m.Attributes+"|"+m.ImplAttributes+"|"+(!m.HasBody?"no-body":m.Body.InitLocals+"|"+string.Join(",",m.Body.Variables.Select(v=>v.VariableType.FullName))+"|"+string.Join("\n",m.Body.Instructions.Select(i=>i.OpCode.Code+":"+Norm(i.Operand)))+"|"+string.Join("\n",m.Body.ExceptionHandlers.Select(e=>e.HandlerType+":"+e.CatchType+":"+e.TryStart?.Offset+":"+e.TryEnd?.Offset+":"+e.HandlerStart?.Offset+":"+e.HandlerEnd?.Offset)));
bool Owned(TypeDefinition t)=>new[]{"ByzantineUnits.UnitPlacement","ByzantineUnits.UnitSprites","ByzantineUnits.UnitsPlugin"}.Any(n=>t.FullName==n||t.FullName.StartsWith(n+"/"));
var newer=Types(after.Types).ToDictionary(t=>t.FullName);var differences=new List<string>();var scoped=new List<string>();int preserved=0;
foreach(var old in Types(before.Types))
{
 if(!newer.TryGetValue(old.FullName,out var candidate)){differences.Add("missing type "+old.FullName);continue;}
 var methods=candidate.Methods.ToDictionary(m=>Norm(m.FullName));
 foreach(var m in old.Methods)
 {
  if(methods.TryGetValue(Norm(m.FullName),out var c)&&Body(c)==Body(m)){preserved++;continue;}
  if(Owned(old))scoped.Add(m.FullName);else differences.Add("unexpected method delta "+m.FullName);
 }
 if(!Owned(old))
 {
  string Fields(TypeDefinition t)=>string.Join("\n",t.Fields.Select(f=>f.FullName+":"+f.Attributes+":"+f.Offset+":"+Norm(f.Constant)));
  if(old.FullName=="<PrivateImplementationDetails>")
  {
   foreach(var f in old.Fields)
   {
    var retained=candidate.Fields.SingleOrDefault(n=>n.Name==f.Name);
    if(retained==null||retained.FullName!=f.FullName||!retained.InitialValue.SequenceEqual(f.InitialValue))differences.Add("private constant changed "+f.Name);
   }
   foreach(var f in candidate.Fields.Where(f=>!old.Fields.Any(o=>o.Name==f.Name)))
    if(!f.InitialValue.SequenceEqual(Enumerable.Range(0,9).Select(n=>(byte)n)))differences.Add("unexpected new private constant "+f.Name);
  }
  else if(Fields(old)!=Fields(candidate))differences.Add("unexpected layout "+old.FullName);
 }
}
if(!before.AssemblyReferences.Select(r=>r.FullName).Order().SequenceEqual(after.AssemblyReferences.Select(r=>r.FullName).Order()))differences.Add("assembly references changed");
var result=new{preservedMethods=preserved,scopedChangedMethods=scoped,unexpectedDifferences=differences,coverage="Exact non-owned compiled method bodies/layouts and assembly references. Three owned appearance/identity-routing types reviewed separately against frozen source; no claim of live activation."};
File.WriteAllText(args[2],JsonSerializer.Serialize(result,new JsonSerializerOptions{WriteIndented=true}));
if(differences.Count>0){Console.Error.WriteLine(string.Join("\n",differences));Environment.Exit(2);}
Console.WriteLine($"PASS {preserved} compiled methods unchanged; {scoped.Count} reviewed routing/appearance methods changed");
