using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using ByzantineStats;

if (args.Length != 1 || !File.Exists(args[0]))
    throw new ArgumentException("Pass the installed CrusaderDETweaker_MeleeDamage.csv path.");

var data = new List<string[]>();
foreach (string line in File.ReadLines(args[0]))
{
    if (string.IsNullOrWhiteSpace(line) || line.TrimStart().StartsWith("#", StringComparison.Ordinal))
        continue;
    data.Add(Array.ConvertAll(line.Split(','), cell => cell.Trim()));
}
if (data.Count < 81) throw new InvalidDataException("Expected header and at least 80 defender rows.");

int spearman = Array.IndexOf(data[0], "CHIMP_TYPE_SPEARMAN");
int pikeman = Array.IndexOf(data[0], "CHIMP_TYPE_PIKEMAN");
if (spearman < 1 || pikeman < 1) throw new InvalidDataException("Missing Spearman/Pikeman attacker columns.");

int checkedRows = 0;
int differentRows = 0;
var differences = new HashSet<string>(StringComparer.Ordinal);
foreach (string[] row in data.GetRange(1, data.Count - 1))
{
    if (row.Length != data[0].Length || !row[0].StartsWith("CHIMP_TYPE_", StringComparison.Ordinal))
        throw new InvalidDataException("Malformed defender row: " + row[0]);
    int native = int.Parse(row[pikeman], CultureInfo.InvariantCulture);
    int desired = int.Parse(row[spearman], CultureInfo.InvariantCulture);
    if (native <= 0 || desired <= 0)
        throw new InvalidDataException("Current fixture has a non-positive melee row: " + row[0]);

    bool overrideHit = DefaultMeleeRow.TrySelect(0, native, desired, 20, 20, out int selected);
    int effective = overrideHit ? selected : native;
    if (effective != desired) throw new Exception("Hoplite differs from live Spearman against " + row[0]);
    if (overrideHit != (native != desired)) throw new Exception("Unexpected rewrite against " + row[0]);
    if (overrideHit) { differentRows++; differences.Add(row[0]); }

    if (DefaultMeleeRow.TrySelect(73, native, desired, 20, 20, out _))
        throw new Exception("Positive explicit damage was rewritten against " + row[0]);
    if (DefaultMeleeRow.TrySelect(0, native, null, 20, 20, out _))
        throw new Exception("Ordinary native row was rewritten against " + row[0]);
    checkedRows++;
}

if (checkedRows != 80 || differentRows != 2 ||
    !differences.SetEquals(new[] { "CHIMP_TYPE_ARAB_SLINGER", "CHIMP_TYPE_TREBUCHET" }))
    throw new Exception("Local melee matrix changed; review the Spearman/Pikeman rows before use.");

// Exact Hoplite targets survive an altered live Pikeman matrix and a prior
// global multiplier; a zero row or damage value fails closed.
if (ProjectileDamageRatio.Scale(1000, 1100, 1000) != 1100 ||
    ProjectileDamageRatio.Scale(3000, 1450, 3000) != 1450 ||
    ProjectileDamageRatio.Scale(2500, 1100, 2500) != 1100 ||
    ProjectileDamageRatio.Scale(3600, 1450, 3600) != 1450 ||
    ProjectileDamageRatio.Scale(3750, 1100, 2500) != 1650 ||
    ProjectileDamageRatio.Scale(0, 1100, 2500) != 0 ||
    ProjectileDamageRatio.Scale(2500, 1100, 0) != 2500 ||
    DefaultMeleeRow.TrySelect(0, 20, 0, 20, 20, out _))
    throw new Exception("Projectile scaling or zero-row fail-closed rule changed.");

Console.WriteLine($"PASS: {checkedRows} defender rows; Spearman exceptions: " +
    string.Join(", ", differences) + "; explicit melee and live-row projectile scaling.");
