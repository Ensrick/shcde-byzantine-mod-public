using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using ByzantineUnits;

int checks = 0;
void Check(bool ok, string name) { checks++; if (!ok) throw new Exception(name); }
bool Available(int slot) => slot >= SentinelMeleeAnimation.First && slot <= SentinelMeleeAnimation.MaxSlot;
int global = Enumerable.Range(1, 100).First(g => SentinelSlots.Pattern(g) == 0);
var trace = new List<object>();
for (int pattern = 0; pattern < 7; pattern++)
{
    int g = Enumerable.Range(1, 1000).First(g => SentinelSlots.Pattern(g) == pattern);
    foreach (int owner in new[] {106, 107})
    for (int facing = 0; facing < 8; facing++)
    {
        var state = new SentinelMeleeAnimation.State();
        for (int tick = 0; tick < 320; tick++)
        {
            // Feed the native ping-pong images, including alternate 10/11/12.
            int[] carrier = {1,2,3,4,5,6,6,6,5,4,3,2,1,10,11,12,11,10};
            int native = 784 + carrier[(tick / 4) % carrier.Length] * 8 + facing;
            int slot = SentinelMeleeAnimation.ArtSlot(ref state, tick, g, owner, native, facing, 800, Available);
            int phase = tick % 160;
            int stage = phase < 64 ? 0 : phase < 80 ? 1 : phase < 144 ? 2 : 3;
            int local = phase - new[] {0,64,80,144}[stage];
            int count = new[] {64,16,64,16}[stage];
            int first = new[] {28672,29696,29184,29824}[stage];
            string action = new[] {"chop","chop_to_sweep","sweep","sweep_to_chop"}[stage];
            Check(slot == first + pattern * 2048 + local * 8 + facing, "continuous native-independent forward playback");
            int repaint = SentinelMeleeAnimation.ArtSlot(ref state, tick, g, owner, native, facing, 800, Available);
            Check(repaint == slot, "paint/pause does not advance time");
            if (pattern == 0 && owner == 106 && facing == 3)
            {
                trace.Add(new {tick, cycle = (tick / 160) * 4 + stage,
                    action, phase = local, slot,
                    source_u = stage == 1 || stage == 3 ? (double)(local+1)/17 : (double)local/(count-1)});
            }
        }
        // A different unit cannot inherit the previous unit's elapsed action.
        Check(SentinelMeleeAnimation.ArtSlot(ref state, 400, g + 1000, owner, 800, facing, 800, Available) ==
            28672 + SentinelSlots.Pattern(g+1000)*2048+facing, "global reuse resets");
        Check(SentinelMeleeAnimation.ArtSlot(ref state, 10, g + 1000, owner, 800, facing, 800, Available) ==
            28672 + SentinelSlots.Pattern(g+1000)*2048+facing, "simulation rewind resets");
        Check(SentinelMeleeAnimation.ArtSlot(ref state, 11, g + 1000, 11, 688, facing, 688, Available) == 688, "cancel to idle");
        Check(SentinelMeleeAnimation.ArtSlot(ref state, 12, g + 1000, owner, 800, facing, 800, Available) ==
            28672 + SentinelSlots.Pattern(g+1000)*2048+facing, "re-entry starts full action");
    }
}
foreach (int owner in new[] {0,2,8,11,101,108,109,122,123,124,125})
{
    var state = new SentinelMeleeAnimation.State();
    Check(SentinelMeleeAnimation.ArtSlot(ref state, 0, global, owner, 800, 3, 42, Available) == 42, "unowned action unchanged");
}
foreach (int native in new[] {0,688,791,888,1000})
{
    var state = new SentinelMeleeAnimation.State();
    Check(SentinelMeleeAnimation.ArtSlot(ref state, 0, global, 106, native, 3, 42, Available) == 42, "native action ownership");
}
foreach (int missing in new[] {28672,29184,29695,28675,29696,29824,29951})
{
    var state = new SentinelMeleeAnimation.State();
    Check(SentinelMeleeAnimation.ArtSlot(ref state, 0, global, 106, 800, 3, 42,
        s => Available(s) && s != missing) == 42, "missing full bank/current pose falls back");
}
if (args.Length != 1) throw new Exception("Pass output trace path");
File.WriteAllText(args[0], JsonSerializer.Serialize(new {
    schema = "animation_playback/1", selector = "compiled SentinelMeleeAnimation.ArtSlot",
    tick_hz = 40, samples = trace,
    contracts = new[] {
        new {action="chop", duration_s=1.6, minimum_unique_phases=64, minimum_pose_hz=40,
            source_sha256="bcc10e450c943d454439b952c8487784a304dc601ce7b131753bf856d8d64f4a"},
        new {action="sweep", duration_s=1.6, minimum_unique_phases=64, minimum_pose_hz=40,
            source_sha256="68159ae5d115eeb727cfe6106c5d8448192c2a27e5449feda320dcd781964f09"},
        new {action="chop_to_sweep", duration_s=.4, minimum_unique_phases=16, minimum_pose_hz=40,
            source_sha256="bcc10e450c943d454439b952c8487784a304dc601ce7b131753bf856d8d64f4a"},
        new {action="sweep_to_chop", duration_s=.4, minimum_unique_phases=16, minimum_pose_hz=40,
            source_sha256="bcc10e450c943d454439b952c8487784a304dc601ce7b131753bf856d8d64f4a"}
    }
}, new JsonSerializerOptions {WriteIndented=true}));
Console.WriteLine($"Sentinel dense melee: {checks} assertions passed; compiled selector trace emitted.");
