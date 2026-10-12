using System;
using System.Collections.Generic;
using System.Linq;
using ByzantineArmorerUI;

// FWP-D1-02 failure injection. Runs the production ArmorerStartup sequence with
// fakes in place of the game parts. Each fake installs named pieces (native
// detours, managed hooks, save handlers, the API binding, the driver) into one
// ledger; a part that throws first removes its own pieces, as the real
// constructors do. After a failed startup the ledger must be empty.
internal static class StartupChecks
{
    private static int checks;
    private static void Check(bool ok, string why) { if (!ok) throw new Exception("Startup: " + why); checks++; }

    internal static readonly string[] Steps =
        { "selection save", "economy", "recruitment", "rack route", "panel", "market", "driver" };

    private sealed class Ledger
    {
        internal readonly HashSet<string> Live = new HashSet<string>();
        internal readonly List<string> Events = new List<string>();
        internal void Add(string piece) { if (!Live.Add(piece)) throw new Exception("installed twice: " + piece); Events.Add("+" + piece); }
        internal void Remove(string piece) { if (!Live.Remove(piece)) throw new Exception("removed twice or never installed: " + piece); Events.Add("-" + piece); }
        internal void RemoveIfLive(string piece) { if (Live.Contains(piece)) Remove(piece); }
        // Every removal takes the most recently installed live piece (last in, first out).
        internal bool LastInFirstOut()
        {
            var stack = new Stack<string>();
            foreach (string e in Events)
            {
                if (e[0] == '+') stack.Push(e.Substring(1));
                else if (stack.Count == 0 || stack.Pop() != e.Substring(1)) return false;
            }
            return stack.Count == 0;
        }
    }

    private sealed class FakePart : IDisposable
    {
        private readonly Ledger ledger;
        private readonly string[] pieces;
        internal int Disposed;
        internal bool ThrowOnDispose;
        internal FakePart(Ledger ledger, string[] pieces, Exception fail)
        {
            this.ledger = ledger; this.pieces = pieces;
            int installed = 0;
            try
            {
                foreach (string piece in pieces)
                {
                    // A failing part fails after installing part of its own pieces.
                    if (fail != null && installed == pieces.Length / 2) throw fail;
                    ledger.Add(piece); installed++;
                }
                if (fail != null) throw fail;
            }
            catch { for (int i = installed - 1; i >= 0; i--) ledger.Remove(pieces[i]); throw; }
        }
        public void Dispose()
        {
            Disposed++;
            if (ThrowOnDispose) throw new InvalidOperationException("injected dispose failure");
            for (int i = pieces.Length - 1; i >= 0; i--) ledger.Remove(pieces[i]);
        }
    }

    private sealed class FakeParts : IArmorerStartupParts
    {
        internal readonly Ledger Ledger = new Ledger();
        internal readonly Dictionary<string, FakePart> Parts = new Dictionary<string, FakePart>();
        internal string FailAt;
        internal Exception Failure = new ArgumentException("Path is empty");
        internal string ThrowOnDisposeOf;
        private Exception FailFor(string step) => step == FailAt ? Failure : null;
        private void Single(string step, string piece) { if (step == FailAt) throw Failure; Ledger.Add(piece); }
        private IDisposable Part(string step, params string[] pieces)
        {
            var part = new FakePart(Ledger, pieces, FailFor(step)) { ThrowOnDispose = step == ThrowOnDisposeOf };
            Parts[step] = part; return part;
        }
        public void RegisterSelectionSave() => Single("selection save", "save:ByzantineArmorerUI");
        public void UnregisterSelectionSave() => Ledger.Remove("save:ByzantineArmorerUI");
        public IDisposable StartEconomy(ReadOnlySpan<byte> image)
        {
            if (image.Length != 3) throw new Exception("image span not forwarded");
            return Part("economy", "native:0x13CF30 worker", "native:0xC6EA0 capacity", "native:0xC6FC0 free",
                "event:goodsyard add", "event:bonus yield", "event:building delete", "event:unit delete", "save:ByzantineMediumEconomy");
        }
        public void BindRecruitment() => Single("recruitment", "api:MediumRecruitmentApi");
        public void UnbindRecruitment() => Ledger.RemoveIfLive("api:MediumRecruitmentApi"); // Unbind is idempotent
        public IDisposable StartRackRoute(ReadOnlySpan<byte> image) => Part("rack route", "native:0xAF210 armory display");
        public IDisposable CreatePanel() => Part("panel", "ui:armorer panel");
        public IDisposable StartMarket() => Part("market", "managed:ButtonNewTradeGoodsType", "managed:ButtonCycleTradeGoodsType",
            "managed:ButtonBuySell", "managed:ButtonNewTradeType", "managed:ButtonExtendedFeaturesFunction", "managed:NoesisGUIUpdateChecksInGame");
        public void StartDriver() => Single("driver", "driver:ByzantineArmorerUI.Driver");
        public void StopDriver() => Ledger.RemoveIfLive("driver:ByzantineArmorerUI.Driver"); // Stop is idempotent
    }

    private static List<string> Run(FakeParts parts, out Exception thrown)
    {
        var reported = new List<string>(); thrown = null;
        try { ArmorerStartup.Run(parts, new byte[3], reported.Add); }
        catch (Exception ex) { thrown = ex; }
        return reported;
    }

    internal static void Run()
    {
        // Success: everything stays installed, nothing is undone.
        var ok = new FakeParts();
        var reported = Run(ok, out Exception none);
        Check(none == null && reported.Count == 0, "clean startup throws nothing and reports nothing");
        Check(ok.Ledger.Live.Count == 19 && ok.Ledger.Events.All(e => e[0] == '+'), "clean startup keeps all 19 pieces, removes none");
        Check(ok.Parts.Values.All(p => p.Disposed == 0), "clean startup disposes nothing");

        // Inject the failure at every step, including the live "Path is empty" in the market.
        foreach (string step in Steps)
        {
            var parts = new FakeParts { FailAt = step };
            reported = Run(parts, out Exception thrown);
            Check(ReferenceEquals(thrown, parts.Failure), step + ": the original failure reaches the plugin log");
            Check(reported.Count == 0, step + ": no rollback step failed");
            Check(parts.Ledger.Live.Count == 0, step + ": nothing stays installed, left " + string.Join(", ", parts.Ledger.Live));
            Check(parts.Ledger.Live.All(p => !p.StartsWith("native:") && !p.StartsWith("managed:")), step + ": no detour stays installed");
            Check(parts.Parts.Values.All(p => p.Disposed <= 1), step + ": each part disposed at most once");
            Check(parts.Parts.Where(p => p.Key != step).All(p => p.Value.Disposed == 1), step + ": every completed part disposed exactly once");
            Check(parts.Ledger.LastInFirstOut(), step + ": rollback runs newest first, every piece removed once");
        }

        // The live failure from the 2026-10-11 log: market hash read throws after the
        // economy and rack route are live. All native and managed detours go.
        var live = new FakeParts { FailAt = "market" };
        Run(live, out _);
        Check(live.Ledger.Events.Contains("-native:0x13CF30 worker") && live.Ledger.Events.Contains("-native:0xAF210 armory display"),
            "market failure removes the Medium worker and Armory display detours");
        Check(!live.Ledger.Live.Contains("save:ByzantineMediumEconomy") && !live.Ledger.Live.Contains("api:MediumRecruitmentApi"),
            "market failure unregisters Medium save data and unbinds the recruitment API");

        // A failing undo is reported and does not stop the others.
        var stubborn = new FakeParts { FailAt = "driver", ThrowOnDisposeOf = "rack route" };
        reported = Run(stubborn, out Exception driverFailure);
        Check(ReferenceEquals(driverFailure, stubborn.Failure), "original failure kept when an undo also fails");
        Check(reported.Count == 1 && reported[0].StartsWith("Medium rack display hook: InvalidOperationException"), "failed undo reported by name");
        Check(stubborn.Ledger.Live.SetEquals(new[] { "native:0xAF210 armory display" }), "only the part whose undo failed remains; all others removed");

        // The transaction itself.
        var tx = new StartupTransaction();
        bool rejected = false;
        try { tx.Own<IDisposable>("missing", null); } catch (InvalidOperationException) { rejected = true; }
        Check(rejected, "a part that was not created is rejected");
        tx.Commit(); rejected = false;
        try { tx.Undo("late", () => { }); } catch (InvalidOperationException) { rejected = true; }
        Check(rejected, "no registration after commit");
        Check(tx.Rollback().Count == 0, "rollback after commit undoes nothing");

        Console.WriteLine($"Startup transaction failure-injection checks passed: {checks}. Fakes replace game parts; native detour removal itself is RedBird's HookTransaction.Dispose.");
    }
}
