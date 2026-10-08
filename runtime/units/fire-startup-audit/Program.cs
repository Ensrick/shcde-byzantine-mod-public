using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.PortableExecutable;
using System.Runtime.InteropServices;
using System.Runtime.Loader;
using System.Text.Json;

// Executes the failed release's actual guard. Allocated memory represents a
// module image; the process/game, hook constructor and native planner are NOT run.
if (args.Length != 3 && args.Length != 5 && args.Length != 6)
    throw new ArgumentException("Pass failed plugin DLL, game directory, output JSON, optionally expected assembly version/hash and captured native DLL.");
string dll = Path.GetFullPath(args[0]), game = Path.GetFullPath(args[1]);
AssemblyLoadContext.Default.Resolving += (context, name) =>
{
    foreach (string dir in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed" })
    {
        string path = Path.Combine(game, dir, name.Name + ".dll");
        if (File.Exists(path)) return context.LoadFromAssemblyPath(path);
    }
    return null;
};
var assembly = AssemblyLoadContext.Default.LoadFromAssemblyPath(dll);
string failedHash = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(dll)));
string expectedVersion = args.Length >= 5 ? args[3] : "0.1.55.0";
string expectedHash = args.Length >= 5 ? args[4].ToUpperInvariant() : "B94B1B68C882DC04BDF9395888B731DE457AC9B526DEF7B83C6FC3F68CA2D08E";
if (expectedHash.Length != 64 || !expectedHash.All(Uri.IsHexDigit) ||
    assembly.GetName().Version.ToString() != expectedVersion || failedHash != expectedHash)
    throw new InvalidOperationException("Failed binary differs from explicitly pinned version/hash; this is not a corrected-candidate activation test.");
var type = assembly.GetType("ByzantineUnits.FireSiphonerRange", true);
var method = type.GetMethod("RequireUnchanged", BindingFlags.NonPublic | BindingFlags.Static)
    ?? throw new InvalidOperationException("This audit reproducer requires the failed entry guard, not a corrected release.");
var guard = method.CreateDelegate<ImageGuard>();
string nativePath = args.Length == 6 ? Path.GetFullPath(args[5]) : Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll");
byte[] file = File.ReadAllBytes(nativePath);
string nativeHash = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(file));
using var pe = new PEReader(new MemoryStream(file));
byte[] image = new byte[pe.PEHeaders.PEHeader.SizeOfImage];
Array.Copy(file, image, pe.PEHeaders.PEHeader.SizeOfHeaders);
foreach (var section in pe.PEHeaders.SectionHeaders)
    Array.Copy(file, section.PointerToRawData, image, section.VirtualAddress, section.SizeOfRawData);
IntPtr buffer = Marshal.AllocHGlobal(image.Length);
int passed = 0;
try
{
    Marshal.Copy(image,0,buffer,image.Length);
    foreach (int site in new[] { 0x18E9A0,0x171049,0x196280 })
    {
        guard(buffer,image,site);
        passed++;
        Console.WriteLine("PASS actual " + expectedVersion + " guard accepts pristine entry " + site.ToString("X"));
    }
    // Representative relative-jump detour. Its address is deliberately synthetic;
    // evidence of the installed owner's real detour comes from the dependency audit.
    int planner = 0x196280;
    Marshal.WriteByte(buffer,planner,0xE9);
    bool rejected = false;
    string reason = "";
    try { guard(buffer,image,planner); }
    catch (InvalidOperationException ex)
    {
        reason = ex.Message;
        rejected = reason == "Fire Siphoner approach site already changed at 196280";
    }
    if (!rejected) throw new Exception("FAIL modified planner entry did not reproduce captured constructor failure");
    passed++;
    Console.WriteLine("PASS actual " + expectedVersion + " guard rejects patched planner with captured failure reason");
    Marshal.WriteByte(buffer,planner,image[planner]);
    guard(buffer,image,planner);
    passed++;
    Console.WriteLine("PASS restored pristine planner is accepted");
    File.WriteAllText(args[2], JsonSerializer.Serialize(new {
        schema="fire_startup_guard_reproduction/1", failedVersion=assembly.GetName().Version.ToString(),
        pluginSha256=failedHash, nativeSha256=nativeHash,
        tests=passed, actualProductionGuardExecuted=true, changedPlannerRejected=true, reason,
        fixture="mapped disk image plus representative synthetic detour opcode",
        limits="No game process, real hook constructor, dependency detour callback or path traversal executed.",
        correctedCandidateTested=false
    }, new JsonSerializerOptions { WriteIndented=true }) + "\n");
}
finally { Marshal.FreeHGlobal(buffer); }
delegate void ImageGuard(IntPtr imageBase, ReadOnlySpan<byte> image, int entry);
