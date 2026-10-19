using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using ByzantineStats;
using F = RosterOwnerFixture;

// Deliberate lookup boundary: known labels only, no native profiles/stats executed.
namespace ByzantineStats
{
    internal sealed class StatProfile
    {
        private static readonly StatProfile profile = new StatProfile();
        private static readonly HashSet<string> known = new HashSet<string> { "byzantine:hoplite", "byzantine:border_rider", "byzantine:vanguard", "byzantine:varangian:sword_shield" };
        internal static bool TryGet(string key, out StatProfile result)
        { bool present = known.Contains(key); result = present ? profile : null; return present; }
    }
}
public static class RosterIdentityChecks
{
    private static int checks;
    private static readonly List<string> failures = new List<string>();
    private static string sink;
    private static void Need(bool value, string message) { if (!value) throw new InvalidOperationException(message); }
    private static void Check(string name, Action run)
    { checks++; try { run(); } catch (Exception error) { failures.Add(name + ": " + error.GetType().Name + ": " + error.Message); } }
    private static void Refuses<T>(Action run) where T : Exception
    { try { run(); } catch (T) { return; } throw new InvalidOperationException("Expected " + typeof(T).Name); }
    private static RosterIdentity Bind() => new RosterIdentity(F.Preview, F.Units);
    private static RosterIdentity Fresh() { F.Reset(); return Bind(); }
    private static void NoCalls() { Need(F.Calls(0) + F.Calls(1) + F.Calls(2) == 0, "Unexpected owner call"); }
    private static void Bad(int kind, string shape) { F.Reset(); F.Malformed(kind, shape); Refuses<MissingMethodException>(() => Bind()); }
    private static string Quote(string s) => s == null ? "null" : "\"" + s.Replace("\\", "\\\\").Replace("\"", "\\\"").Replace("\n", "\\n").Replace("\r", "\\r") + "\"";
    public static int Main(string[] args)
    {
        Check("Hoplite exact", () => { var r = Fresh(); F.PreviewRecord(0, 7, 107, true); Need(r.Resolve(7, 107) == "byzantine:hoplite" && F.Calls(1) == 0 && F.Calls(2) == 0, "Hoplite result/order changed"); });
        Check("Hoplite mismatched global", () => { var r = Fresh(); F.PreviewRecord(0, 7, 999, true); Need(r.Resolve(7, 107) == null, "Global mismatch accepted"); });
        Check("Border exact", () => { var r = Fresh(); F.PreviewRecord(1, 7, 107, true); Need(r.Resolve(7, 107) == "byzantine:border_rider" && F.Calls(0) == 1 && F.Calls(2) == 0, "Border result/order changed"); });
        Check("Hoplite priority", () => { var r = Fresh(); F.PreviewRecord(0, 7, 107, true); F.PreviewRecord(1, 7, 107, true); Need(r.Resolve(7, 107) == "byzantine:hoplite" && F.Calls(1) == 0, "Owner priority changed"); });
        Check("Units key fallback", () => { var r = Fresh(); F.UnitRecord(7, 107, "byzantine:vanguard", null); Need(r.Resolve(7, 107) == "byzantine:vanguard" && F.Calls(0) == 1 && F.Calls(1) == 1 && F.Calls(2) == 1, "Units path changed"); });
        Check("Units loadout fallback", () => { var r = Fresh(); F.UnitRecord(7, 107, "byzantine:varangian", "sword_shield"); Need(r.Resolve(7, 107) == "byzantine:varangian:sword_shield", "Loadout path changed"); });
        Check("Unknown profile rejected", () => { var r = Fresh(); F.UnitRecord(7, 107, "byzantine:unknown", null); Need(r.Resolve(7, 107) == null, "Lookup boundary bypassed"); });
        Check("Units nonpositive global", () => { var r = Fresh(); F.UnitRecord(7, -1, "byzantine:vanguard", null); Need(r.Resolve(7, 107) == null, "Nonpositive Units global accepted"); });
        Check("Units mismatched global", () => { var r = Fresh(); F.UnitRecord(7, 999, "byzantine:vanguard", null); Need(r.Resolve(7, 107) == null, "Wrong Units global accepted"); });
        Check("Units false return", () => { var r = Fresh(); F.UnitRecord(7, 107, "byzantine:vanguard", null, false); Need(r.Resolve(7, 107) == null, "False return accepted"); });
        Check("Units null variant", () => { var r = Fresh(); F.UnitRecord(7, 107, null, null, true, true); Need(r.Resolve(7, 107) == null, "Null variant accepted"); });
        Check("Zero slot", () => { var r = Fresh(); Need(r.Resolve(0, 107) == null, "Zero slot accepted"); NoCalls(); });
        Check("Negative slot", () => { var r = Fresh(); Need(r.Resolve(-1, 107) == null, "Negative slot accepted"); NoCalls(); });
        Check("Zero supplied global", () => { var r = Fresh(); Need(r.Resolve(7, 0) == null, "Zero global accepted"); NoCalls(); });
        Check("Preview zero global", () => { var r = Fresh(); F.PreviewRecord(0, 7, 0, true); Need(r.Resolve(7, 107) == null, "Zero output accepted"); });
        Check("Preview negative global", () => { var r = Fresh(); F.PreviewRecord(0, 7, -1, true); Need(r.Resolve(7, 107) == null, "Negative output accepted"); });
        Check("Preview inexact", () => { var r = Fresh(); F.PreviewRecord(0, 7, 107, false); Need(r.Resolve(7, 107) == null, "Inexact output accepted"); });
        for (int kind = 0; kind < 3; kind++)
        {
            int selected = kind;
            Check("Owner replacement " + kind, () => { var r = Fresh(); F.Replace(selected); Need(!r.Ready && r.Resolve(7, 107) == null, "Replaced owner used"); NoCalls(); });
        }
        Check("Owner restoration", () => { var r = Fresh(); object owner = F.Owner(0); F.PreviewRecord(0, 7, 107, true); F.Replace(0); Need(!r.Ready, "Replacement missed"); F.Activate(0, owner); Need(r.Ready && r.Resolve(7, 107) == "byzantine:hoplite", "Restored owner changed"); });
        Check("Rebind replacement owners", () => { Fresh(); F.Replace(0); F.Replace(1); F.Replace(2); F.PreviewRecord(1, 7, 107, true); var r = Bind(); Need(r.Ready && r.Resolve(7, 107) == "byzantine:border_rider", "Rebind failed"); });
        Check("Units not ready", () => { var r = Fresh(); F.Ready(false); Need(!r.Ready && r.Resolve(7, 107) == null, "Not-ready Units accepted"); NoCalls(); });
        Check("Ready getter throws closed", () => { var r = Fresh(); F.ThrowReady(true); Need(!r.Ready && r.Resolve(7, 107) == null, "Ready exception leaked"); NoCalls(); });
        Check("Hoplite throw no fallthrough", () => { var r = Fresh(); F.Throw(0, true); Need(r.Resolve(7, 107) == null && F.Calls(0) == 1 && F.Calls(1) == 0 && F.Calls(2) == 0, "First-owner exception fell through"); });
        Check("Border throw no Units fallthrough", () => { var r = Fresh(); F.Throw(1, true); Need(r.Resolve(7, 107) == null && F.Calls(0) == 1 && F.Calls(1) == 1 && F.Calls(2) == 0, "Border exception fell through"); });
        Check("Units target throws closed", () => { var r = Fresh(); F.Throw(2, true); Need(r.Resolve(7, 107) == null, "Units exception leaked"); });
        Check("Variant Key throws closed", () => { var r = Fresh(); F.UnitRecord(7, 107, "byzantine:vanguard", null); F.ThrowVariant(true, false); Need(r.Resolve(7, 107) == null, "Key exception leaked"); });
        Check("Variant Loadout throws closed", () => { var r = Fresh(); F.UnitRecord(7, 107, "byzantine:vanguard", null); F.ThrowVariant(false, true); Need(r.Resolve(7, 107) == null, "Loadout exception leaked"); });
        Check("Reentrant independent outputs", () => { var r = Fresh(); F.PreviewRecord(0, 7, 107, true); F.PreviewRecord(1, 8, 108, true); string inner = null; F.OnHopRead(() => inner = r.Resolve(8, 108)); Need(r.Resolve(7, 107) == "byzantine:hoplite" && inner == "byzantine:border_rider" && F.Calls(0) == 2 && F.Calls(1) == 1, "Reentrant outputs changed"); });
        Check("Identity not cached", () => { var r = Fresh(); F.PreviewRecord(0, 7, 107, true); Need(r.Resolve(7, 107) != null, "Initial missing"); F.PreviewRecord(0, 7, 999, true); Need(r.Resolve(7, 107) == null, "Old identity cached"); });
        Check("Missing Preview method refused", () => Bad(0, "missing"));
        Check("Wrong Preview return refused", () => Bad(1, "return"));
        Check("Wrong Preview slot refused", () => Bad(0, "string"));
        Check("Ref global refused", () => Bad(0, "global-ref"));
        Check("Ref exact refused", () => Bad(1, "exact-ref"));
        Check("Widened Hoplite slot refused", () => Bad(0, "long"));
        Check("Widened Border slot refused", () => Bad(1, "long"));
        Check("Named separate owner ABI", () => { var r = Fresh(); Need(F.NamedABI && r.GetType().Assembly != typeof(F).Assembly, "Not separate exact ABI"); });
        Check("Null owner refused", () => { F.Reset(); F.Activate(0, null); Refuses<InvalidOperationException>(() => Bind()); });
        Check("Missing owner field refused", () => { F.Reset(); Refuses<MissingFieldException>(() => new RosterIdentity(F.MissingPreview, F.Units)); });

        var metrics = new StringBuilder();
        for (int scenario = 0; scenario < 3; scenario++)
        {
            var r = Fresh();
            string label = scenario == 0 ? "Hoplite-hit" : scenario == 1 ? "Border-hit" : "Units-miss";
            if (scenario < 2) F.PreviewRecord(scenario, 7, 107, true);
            for (int n = 0; n < 1024; n++) sink = r.Resolve(7, 107);
            F.ClearCalls();
            long before = GC.GetAllocatedBytesForCurrentThread();
            for (int n = 0; n < 100000; n++) sink = r.Resolve(7, 107);
            long bytes = GC.GetAllocatedBytesForCurrentThread() - before;
            Need(sink == (scenario == 0 ? "byzantine:hoplite" : scenario == 1 ? "byzantine:border_rider" : null), "Repeated result changed");
            Need(F.Calls(0) == 100000 && F.Calls(1) == (scenario == 0 ? 0 : 100000) && F.Calls(2) == (scenario == 2 ? 100000 : 0), "Repeated owner call counts changed");
            if (metrics.Length != 0) metrics.Append(',');
            metrics.Append("{\"label\":").Append(Quote(label)).Append(",\"calls\":100000,\"bytes\":").Append(bytes.ToString(CultureInfo.InvariantCulture)).Append('}');
        }
        var errors = new StringBuilder();
        foreach (string failure in failures) { if (errors.Length != 0) errors.Append(','); errors.Append(Quote(failure)); }
        string json = "{\"passed\":" + (failures.Count == 0 ? "true" : "false") + ",\"checks\":" + checks + ",\"failures\":[" + errors + "],\"allocations\":[" + metrics + "],\"nativeOrGameExecuted\":false,\"scope\":\"actual adapter; separate controlled owners and explicit StatProfile label boundary; NET allocations only\"}";
        File.WriteAllText(args[0], json + "\n", new UTF8Encoding(false));
        return failures.Count == 0 ? 0 : 1;
    }
}
