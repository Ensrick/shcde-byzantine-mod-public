using ByzantineUnits;
using System;
using System.Collections.Generic;
using System.IO;

var order = new VarangianRecruitmentOrder();
var firstThree = new HashSet<string>(StringComparer.Ordinal);
for (int i = 0; i < 3; i++)
{
    UnitVariant peek = order.Peek(1);
    if (!ReferenceEquals(peek, order.Peek(1))) throw new Exception("A failed receipt advanced the bag.");
    if (!firstThree.Add(peek.Loadout)) throw new Exception("The first paid group repeated a loadout.");
    order.Commit(1, peek);
}
if (firstThree.Count != 3) throw new Exception("Not all three Varangian loadouts were issued.");

// Saving after one accepted purchase must preserve the two unissued choices.
UnitVariant issued = order.Peek(2);
order.Commit(2, issued);
byte[] saved = order.Save();
var restored = new VarangianRecruitmentOrder();
restored.Load(saved);
var remaining = new HashSet<string>(StringComparer.Ordinal);
for (int i = 0; i < 2; i++)
{
    UnitVariant next = restored.Peek(2);
    if (next.Loadout == issued.Loadout || !remaining.Add(next.Loadout))
        throw new Exception("Save/load repeated or lost a pending loadout.");
    restored.Commit(2, next);
}
if (remaining.Count != 2) throw new Exception("The reloaded bag was incomplete.");

// A malformed save must be rejected without changing a live valid bag.
byte[] good = order.Save();
UnitVariant before = order.Peek(3);
bool rejected = false;
try { order.Load(new byte[] { 1, 2, 3 }); }
catch (InvalidDataException) { rejected = true; }
if (!rejected || !ReferenceEquals(before, order.Peek(3)))
    throw new Exception("Malformed state replaced the live bag.");
order.Load(good);
var all = new VarangianRecruitmentOrder();
for (int player = 1; player <= 8; player++)
    for (int group = 0; group < 2; group++)
    {
        var seen = new HashSet<string>(StringComparer.Ordinal);
        for (int n = 0; n < 3; n++)
        {
            UnitVariant variant = all.Peek(player);
            if (!seen.Add(variant.Loadout)) throw new Exception($"Player {player} bag repeated a loadout.");
            all.Commit(player, variant);
        }
        if (seen.Count != 3) throw new Exception($"Player {player} bag was incomplete.");
    }
Console.WriteLine("PASS: Varangian bag preserves three unique loadouts, paid-only advancement, player separation and save/load state.");
