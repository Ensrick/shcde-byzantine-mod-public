// Runs the installed production constructor/parser/shuffle in a private process.
// Never calls Install, Unity playback, the hook callback or game startup.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;

internal static class Program
{
    private const BindingFlags All = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
    private static readonly Dictionary<string, string> Assemblies = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
    private static int checks;
    private static void Check(bool value, string message) { if (!value) throw new Exception(message); checks++; }
    private static string Hash(byte[] value) { using (var sha = SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(value)).Replace("-", "").ToLowerInvariant(); }
    private static int Main(string[] args)
    {
        try
        {
            if (args.Length != 2) throw new Exception("BowProbe <game> <bow pack>");
            string game = Path.GetFullPath(args[0]), bank = Path.GetFullPath(args[1]);
            foreach (string directory in new[] { "BepInEx/plugins/000shcdese", "BepInEx/core", "Stronghold Crusader Definitive Edition_Data/Managed" })
                foreach (string file in Directory.GetFiles(Path.Combine(game, directory), "*.dll", SearchOption.AllDirectories))
                    try { string name = AssemblyName.GetAssemblyName(file).Name; if (!Assemblies.ContainsKey(name)) Assemblies.Add(name, file); } catch (BadImageFormatException) { }
            AppDomain.CurrentDomain.AssemblyResolve += (_, e) => Assemblies.TryGetValue(new AssemblyName(e.Name).Name, out string file) ? Assembly.LoadFrom(file) : null;
            string path = Path.Combine(game, "BepInEx/plugins/ByzantineCombatAudio/ByzantineCombatAudio.dll");
            Check(Hash(File.ReadAllBytes(path)) == "93c861f6ee4b1e88416d3323422523a9e4b310f26f9d819713830ff0bb73d573", "Pinned installed production assembly (0.2.0.1, 2026-11-27: info.json release, IL identical to 0.2.0 apart from version strings)");
            Check(Hash(File.ReadAllBytes(bank)) == "d4e0758c5c6719e10b421f93aae3a9095c65a8f488278645698583758cff02fb", "Exact author bow pack");
            Assembly production = Assembly.LoadFrom(path), bep = Assembly.LoadFrom(Assemblies["BepInEx"]);
            object log = Activator.CreateInstance(bep.GetType("BepInEx.Logging.ManualLogSource", true), new object[] { "Offline bow probe" });
            Type route = production.GetType("ByzantineCombatAudio.NativeSfxSwapRoute", true);
            ConstructorInfo ctor = route.GetConstructors(All).Single(c => !c.IsStatic);
            Check(ctor.GetParameters().Length == 4, "Production constructor contract");
            object disabled = ctor.Invoke(new object[] { log, null, null, 0 });
            Check(!(bool)route.GetProperty("HasWork", All).GetValue(disabled), "RED current disabled/missing-bank path has no swap work");
            object missing = ctor.Invoke(new object[] { log, bank + ".missing", null, 0 });
            Check(!(bool)route.GetProperty("HasWork", All).GetValue(missing), "Missing bow pack retains native fallback");
            object enabled = ctor.Invoke(new object[] { log, bank, null, 0 });
            Check((bool)route.GetProperty("HasWork", All).GetValue(enabled), "GREEN restored bank arms production work");
            Check(route.GetField("swordSamples", All).GetValue(enabled) == null, "Sword swaps remain disabled");
            Check(route.GetField("bowCustom", All).GetValue(enabled) == null && route.GetField("hook", All).GetValue(enabled) == null, "No Unity clips or hook created by this probe");
            Array samples = (Array)route.GetField("bowSamples", All).GetValue(enabled);
            Check(samples.Length == 4, "Four custom recordings parsed by installed code");
            var hashes = new HashSet<string>();
            foreach (object sample in samples)
            {
                Type type = sample.GetType();
                int rate = (int)type.GetField("Item1").GetValue(sample);
                short[] pcm = (short[])type.GetField("Item2").GetValue(sample);
                Check(rate == 48000 && pcm.Length > 0 && pcm.Length <= 48000 * 2, "Valid bow dimensions");
                Check(pcm[0] == 0 && pcm[pcm.Length - 1] == 0 && pcm.Max(v => Math.Abs((int)v)) <= 20675, "Fades and peak bounds");
                byte[] bytes = new byte[pcm.Length * 2]; Buffer.BlockCopy(pcm, 0, bytes, 0, bytes.Length); hashes.Add(Hash(bytes));
            }
            Check(hashes.Count == 4, "Four distinct production PCM recordings");
            object shuffle = route.GetField("bowShuffle", All).GetValue(enabled);
            MethodInfo next = shuffle.GetType().GetMethod("Next", All);
            int last = -1;
            for (int bag = 0; bag < 10000; bag++)
            {
                var choices = new HashSet<int>();
                for (int i = 0; i < 8; i++)
                {
                    int value = (int)next.Invoke(shuffle, null);
                    Check(value >= 0 && value < 8 && value != last, "Eight-way rotation/no adjacent repeats");
                    choices.Add(value); last = value;
                }
                Check(choices.Count == 8, "Every bag includes four custom and four native choices");
            }
            Type policy = production.GetType("ByzantineCombatAudio.BowShotPolicy", true);
            MethodInfo release = policy.GetMethod("IsRelease", All);
            string[] names = (string[])policy.GetField("NativeReleaseNames", All).GetValue(null);
            Check(names.Length == 4, "Four named native releases");
            foreach (string name in names) Check((bool)release.Invoke(null, new object[] { name, false }), "Production release inclusion");
            foreach (string name in new[] { "crossbow", "crossbowshoot", "arrowhit", "swclang", "malescream", "Byzantine custom bow release 1", "" })
                Check(!(bool)release.Invoke(null, new object[] { name, false }), "Non-bow cue excluded: " + name);
            foreach (object value in new[] { disabled, missing, enabled }) route.GetMethod("Dispose", All).Invoke(value, null);
            Console.WriteLine("PASS: " + checks + " installed-production bow constructor/parser/rotation/scope checks; RED disabled, GREEN restored. No hook or playback invoked.");
            Console.WriteLine("Limits: Unity clip creation, live hook attachment/coexistence and physical audio require author launch/listening.");
            return 0;
        }
        catch (Exception ex) { Console.Error.WriteLine(ex); return 1; }
    }
}
