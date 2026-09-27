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
Console.WriteLine("HORSE COAT CHECKS PASSED");
