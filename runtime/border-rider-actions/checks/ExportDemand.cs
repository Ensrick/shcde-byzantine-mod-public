using ByzantineBorderRiderActions;
using System.Reflection;
using System.Text.Json;
using Mono.Cecil;

internal static class ExportDemand
{
    internal static void VerifyAtlas(string original, string compact)
    {
        const int phases = 64;
        var originalPixels = Path.Combine(original, "page0.png");
        var compactPixels = Path.Combine(compact, "page0.png");
        var source = AssetContract.Table(File.ReadAllText(Path.Combine(original, "frames.tsv")),
            phases, new() {AssetContract.Size(originalPixels)});
        var result = AssetContract.Table(File.ReadAllText(Path.Combine(compact, "frames.tsv")),
            phases, new() {AssetContract.Size(compactPixels)});
        var actualRects = new HashSet<(int, int, int, int, int)>();
        for (int slot = 0; slot < result.Count; slot++)
        {
            int phase = slot / 8;
            int facing = slot % 8;
            var newRow = result[slot];
            var recorded = source[(phase & ~1) * 8 + facing];
            var alias = result[recorded.Slot];
            var rect = (newRow.Page, newRow.X, newRow.Y, newRow.W, newRow.H);
            if (rect != (alias.Page, alias.X, alias.Y, alias.W, alias.H) ||
                (newRow.W, newRow.H, newRow.PX, newRow.PY, newRow.PPU) !=
                (recorded.W, recorded.H, recorded.PX, recorded.PY, recorded.PPU))
                throw new InvalidDataException($"Alias geometry differs at slot {slot}.");
            actualRects.Add(rect);
        }
        if (actualRects.Count != 256)
            throw new InvalidDataException("Compact horse atlas must contain 256 distinct sprites.");
        Console.WriteLine($"PASS production asset table accepts {result.Count} slots in {actualRects.Count} rectangles; reachable pivots and PPU match.");
    }

    internal static void Write(string path)
    {
        var lower = new SortedSet<int>();
        var upper = new SortedSet<int>();
        const int outputSamples = 64;
        const double tolerance = 0.000001;

        // The lower moving-shot branch only consumes native gait and alternate.
        // A rider shot's progress never feeds back into that calculation.
        for (int gait = 0; gait < 16; gait++)
        for (int facing = 0; facing < 8; facing++)
        for (int aim = 0; aim < 8; aim++)
        {
            foreach (bool alternate in new[] {false, true})
            {
                int targetFacing = (facing - aim + 8) % 8;
                int horseSlot = 272 + gait * 8 + facing;
                int riderSlot = 272 + (gait * 3 % 32) * 8 + targetFacing;
                if (!ActionRouter.Try(199, horseSlot, riderSlot, alternate, false, 0, 0,
                    out Draw draw, .49, outputSamples) || draw.Action != $"moving_aim_{aim}" || draw.Facing != facing)
                    throw new InvalidDataException("Moving lower clock route changed.");
                lower.Add(draw.Phase);
            }
        }
        if (!lower.SetEquals(Enumerable.Range(0,32).Select(n => n*2)))
            throw new InvalidDataException("Moving lower phase budget needs a fresh audit.");

        // These are the current driver clock lengths at 40 simulation ticks
        // per second. Include a small value on each side of exact rational
        // tick fractions to cover floating-point evaluation at map time.
        for (int phase = 1; phase <= 32; phase++)
        {
            int ticksPerKey = phase == 21 ? 4 : phase == 22 || phase == 32 ? 8 : 2;
            for (int tick = 0; tick <= ticksPerKey; tick++)
            {
                double fraction = tick / (double)ticksPerKey;
                foreach (double offset in new[] {-tolerance, 0, tolerance})
                {
                    int slot = 272 + (phase - 1) * 8;
                    foreach (int horse in new[] { 272, 944 })
                    {
                        if (!ActionRouter.Try(194, horse, slot, false, false, 0, 0,
                            out Draw draw, fraction + offset, outputSamples))
                            throw new InvalidDataException("Unexpected upper shot route refusal.");
                        upper.Add(draw.Phase);
                    }
                }
            }
        }

        // Discovery for planning: trace action names in the real compiled
        // route. Sources missing from these sites are left in the release
        // catalogue until their intended behavior is wired or established.
        using var module = ModuleDefinition.ReadModule(typeof(ActionRouter).Assembly.Location);
        var literalStrings = new HashSet<string>(StringComparer.Ordinal);
        foreach (Type type in new[] {typeof(ActionRouter), typeof(Runtime)})
        {
            var routed = module.GetType(type.FullName);
            foreach (var method in routed.Methods.Where(m => m.HasBody))
                foreach (var instruction in method.Body.Instructions)
                    if (instruction.OpCode == Mono.Cecil.Cil.OpCodes.Ldstr && instruction.Operand is string value)
                        literalStrings.Add(value);
        }
        var evidence = new
        {
            schema = "border-rider-render-demand/1",
            movingLowerPhases = lower,
            modeledUpperShotPhases = upper,
            literalActionNames = literalStrings.OrderBy(a => a).ToArray(),
            boundary = "Compiled production selector. Lower gait domain exhausted. Upper uses current driver tick lengths, no native game run."
        };
        using var file = new FileStream(path, FileMode.CreateNew);
        JsonSerializer.Serialize(file, evidence, new JsonSerializerOptions {WriteIndented = true});
        Console.WriteLine($"PASS current moving shot requests {lower.Count}/64 lower phases. Modeled upper clock requests {upper.Count}/64.");
    }
}
