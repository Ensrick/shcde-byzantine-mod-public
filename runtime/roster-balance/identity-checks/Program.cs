using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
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
    private static object allocationSink;
    private static bool readySink;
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
        string report = Run();
        File.WriteAllText(args[0], report + "\n", new UTF8Encoding(false));
        return failures.Count == 0 ? 0 : 1;
    }
    public static string Run()
    {
        failures.Clear(); checks = 0;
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

        foreach (string shape in new[] { "global-ref", "state-ref", "facing-ref", "generic", "value-variant", "write-only", "indexed" })
        {
            string selected = shape;
            Check("Units ABI " + shape + " refused", () => { F.Reset(); F.MalformedUnits(selected); Refuses<MissingMemberException>(() => Bind()); });
        }
        Check("Private variant and private getter key", () => { F.Reset(); F.PrivateRecord(7, 107, "byzantine:vanguard", null); var r = Bind(); Need(r.Resolve(7, 107) == "byzantine:vanguard" && r.GetType().Assembly != typeof(F).Assembly, "Separate private getter key failed"); });
        Check("Private variant and private getter loadout", () => { F.Reset(); F.PrivateRecord(7, 107, "byzantine:varangian", "sword_shield"); var r = Bind(); Need(r.Resolve(7, 107) == "byzantine:varangian:sword_shield", "Private getter loadout failed"); });
        Check("Private Key throws closed before Loadout", () => { F.Reset(); F.PrivateRecord(7, 107, "byzantine:vanguard", null); var r = Bind(); F.CaptureLabels(); F.ThrowVariant(true, false); Need(r.Resolve(7, 107) == null && F.Labels == "K", "Private Key throw/gating changed"); });
        Check("Private Loadout throws closed", () => { F.Reset(); F.PrivateRecord(7, 107, "byzantine:vanguard", null); var r = Bind(); F.CaptureLabels(); F.ThrowVariant(false, true); Need(r.Resolve(7, 107) == null && F.Labels == "KL", "Private Loadout throw/order changed"); });
        Check("Units false skips getters", () => { var r = Fresh(); F.UnitRecord(7, 107, "byzantine:vanguard", null, false); F.CaptureLabels(); Need(r.Resolve(7, 107) == null && F.Labels == "", "False result invoked getters"); });
        Check("Units nonpositive global skips getters", () => { var r = Fresh(); F.UnitRecord(7, 0, "byzantine:vanguard", null); F.CaptureLabels(); Need(r.Resolve(7, 107) == null && F.Labels == "", "Nonpositive global invoked getters"); });
        Check("Units wrong global skips getters", () => { var r = Fresh(); F.UnitRecord(7, 999, "byzantine:vanguard", null); F.CaptureLabels(); Need(r.Resolve(7, 107) == null && F.Labels == "", "Wrong global invoked getters"); });
        Check("Units null skips getters", () => { var r = Fresh(); F.UnitRecord(7, 107, null, null, true, true); F.CaptureLabels(); Need(r.Resolve(7, 107) == null && F.Labels == "", "Null variant invoked getters"); });
        Check("Units successful getter order", () => { var r = Fresh(); F.UnitRecord(7, 107, "byzantine:vanguard", null); F.CaptureLabels(); Need(r.Resolve(7, 107) == "byzantine:vanguard" && F.Labels == "KL", "Getters not Key then Loadout once"); });
        Check("Units target failure skips getters", () => { var r = Fresh(); F.Throw(2, true); F.CaptureLabels(); Need(r.Resolve(7, 107) == null && F.Labels == "" && F.Calls(2) == 1, "Target exception leaked or repeated"); });
        Check("Units reentrant independent outputs", () => { var r = Fresh(); F.UnitRecord(7, 107, "byzantine:vanguard", null); F.UnitRecord(8, 108, "byzantine:varangian", "sword_shield"); string inner = null; F.OnUnitsRead(() => inner = r.Resolve(8, 108)); Need(r.Resolve(7, 107) == "byzantine:vanguard" && inner == "byzantine:varangian:sword_shield" && F.Calls(2) == 2, "Units reentrant outputs changed"); });
        Check("Units identity not cached", () => { var r = Fresh(); F.UnitRecord(7, 107, "byzantine:vanguard", null); Need(r.Resolve(7, 107) == "byzantine:vanguard", "Initial Units identity missing"); F.UnitRecord(7, 999, "byzantine:vanguard", null); Need(r.Resolve(7, 107) == null && F.Calls(2) == 2, "Old Units identity cached"); });

        Check("Ready live toggles each poll", () => { var r = Fresh(); F.ClearReadyCalls(); Need(r.Ready && F.ReadyCalls == 1, "Initial Ready poll"); F.Ready(false); Need(!r.Ready && F.ReadyCalls == 2, "False state was cached"); F.Ready(true); Need(r.Ready && F.ReadyCalls == 3, "True state was cached"); F.Ready(false); Need(!r.Ready && F.ReadyCalls == 4, "Later false was cached"); NoCalls(); });
        for (int kind = 0; kind < 3; kind++)
        {
            int selected = kind;
            Check("Ready owner short circuit and restoration " + kind, () => { var r = Fresh(); F.Ready(false); object original = F.Owner(selected); F.ClearReadyCalls(); F.Replace(selected); Need(!r.Ready && F.ReadyCalls == 0, "Replaced owner called captured getter"); F.Activate(selected, original); Need(!r.Ready && F.ReadyCalls == 1, "Restored owner ignored live false"); F.Ready(true); Need(r.Ready && F.ReadyCalls == 2, "Restored owner did not poll again"); NoCalls(); });
        }
        Check("Ready target failure polls once and closes", () => { var r = Fresh(); F.ThrowReady(true); F.ClearReadyCalls(); Need(!r.Ready && F.ReadyCalls == 1, "Throwing Ready count changed"); Need(r.Resolve(7, 107) == null && F.ReadyCalls == 2, "Resolve did not poll failing getter once"); NoCalls(); });
        Check("Private Ready getter polls without caching", () => { F.Reset(); F.PrivateRecord(7, 107, "byzantine:vanguard", null); var r = Bind(); F.ClearReadyCalls(); Need(r.Ready && F.ReadyCalls == 1, "Private Ready poll failed"); Need(r.Resolve(7, 107) == "byzantine:vanguard" && F.ReadyCalls == 2, "Private Ready was cached"); });
        foreach (string shape in new[] { "ready-indexed", "ready-write-only" })
        {
            string selected = shape;
            Check("Ready ABI " + shape + " refused", () => { F.Reset(); F.MalformedUnits(selected); Refuses<MissingMemberException>(() => Bind()); });
        }

        var metrics = new StringBuilder();
        long previewBytes = -1, unitsBytes = -1;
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
            if (scenario == 0) previewBytes = bytes;
            if (scenario == 2) unitsBytes = bytes;
            Need(sink == (scenario == 0 ? "byzantine:hoplite" : scenario == 1 ? "byzantine:border_rider" : null), "Repeated result changed");
            Need(F.Calls(0) == 100000 && F.Calls(1) == (scenario == 0 ? 0 : 100000) && F.Calls(2) == (scenario == 2 ? 100000 : 0), "Repeated owner call counts changed");
            if (metrics.Length != 0) metrics.Append(',');
            metrics.Append("{\"label\":").Append(Quote(label)).Append(",\"calls\":100000,\"bytes\":").Append(bytes.ToString(CultureInfo.InvariantCulture)).Append('}');
        }
        var readiness = Fresh();
        for (int n = 0; n < 1024; n++) readySink = readiness.Ready;
        F.ClearReadyCalls();
        long readyBefore = GC.GetAllocatedBytesForCurrentThread();
        for (int n = 0; n < 100000; n++) readySink = readiness.Ready;
        long readyBytes = GC.GetAllocatedBytesForCurrentThread() - readyBefore;
        Need(readySink && F.ReadyCalls == 100000, "Repeated Ready polls/result changed");
        NoCalls();
        long meterBefore = GC.GetAllocatedBytesForCurrentThread();
        for (int n = 0; n < 1024; n++) allocationSink = new byte[128];
        long allocationControlBytes = GC.GetAllocatedBytesForCurrentThread() - meterBefore;
        GC.KeepAlive(allocationSink);
        bool meterAvailable = allocationControlBytes >= 1024L * 128;
        bool realMono = Type.GetType("Mono.Runtime") != null;
        if (!realMono) Check("Units miss near Preview allocation", () => Need(meterAvailable && unitsBytes <= previewBytes + 16384, "Units fallback still allocates beyond Ready residual"));
        if (!realMono) Check("Ready-only near zero allocation", () => Need(meterAvailable && readyBytes <= 16384, "Ready getter still boxes each poll"));
        var assemblies = new StringBuilder();
        foreach (Assembly assembly in AppDomain.CurrentDomain.GetAssemblies())
        {
            if (assembly.IsDynamic) continue;
            if (assemblies.Length != 0) assemblies.Append(',');
            assemblies.Append("{\"name\":").Append(Quote(assembly.GetName().Name)).Append(",\"path\":").Append(Quote(assembly.Location)).Append('}');
        }
        var errors = new StringBuilder();
        foreach (string failure in failures) { if (errors.Length != 0) errors.Append(','); errors.Append(Quote(failure)); }
        return "{\"passed\":" + (failures.Count == 0 ? "true" : "false") + ",\"real_mono\":" + (realMono ? "true" : "false") + ",\"checks\":" + checks + ",\"failures\":[" + errors + "],\"allocations\":[" + metrics + "],\"readyAllocation\":{\"calls\":100000,\"getterCalls\":" + F.ReadyCalls + ",\"bytes\":" + readyBytes.ToString(CultureInfo.InvariantCulture) + "},\"allocationCounter\":{\"available\":" + (meterAvailable ? "true" : "false") + ",\"positiveControlBytes\":" + allocationControlBytes.ToString(CultureInfo.InvariantCulture) + ",\"controlObjects\":1024,\"payloadBytesEach\":128},\"assemblies\":[" + assemblies + "],\"nativeOrGameExecuted\":false,\"scope\":\"actual adapter; separate controlled owners and explicit StatProfile label boundary; NET allocations and same-source Mono semantics\"}";
    }
}
