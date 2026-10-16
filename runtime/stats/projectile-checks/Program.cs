using System;
using ByzantineStats;

static class Program
{
    private static int checks;

    private static void Equal<T>(T actual, T expected, string label)
    {
        if (!Equals(actual, expected))
            throw new Exception(label + ": expected " + expected + ", got " + actual);
        checks++;
    }

    private static void Factor(ExactShotKind kind, ExactShotTarget target,
        int liveDamage, int expectedDamage)
    {
        bool changed = ExactProjectileRules.TryFactor(kind, target, out int num, out int den);
        Equal(changed, expectedDamage != liveDamage, kind + "/" + target + " exception");
        Equal(ExactProjectileRules.Scale(liveDamage, num, den), expectedDamage,
            kind + "/" + target + " damage");
    }

    private static void Main()
    {
        // Source + projectile global IDs must both survive a successful spawn receipt.
        var tracker = new ExactShotTracker();
        var first = new ExactShot(81, 9001, 42, 7001, 1, ExactShotKind.SentinelArrow);
        Equal(tracker.Record(first), true, "record valid exact arrow");
        Equal(tracker.TryMatch(81, 9001, 42, 42, 1, out var matched), true,
            "match global/source/type");
        Equal(matched.SourceGlobal, 7001u, "spawn-time shooter identity retained");
        Equal(tracker.TryMatch(81, 9001, 43, 42, 1, out _), false,
            "event attacker mismatch");
        Equal(tracker.TryMatch(81, 9001, 42, 43, 1, out _), false,
            "native projectile source mismatch");
        Equal(tracker.TryMatch(81, 9001, 42, 42, 38, out _), false,
            "projectile type mismatch");
        Equal(tracker.TryMatch(81, 9002, 42, 42, 1, out _), false,
            "recycled projectile slot rejected");
        Equal(tracker.Count, 0, "stale record forgotten on global mismatch");
        Equal(tracker.Record(new ExactShot(81, 9003, 42, 7002, 1,
            ExactShotKind.BorderRiderArrow)), true, "replacement shot recorded");
        Equal(tracker.TryMatch(81, 9001, 42, 42, 1, out _), false,
            "old global cannot inherit replacement");
        Equal(tracker.Record(new ExactShot(82, 0, 42, 7001, 1,
            ExactShotKind.SentinelArrow)), false, "zero projectile global rejected");
        Equal(tracker.Record(new ExactShot(82, 9004, 42, 0, 1,
            ExactShotKind.SentinelArrow)), false, "zero source global rejected");
        Equal(tracker.Record(new ExactShot(6000, 9004, 42, 7001, 1,
            ExactShotKind.SentinelArrow)), false, "out-of-range projectile slot rejected");
        tracker.Record(first);
        Equal(tracker.Retire(81, 9001), true, "native delete verified by global ID");
        Equal(tracker.TryMatch(81, 9001, 42, 42, 1, out _), false,
            "verified delete clears exact attribution");
        tracker.Record(first);
        Equal(tracker.Retire(81, 9002), false, "stale delete detected by global ID");
        Equal(tracker.Count, 0, "stale delete also clears record conservatively");
        tracker.Record(first);
        tracker.Forget(81); // ordinary next spawn
        Equal(tracker.Count, 0, "ordinary spawn clears exact attribution");
        tracker.Record(first);
        tracker.Clear(); // map unload/load/save
        Equal(tracker.Count, 0, "map transition clears in-flight attribution");

        // These are exception ratios, applied to an already-modified live damage value.
        Factor(ExactShotKind.SentinelArrow, ExactShotTarget.Crossbowman, 1500, 2813);
        Factor(ExactShotKind.SentinelArrow, ExactShotTarget.HorseArcher, 1250, 938);
        Factor(ExactShotKind.SentinelArrow, ExactShotTarget.Maceman, 1000, 750);
        Factor(ExactShotKind.SentinelArrow, ExactShotTarget.CamelLancer, 1250, 938);
        Factor(ExactShotKind.SentinelArrow, ExactShotTarget.HeavyCamel, 250, 600);
        Factor(ExactShotKind.SentinelArrow, ExactShotTarget.Other, 1000, 750);
        Factor(ExactShotKind.VanguardJavelin, ExactShotTarget.HorseArcher, 3000, 3600);
        Factor(ExactShotKind.VanguardJavelin, ExactShotTarget.CamelLancer, 3000, 3600);
        Factor(ExactShotKind.VanguardJavelin, ExactShotTarget.HeavyCamel, 300, 360);
        Factor(ExactShotKind.VanguardJavelin, ExactShotTarget.Knight, 200, 240);
        Factor(ExactShotKind.VanguardJavelin, ExactShotTarget.Other, 2500, 3000);
        Factor(ExactShotKind.BorderRiderArrow, ExactShotTarget.Knight, 250, 188);
        Equal(ExactProjectileRules.Scale(2400, 3750, 1500), 6000,
            "Tweaker-adjusted live hit still receives exact-attacker multiplier");
        Equal(ExactProjectileRules.Scale(0, 6, 1), 0, "zero native damage stays zero");
        Equal(ExactProjectileRules.Scale(int.MaxValue, 6, 1), int.MaxValue,
            "large damage saturates without overflow");
        Console.WriteLine("Exact projectile checks passed: " + checks);
    }
}
