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
        for (int tick = 0; tick < 336; tick++)
        {
            // Feed the native ping-pong images, including alternate 10/11/12.
            int[] carrier = {1,2,3,4,5,6,6,6,5,4,3,2,1,10,11,12,11,10};
            int native = 784 + carrier[(tick / 4) % carrier.Length] * 8 + facing;
            int slot = SentinelMeleeAnimation.ArtSlot(ref state, tick, g, owner, native, facing, 800, Available);
            int phase = tick % 168;
            int stage = phase < 64 ? 0 : phase < 72 ? 1 : phase < 160 ? 2 : 3;
            int local = phase - new[] {0,64,72,160}[stage];
            int count = new[] {64,8,88,8}[stage];
            int first = new[] {14336,15552,14848,15616}[stage];
            string action = new[] {"chop","chop_to_sweep","sweep","sweep_to_chop"}[stage];
            Check(slot == first + pattern * 2048 + local * 8 + facing, "continuous native-independent forward playback");
            int repaint = SentinelMeleeAnimation.ArtSlot(ref state, tick, g, owner, native, facing, 800, Available);
            Check(repaint == slot, "paint/pause does not advance time");
            if (pattern == 0 && owner == 106 && facing == 3)
            {
                trace.Add(new {tick, cycle = (tick / 168) * 4 + stage,
                    action, phase = local, slot,
                    source_u = stage == 1 || stage == 3 ? (double)(local+1)/9 : (double)local/(count-1)});
            }
        }
        // A different unit cannot inherit the previous unit's elapsed action.
        Check(SentinelMeleeAnimation.ArtSlot(ref state, 400, g + 1000, owner, 800, facing, 800, Available) ==
            14336 + SentinelSlots.Pattern(g+1000)*2048+facing, "global reuse resets");
        Check(SentinelMeleeAnimation.ArtSlot(ref state, 10, g + 1000, owner, 800, facing, 800, Available) ==
            14336 + SentinelSlots.Pattern(g+1000)*2048+facing, "simulation rewind resets");
        Check(SentinelMeleeAnimation.ArtSlot(ref state, 11, g + 1000, 11, 688, facing, 688, Available) == 688, "cancel to idle");
        Check(SentinelMeleeAnimation.ArtSlot(ref state, 12, g + 1000, owner, 800, facing, 800, Available) ==
            14336 + SentinelSlots.Pattern(g+1000)*2048+facing, "re-entry starts full action");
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
foreach (int missing in new[] {14336,14848,15551,14339,15552,15616,15679})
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
            source_sha256="ef4bcafa5b7baa9ebab7708f0d53e1ab697bec3cdd6e6a601c6f3cc5f43bef01"},
        new {action="sweep", duration_s=2.2, minimum_unique_phases=88, minimum_pose_hz=40,
            source_sha256="83daa247fbe7da72f152dc6ded2a06ac35389d060db31fe220e74d0090e62421"},
        new {action="chop_to_sweep", duration_s=.2, minimum_unique_phases=8, minimum_pose_hz=40,
            source_sha256="ef4bcafa5b7baa9ebab7708f0d53e1ab697bec3cdd6e6a601c6f3cc5f43bef01"},
        new {action="sweep_to_chop", duration_s=.2, minimum_unique_phases=8, minimum_pose_hz=40,
            source_sha256="ef4bcafa5b7baa9ebab7708f0d53e1ab697bec3cdd6e6a601c6f3cc5f43bef01"}
    }
}, new JsonSerializerOptions {WriteIndented=true}));
Console.WriteLine($"Sentinel dense melee: {checks} assertions passed; compiled selector trace emitted.");
