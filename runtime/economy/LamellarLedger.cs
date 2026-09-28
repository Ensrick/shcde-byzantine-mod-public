using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineEconomy
{
    // Pure state only. A future game adapter must validate live global IDs and hold the
    // engine lock while constructing proof and invoking this ledger.
    internal enum ArmorerMode : byte { HeavyArmour = 0, Lamellar = 1 }
    internal enum LedgerOutcome : byte { Rejected = 0, Applied = 1, Duplicate = 2 }
    internal enum TradeSide : byte { Buy = 1, Sell = 2 }
    internal enum ReservationState : byte { Active = 1, Committed = 2, Released = 3 }
    internal enum DepositState : byte { Claimed = 1, Declined = 2, Converted = 3 }

    internal readonly struct ArmorerTicket
    {
        internal readonly uint BuildingGlobal, WorkerGlobal;
        internal readonly byte Player;
        internal readonly ArmorerMode Mode;
        internal readonly Guid ModeToken;

        internal ArmorerTicket(uint buildingGlobal, uint workerGlobal, byte player,
            ArmorerMode mode, Guid modeToken)
        {
            BuildingGlobal = buildingGlobal; WorkerGlobal = workerGlobal;
            Player = player; Mode = mode; ModeToken = modeToken;
        }
    }

    /// <summary>
    /// Candidate supplied at a future cancellable exact-worker native deposit boundary,
    /// before native Heavy Armour is suppressed. The caller verifies identity, iron,
    /// completed cycle and destination capacity. The ledger cannot inspect native state.
    /// DepositId must be stable for retries of the *same* native transaction.
    /// </summary>
    internal readonly struct ArmourDepositCandidate
    {
        internal readonly Guid DepositId, ModeToken;
        internal readonly uint BuildingGlobal, WorkerGlobal, DestinationGlobal;
        internal readonly byte Player;
        internal readonly int HeavyArmourReplaced, IronConsumed;
        internal readonly bool CompletedCycle, DestinationCanAccept;

        internal ArmourDepositCandidate(Guid depositId, ArmorerTicket cycleStart,
            uint destinationGlobal, int heavyArmourReplaced, int ironConsumed,
            bool completedCycle, bool destinationCanAccept)
        {
            DepositId = depositId; ModeToken = cycleStart.ModeToken;
            BuildingGlobal = cycleStart.BuildingGlobal; WorkerGlobal = cycleStart.WorkerGlobal;
            DestinationGlobal = destinationGlobal; Player = cycleStart.Player;
            HeavyArmourReplaced = heavyArmourReplaced; IronConsumed = ironConsumed;
            CompletedCycle = completedCycle; DestinationCanAccept = destinationCanAccept;
        }
    }

    internal readonly struct ConversionReceipt
    {
        internal readonly Guid DepositId;
        internal readonly byte Player;
        internal readonly int LamellarCredited;
        internal readonly bool NativeDepositMustRemainSuppressed;

        internal ConversionReceipt(Guid depositId, byte player)
        {
            DepositId = depositId; Player = player; LamellarCredited = 2;
            NativeDepositMustRemainSuppressed = true;
        }
    }

    /// <summary>
    /// The future native adapter must make each call atomic and fail-before-mutate.
    /// In particular, TryCreditGold must reject overflow before adding any gold.
    /// These methods must not re-enter this ledger or throw after changing gold.
    /// </summary>
    internal interface IGoldWallet
    {
        bool TryDebitGold(byte player, int amount);
        bool TryCreditGold(byte player, int amount);
    }

    internal static class LamellarPricing
    {
        /// <summary>
        /// Suggested one-piece prices from a live Heavy Armour market quote: buy rounds
        /// half upward, sell rounds half downward. This does not mutate native prices.
        /// </summary>
        internal static bool TryFromHeavyArmour(int heavyBuy, int heavySell,
            out int lamellarBuy, out int lamellarSell)
        {
            lamellarBuy = lamellarSell = 0;
            if (heavyBuy <= 0 || heavySell < 2) return false;
            int buy = (int)(((long)heavyBuy + 1) / 2);
            int sell = heavySell / 2;
            if (buy <= sell) return false; // No buy/sell arbitrage under custom quotes.
            lamellarBuy = buy;
            lamellarSell = sell;
            return true;
        }
    }

    internal sealed class LamellarLedger
    {
        private const int Magic = 0x4C4D414C; // LAML
        private const int Version = 2;
        private const int MaxRecords = 100000;
        private const int Players = 8;
        private readonly object gate = new object();
        private int[] stock = new int[Players + 1];
        private Dictionary<uint, ArmorerRecord> armorers = new Dictionary<uint, ArmorerRecord>();
        private Dictionary<Guid, DepositRecord> deposits = new Dictionary<Guid, DepositRecord>();
        private Dictionary<Guid, TradeRecord> trades = new Dictionary<Guid, TradeRecord>();
        private Dictionary<Guid, ReservationRecord> reservations = new Dictionary<Guid, ReservationRecord>();
        private bool replacementActive;

        private static bool ValidPlayer(int player) => player >= 1 && player <= Players;

        internal int Stock(byte player)
        {
            if (!ValidPlayer(player)) throw new ArgumentOutOfRangeException(nameof(player));
            lock (gate) return stock[player];
        }

        internal int Available(byte player)
        {
            if (!ValidPlayer(player)) throw new ArgumentOutOfRangeException(nameof(player));
            lock (gate) return AvailableLocked(player);
        }

        private int AvailableLocked(byte player) => stock[player] -
            reservations.Values.Where(r => r.Player == player && r.State == ReservationState.Active)
                .Sum(r => r.Quantity);

        /// <summary>Register only after the caller verifies a live Armorer and its worker.</summary>
        internal bool TryRegisterArmorer(uint buildingGlobal, uint workerGlobal, byte player,
            out ArmorerTicket ticket)
        {
            ticket = default(ArmorerTicket);
            if (buildingGlobal == 0 || workerGlobal == 0 || !ValidPlayer(player)) return false;
            lock (gate)
            {
                if (replacementActive) return false;
                if (armorers.TryGetValue(buildingGlobal, out ArmorerRecord existing))
                {
                    if (existing.Player != player || existing.WorkerGlobal != workerGlobal) return false;
                    ticket = existing.Ticket(buildingGlobal);
                    return true;
                }
                if (armorers.Count >= MaxRecords) return false;
                var created = new ArmorerRecord(player, workerGlobal, ArmorerMode.HeavyArmour, Guid.NewGuid());
                armorers.Add(buildingGlobal, created);
                ticket = created.Ticket(buildingGlobal);
                return true;
            }
        }

        /// <summary>A mode change rotates the token, invalidating any in-flight cycle.</summary>
        internal bool TrySetMode(uint buildingGlobal, byte player, Guid expectedModeToken,
            ArmorerMode mode, out ArmorerTicket ticket)
        {
            ticket = default(ArmorerTicket);
            if (!ValidPlayer(player) || expectedModeToken == Guid.Empty ||
                (mode != ArmorerMode.HeavyArmour && mode != ArmorerMode.Lamellar)) return false;
            lock (gate)
            {
                if (replacementActive) return false;
                if (!armorers.TryGetValue(buildingGlobal, out ArmorerRecord record) ||
                    record.Player != player || record.ModeToken != expectedModeToken) return false;
                if (record.Mode != mode)
                {
                    record.Mode = mode;
                    record.ModeToken = Guid.NewGuid();
                }
                ticket = record.Ticket(buildingGlobal);
                return true;
            }
        }

        /// <summary>Explicit worker replacement starts a new production session.</summary>
        internal bool TryRebindWorker(uint buildingGlobal, byte player, Guid expectedModeToken,
            uint newWorkerGlobal, out ArmorerTicket ticket)
        {
            ticket = default(ArmorerTicket);
            if (!ValidPlayer(player) || newWorkerGlobal == 0 || expectedModeToken == Guid.Empty)
                return false;
            lock (gate)
            {
                if (replacementActive) return false;
                if (!armorers.TryGetValue(buildingGlobal, out ArmorerRecord record) ||
                    record.Player != player || record.ModeToken != expectedModeToken) return false;
                if (record.WorkerGlobal != newWorkerGlobal)
                {
                    record.WorkerGlobal = newWorkerGlobal;
                    record.ModeToken = Guid.NewGuid();
                }
                ticket = record.Ticket(buildingGlobal);
                return true;
            }
        }

        internal bool TryRemoveArmorer(uint buildingGlobal, byte player, Guid expectedModeToken)
        {
            if (!ValidPlayer(player) || expectedModeToken == Guid.Empty) return false;
            lock (gate)
            {
                if (replacementActive) return false;
                if (!armorers.TryGetValue(buildingGlobal, out ArmorerRecord record) ||
                    record.Player != player || record.ModeToken != expectedModeToken) return false;
                armorers.Remove(buildingGlobal);
                return true;
            }
        }

        /// <summary>
        /// Claim + native replacement + virtual credit are one guarded operation.
        /// After all exact-identity and capacity checks, a pending claim is recorded
        /// before invoking trySuppressNative exactly once. That callback must atomically
        /// return true only when this native deposit will NOT add Heavy Armour; false
        /// leaves the native Heavy Armour path intact. A Duplicate result supplies a
        /// receipt that also tells the adapter to suppress the replayed native call.
        /// The callback must be exception-safe and
        /// fail-before-mutate. The game adapter holds the engine lock outside this call.
        /// </summary>
        internal LedgerOutcome TryReplaceDeposit(ArmourDepositCandidate candidate,
            Func<bool> trySuppressNative, out ConversionReceipt receipt)
        {
            receipt = default(ConversionReceipt);
            if (candidate.DepositId == Guid.Empty || candidate.ModeToken == Guid.Empty ||
                candidate.BuildingGlobal == 0 || candidate.WorkerGlobal == 0 ||
                candidate.DestinationGlobal == 0 || !ValidPlayer(candidate.Player) ||
                candidate.HeavyArmourReplaced != 1 || candidate.IronConsumed != 1 ||
                !candidate.CompletedCycle || !candidate.DestinationCanAccept ||
                trySuppressNative == null) return LedgerOutcome.Rejected;
            lock (gate)
            {
                if (replacementActive) return LedgerOutcome.Rejected;
                if (deposits.TryGetValue(candidate.DepositId, out DepositRecord previous))
                {
                    if (!previous.Matches(candidate) || previous.State != DepositState.Converted)
                        return LedgerOutcome.Rejected;
                    receipt = new ConversionReceipt(candidate.DepositId, previous.Player);
                    return LedgerOutcome.Duplicate;
                }
                if (!armorers.TryGetValue(candidate.BuildingGlobal, out ArmorerRecord armorer) ||
                    armorer.Player != candidate.Player ||
                    armorer.WorkerGlobal != candidate.WorkerGlobal ||
                    armorer.Mode != ArmorerMode.Lamellar ||
                    armorer.ModeToken != candidate.ModeToken ||
                    stock[candidate.Player] > int.MaxValue - 2 || deposits.Count >= MaxRecords)
                    return LedgerOutcome.Rejected;
                // Claim before suppression: there is now room and a durable in-memory
                // receipt slot. No other ledger operation can interleave under this lock.
                var claim = new DepositRecord(candidate, DepositState.Claimed);
                deposits.Add(candidate.DepositId, claim);
                replacementActive = true;
                try
                {
                    bool suppressed;
                    try { suppressed = trySuppressNative(); }
                    catch
                    {
                        claim.State = DepositState.Declined;
                        // The callback contract requires no native side effect on throw;
                        // rejecting here lets the detour continue its ordinary deposit.
                        return LedgerOutcome.Rejected;
                    }
                    if (!suppressed)
                    {
                        claim.State = DepositState.Declined;
                        return LedgerOutcome.Rejected;
                    }
                    // These final steps cannot reject: capacity and receipt slot were claimed
                    // before suppression, and stock arithmetic was bounded above.
                    stock[candidate.Player] += 2;
                    claim.State = DepositState.Converted;
                    receipt = new ConversionReceipt(candidate.DepositId, candidate.Player);
                    return LedgerOutcome.Applied;
                }
                finally { replacementActive = false; }
            }
        }

        /// <summary>Reserve before native purchase; it does not spend Lamellar yet.</summary>
        internal LedgerOutcome TryReserve(byte player, int quantity, Guid reservationId)
        {
            if (!ValidPlayer(player) || quantity <= 0 || reservationId == Guid.Empty)
                return LedgerOutcome.Rejected;
            lock (gate)
            {
                if (replacementActive) return LedgerOutcome.Rejected;
                if (reservations.TryGetValue(reservationId, out ReservationRecord previous))
                    return previous.Player == player && previous.Quantity == quantity &&
                           previous.State == ReservationState.Active
                        ? LedgerOutcome.Duplicate : LedgerOutcome.Rejected;
                if (reservations.Count >= MaxRecords || AvailableLocked(player) < quantity)
                    return LedgerOutcome.Rejected;
                reservations.Add(reservationId,
                    new ReservationRecord(player, quantity, ReservationState.Active, 0));
                return LedgerOutcome.Applied;
            }
        }

        /// <summary>Commit only after a paid native recruit with this exact player's new unit ID.</summary>
        internal LedgerOutcome CommitVerifiedRecruit(Guid reservationId, byte player,
            uint recruitedUnitGlobal)
        {
            if (reservationId == Guid.Empty || !ValidPlayer(player) || recruitedUnitGlobal == 0)
                return LedgerOutcome.Rejected;
            lock (gate)
            {
                if (replacementActive) return LedgerOutcome.Rejected;
                if (!reservations.TryGetValue(reservationId, out ReservationRecord record) ||
                    record.Player != player) return LedgerOutcome.Rejected;
                if (record.State == ReservationState.Committed)
                    return record.RecruitedUnitGlobal == recruitedUnitGlobal
                        ? LedgerOutcome.Duplicate : LedgerOutcome.Rejected;
                if (record.State != ReservationState.Active || stock[player] < record.Quantity)
                    return LedgerOutcome.Rejected;
                if (reservations.Values.Any(other => other.State == ReservationState.Committed &&
                    other.RecruitedUnitGlobal == recruitedUnitGlobal)) return LedgerOutcome.Rejected;
                stock[player] -= record.Quantity;
                record.RecruitedUnitGlobal = recruitedUnitGlobal;
                record.State = ReservationState.Committed;
                return LedgerOutcome.Applied;
            }
        }

        internal LedgerOutcome ReleaseReservation(Guid reservationId, byte player)
        {
            if (reservationId == Guid.Empty || !ValidPlayer(player)) return LedgerOutcome.Rejected;
            lock (gate)
            {
                if (replacementActive) return LedgerOutcome.Rejected;
                if (!reservations.TryGetValue(reservationId, out ReservationRecord record) ||
                    record.Player != player || record.State == ReservationState.Committed)
                    return LedgerOutcome.Rejected;
                if (record.State == ReservationState.Released) return LedgerOutcome.Duplicate;
                record.State = ReservationState.Released;
                return LedgerOutcome.Applied;
            }
        }

        /// <summary>
        /// One native wallet action and one virtual stock action. IGoldWallet must be
        /// atomic/fail-before-mutate; the future adapter also needs the game engine lock.
        /// </summary>
        internal LedgerOutcome TryTrade(byte player, TradeSide side, int quantity,
            int unitPrice, Guid tradeId, IGoldWallet wallet)
        {
            if (!ValidPlayer(player) || (side != TradeSide.Buy && side != TradeSide.Sell) ||
                quantity <= 0 || unitPrice <= 0 || tradeId == Guid.Empty || wallet == null)
                return LedgerOutcome.Rejected;
            long total = (long)quantity * unitPrice;
            if (total > int.MaxValue) return LedgerOutcome.Rejected;
            lock (gate)
            {
                if (replacementActive) return LedgerOutcome.Rejected;
                if (trades.TryGetValue(tradeId, out TradeRecord previous))
                    return previous.Matches(player, side, quantity, unitPrice)
                        ? LedgerOutcome.Duplicate : LedgerOutcome.Rejected;
                if (trades.Count >= MaxRecords) return LedgerOutcome.Rejected;
                if (side == TradeSide.Buy)
                {
                    if (stock[player] > int.MaxValue - quantity ||
                        !wallet.TryDebitGold(player, (int)total)) return LedgerOutcome.Rejected;
                    stock[player] += quantity;
                }
                else
                {
                    if (AvailableLocked(player) < quantity ||
                        !wallet.TryCreditGold(player, (int)total)) return LedgerOutcome.Rejected;
                    stock[player] -= quantity;
                }
                trades.Add(tradeId, new TradeRecord(player, side, quantity, unitPrice));
                return LedgerOutcome.Applied;
            }
        }

        internal void Clear()
        {
            lock (gate)
            {
                if (replacementActive) throw new InvalidOperationException("Cannot clear during a native deposit replacement.");
                stock = new int[Players + 1];
                armorers.Clear(); deposits.Clear(); trades.Clear(); reservations.Clear();
            }
        }

        internal byte[] Save()
        {
            lock (gate)
            using (var stream = new MemoryStream())
            using (var writer = new BinaryWriter(stream))
            {
                if (replacementActive) throw new InvalidOperationException("Cannot save an uncommitted native deposit claim.");
                writer.Write(Magic); writer.Write(Version);
                for (int player = 1; player <= Players; player++) writer.Write(stock[player]);
                writer.Write(armorers.Count);
                foreach (var item in armorers.OrderBy(x => x.Key))
                {
                    writer.Write(item.Key); writer.Write(item.Value.Player);
                    writer.Write(item.Value.WorkerGlobal); writer.Write((byte)item.Value.Mode);
                    WriteGuid(writer, item.Value.ModeToken);
                }
                writer.Write(deposits.Count);
                foreach (var item in deposits.OrderBy(x => x.Key))
                {
                    WriteGuid(writer, item.Key);
                    var value = item.Value;
                    writer.Write(value.BuildingGlobal); writer.Write(value.WorkerGlobal);
                    writer.Write(value.DestinationGlobal); writer.Write(value.Player);
                    WriteGuid(writer, value.ModeToken);
                    writer.Write((byte)value.State);
                }
                writer.Write(trades.Count);
                foreach (var item in trades.OrderBy(x => x.Key))
                {
                    WriteGuid(writer, item.Key);
                    var value = item.Value;
                    writer.Write(value.Player); writer.Write((byte)value.Side);
                    writer.Write(value.Quantity); writer.Write(value.UnitPrice);
                }
                writer.Write(reservations.Count);
                foreach (var item in reservations.OrderBy(x => x.Key))
                {
                    WriteGuid(writer, item.Key);
                    var value = item.Value;
                    writer.Write(value.Player); writer.Write(value.Quantity);
                    writer.Write((byte)value.State); writer.Write(value.RecruitedUnitGlobal);
                }
                writer.Flush();
                return stream.ToArray();
            }
        }

        /// <summary>Parse and validate fully before replacing live state.</summary>
        internal void Load(byte[] bytes)
        {
            if (bytes == null) throw new ArgumentNullException(nameof(bytes));
            var nextStock = new int[Players + 1];
            var nextArmorers = new Dictionary<uint, ArmorerRecord>();
            var nextDeposits = new Dictionary<Guid, DepositRecord>();
            var nextTrades = new Dictionary<Guid, TradeRecord>();
            var nextReservations = new Dictionary<Guid, ReservationRecord>();
            try
            {
                using (var stream = new MemoryStream(bytes, false))
                using (var reader = new BinaryReader(stream))
                {
                    int magic = reader.ReadInt32(), version = reader.ReadInt32();
                    if (magic != Magic || (version != 1 && version != Version))
                        throw new InvalidDataException("Unsupported Lamellar ledger save version.");
                    for (int player = 1; player <= Players; player++)
                    {
                        nextStock[player] = reader.ReadInt32();
                        if (nextStock[player] < 0) throw new InvalidDataException("Negative Lamellar stock.");
                    }
                    int count = ReadCount(reader);
                    for (int i = 0; i < count; i++)
                    {
                        uint building = reader.ReadUInt32(); byte player = reader.ReadByte();
                        uint worker = reader.ReadUInt32(); var mode = (ArmorerMode)reader.ReadByte();
                        Guid token = ReadGuid(reader);
                        if (building == 0 || worker == 0 || !ValidPlayer(player) || token == Guid.Empty ||
                            (mode != ArmorerMode.HeavyArmour && mode != ArmorerMode.Lamellar) ||
                            nextArmorers.ContainsKey(building))
                            throw new InvalidDataException("Invalid Armorer mode record.");
                        nextArmorers.Add(building, new ArmorerRecord(player, worker, mode, token));
                    }
                    count = ReadCount(reader);
                    for (int i = 0; i < count; i++)
                    {
                        Guid id = ReadGuid(reader);
                        uint building = reader.ReadUInt32(), worker = reader.ReadUInt32(),
                            destination = reader.ReadUInt32();
                        byte player = reader.ReadByte(); Guid token = ReadGuid(reader);
                        DepositState state = version == 1 ? DepositState.Converted :
                            (DepositState)reader.ReadByte();
                        if (id == Guid.Empty || building == 0 || worker == 0 || destination == 0 ||
                            !ValidPlayer(player) || token == Guid.Empty ||
                            (state != DepositState.Converted && state != DepositState.Declined) ||
                            nextDeposits.ContainsKey(id))
                            throw new InvalidDataException("Invalid conversion receipt.");
                        nextDeposits.Add(id, new DepositRecord(building, worker, destination,
                            player, token, state));
                    }
                    count = ReadCount(reader);
                    for (int i = 0; i < count; i++)
                    {
                        Guid id = ReadGuid(reader); byte player = reader.ReadByte();
                        var side = (TradeSide)reader.ReadByte();
                        int quantity = reader.ReadInt32(), price = reader.ReadInt32();
                        if (id == Guid.Empty || !ValidPlayer(player) ||
                            (side != TradeSide.Buy && side != TradeSide.Sell) ||
                            quantity <= 0 || price <= 0 || (long)quantity * price > int.MaxValue ||
                            nextTrades.ContainsKey(id))
                            throw new InvalidDataException("Invalid trade receipt.");
                        nextTrades.Add(id, new TradeRecord(player, side, quantity, price));
                    }
                    count = ReadCount(reader);
                    var reserved = new long[Players + 1];
                    var recruitedIds = new HashSet<uint>();
                    for (int i = 0; i < count; i++)
                    {
                        Guid id = ReadGuid(reader); byte player = reader.ReadByte();
                        int quantity = reader.ReadInt32();
                        var state = (ReservationState)reader.ReadByte();
                        uint recruited = reader.ReadUInt32();
                        if (id == Guid.Empty || !ValidPlayer(player) || quantity <= 0 ||
                            (state != ReservationState.Active && state != ReservationState.Committed &&
                             state != ReservationState.Released) ||
                            (state == ReservationState.Committed) != (recruited != 0) ||
                            (recruited != 0 && !recruitedIds.Add(recruited)) ||
                            nextReservations.ContainsKey(id))
                            throw new InvalidDataException("Invalid Lamellar reservation.");
                        nextReservations.Add(id, new ReservationRecord(player, quantity, state, recruited));
                        if (state == ReservationState.Active) reserved[player] += quantity;
                    }
                    for (int player = 1; player <= Players; player++)
                        if (reserved[player] > nextStock[player])
                            throw new InvalidDataException("Reservations exceed Lamellar stock.");
                    if (stream.Position != stream.Length)
                        throw new InvalidDataException("Trailing Lamellar ledger save bytes.");
                }
            }
            catch (EndOfStreamException ex)
            {
                throw new InvalidDataException("Truncated Lamellar ledger save.", ex);
            }
            lock (gate)
            {
                if (replacementActive) throw new InvalidOperationException("Cannot load during a native deposit replacement.");
                stock = nextStock; armorers = nextArmorers; deposits = nextDeposits;
                trades = nextTrades; reservations = nextReservations;
            }
        }

        private static int ReadCount(BinaryReader reader)
        {
            int count = reader.ReadInt32();
            if (count < 0 || count > MaxRecords) throw new InvalidDataException("Invalid ledger record count.");
            return count;
        }

        private static void WriteGuid(BinaryWriter writer, Guid value) => writer.Write(value.ToByteArray());

        private static Guid ReadGuid(BinaryReader reader)
        {
            byte[] bytes = reader.ReadBytes(16);
            if (bytes.Length != 16) throw new EndOfStreamException();
            return new Guid(bytes);
        }

        private sealed class ArmorerRecord
        {
            internal readonly byte Player;
            internal uint WorkerGlobal;
            internal ArmorerMode Mode;
            internal Guid ModeToken;

            internal ArmorerRecord(byte player, uint worker, ArmorerMode mode, Guid token)
            { Player = player; WorkerGlobal = worker; Mode = mode; ModeToken = token; }

            internal ArmorerTicket Ticket(uint building) =>
                new ArmorerTicket(building, WorkerGlobal, Player, Mode, ModeToken);
        }

        private sealed class DepositRecord
        {
            internal readonly uint BuildingGlobal, WorkerGlobal, DestinationGlobal;
            internal readonly byte Player;
            internal readonly Guid ModeToken;
            internal DepositState State;

            internal DepositRecord(ArmourDepositCandidate candidate, DepositState state) :
                this(candidate.BuildingGlobal, candidate.WorkerGlobal,
                    candidate.DestinationGlobal, candidate.Player, candidate.ModeToken, state) { }

            internal DepositRecord(uint building, uint worker, uint destination,
                byte player, Guid token, DepositState state)
            { BuildingGlobal = building; WorkerGlobal = worker; DestinationGlobal = destination;
              Player = player; ModeToken = token; State = state; }

            internal bool Matches(ArmourDepositCandidate candidate) =>
                BuildingGlobal == candidate.BuildingGlobal &&
                WorkerGlobal == candidate.WorkerGlobal &&
                DestinationGlobal == candidate.DestinationGlobal &&
                Player == candidate.Player && ModeToken == candidate.ModeToken;
        }

        private sealed class TradeRecord
        {
            internal readonly byte Player;
            internal readonly TradeSide Side;
            internal readonly int Quantity, UnitPrice;
            internal TradeRecord(byte player, TradeSide side, int quantity, int price)
            { Player = player; Side = side; Quantity = quantity; UnitPrice = price; }
            internal bool Matches(byte player, TradeSide side, int quantity, int price) =>
                Player == player && Side == side && Quantity == quantity && UnitPrice == price;
        }

        private sealed class ReservationRecord
        {
            internal readonly byte Player;
            internal readonly int Quantity;
            internal ReservationState State;
            internal uint RecruitedUnitGlobal;
            internal ReservationRecord(byte player, int quantity, ReservationState state, uint recruited)
            { Player = player; Quantity = quantity; State = state; RecruitedUnitGlobal = recruited; }
        }
    }
}
