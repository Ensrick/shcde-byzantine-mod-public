using ByzantineHorse;
using System;
using System.IO;
using System.Linq;

static void Must(bool condition, string message)
{
    if (!condition) throw new Exception(message);
}

var original = new HorseCoatState();
HorseCoat[] first = Enumerable.Range(1, 4).Select(id => original.Assign(id, 1)).ToArray();
Must(first.Distinct().Count() == 4, "a bag repeated a coat before all four appeared");
Must(original.Assign(1, 1) == first[0], "duplicate receipt changed an assigned coat");
Must(original.Count == 4, "duplicate receipt added a second ID");
HorseCoat[] second = Enumerable.Range(5, 4).Select(id => original.Assign(id, 1)).ToArray();
Must(second.Distinct().Count() == 4, "reshuffle did not contain every coat");
HorseCoat[] player2 = Enumerable.Range(100, 2).Select(id => original.Assign(id, 2)).ToArray();
Must(player2[0] != player2[1], "a second player's bag repeated immediately");
byte[] saved = original.Save();
var reloaded = new HorseCoatState();
reloaded.Load(saved);
Must(reloaded.Count == 10 && Enumerable.Range(1, 4).All(id => reloaded.GetOrBay(id) == first[id - 1]),
    "exact coats did not survive save/load");
HorseCoat[] player2Rest = Enumerable.Range(102, 2).Select(id => reloaded.Assign(id, 2)).ToArray();
Must(player2.Concat(player2Rest).Distinct().Count() == 4, "part-used bag did not survive save/load");
Must(reloaded.GetOrBay(2000) == HorseCoat.Bay, "an old save without a coat should render Bay");
byte[] bad = (byte[])saved.Clone();
bad[0] = 0;
try { reloaded.Load(bad); throw new Exception("corrupt payload was accepted"); }
catch (InvalidDataException) { }
Must(reloaded.Count == 12, "a rejected payload changed live assignments");
Must(reloaded.Remove(1) && !reloaded.Has(1), "deleted unit kept its coat");
reloaded.Clear();
Must(reloaded.Count == 0, "map unload kept exact coats");

static void CheckCataphractCycle(CataphractAppearance[] cycle)
{
    Must(cycle.Length == 56, "Cataphract cycle length changed");
    for (int offset = 0; offset < 56; offset += 2)
        Must(cycle.Skip(offset).Take(2).Select(a => a.Weapon).Distinct().Count() == 2,
            "a weapon pair repeated a weapon");
    for (int offset = 0; offset < 56; offset += 4)
        Must(cycle.Skip(offset).Take(4).Select(a => a.Coat).Distinct().Count() == 4,
            "a horse quartet repeated a coat");
    for (int offset = 0; offset < 56; offset += 7)
        Must(cycle.Skip(offset).Take(7).Count(a => a.Lamellar == CataphractLamellar.Gold) == 1,
            "a seven-card block did not contain exactly one gold set");
    for (int offset = 0; offset < 56; offset += 8)
        Must(cycle.Skip(offset).Take(8).Select(a => a.Combination).Distinct().Count() == 8,
            "an eight-card block omitted a horse/weapon combination");
    Must(cycle.Count(a => a.Lamellar == CataphractLamellar.Gold) == 8,
        "56 Cataphracts did not contain eight gold sets");
    for (int combo = 0; combo < 8; combo++)
    {
        Must(cycle.Count(a => a.Combination == combo && a.Lamellar == CataphractLamellar.Gold) == 1,
            "gold set did not cover each horse/weapon combination once");
        Must(cycle.Count(a => a.Combination == combo && a.Lamellar == CataphractLamellar.Steel) == 6,
            "steel set did not cover each horse/weapon combination six times");
    }
}

for (int seed = 0; seed < 16; seed++)
{
    var variants = new CataphractVariantState(new Random(seed));
    CataphractAppearance[] cycle = Enumerable.Range(1, 56).Select(id => variants.Assign(id, 1)).ToArray();
    CheckCataphractCycle(cycle);
    Must(variants.Assign(1, 1).Card == cycle[0].Card && variants.Count == 56,
        "a duplicate Cataphract receipt consumed a card");
    CheckCataphractCycle(Enumerable.Range(57, 56).Select(id => variants.Assign(id, 1)).ToArray());
    CheckCataphractCycle(Enumerable.Range(1000, 56).Select(id => variants.Assign(id, 2)).ToArray());
}

var sourceVariants = new CataphractVariantState(new Random(1701));
CataphractAppearance[] beforeSave = Enumerable.Range(1, 23).Select(id => sourceVariants.Assign(id, 1)).ToArray();
var loadedVariants = new CataphractVariantState(new Random(999));
byte[] midCycleSave = sourceVariants.Save();
loadedVariants.Load(midCycleSave);
Must(loadedVariants.Count == 23 && Enumerable.Range(1, 23).All(id =>
    loadedVariants.GetOrDefault(id).Card == beforeSave[id - 1].Card),
    "exact Cataphract variants did not survive save/load");
byte[] brokenDeck = (byte[])midCycleSave.Clone();
brokenDeck[brokenDeck.Length - 1] = 255;
try { loadedVariants.Load(brokenDeck); throw new Exception("invalid Cataphract bag was accepted"); }
catch (InvalidDataException) { }
try { loadedVariants.Load(midCycleSave.Take(midCycleSave.Length - 1).ToArray());
    throw new Exception("truncated Cataphract bag was accepted"); }
catch (InvalidDataException) { }
Must(loadedVariants.Count == 23, "rejected Cataphract bags changed live assignments");
CataphractAppearance[] sourceRest = Enumerable.Range(24, 33).Select(id => sourceVariants.Assign(id, 1)).ToArray();
CataphractAppearance[] loadedRest = Enumerable.Range(24, 33).Select(id => loadedVariants.Assign(id, 1)).ToArray();
Must(sourceRest.Select(a => a.Card).SequenceEqual(loadedRest.Select(a => a.Card)),
    "part-used 56-card bag did not survive save/load");
CheckCataphractCycle(beforeSave.Concat(loadedRest).ToArray());

var oldCoats = new HorseCoatState();
HorseCoat[] old = Enumerable.Range(101, 3).Select(id => oldCoats.Assign(id, 2)).ToArray();
loadedVariants.Load(oldCoats.Save());
Must(loadedVariants.Count == 3 && Enumerable.Range(101, 3).All(id =>
    loadedVariants.GetOrDefault(id).Coat == old[id - 101] &&
    loadedVariants.GetOrDefault(id).Weapon == CataphractWeapon.Native &&
    loadedVariants.GetOrDefault(id).Lamellar == CataphractLamellar.Steel),
    "v1 horse coats did not migrate without changing existing weapons");
CheckCataphractCycle(Enumerable.Range(200, 56).Select(id => loadedVariants.Assign(id, 2)).ToArray());

byte[] malformed = loadedVariants.Save();
malformed[0] = 0;
int countBeforeReject = loadedVariants.Count;
try { loadedVariants.Load(malformed); throw new Exception("corrupt Cataphract payload was accepted"); }
catch (InvalidDataException) { }
Must(loadedVariants.Count == countBeforeReject, "a rejected Cataphract payload changed live assignments");
Must(loadedVariants.Remove(101) && !loadedVariants.Has(101), "deleted Cataphract kept its appearance");
loadedVariants.Clear();
Must(loadedVariants.Count == 0, "map unload kept exact Cataphract appearances");
Console.WriteLine("HORSE COAT AND CATAPHRACT VARIANT CHECKS PASSED");
