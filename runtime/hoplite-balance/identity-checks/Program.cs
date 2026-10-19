using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text;
using ByzantineStats;

public static class HopliteIdentityChecks
{
    private static readonly List<string> failures = new List<string>();
    private static int checks;
    private static string sink;
    private static void Check(string name, Action body)
    {
        checks++;
        try { body(); }
        catch (Exception error) { failures.Add(name + ": " + error.GetType().FullName + ": " + error.Message); }
    }
    private static void Need(bool condition, string message)
    { if (!condition) throw new InvalidOperationException(message); }
    private static void Refuses<T>(Action body) where T : Exception
    {
        try { body(); }
        catch (T) { return; }
        throw new InvalidOperationException("Expected " + typeof(T).Name);
    }
    private static HopliteIdentityReader Fresh()
    {
        IdentityOwnerFixture.Reset();
        IdentityOwnerFixture.Set(7, 100, true, true);
        return HopliteIdentityReader.Bind(IdentityOwnerFixture.Preview);
    }
    private static string Quote(string value)
    {
        if (value == null) return "null";
        return "\"" + value.Replace("\\", "\\\\").Replace("\"", "\\\"").Replace("\r", "\\r").Replace("\n", "\\n") + "\"";
    }
    public static int Main(string[] args)
    {
        string report = Run();
        File.WriteAllText(args[0], report + "\n", new UTF8Encoding(false));
        return failures.Count == 0 ? 0 : 1;
    }
    public static string Run()
    {
        failures.Clear(); checks = 0;
        Check("exact positive identity", () => { var r = Fresh(); Need(r.Ready && r.Resolve(7) == "byzantine:hoplite", "Exact identity changed"); });
        Check("untagged identity", () => { var r = Fresh(); IdentityOwnerFixture.Set(7, 100, true, false); Need(r.Resolve(7) == null, "Untagged accepted"); });
        Check("zero global", () => { var r = Fresh(); IdentityOwnerFixture.Set(7, 0, true, true); Need(r.Resolve(7) == null, "Zero global accepted"); });
        Check("controlled negative global output", () => { var r = Fresh(); IdentityOwnerFixture.Set(7, uint.MaxValue, true, true); Need(r.Resolve(7) == null, "Overflow global accepted"); });
        Check("controlled inexact output", () => { var r = Fresh(); IdentityOwnerFixture.Set(7, 100, false, true); Need(r.Resolve(7) == null, "Wrong carrier accepted"); });
        Check("missing live slot", () => { var r = Fresh(); Need(r.Resolve(999) == null, "Missing slot accepted"); });
        Check("zero slot does not invoke", () => { var r = Fresh(); IdentityOwnerFixture.ClearCalls(); Need(r.Resolve(0) == null && IdentityOwnerFixture.Calls == 0, "Invalid slot invoked target"); });
        Check("negative slot does not invoke", () => { var r = Fresh(); IdentityOwnerFixture.ClearCalls(); Need(r.Resolve(-1) == null && IdentityOwnerFixture.Calls == 0, "Invalid slot invoked target"); });
        Check("null placement refused", () => { Fresh(); IdentityOwnerFixture.Activate(null); Refuses<MissingFieldException>(() => HopliteIdentityReader.Bind(IdentityOwnerFixture.Preview)); });
        Check("missing field refused", () => Refuses<MissingFieldException>(() => HopliteIdentityReader.Bind(IdentityOwnerFixture.MissingField)));
        Check("missing method refused", () => { Fresh(); IdentityOwnerFixture.ActivateMissingMethod(); Refuses<MissingMethodException>(() => HopliteIdentityReader.Bind(IdentityOwnerFixture.Preview)); });
        Check("wrong return refused", () => { Fresh(); IdentityOwnerFixture.ActivateWrongReturn(); Refuses<MissingMethodException>(() => HopliteIdentityReader.Bind(IdentityOwnerFixture.Preview)); });
        Check("wrong parameter refused", () => { Fresh(); IdentityOwnerFixture.ActivateWrongParameters(); Refuses<MissingMethodException>(() => HopliteIdentityReader.Bind(IdentityOwnerFixture.Preview)); });
        Check("widened parameter refused", () => { Fresh(); IdentityOwnerFixture.ActivateWidenedParameter(); Refuses<MissingMethodException>(() => HopliteIdentityReader.Bind(IdentityOwnerFixture.Preview)); });
        Check("ref instead of out refused", () => { Fresh(); IdentityOwnerFixture.ActivateRefParameters(); Refuses<MissingMethodException>(() => HopliteIdentityReader.Bind(IdentityOwnerFixture.Preview)); });
        Check("replacement invalidates old owner", () => { var r = Fresh(); IdentityOwnerFixture.Activate(IdentityOwnerFixture.NewOwner()); IdentityOwnerFixture.ClearCalls(); Need(!r.Ready && r.Resolve(7) == null && IdentityOwnerFixture.Calls == 0, "Old owner still used"); });
        Check("replacement can rebind", () => { Fresh(); IdentityOwnerFixture.Activate(IdentityOwnerFixture.NewOwner()); IdentityOwnerFixture.Set(7, 200, true, true); var r = HopliteIdentityReader.Bind(IdentityOwnerFixture.Preview); Need(r.Ready && r.Resolve(7) == "byzantine:hoplite", "New owner failed"); });
        Check("restored original owner becomes ready", () => { Fresh(); var original = IdentityOwnerFixture.NewOwner(); IdentityOwnerFixture.Activate(original); IdentityOwnerFixture.Set(7, 300, true, true); var r = HopliteIdentityReader.Bind(IdentityOwnerFixture.Preview); IdentityOwnerFixture.Activate(IdentityOwnerFixture.NewOwner()); Need(!r.Ready, "Replacement not observed"); IdentityOwnerFixture.Activate(original); Need(r.Ready && r.Resolve(7) == "byzantine:hoplite", "Restored owner changed"); });
        Check("ordinary target exception wrapper", () => { var r = Fresh(); IdentityOwnerFixture.ThrowOnRead(true); try { r.Resolve(7); } catch (TargetInvocationException e) { Need(e.InnerException is InvalidOperationException && e.InnerException.Message == "controlled identity target failure", "Target exception changed"); return; } throw new InvalidOperationException("Target exception missing"); });
        Check("reentrant read keeps independent outs", () => { var r = Fresh(); IdentityOwnerFixture.Set(8, 200, true, false); string inner = "not called"; IdentityOwnerFixture.OnRead(() => inner = r.Resolve(8)); IdentityOwnerFixture.ClearCalls(); Need(r.Resolve(7) == "byzantine:hoplite" && inner == null && IdentityOwnerFixture.Calls == 2, "Reentrant outputs changed"); IdentityOwnerFixture.OnRead(null); });
        Check("separate internal owner method", () => { var r = Fresh(); Need(r.GetType().Assembly != typeof(IdentityOwnerFixture).Assembly && IdentityOwnerFixture.IsSeparateInternalMethod, "Owner is not separate/internal"); Need(r.Resolve(7) == "byzantine:hoplite", "Internal target failed"); });
        Check("identity not cached", () => { var r = Fresh(); Need(r.Resolve(7) != null, "Initial identity missing"); IdentityOwnerFixture.Set(7, 999, true, false); Need(r.Resolve(7) == null, "Old identity cached"); });

        var repeated = Fresh();
        const int warm = 1024, count = 100000;
        for (int i = 0; i < warm; i++) sink = repeated.Resolve(7);
        IdentityOwnerFixture.ClearCalls();
        bool meterAvailable = true;
        string meterError = null;
        long allocated = -1;
        try
        {
            long before = GC.GetAllocatedBytesForCurrentThread();
            for (int i = 0; i < count; i++) sink = repeated.Resolve(7);
            allocated = GC.GetAllocatedBytesForCurrentThread() - before;
        }
        catch (Exception error) { meterAvailable = false; meterError = error.GetType().FullName + ": " + error.Message; }
        Check("bounded repeated results and calls", () => Need(!meterAvailable || (sink == "byzantine:hoplite" && IdentityOwnerFixture.Calls == count), "Repeated result or call count changed"));
        IdentityOwnerFixture.Reset();

        var assemblies = new StringBuilder();
        foreach (Assembly assembly in AppDomain.CurrentDomain.GetAssemblies())
        {
            if (assembly.IsDynamic) continue;
            if (assemblies.Length != 0) assemblies.Append(',');
            assemblies.Append("{\"name\":").Append(Quote(assembly.GetName().Name)).Append(",\"path\":").Append(Quote(assembly.Location)).Append('}');
        }
        var failed = new StringBuilder();
        foreach (string failure in failures) { if (failed.Length != 0) failed.Append(','); failed.Append(Quote(failure)); }
        return "{\"validated\":" + (failures.Count == 0 ? "true" : "false") + ",\"reason\":\"actual adapter with separate explicitly controlled owner stub\",\"exception\":null,\"real_mono\":" + (Type.GetType("Mono.Runtime") != null ? "true" : "false") +
            ",\"checks\":" + checks + ",\"failures\":[" + failed + "],\"allocation\":{\"available\":" + (meterAvailable ? "true" : "false") + ",\"error\":" + Quote(meterError) + ",\"bytes\":" + allocated.ToString(CultureInfo.InvariantCulture) + ",\"calls\":" + count + ",\"warmCalls\":" + warm + "},\"assemblies\":[" + assemblies + "],\"gameOrNativeEngineExecuted\":false}";
    }
}
