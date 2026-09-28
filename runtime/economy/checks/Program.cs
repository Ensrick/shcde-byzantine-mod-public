using System;
using System.IO;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using ByzantineEconomy;

internal static class Program
{
    private static int checks;

    private static void Must(bool condition, string description)
    {
        checks++;
        if (!condition) throw new Exception("Lamellar ledger check failed: " + description);
    }

    private static ArmourDepositCandidate Proof(ArmorerTicket ticket, Guid id,
        uint destination = 301, bool completed = true,
        bool accepted = true, int iron = 1, int armour = 1) =>
        new ArmourDepositCandidate(id, ticket, destination, armour, iron,
            completed, accepted);

    private static LedgerOutcome TryReplace(this LamellarLedger ledger,
        ArmourDepositCandidate candidate, out ConversionReceipt receipt) =>
        ledger.TryReplaceDeposit(candidate, () => true, out receipt);

    private static ArmorerTicket RegisterLamellar(LamellarLedger ledger, uint building,
        uint worker, byte player)
    {
        Must(ledger.TryRegisterArmorer(building, worker, player, out ArmorerTicket heavy),
            "register exact Armorer");
        Must(heavy.Mode == ArmorerMode.HeavyArmour, "new Armorer defaults to native Heavy Armour");
        Must(ledger.TrySetMode(building, player, heavy.ModeToken, ArmorerMode.Lamellar,
            out ArmorerTicket lamellar), "switch exact Armorer to Lamellar");
        Must(heavy.ModeToken != lamellar.ModeToken, "mode switch invalidates in-flight cycles");
        return lamellar;
    }

    private sealed class Wallet : IGoldWallet
    {
        internal readonly int[] Gold = new int[9];
        internal int Debits, Credits;
        internal bool FailDebit, FailCredit;
        public bool TryDebitGold(byte player, int amount)
        {
            Debits++;
            if (FailDebit || Gold[player] < amount) return false;
            Gold[player] -= amount;
            return true;
        }
        public bool TryCreditGold(byte player, int amount)
        {
            Credits++;
            if (FailCredit || Gold[player] > int.MaxValue - amount) return false;
            Gold[player] += amount;
            return true;
        }
    }

    private static void ProductionIsolationAndIdempotency()
    {
        var ledger = new LamellarLedger();
        ArmorerTicket lamellar = RegisterLamellar(ledger, 101, 201, 1);
        Must(ledger.TryRegisterArmorer(102, 202, 1, out ArmorerTicket heavy),
            "a simultaneous Heavy Armour worker remains separate");
        Must(ledger.TryRegisterArmorer(103, 203, 2, out ArmorerTicket otherPlayer),
            "second player has independent worker and stock");
        Guid id = Guid.NewGuid();
        int preflightSuppressionCalls = 0;
        Must(ledger.TryReplaceDeposit(Proof(heavy, Guid.NewGuid()),
            () => { preflightSuppressionCalls++; return true; }, out _) == LedgerOutcome.Rejected &&
            preflightSuppressionCalls == 0,
            "native Heavy Armour mode rejects before suppression callback");
        Must(ledger.TryReplace(Proof(lamellar, Guid.NewGuid(), accepted: false), out _) ==
            LedgerOutcome.Rejected, "full destination produces no Lamellar");
        int failedSuppressionCalls = 0;
        Guid failedSuppressionId = Guid.NewGuid();
        Must(ledger.TryReplaceDeposit(Proof(lamellar, failedSuppressionId),
            () => { failedSuppressionCalls++; return false; },
            out ConversionReceipt declined) ==
            LedgerOutcome.Rejected && failedSuppressionCalls == 1 &&
            !declined.NativeDepositMustRemainSuppressed,
            "failed native suppression keeps ordinary Heavy Armour and credits no Lamellar");
        Must(ledger.TryReplaceDeposit(Proof(lamellar, failedSuppressionId),
            () => { failedSuppressionCalls++; return true; }, out _) ==
            LedgerOutcome.Rejected && failedSuppressionCalls == 1,
            "declined native deposit ID cannot later be converted");
        byte[] declinedSave = ledger.Save();
        var declinedLoad = new LamellarLedger();
        declinedLoad.Load(declinedSave);
        Must(declinedLoad.TryReplaceDeposit(Proof(lamellar, failedSuppressionId),
            () => { failedSuppressionCalls++; return true; }, out _) ==
            LedgerOutcome.Rejected && failedSuppressionCalls == 1,
            "declined receipt survives save/load and cannot be reclassified");
        Must(ledger.TryReplace(Proof(lamellar, Guid.NewGuid(), completed: false), out _) ==
            LedgerOutcome.Rejected, "interrupted production cannot credit");
        Must(ledger.TryReplace(Proof(lamellar, Guid.NewGuid(), iron: 0), out _) ==
            LedgerOutcome.Rejected, "one iron must be verified");
        Must(ledger.TryReplace(Proof(lamellar, Guid.NewGuid(), armour: 2), out _) ==
            LedgerOutcome.Rejected, "exactly one Heavy Armour must be replaced");
        Must(ledger.TryReplace(Proof(lamellar, id), out ConversionReceipt first) ==
            LedgerOutcome.Applied && first.LamellarCredited == 2 &&
            first.NativeDepositMustRemainSuppressed,
            "one verified deposit credits exactly two Lamellar");
        Must(ledger.Stock(1) == 2 && ledger.Stock(2) == 0, "player stock isolated");
        Must(ledger.TryReplace(Proof(lamellar, id), out ConversionReceipt repeat) ==
            LedgerOutcome.Duplicate && repeat.DepositId == first.DepositId &&
            repeat.NativeDepositMustRemainSuppressed,
            "same exact receipt is idempotent");
        Must(ledger.Stock(1) == 2, "retry did not duplicate stock");
        Must(ledger.TryReplace(Proof(lamellar, id, destination: 999), out _) ==
            LedgerOutcome.Rejected, "same ID with changed destination is rejected");
        Must(ledger.TryReplace(Proof(otherPlayer, Guid.NewGuid()), out _) ==
            LedgerOutcome.Rejected, "other player's native Heavy mode stays unchanged");
        bool reentryBlocked = false, saveBlocked = false;
        Must(ledger.TryReplaceDeposit(Proof(lamellar, Guid.NewGuid()), () =>
        {
            reentryBlocked = !ledger.TrySetMode(101, 1, lamellar.ModeToken,
                ArmorerMode.HeavyArmour, out _);
            try { ledger.Save(); }
            catch (InvalidOperationException) { saveBlocked = true; }
            return true;
        }, out _) == LedgerOutcome.Applied && reentryBlocked && saveBlocked,
            "claim blocks reentrant mode mutation and saving until native decision completes");
    }

    private static void CyclesAndRecycledIds()
    {
        var ledger = new LamellarLedger();
        ArmorerTicket first = RegisterLamellar(ledger, 111, 211, 1);
        Must(ledger.TrySetMode(111, 1, first.ModeToken, ArmorerMode.HeavyArmour,
            out ArmorerTicket heavy), "switch away during a cycle");
        Must(ledger.TrySetMode(111, 1, heavy.ModeToken, ArmorerMode.Lamellar,
            out ArmorerTicket second), "switch back for a new cycle");
        Must(ledger.TryReplace(Proof(first, Guid.NewGuid()), out _) ==
            LedgerOutcome.Rejected, "old Lamellar cycle cannot complete after mode flip");
        Must(ledger.TryRebindWorker(111, 1, second.ModeToken, 212,
            out ArmorerTicket newWorker), "replace Armorer worker");
        Must(ledger.TryReplace(Proof(second, Guid.NewGuid()), out _) ==
            LedgerOutcome.Rejected, "old worker proof rejected after rebind");
        Must(!ledger.TryRemoveArmorer(111, 1, second.ModeToken),
            "stale UI ticket cannot delete rebound worker");
        Must(ledger.TryRemoveArmorer(111, 1, newWorker.ModeToken), "destroy exact building");
        Must(ledger.TryRegisterArmorer(111, 212, 1, out ArmorerTicket recycled),
            "recycled global ID creates a fresh building session");
        Must(recycled.ModeToken != newWorker.ModeToken &&
            ledger.TryReplace(Proof(newWorker, Guid.NewGuid()), out _) == LedgerOutcome.Rejected,
            "recycled ID cannot accept old deposit proof");
        Must(!ledger.TrySetMode(111, 2, recycled.ModeToken, ArmorerMode.Lamellar, out _),
            "wrong player cannot toggle building");
        Must(!ledger.TryRegisterArmorer(111, 212, 2, out _),
            "same building global ID cannot silently change owner");
    }

    private static void ConcurrentDuplicateDeposit()
    {
        var ledger = new LamellarLedger();
        ArmorerTicket armorer = RegisterLamellar(ledger, 131, 231, 3);
        ArmourDepositCandidate proof = Proof(armorer, Guid.NewGuid());
        int applied = 0, duplicate = 0;
        Parallel.For(0, 64, iteration =>
        {
            LedgerOutcome outcome = ledger.TryReplace(proof, out _);
            if (outcome == LedgerOutcome.Applied) Interlocked.Increment(ref applied);
            if (outcome == LedgerOutcome.Duplicate) Interlocked.Increment(ref duplicate);
        });
        Must(applied == 1 && duplicate == 63 && ledger.Stock(3) == 2,
            "concurrent replay of one native deposit credits exactly once");
    }

    private static void CapacityAndCallbackFailure()
    {
        var full = new LamellarLedger();
        ArmorerTicket armorer = RegisterLamellar(full, 141, 241, 4);
        var wallet = new Wallet();
        wallet.Gold[4] = int.MaxValue;
        Must(full.TryTrade(4, TradeSide.Buy, int.MaxValue, 1, Guid.NewGuid(), wallet) ==
            LedgerOutcome.Applied && full.Stock(4) == int.MaxValue,
            "full virtual stock fixture");
        int callbackCalls = 0;
        Must(full.TryReplaceDeposit(Proof(armorer, Guid.NewGuid()),
            () => { callbackCalls++; return true; }, out _) == LedgerOutcome.Rejected &&
            callbackCalls == 0 && full.Stock(4) == int.MaxValue,
            "capacity failure happens before native suppression");

        var failed = new LamellarLedger();
        ArmorerTicket retry = RegisterLamellar(failed, 142, 242, 4);
        Guid id = Guid.NewGuid();
        Must(failed.TryReplaceDeposit(Proof(retry, id), () =>
            { throw new InvalidOperationException("native callback failed before mutation"); },
            out _) == LedgerOutcome.Rejected && failed.Stock(4) == 0,
            "exception before native mutation rejects and leaves virtual stock untouched");
        Must(failed.TryReplaceDeposit(Proof(retry, id), () =>
            { callbackCalls++; return true; }, out _) == LedgerOutcome.Rejected &&
            callbackCalls == 0,
            "ambiguous failed callback receipt cannot be retried into conversion");
    }

    private static void ReservationsAndTrades()
    {
        var ledger = new LamellarLedger();
        var wallet = new Wallet();
        Must(LamellarPricing.TryFromHeavyArmour(290, 150, out int lamellarBuy,
            out int lamellarSell) && lamellarBuy == 145 && lamellarSell == 75,
            "live Heavy Armour 290/150 suggests Lamellar 145/75");
        Must(LamellarPricing.TryFromHeavyArmour(291, 151, out lamellarBuy,
            out lamellarSell) && lamellarBuy == 146 && lamellarSell == 75,
            "odd Heavy Armour prices round buy up and sell down");
        Must(!LamellarPricing.TryFromHeavyArmour(100, 200, out lamellarBuy,
            out lamellarSell) && lamellarBuy == 0 && lamellarSell == 0,
            "custom quote that would allow Lamellar arbitrage is rejected");
        Must(!LamellarPricing.TryFromHeavyArmour(1, 2, out lamellarBuy,
            out lamellarSell), "equal rounded Lamellar buy and sell is rejected");
        wallet.Gold[1] = 100;
        wallet.Gold[2] = 100;
        Guid buyId = Guid.NewGuid();
        Must(ledger.TryTrade(1, TradeSide.Buy, 4, 10, buyId, wallet) == LedgerOutcome.Applied,
            "buy debits gold once and credits virtual stock");
        Must(wallet.Gold[1] == 60 && ledger.Stock(1) == 4,
            "buy arithmetic: gold -40, Lamellar +4");
        Must(ledger.TryTrade(1, TradeSide.Buy, 4, 10, buyId, wallet) == LedgerOutcome.Duplicate &&
            wallet.Debits == 1, "buy receipt idempotent after duplicate click");
        Must(ledger.TryTrade(1, TradeSide.Buy, 5, 10, buyId, wallet) == LedgerOutcome.Rejected,
            "same trade ID with different payload rejected");
        Guid reserve = Guid.NewGuid();
        Must(ledger.TryReserve(1, 3, reserve) == LedgerOutcome.Applied &&
            ledger.Available(1) == 1 && ledger.Stock(1) == 4,
            "reservation makes only unreserved stock tradable");
        Must(ledger.TryReserve(1, 3, reserve) == LedgerOutcome.Duplicate,
            "same reservation does not hold stock twice");
        Must(ledger.TryTrade(1, TradeSide.Sell, 2, 7, Guid.NewGuid(), wallet) ==
            LedgerOutcome.Rejected, "cannot sell reserved inventory");
        Must(ledger.TryTrade(1, TradeSide.Sell, 1, 7, Guid.NewGuid(), wallet) ==
            LedgerOutcome.Applied && ledger.Stock(1) == 3 && wallet.Gold[1] == 67,
            "sell removes available stock and credits gold once");
        Must(ledger.CommitVerifiedRecruit(reserve, 1, 501) == LedgerOutcome.Applied &&
            ledger.Stock(1) == 0, "paid recruit consumes reserved virtual good once");
        Must(ledger.CommitVerifiedRecruit(reserve, 1, 501) == LedgerOutcome.Duplicate,
            "repeated recruit receipt does not consume twice");
        Must(ledger.CommitVerifiedRecruit(reserve, 1, 502) == LedgerOutcome.Rejected &&
            ledger.ReleaseReservation(reserve, 1) == LedgerOutcome.Rejected,
            "committed reservation cannot be reused or released");
        Guid secondReservation = Guid.NewGuid();
        Must(ledger.TryTrade(1, TradeSide.Buy, 1, 1, Guid.NewGuid(), wallet) ==
            LedgerOutcome.Applied &&
            ledger.TryReserve(1, 1, secondReservation) == LedgerOutcome.Applied &&
            ledger.CommitVerifiedRecruit(secondReservation, 1, 501) == LedgerOutcome.Rejected,
            "same native recruited global ID cannot debit two reservations");
        Must(ledger.ReleaseReservation(secondReservation, 1) == LedgerOutcome.Applied,
            "failed duplicate-unit commit can be refunded");
        Guid failing = Guid.NewGuid();
        Must(ledger.TryTrade(2, TradeSide.Buy, 11, 10, failing, wallet) ==
            LedgerOutcome.Rejected && ledger.Stock(2) == 0 && wallet.Gold[2] == 100,
            "insufficient funds causes no partial purchase");
        wallet.FailDebit = true;
        Must(ledger.TryTrade(1, TradeSide.Buy, 1, 1, Guid.NewGuid(), wallet) ==
            LedgerOutcome.Rejected && ledger.Stock(1) == 1,
            "failed wallet debit causes no stock credit");
        wallet.FailDebit = false;
        Must(ledger.TryTrade(1, TradeSide.Buy, int.MaxValue, 2, Guid.NewGuid(), wallet) ==
            LedgerOutcome.Rejected, "trade price overflow rejected");
        Must(ledger.TryTrade(1, TradeSide.Buy, -1, 10, Guid.NewGuid(), wallet) ==
            LedgerOutcome.Rejected, "negative trade quantity rejected");
        Must(ledger.TryTrade(1, TradeSide.Buy, 2, 1, Guid.NewGuid(), wallet) ==
            LedgerOutcome.Applied, "restock for rollback test");
        Guid failedRecruit = Guid.NewGuid();
        Must(ledger.TryReserve(1, 2, failedRecruit) == LedgerOutcome.Applied,
            "reserve before native recruit attempt");
        Must(ledger.ReleaseReservation(failedRecruit, 1) == LedgerOutcome.Applied &&
            ledger.Stock(1) == 3 && ledger.Available(1) == 3,
            "failed native recruit releases without spending");
        Must(ledger.ReleaseReservation(failedRecruit, 1) == LedgerOutcome.Duplicate &&
            ledger.CommitVerifiedRecruit(failedRecruit, 1, 503) == LedgerOutcome.Rejected,
            "released reservation stays released");
        wallet.FailCredit = true;
        Must(ledger.TryTrade(1, TradeSide.Sell, 1, 1, Guid.NewGuid(), wallet) ==
            LedgerOutcome.Rejected && ledger.Stock(1) == 3,
            "failed wallet credit cannot consume virtual stock");
    }

    private static void SaveLoadAndCorruption()
    {
        var ledger = new LamellarLedger();
        var wallet = new Wallet();
        wallet.Gold[1] = 100;
        Guid trade = Guid.NewGuid();
        Must(ledger.TryTrade(1, TradeSide.Buy, 2, 10, trade, wallet) == LedgerOutcome.Applied,
            "trade before save");
        ArmorerTicket armorer = RegisterLamellar(ledger, 121, 221, 2);
        Guid deposit = Guid.NewGuid();
        Must(ledger.TryReplace(Proof(armorer, deposit), out _) == LedgerOutcome.Applied,
            "deposit before save");
        Guid pending = Guid.NewGuid();
        Must(ledger.TryReserve(2, 1, pending) == LedgerOutcome.Applied,
            "active reservation before save");
        byte[] save = ledger.Save();
        var loaded = new LamellarLedger();
        loaded.Load(save);
        Must(loaded.Stock(2) == 2 && loaded.Available(2) == 1,
            "stock and active reservation survive save/load");
        Must(loaded.Save().SequenceEqual(save), "versioned save roundtrip is deterministic");
        Must(loaded.TryTrade(1, TradeSide.Buy, 2, 10, trade, wallet) == LedgerOutcome.Duplicate &&
            wallet.Debits == 1 && loaded.Stock(1) == 2,
            "trade receipt survives save/load without another native debit");
        Must(loaded.TryReplace(Proof(armorer, deposit), out _) == LedgerOutcome.Duplicate &&
            loaded.Stock(2) == 2, "deposit receipt survives save/load");
        Must(loaded.CommitVerifiedRecruit(pending, 2, 601) == LedgerOutcome.Applied &&
            loaded.Stock(2) == 1, "saved active reservation commits once");
        byte[] committed = loaded.Save();
        var twice = new LamellarLedger();
        twice.Load(committed);
        Must(twice.CommitVerifiedRecruit(pending, 2, 601) == LedgerOutcome.Duplicate &&
            twice.Stock(2) == 1, "committed receipt survives second save/load");
        byte[] corruptVersion = (byte[])save.Clone();
        corruptVersion[4] = 3;
        bool rejected = false;
        try { loaded.Load(corruptVersion); }
        catch (InvalidDataException) { rejected = true; }
        Must(rejected && loaded.Stock(2) == 1,
            "unsupported save version rejected without changing live state");
        byte[] overReserved = (byte[])save.Clone();
        // Header is magic/version, then eight Int32 stock values. Player two is at 12.
        Array.Copy(BitConverter.GetBytes(0), 0, overReserved, 12, 4);
        rejected = false;
        try { loaded.Load(overReserved); }
        catch (InvalidDataException) { rejected = true; }
        Must(rejected && loaded.Stock(2) == 1,
            "saved active reservations cannot exceed saved stock");
        byte[] truncated = new byte[save.Length - 1];
        Array.Copy(save, truncated, truncated.Length);
        rejected = false;
        try { loaded.Load(truncated); }
        catch (InvalidDataException) { rejected = true; }
        Must(rejected && loaded.Stock(2) == 1,
            "truncated save rejected without changing live state");
    }

    private static void LegacySaveReadsAsConverted()
    {
        Guid id = Guid.NewGuid(), token = Guid.NewGuid();
        byte[] versionOne;
        using (var stream = new MemoryStream())
        using (var writer = new BinaryWriter(stream))
        {
            writer.Write(0x4C4D414C); // LAML
            writer.Write(1);          // old source-only save version
            for (int player = 1; player <= 8; player++) writer.Write(player == 1 ? 2 : 0);
            writer.Write(0);          // no active buildings
            writer.Write(1);          // one previously converted deposit
            writer.Write(id.ToByteArray());
            writer.Write((uint)101); writer.Write((uint)201); writer.Write((uint)301);
            writer.Write((byte)1); writer.Write(token.ToByteArray());
            writer.Write(0);          // no trades
            writer.Write(0);          // no reservations
            writer.Flush();
            versionOne = stream.ToArray();
        }
        var ledger = new LamellarLedger();
        ledger.Load(versionOne);
        int suppressCalls = 0;
        var oldTicket = new ArmorerTicket(101, 201, 1, ArmorerMode.Lamellar, token);
        Must(ledger.TryReplaceDeposit(Proof(oldTicket, id),
            () => { suppressCalls++; return true; }, out _) == LedgerOutcome.Duplicate &&
            suppressCalls == 0 && ledger.Stock(1) == 2,
            "v1 converted receipt migrates without another native suppression");
        byte[] newSave = ledger.Save();
        Must(BitConverter.ToInt32(newSave, 4) == 2,
            "re-saved legacy data uses v2 receipt status format");
    }

    private static int Main()
    {
        ProductionIsolationAndIdempotency();
        CyclesAndRecycledIds();
        ConcurrentDuplicateDeposit();
        CapacityAndCallbackFailure();
        ReservationsAndTrades();
        SaveLoadAndCorruption();
        LegacySaveReadsAsConverted();
        Console.WriteLine("Lamellar source-only ledger: " + checks + " assertions passed.");
        return 0;
    }
}
