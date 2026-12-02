using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Collections.Generic;
using ByzantineGoodsIntegration;
using SHCDESE.EventAPI.Buildings;

internal static class Checks
{
    private static int assertions;
    private static string game;
    private static string[] extraArmorers = new string[0];
    private static void Require(bool condition, string message)
    { assertions++; if (!condition) throw new Exception("FAILED: " + message); }
    private static void Reject(Action action, string message)
    {
        bool failed = false;
        try { action(); } catch { failed = true; }
        Require(failed, message);
    }
    private static string Hash(string file)
    { using (var sha = SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(file))).Replace("-", "").ToLowerInvariant(); }
    private static int Main(string[] args)
    {
        try { Run(args); return 0; }
        catch (Exception ex) { Console.Error.WriteLine(ex); return 1; }
    }
    private static void Run(string[] args)
    {
        game = args[0];
        extraArmorers = args.Skip(1).ToArray();
        AppDomain.CurrentDomain.AssemblyResolve += (sender, e) => {
            string file = new AssemblyName(e.Name).Name + ".dll";
            foreach (string dir in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed" })
            {
                string path = Path.Combine(game, dir, file);
                if (File.Exists(path)) return Assembly.LoadFrom(path);
            }
            return null;
        };
        StateChecks();
        PublishedViewModelChecks();
        HookChecks();
        ShippedContractChecks();
        Console.WriteLine("PASS: " + assertions + " policy/persistence/published-VM/managed-hook assertions. Native worker boundary is simulated; GoodsPanel/AllNone runtime behavior is not exercised. Shipped contracts are checked as metadata. No game launch or writes.");
    }
    private static void StateChecks()
    {
        var state = new MediumGoodsState();
        Require(state.TradingAllowed(true), "unrestricted legacy map stays enabled");
        Require(!state.TradingAllowed(false), "restricted legacy map does not silently gain a new tradable good");
        state.SetRule(TradeRule.Allowed);
        Require(state.TradingAllowed(false), "explicit Medium rule independent of restricted native goods");
        state.SetRule(TradeRule.Disabled);
        Require(!state.TradingAllowed(true), "Medium disabled independently of unrestricted native goods");
        state.Credit(1, MediumCounter.Produced, 2); state.Credit(1, MediumCounter.Bought, 5);
        state.Credit(1, MediumCounter.Sold, 5); state.Credit(1, MediumCounter.Equipped, 1);
        state.Credit(8, MediumCounter.Produced, 3);
        var restored = new MediumGoodsState(); restored.Load(state.Save(true), true);
        for (int owner = 1; owner <= 8; owner++) for (int column = 0; column < 4; column++)
            Require(restored.Count(owner, (MediumCounter)column) == state.Count(owner, (MediumCounter)column), "gameplay counters roundtrip");
        Require(!restored.TradingAllowed(true), "save retains disabled policy");
        restored.Load(state.Save(false), false);
        Require(restored.Count(1, MediumCounter.Produced) == 0 && !restored.TradingAllowed(true), "map saves retain rule but never seed gameplay statistics");
        restored.Load(state.Save(true), false);
        Require(restored.Count(1, MediumCounter.Produced) == 0, "loading a map strips statistics even from wrong-context payload");
        restored.Load(state.Save(true), true); restored.Load(state.Save(true), true);
        Require(restored.Count(1, MediumCounter.Bought) == 5, "duplicate save-load notification does not add statistics");
        restored.Reset(); Require(restored.Rule == TradeRule.Legacy && restored.Count(8, MediumCounter.Produced) == 0, "unload resets policy and all owners");
        Reject(() => state.Credit(0, MediumCounter.Bought, 5), "invalid owner rejected");
        Reject(() => state.Credit(1, MediumCounter.Bought, -5), "negative quantity rejected");
        Reject(() => state.Credit(1, (MediumCounter)4, 5), "unknown counter rejected");
        Reject(() => state.SetRule((TradeRule)3), "unknown rule rejected");
        foreach (var payload in new[] { new byte[0], state.Save(true).Concat(new byte[] {0}).ToArray(), state.Save(true).Take(20).ToArray() })
        {
            Reject(() => restored.Load(payload, true), "invalid length rejected");
            Require(restored.Corrupt && !restored.TradingAllowed(true), "corrupt payload fails closed");
            Reject(() => restored.Save(true), "corrupt payload not replaced during save");
        }
        var wrongSchema = state.Save(true); wrongSchema[4] = 2;
        Reject(() => restored.Load(wrongSchema, true), "future schema rejected");
        var negative = state.Save(true); for (int n = 9; n < 17; n++) negative[n] = 255;
        Reject(() => restored.Load(negative, true), "negative saved statistic rejected");
        restored.Load(state.Save(true), true); Require(!restored.Corrupt, "valid load recovers corruption state");
        long[,] snapshot = state.Snapshot(); state.Reset(); Require(snapshot[1, 0] == 2, "result snapshot survives unload without shared mutation");
        var session = new MediumGoodsSession();
        session.State.Credit(1, MediumCounter.Produced, 3);
        session.State.Credit(3, MediumCounter.Produced, 7);
        session.ObserveResultPlayer(3);
        session.ObserveResultPlayer(null);
        Require(session.ResultPlayer == 3, "an unavailable player sample leaves the current slot intact");
        session.Unload();
        session.ObserveResultPlayer(1);
        session.Unload();
        Require(session.Results()[1, 0] == 3, "Pre/Post unload retains final results once");
        Require(session.ResultPlayer == 3 && session.Results()[session.ResultPlayer, 0] == 7,
            "results after teardown use the completed mission's local slot when the engine reports a different valid slot");
        Require(session.State.Count(1, MediumCounter.Produced) == 0 && session.State.Rule == TradeRule.Legacy, "unload clears active gameplay state");
        session.BeginLoad();
        session.ObserveResultPlayer(9);
        Require(session.ResultPlayer == 1 && session.Results()[1, 0] == 0,
            "new map with no custom payload resets the local slot and does not inherit old counters");
        session.Load(restored.Save(true), true); session.Unload(); session.BeginLoad(); session.Load(restored.Save(true), true);
        Require(session.Results()[1, 0] == 2, "duplicate load plus unload/load sequence retains save counters");
    }
    private static void PublishedViewModelChecks()
    {
        CrusaderDE.MainViewModel.Reset();
        try
        {
            var reader = new PublishedViewModel();
            CrusaderDE.MainViewModel.ThrowOnConstruction = CrusaderDE.MainViewModel.ThrowOnGetter = true;
            Require(reader.ReadLoaded() == null, "not-ready VM is not constructed");
            CrusaderDE.MainViewModel.viewModelLoaded = true;
            Require(reader.ReadLoaded() == null, "loaded flag before publication remains unavailable");
            Require(CrusaderDE.MainViewModel.ConstructorCalls == 0 && CrusaderDE.MainViewModel.GetterCalls == 0,
                "unavailable reads never invoke constructor or lazy getter");

            CrusaderDE.MainViewModel.Reset();
            bool observedBeforePublication = false;
            CrusaderDE.MainViewModel.DuringConstruction = () => {
                observedBeforePublication = CrusaderDE.MainViewModel.viewModelLoaded && reader.ReadLoaded() == null;
            };
            var first = new CrusaderDE.MainViewModel();
            CrusaderDE.MainViewModel.DuringConstruction = null;
            Require(observedBeforePublication, "constructor readiness flag does not publish a partially constructed VM");
            Require(reader.ReadLoaded() == null, "completed but unpublished VM remains unavailable");
            CrusaderDE.MainViewModel.Publish(first);
            Require(ReferenceEquals(reader.ReadLoaded(), first), "published VM becomes available without reader recreation");
            var replacement = new CrusaderDE.MainViewModel();
            CrusaderDE.MainViewModel.Publish(replacement);
            Require(ReferenceEquals(reader.ReadLoaded(), replacement), "replacement publication is read without retaining the prior VM");
            CrusaderDE.MainViewModel.Publish(null);
            Require(reader.ReadLoaded() == null, "cleared publication is unavailable");
            CrusaderDE.MainViewModel.Publish(first);
            Require(ReferenceEquals(reader.ReadLoaded(), first), "publication after a clear recovers");
            CrusaderDE.MainViewModel.viewModelLoaded = false;
            Require(reader.ReadLoaded() == null, "readiness gate also protects an existing published value");
            CrusaderDE.MainViewModel.viewModelLoaded = true;
            CrusaderDE.MainViewModel.ThrowOnConstruction = CrusaderDE.MainViewModel.ThrowOnGetter = true;
            int constructors = CrusaderDE.MainViewModel.ConstructorCalls;
            Require(ReferenceEquals(reader.ReadLoaded(), first), "ready read bypasses throwing constructor and getter");
            Require(CrusaderDE.MainViewModel.ConstructorCalls == constructors && CrusaderDE.MainViewModel.GetterCalls == 0,
                "all production-reader accesses avoid the lazy getter and new VM construction");

            CrusaderDE.MainViewModel.viewModelLoaded = false;
            RequirePublishedContractRejected(null, "missing field metadata refuses reader initialization");
            RequirePublishedContractRejected(typeof(CrusaderDE.MainViewModel).GetField("viewModelLoaded",
                BindingFlags.Public | BindingFlags.Static | BindingFlags.DeclaredOnly), "incompatible field metadata refuses reader initialization");
            RequirePublishedContractRejected(typeof(CrusaderDE.PublishedViewModelLookalike).GetField("instance",
                BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.DeclaredOnly), "a lookalike owner cannot satisfy the publication contract");
            CrusaderDE.MainViewModel.viewModelLoaded = true;
            Require(ReferenceEquals(new PublishedViewModel().ReadLoaded(), first), "rejected metadata does not mutate the valid publication");
            Require(typeof(PublishedViewModel).GetFields(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)
                .All(field => field.FieldType != typeof(CrusaderDE.MainViewModel)), "reader stores no VM reference");
        }
        finally { CrusaderDE.MainViewModel.Reset(); }
    }
    private static void RequirePublishedContractRejected(FieldInfo field, string message)
    {
        bool rejected = false;
        try { new PublishedViewModel(field); }
        catch (InvalidOperationException ex) { rejected = ex.Message.Contains("MainViewModel observer contract changed"); }
        Require(rejected, message);
    }
    private static void HookChecks()
    {
        var boundary = new ByzantineArmorerUI.MediumEconomy();
        var state = new MediumGoodsState(); state.SetRule(TradeRule.Disabled);
        // The old path has no custom policy/counters. Record concrete RED
        // behavior before installing the production candidate hooks.
        Require(boundary.IsTradeAvailable(out _, out _), "baseline exposes policy bypass");
        boundary.Finish = true; boundary.WorkerStep();
        Require(state.Count(1, MediumCounter.Produced) == 0, "baseline misses completed Medium production statistics");
        Console.WriteLine("BASELINE RED: disabled Medium still available; completed batch absent from custom statistics.");
        boundary = new ByzantineArmorerUI.MediumEconomy();
        var ownAssembly = Assembly.GetExecutingAssembly();
        var contract = new ArmorerContract(ownAssembly, typeof(AddGoodToGoodsyardEventArgs), Hash(ownAssembly.Location));
        var errors = new List<Exception>(); object gate = new object();
        using (var hooks = new EconomyHooks(contract, state, gate, () => state.TradingAllowed(true), () => 1, errors.Add))
        {
            Require(!boundary.IsTradeAvailable(out int owner, out string reason) && owner == 1 && reason.Contains("scenario"), "registered availability route enforces policy");
            Require(!boundary.Trade(true, 5, out _) && boundary.TradeCalls == 0, "direct trade cannot bypass rule");
            Require(state.Count(1, MediumCounter.Bought) == 0, "blocked buy not credited");
            state.SetRule(TradeRule.Allowed); boundary.NativeAvailable = false;
            Require(!boundary.IsTradeAvailable(out _, out reason) && reason == "Native unavailable", "native prerequisite/reason preserved");
            boundary.NativeAvailable = true; boundary.RejectTrade = true;
            Require(!boundary.Trade(true, 5, out _) && boundary.TradeCalls == 1, "failed native trade forwards once");
            Require(state.Count(1, MediumCounter.Bought) == 0, "failed buy not credited");
            boundary.RejectTrade = false;
            Require(boundary.Trade(true, 5, out _) && state.Count(1, MediumCounter.Bought) == 5, "successful five-unit buy credited once");
            Require(boundary.Trade(false, 5, out _) && state.Count(1, MediumCounter.Sold) == 5, "successful sale credited once");
            Require(boundary.Trade(true, 25, out _) && state.Count(1, MediumCounter.Bought) == 30, "Shift lot preserved");
            state.SetRule(TradeRule.Disabled);
            Require(boundary.ConsumeReserved(1, "byzantine:icon_bearer", 42) && state.Count(1, MediumCounter.Equipped) == 1, "trade restriction does not prohibit equipped stock");
            Require(!boundary.ConsumeReserved(1, "byzantine:icon_bearer", 0) && state.Count(1, MediumCounter.Equipped) == 1, "failed recruitment not credited");
            boundary.Finish = true; boundary.WorkerStep();
            Require(boundary.WorkerCalls == 1 && boundary.AddCalls == 1 && state.Count(1, MediumCounter.Produced) == 2, "registered worker and add hooks credit real transition");
            boundary.WorkerStep(); Require(state.Count(1, MediumCounter.Produced) == 2, "ready batch not credited twice");
            boundary.Finish = false; boundary.Pick = true; boundary.WorkerStep();
            Require(state.Count(1, MediumCounter.Produced) == 3, "native productivity bonus credited once at pickup");
            boundary.WorkerStep(); Require(state.Count(1, MediumCounter.Produced) == 3, "carried batch not credited twice");
            var failedOutput = new ByzantineArmorerUI.MediumEconomy { Finish = true, FailOutput = true };
            failedOutput.WorkerStep(); Require(state.Count(1, MediumCounter.Produced) == 3, "aborted output does not count as production");
            var throws = new ByzantineArmorerUI.MediumEconomy { Finish = true, ThrowWorker = true };
            Reject(throws.WorkerStep, "native exception propagation preserved");
            Require(throws.WorkerCalls == 1 && state.Count(1, MediumCounter.Produced) == 3, "failed worker forwarded once and no credit");
            var fresh = new ByzantineArmorerUI.MediumEconomy { Finish = true };
            fresh.WorkerStep(); Require(state.Count(1, MediumCounter.Produced) == 5, "observation scope restored after native exception");
            var inner = new ByzantineArmorerUI.MediumEconomy { Finish = true };
            var outer = new ByzantineArmorerUI.MediumEconomy { Finish = true, Nested = inner.WorkerStep };
            outer.WorkerStep(); Require(state.Count(1, MediumCounter.Produced) == 9, "nested worker scopes preserve both identities");
            int before = boundary.AddCalls; boundary.UnrelatedAdd();
            Require(boundary.AddCalls == before + 1 && errors.Count == 0, "unrelated native add forwarded without observer errors");
        }
        Require(boundary.IsTradeAvailable(out _, out _), "disposing detours restores native availability");
        long count = state.Count(1, MediumCounter.Bought); boundary.Trade(true, 5, out _);
        Require(state.Count(1, MediumCounter.Bought) == count, "disposing detours stops custom statistics");
    }
    private static void ShippedContractChecks()
    {
        string armorerPath = Path.Combine(game, "BepInEx/plugins/ByzantineArmorerUI/ByzantineArmorerUI.dll");
        var armorer = Assembly.LoadFrom(armorerPath);
        var contract = new ArmorerContract(armorer, typeof(AddGoodToGoodsyardEventArgs));
        Require(contract.Economy.FullName == "ByzantineArmorerUI.MediumEconomy", "actual installed Armorer private hooks and fields match pinned contract");
        ArmorerContract.RequireHash(Path.Combine(game, "Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll"), ArmorerContract.ManagedHash);
        Require(true, "actual managed native UI hash matches");
        // FWP-D1-02. RED: SE's KillSwitch preloader leaves Assembly-CSharp loaded from memory, which
        // has no Location; hashing it fails as in the live log. GREEN: BepInEx's ManagedPath, which
        // the plugin now hashes, names the game's Managed folder, whose file matches the pin.
        string managedFile = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Managed", "Assembly-CSharp.dll");
        var inMemory = Assembly.Load(File.ReadAllBytes(managedFile));
        Require(inMemory.Location == "", "an in-memory Assembly-CSharp has an empty Location");
        // Metadata only: never read actual target field values or invoke its getter/constructor.
        var viewModel = inMemory.GetType("CrusaderDE.MainViewModel", true);
        var published = viewModel.GetField("instance", BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.DeclaredOnly);
        Require(published != null && published.DeclaringType == viewModel && published.IsStatic && published.IsPrivate &&
            published.FieldType == viewModel, "actual shipped VM publication field matches the reader contract");
        var loaded = viewModel.GetField("viewModelLoaded", BindingFlags.Static | BindingFlags.Public | BindingFlags.DeclaredOnly);
        Require(loaded != null && loaded.DeclaringType == viewModel && loaded.IsStatic && loaded.IsPublic &&
            loaded.FieldType == typeof(bool), "actual shipped VM readiness flag matches the reader contract");
        bool emptyPath = false;
        try { ArmorerContract.RequireHash(inMemory.Location, ArmorerContract.ManagedHash); } catch (ArgumentException) { emptyPath = true; }
        Require(emptyPath, "RED: hashing the empty Location throws ArgumentException (live: Path is empty)");
        var paths = Type.GetType("BepInEx.Paths, BepInEx", true);
        paths.GetMethod("SetExecutablePath", BindingFlags.Static | BindingFlags.NonPublic)
            .Invoke(null, new object[] { Path.Combine(game, "Stronghold Crusader Definitive Edition.exe"), null, null, null });
        string managedPath = (string)paths.GetProperty("ManagedPath").GetValue(null);
        Require(string.Equals(Path.GetFullPath(Path.Combine(managedPath, "Assembly-CSharp.dll")), Path.GetFullPath(managedFile), StringComparison.OrdinalIgnoreCase),
            "BepInEx Paths.ManagedPath names the game's Managed folder");
        ArmorerContract.RequireHash(Path.Combine(managedPath, "Assembly-CSharp.dll"), ArmorerContract.ManagedHash);
        Require(true, "GREEN: the on-disk file at Paths.ManagedPath matches the pin");
        Reject(() => ArmorerContract.RequireHash(armorerPath, new string('0', 64)), "changed dependency fails before attaching any hook");
        // A staged build must satisfy the same pinned contract as the installed dependency.
        string installedHash = Hash(armorerPath);
        foreach (string candidate in extraArmorers)
        {
            var staged = Assembly.LoadFile(Path.GetFullPath(candidate));
            string stagedHash = Hash(candidate);
            Require(new ArmorerContract(staged, typeof(AddGoodToGoodsyardEventArgs)).Economy.Assembly == staged,
                "staged Armorer " + stagedHash.Substring(0, 12) + " matches the pinned contract");
            if (stagedHash == installedHash) continue;
            bool rejected = false;
            try { _ = new ArmorerContract(staged, typeof(AddGoodToGoodsyardEventArgs), installedHash); }
            catch (InvalidDataException) { rejected = true; }
            Require(rejected, "a staged Armorer is refused when only the installed build's hash is allowed");
        }
    }
}
