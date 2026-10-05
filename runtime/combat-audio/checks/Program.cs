using ByzantineCombatAudio;
using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.Json;
using System.Reflection.Metadata;
using System.Reflection.Metadata.Ecma335;
using System.Reflection.PortableExecutable;

void Check(bool condition, string name)
{
    if (!condition) throw new Exception(name);
}

var woodTypes = new HashSet<short> { 39, 40, 41, 58, 59, 61, 77 };
for (short type = 1; type <= 90; type++)
{
    bool nativeWood = (ushort)(type - 39) < 39 && ((0x4000580007UL >> (type - 39)) & 1) != 0;
    Check(nativeWood == woodTypes.Contains(type), "native siege classification " + type);
    Check(HurtSoundPolicy.IsVocal(type, 100, 0, 1) == !nativeWood, "vocal classification " + type);
    Check(!HurtSoundPolicy.IsVocal(type, 10, 0, 1), "native low-health silence " + type);
    Check(!HurtSoundPolicy.IsVocal(type, 100, 1, 1), "native flag silence " + type);
}
Check(!HurtSoundPolicy.IsVocal(0, 100, 0, 1), "empty type");
Check(!HurtSoundPolicy.IsVocal(-1, 100, 0, 1), "invalid type");
Check(!HurtSoundPolicy.IsVocal(60, 100, 0, 0), "uncrewed shield silent");
Check(HurtSoundPolicy.IsVocal(60, 100, 0, 1), "crewed shield vocal");
foreach (short type in new short[] {17, 21, 56, 63, 64})
    Check(HurtSoundPolicy.IsVocal(type, 100, 0, 1), "female/civilian vocal " + type);
for (int percent = 0; percent <= 100; percent++)
{
    int kept = 0;
    for (int roll = 0; roll < 100; roll++) if (HurtSoundPolicy.KeepRoll(percent, roll)) kept++;
    Check(kept == percent, "exact percentage boundary " + percent);
}
var chance = new HurtSoundChance(new Random(20261001));
int sampleKept = 0;
for (int i = 0; i < 1000000; i++) if (chance.Keep(25)) sampleKept++;
Check(sampleKept > 248000 && sampleKept < 252000, "25% random sample");
Check(!chance.Keep(0) && chance.Keep(100), "mute and stock controls");
Parallel.For(0, 10000, _ => chance.Keep(25));
Console.WriteLine($"PASS: native vocal/siege/silent branch classification; all 101 percentage boundaries; 25% sample {sampleKept}/1000000; parallel RNG access.");

foreach (string name in new[] { "bowtwang 22k", "arrowswish1 22k", "arrowswish2 22k", "arrowshoot1 22k" })
{
    Check(BowShotPolicy.IsRelease(name,false),"native bow release " + name);
    Check(BowShotPolicy.IsRelease("FX\\"+name.ToUpperInvariant()+".wav",false),"bow path normalization " + name);
}
foreach (string name in new[] { "arrowhit4", "arrowbasic", "arrowstab", "flamearrow", "cbowwind_01", "catapult", "axe", "Arch_ATKM1", "Byzantine custom bow release 1", "", null })
    Check(!BowShotPolicy.IsRelease(name,true),"unrelated sound preserved " + name);
for (int i=1;i<=5;i++)
    Check(!BowShotPolicy.IsRelease("cbow_0"+i,false) && BowShotPolicy.IsRelease("cbow_0"+i,true),"crossbow scope " + i);
var shuffle = new BowShotShuffle(4,20261003);
int previous=-1;
for (int bag=0;bag<10000;bag++)
{
    var seen=new HashSet<int>();
    for (int i=0;i<4;i++) { int next=shuffle.Next(); Check(next!=previous,"no adjacent bow repeat"); seen.Add(next); previous=next; }
    Check(seen.Count==4,"all four bow recordings in each shuffle");
}
Check(BowShotPolicy.NativeReleaseNames.Length==4 && BowShotPolicy.NativeReleaseNames.Distinct().Count()==4 &&
    BowShotPolicy.NativeReleaseNames.All(n=>BowShotPolicy.IsRelease(n,false)),"four exact vanilla rotation choices");
var mixed=new BowShotShuffle(8,20261004);previous=-1;
for(int bag=0;bag<10000;bag++)
{
    var seen=new HashSet<int>();
    for(int i=0;i<8;i++){int next=mixed.Next();Check(next!=previous,"no adjacent native/custom repeat");seen.Add(next);previous=next;}
    Check(seen.Count==8 && seen.Count(n=>n<4)==4 && seen.Count(n=>n>=4)==4,"equal custom/vanilla coverage per eight-shot bag");
}
Console.WriteLine("PASS: 10000 mixed eight-shot bags: all four custom plus all four vanilla recordings, equal coverage, no adjacent repeats.");
if (args.Length!=4) throw new Exception("Pass production BowShots.dat/json and ShieldHits.dat/json paths.");
var bank=BowShotPack.Read(args[0]);
using var manifest=JsonDocument.Parse(File.ReadAllText(args[1]));
Check(bank.Length==4 && manifest.RootElement.GetProperty("clips").GetArrayLength()==4,"four production bow clips");
string Sha(byte[] data)=>Convert.ToHexString(SHA256.HashData(data)).ToLowerInvariant();
byte[] packed=File.ReadAllBytes(args[0]);
Check(Sha(packed)==manifest.RootElement.GetProperty("pack_sha256").GetString(),"production bank hash");
var hashes=new HashSet<string>();
for (int i=0;i<bank.Length;i++)
{
    var clip=bank[i];var meta=manifest.RootElement.GetProperty("clips")[i];
    byte[] pcm=new byte[clip.Samples.Length*2];Buffer.BlockCopy(clip.Samples,0,pcm,0,pcm.Length);
    Check(clip.Rate==meta.GetProperty("rate").GetInt32() && clip.Samples.Length==meta.GetProperty("samples").GetInt32(),"bank/manifest dimensions");
    Check(Sha(pcm)==meta.GetProperty("pcm_sha256").GetString(),"source-to-production PCM identity");
    Check(clip.Samples[0]==0 && clip.Samples.Last()==0 && clip.Samples.Max(v=>Math.Abs((int)v))<=20675,"bow fade and peak bounds");
    hashes.Add(Sha(pcm));
}
Check(hashes.Count==4,"four distinct recordings");
string temp=Path.GetTempFileName();
void Reject(byte[] invalid,string name)
{
    File.WriteAllBytes(temp,invalid);
    bool rejected=false;
    try { BowShotPack.Read(temp); } catch (Exception ex) when (ex is IOException || ex is InvalidDataException) { rejected=true; }
    Check(rejected,"malformed bank rejected: " + name);
}
try
{
    Reject(packed.Take(7).ToArray(),"header truncation");
    Reject(packed.Take(packed.Length-1).ToArray(),"PCM truncation");
    Reject(packed.Concat(new byte[] {0}).ToArray(),"trailing bytes");
    byte[] copy=(byte[])packed.Clone();BitConverter.GetBytes(65).CopyTo(copy,8);Reject(copy,"count bound");
    copy=(byte[])packed.Clone();BitConverter.GetBytes(44100).CopyTo(copy,12);Reject(copy,"rate bound");
    copy=(byte[])packed.Clone();BitConverter.GetBytes(int.MaxValue).CopyTo(copy,16);Reject(copy,"frame bound");
}
finally { File.Delete(temp); }
Console.WriteLine("PASS: exact native bow/crossbow scope, 10000 complete shuffle bags without adjacent repeats, four distinct production PCMs, fades/peak bounds, malformed-bank fallback checks.");

string managed=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),
    "Steam","steamapps","common","Stronghold Crusader Definitive Edition","Stronghold Crusader Definitive Edition_Data","Managed","Assembly-CSharp.dll");
using var gameAssembly=File.OpenRead(managed);
using var pe=new PEReader(gameAssembly);
var metadata=pe.GetMetadataReader();
var audio=metadata.TypeDefinitions.Select(h=>metadata.GetTypeDefinition(h)).Single(t=>metadata.GetString(t.Name)=="MyAudioManager");
string ClassName(ref BlobReader signature)
{
    Check(signature.ReadByte()==0x12,"managed audio class signature");
    int coded=signature.ReadCompressedInteger();Check((coded&3)==1,"managed audio type reference");
    var type=metadata.GetTypeReference(MetadataTokens.TypeReferenceHandle(coded>>2));
    return metadata.GetString(type.Namespace)+"."+metadata.GetString(type.Name);
}
var play=audio.GetMethods().Select(h=>metadata.GetMethodDefinition(h)).Single(m=>metadata.GetString(m.Name)=="playSFX");
var methodSignature=metadata.GetBlobReader(play.Signature);
Check(methodSignature.ReadSignatureHeader().IsInstance && methodSignature.ReadCompressedInteger()==5 && methodSignature.ReadByte()==1,"playSFX instance, five arguments, void");
Check(ClassName(ref methodSignature)=="UnityEngine.AudioClip","native audio clip parameter");
Check(methodSignature.ReadByte()==12 && methodSignature.ReadByte()==12 && methodSignature.ReadByte()==2 && methodSignature.ReadByte()==2 && methodSignature.RemainingBytes==0,"native volume, pan, unstoppable, force parameters");
var field=audio.GetFields().Select(h=>metadata.GetFieldDefinition(h)).Single(f=>metadata.GetString(f.Name)=="sfxSource");
var fieldSignature=metadata.GetBlobReader(field.Signature);
Check(fieldSignature.ReadByte()==6 && fieldSignature.ReadByte()==0x1d && ClassName(ref fieldSignature)=="UnityEngine.AudioSource" && fieldSignature.RemainingBytes==0,"native SFX channel array metadata");
Console.WriteLine("PASS: installed managed playSFX and SFX-channel field signatures match the hook without loading game code.");
ContactChecks.Run(args[2],args[3]);
DiagnosticsChecks.Run();
