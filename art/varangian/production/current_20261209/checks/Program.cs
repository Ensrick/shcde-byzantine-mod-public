using System;
using System.Linq;
using ByzantineUnits;

const int sample = 100_000;
var counts = new int[VarangianAppearance.BankCount];
for (int global = 1; global <= sample; global++)
    counts[VarangianAppearance.BankFor(global)]++;

Require(VarangianAppearance.BankFor(0) == 0 && VarangianAppearance.BankFor(-1) == 0, "Preview uses steel petals");
Require(counts.Length == 10, "Five patterns and two finishes");
Require(counts.Sum() == sample && counts.All(count => count > 0), "All appearances reachable");
double gold = Enumerable.Range(0, counts.Length).Where(bank => VarangianAppearance.Finish(bank) == "gilded")
    .Sum(bank => counts[bank]) / (double)sample;
Require(Math.Abs(gold - 1.0 / 7) < .005, "Gilding stays close to the Cataphract frequency");
foreach (var group in Enumerable.Range(0, counts.Length).GroupBy(VarangianAppearance.Pattern))
    Require(group.Count() == 2 && Math.Abs(group.Sum(bank => counts[bank]) / (double)sample - .2) < .005,
        "Each shield pattern remains equally likely");
for (int global = sample; global > 0; global--)
    counts[VarangianAppearance.BankFor(global)]--;
Require(counts.All(count => count == 0), "Read order does not affect bank selection");
Require(VarangianAppearance.BankFor(int.MaxValue) is >= 0 and < 10, "Largest valid game ID");
var before = new UnitIdentities();
Require(UnitCatalog.TryFind("byzantine:varangian", "sword_shield", out UnitVariant sword), "Sword loadout");
Require(before.Add(317, sword), "Store exact Varangian identity");
var after = new UnitIdentities();
after.Load(before.Save());
Require(after.TryGet(317, out UnitVariant reloaded) && ReferenceEquals(sword, reloaded)
    && !after.TryGet(318, out _), "Save reload restores precisely the Varangian identity");
Console.WriteLine($"Appearance policy passed for {sample} exact IDs. Gilding {gold:P2}.");

if (args.Length > 0)
{
    Require(args.Length == 3, "Supply the carrier atlas, loadout name and expected frame count");
    Require(UnitCatalog.TryFind("byzantine:varangian", args[1], out UnitVariant variant), "Exact Varangian loadout");
    VerifiedAtlas atlas = AtlasManifest.ReadVerified(args[0], variant);
    Require(atlas.Frames.Count == int.Parse(args[2]), "All expected carrier frames pass the production verifier");
    Require(atlas.Manifest.TeamColour == "source mask red preserved", "Native team-color mask retained");
    Console.WriteLine($"{variant.DisplayName} verified {atlas.Frames.Count} native DDS carrier records.");
}

static void Require(bool passed, string message)
{
    if (!passed) throw new InvalidOperationException(message);
}
