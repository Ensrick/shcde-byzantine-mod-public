using Mono.Cecil;
using Mono.Cecil.Cil;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.Json;

if(args.Length!=3)throw new Exception("Pass installed input DLL, candidate output DLL and game directory.");
const string baseline="0aa02f09499cfc93d2829fe4f3d648603fdc64115bfa4e2bf001d9e9051ad8d3";
string Sha(string path)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path))).ToLowerInvariant();
if(Sha(args[0])!=baseline)throw new Exception("Installed units baseline changed; re-audit before patching.");
var resolver=new DefaultAssemblyResolver();
resolver.AddSearchDirectory(Path.Combine(args[2],"BepInEx/core"));
resolver.AddSearchDirectory(Path.Combine(args[2],"BepInEx/plugins/000shcdese"));
resolver.AddSearchDirectory(Path.Combine(args[2],"Stronghold Crusader Definitive Edition_Data/Managed"));
using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{AssemblyResolver=resolver,ReadSymbols=false});
IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> ts)=>ts.SelectMany(t=>new[]{t}.Concat(Types(t.NestedTypes)));
string Body(MethodDefinition m)=>!m.HasBody?"no-body":string.Join("\n",m.Body.Instructions.Select(i=>i.OpCode.Code+":"+i.Operand));
var all=Types(module.Types).ToArray();
var methods=all.SelectMany(t=>t.Methods).ToDictionary(m=>m.FullName,Body);
var target=all.Single(t=>t.FullName=="ByzantineUnits.UnitPlacement").Methods.Single(m=>m.Name=="TryArmorOrderGroup");
var reads=target.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ldfld&&i.Operand is FieldReference f&&f.Name=="N0000019A").ToArray();
if(reads.Length!=2||reads.Any(i=>i.Next.OpCode.Code!=Code.Brtrue&&i.Next.OpCode.Code!=Code.Brtrue_S))
    throw new Exception("Unknown group-validation IL; expected two UInt32 flag branches.");
foreach(var read in reads)target.Body.GetILProcessor().InsertAfter(read,Instruction.Create(OpCodes.Conv_U2));
var plugin=all.Single(t=>t.FullName=="ByzantineUnits.UnitsPlugin");
var version=plugin.Fields.Single(f=>f.Name=="Version");
if((string)version.Constant!="0.1.43")throw new Exception("Wrong baseline unit version.");
version.Constant="0.1.44";
var attribute=plugin.CustomAttributes.Single(a=>a.AttributeType.Name=="BepInPlugin");
attribute.ConstructorArguments[2]=new CustomAttributeArgument(module.TypeSystem.String,"0.1.44");
module.Assembly.Name.Version=new Version(0,1,44,0);
foreach(var a in module.Assembly.CustomAttributes.Where(a=>a.AttributeType.Name is "AssemblyFileVersionAttribute" or "AssemblyInformationalVersionAttribute"))
    a.ConstructorArguments[0]=new CustomAttributeArgument(module.TypeSystem.String,a.AttributeType.Name=="AssemblyFileVersionAttribute"?"0.1.44.0":"0.1.44");
Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(args[1])));
module.Write(args[1],new WriterParameters{WriteSymbols=false});
using var verified=ModuleDefinition.ReadModule(args[1],new ReaderParameters{AssemblyResolver=resolver});
var after=Types(verified.Types).SelectMany(t=>t.Methods).ToDictionary(m=>m.FullName,Body);
var differences=methods.Where(kv=>after[kv.Key]!=kv.Value).Select(kv=>kv.Key).ToArray();
if(differences.Length!=1||differences[0]!=target.FullName||after.Count!=methods.Count)
    throw new Exception("Unrelated compiled unit methods changed.");
var patched=Types(verified.Types).Single(t=>t.FullName=="ByzantineUnits.UnitPlacement").Methods.Single(m=>m.Name=="TryArmorOrderGroup");
var patchedReads=patched.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ldfld&&i.Operand is FieldReference f&&f.Name=="N0000019A").ToArray();
if(patchedReads.Length!=2||patchedReads.Any(i=>i.Next.OpCode!=OpCodes.Conv_U2))throw new Exception("Two exact low-word checks missing.");
var report=new{baseline_sha256=baseline,candidate_sha256=Sha(args[1]),version="0.1.44",changed_method=target.FullName,
    inserted_conversions=2,unchanged_method_count=methods.Count-1,scope="Only two low-word conversions in armor group validation and version metadata; preserves latest installed Medium/Garrison code."};
File.WriteAllText(Path.ChangeExtension(args[1],"patch.json"),JsonSerializer.Serialize(report,new JsonSerializerOptions{WriteIndented=true}));
Console.WriteLine($"PASS: two low-word conversions; {methods.Count-1} other compiled methods unchanged; units 0.1.44: {Sha(args[1])}");
