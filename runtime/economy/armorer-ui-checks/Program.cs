using System;
using System.IO;
using System.Linq;
using ByzantineArmorerUI;

internal static class Program
{
    private static int checks;
    private static void Check(bool result, string message)
    { if (!result) throw new Exception(message); checks++; }
    // Optional arguments (stage.py passes all three): --plugin <built ByzantineArmorerUI.dll>,
    // --satellite <built ByzantineArmorerUI.SharedStorage.dll>, --apishared-capable <dir with an APIShared NativeStorage pair>,
    // --apishared-incapable <dir with APIShared 0.73.4>.
    private static void Main(string[] args)
    {
        var store = new ArmorerSelection();
        var a = new ArmorerIdentity(100, 1); var b = new ArmorerIdentity(101, 1);
        var enemy = new ArmorerIdentity(100, 2);
        Check(store.Get(a) == ArmorChoice.Heavy, "Old saves/new Armorers must default to Heavy.");
        Check(store.Select(a, a, 1, true, ArmorChoice.Medium), "Own Armorer selection.");
        Check(store.Get(a) == ArmorChoice.Medium && store.Get(b) == ArmorChoice.Heavy, "Per-building isolation.");
        Check(store.Get(enemy) == ArmorChoice.Heavy, "Owner identity isolation.");
        Check(!store.Select(a, b, 1, true, ArmorChoice.Heavy), "Stale click after selected slot changes.");
        Check(!store.Select(a, new ArmorerIdentity(200, 1), 1, true, ArmorChoice.Heavy), "Reused slot cannot change new building.");
        Check(!store.Select(a, enemy, 1, true, ArmorChoice.Heavy), "Ownership change cannot reuse displayed identity.");
        Check(!store.Select(enemy, enemy, 1, true, ArmorChoice.Medium), "Enemy ownership rejected.");
        Check(!store.Select(a, a, 1, false, ArmorChoice.Heavy), "Nonselectable/report/multiplayer rejects writes.");
        Check(!store.Select(a, a, 1, true, (ArmorChoice)7), "Invalid mode rejected.");
        Check(!store.Select(default, default, 1, true, ArmorChoice.Medium), "Empty identity rejected.");
        Check(!store.Select(new ArmorerIdentity(1, 9), new ArmorerIdentity(1, 9), 9, true, ArmorChoice.Medium), "Invalid owner rejected.");
        Check(store.Get(a) == ArmorChoice.Medium, "Rejected actions preserve choice.");
        byte[] saved = store.Save(); var loaded = new ArmorerSelection(); loaded.Load(saved);
        Check(loaded.Get(a) == ArmorChoice.Medium && loaded.Get(b) == ArmorChoice.Heavy, "Save/load preserves own choices only.");
        Check(saved.SequenceEqual(loaded.Save()), "Stable serialization.");
        loaded.Select(b,b,1,true,ArmorChoice.Medium);
        var reverse = new ArmorerSelection(); reverse.Select(b,b,1,true,ArmorChoice.Medium); reverse.Select(a,a,1,true,ArmorChoice.Medium);
        Check(loaded.Save().SequenceEqual(reverse.Save()), "Save ordering independent of click order.");
        foreach (byte[] corrupt in new[]{ saved.Take(3).ToArray(), saved.Take(saved.Length-1).ToArray(), saved.Concat(new byte[]{0}).ToArray(), Corrupt(saved,4,99),Corrupt(saved,8,255),Corrupt(saved,12,0),Corrupt(saved,16,9),Corrupt(saved,17,3) })
        {
            bool rejected=false;
            try { loaded.Load(corrupt); } catch (Exception ex) when (ex is IOException || ex is InvalidDataException) { rejected=true; }
            Check(rejected, "Malformed save rejected.");
            Check(loaded.Get(a)==ArmorChoice.Medium && loaded.Get(b)==ArmorChoice.Medium,"Malformed load atomic.");
        }
        byte[] duplicate = loaded.Save(); Array.Copy(duplicate,12,duplicate,18,6);
        bool dupRejected=false;try { loaded.Load(duplicate); } catch (InvalidDataException) { dupRejected=true; }
        Check(dupRejected,"Duplicate identity rejected.");
        Check(store.Select(a,a,1,true,ArmorChoice.Heavy) && store.Get(a)==ArmorChoice.Heavy,"Heavy restores default selection.");
        Check(store.Save().Length==12,"Heavy does not leave unnecessary records.");
        loaded.Clear();Check(loaded.Get(a)==ArmorChoice.Heavy,"Unload clears map selections.");
        loaded.Load(saved);loaded.Load(null);Check(loaded.Get(a)==ArmorChoice.Heavy,"Save with no UI data defaults to Heavy.");
        Console.WriteLine($"Armorer selection checks passed: {checks}. No native game process launched.");
        MediumChecks.Run();
        DualPathChecks.Run();
        VisualChecks.Run();
        MarketChecks.Run();
        StartupChecks.Run();
        ArchiveChecks.Run();
        string plugin = Arg(args, "--plugin"), capable = Arg(args, "--apishared-capable"), incapable = Arg(args, "--apishared-incapable");
        if (capable != null && incapable != null) ProbeChecks.Run(capable, incapable);
        else Console.WriteLine("Medium capability probe checks skipped: pass --apishared-capable and --apishared-incapable.");
        if (plugin != null) IlIsolationChecks.Run(plugin, Arg(args, "--satellite"));
        else Console.WriteLine("Medium assembly isolation checks skipped: pass --plugin <built ByzantineArmorerUI.dll> [--satellite <dll>].");
    }
    private static string Arg(string[] args, string name)
    { int i = Array.IndexOf(args, name); return i >= 0 && i + 1 < args.Length ? args[i + 1] : null; }
    private static byte[] Corrupt(byte[] source,int offset,byte value) { var c=(byte[])source.Clone();c[offset]=value;return c; }
}
