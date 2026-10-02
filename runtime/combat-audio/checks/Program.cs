using ByzantineCombatAudio;
using System;
using System.Collections.Generic;
using System.Threading.Tasks;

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
