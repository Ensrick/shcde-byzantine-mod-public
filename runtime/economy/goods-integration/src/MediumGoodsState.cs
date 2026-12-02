using System;
using System.IO;

namespace ByzantineGoodsIntegration
{
    public enum TradeRule : byte { Legacy = 0, Allowed = 1, Disabled = 2 }
    public enum MediumCounter { Produced = 0, Bought = 1, Sold = 2, Equipped = 3 }

    // Callers serialize access under the simulation lock. Never derive production
    // or equipment availability from a trading rule: native scenario switches
    // restrict the market, not the possession or use of existing suits.
    public sealed class MediumGoodsState
    {
        public const int Magic = 0x3147494D;
        public const int Schema = 1;
        public const int PayloadSize = 9 + 8 * 4 * 8;
        private readonly long[,] counters = new long[9, 4];
        public TradeRule Rule { get; private set; }
        public bool Corrupt { get; private set; }

        public void Reset() { Rule = TradeRule.Legacy; Corrupt = false; Array.Clear(counters, 0, counters.Length); }
        public void SetRule(TradeRule rule)
        {
            if (Corrupt) throw new InvalidDataException("Reload a valid map before changing invalid Medium goods data.");
            if (rule != TradeRule.Legacy && rule != TradeRule.Allowed && rule != TradeRule.Disabled)
                throw new ArgumentOutOfRangeException(nameof(rule));
            Rule = rule;
        }
        public bool TradingAllowed(bool legacyUnrestricted) => !Corrupt &&
            (Rule == TradeRule.Allowed || (Rule == TradeRule.Legacy && legacyUnrestricted));
        public long Count(int owner, MediumCounter counter) => ValidOwner(owner) && ValidCounter(counter) ? counters[owner, (int)counter] : 0;
        public void Credit(int owner, MediumCounter counter, int quantity)
        {
            if (Corrupt || !ValidOwner(owner) || !ValidCounter(counter) || quantity <= 0 || quantity > 100)
                throw new InvalidDataException("Invalid Medium goods statistic.");
            counters[owner, (int)counter] = checked(counters[owner, (int)counter] + quantity);
        }
        public long[,] Snapshot() => (long[,])counters.Clone();
        private static bool ValidOwner(int owner) => owner >= 1 && owner <= 8;
        private static bool ValidCounter(MediumCounter counter) => (int)counter >= 0 && (int)counter <= 3;
        public byte[] Save(bool gameplaySave)
        {
            if (Corrupt) throw new InvalidDataException("Refusing to overwrite corrupt Medium goods data.");
            using (var stream = new MemoryStream()) using (var writer = new BinaryWriter(stream))
            {
                writer.Write(Magic); writer.Write(Schema); writer.Write((byte)Rule);
                for (int owner = 1; owner <= 8; owner++) for (int counter = 0; counter < 4; counter++)
                    writer.Write(gameplaySave ? counters[owner, counter] : 0L);
                return stream.ToArray();
            }
        }
        public void Load(byte[] payload, bool gameplaySave)
        {
            Reset();
            try
            {
                if (payload == null || payload.Length != PayloadSize) throw new InvalidDataException("Invalid Medium goods payload length.");
                using (var stream = new MemoryStream(payload, false)) using (var reader = new BinaryReader(stream))
                {
                    if (reader.ReadInt32() != Magic || reader.ReadInt32() != Schema) throw new InvalidDataException("Unknown Medium goods schema.");
                    SetRule((TradeRule)reader.ReadByte());
                    var restored = new long[9, 4];
                    for (int owner = 1; owner <= 8; owner++) for (int counter = 0; counter < 4; counter++)
                    {
                        long value = reader.ReadInt64();
                        if (value < 0) throw new InvalidDataException("Negative Medium statistic.");
                        restored[owner, counter] = gameplaySave ? value : 0;
                    }
                    Array.Copy(restored, counters, restored.Length);
                }
            }
            catch { Reset(); Corrupt = true; throw; }
        }
    }
    // SE unload notifications occur at both Pre and Post. Keep the final
    // results snapshot once; a second notification must not overwrite it with
    // zeros. BeginLoad also handles maps with no custom archive/payload.
    public sealed class MediumGoodsSession
    {
        public MediumGoodsState State { get; } = new MediumGoodsState();
        public bool Unloaded { get; private set; }
        internal int ResultPlayer { get; private set; } = 1;
        private long[,] pendingResults;
        public void BeginLoad()
        {
            State.Reset();
            Unloaded = false;
            pendingResults = null;
            ResultPlayer = 1;
        }
        internal void ObserveResultPlayer(int? playerId)
        {
            // The final result belongs to the unloaded mission even if the game reuses its player slot.
            if (!Unloaded && playerId is int slot && slot >= 1 && slot <= 8)
                ResultPlayer = slot;
        }
        public void Load(byte[] payload, bool gameplaySave) { State.Load(payload, gameplaySave); Unloaded = false; pendingResults = null; }
        public void Unload()
        {
            if (!Unloaded) pendingResults = State.Corrupt ? null : State.Snapshot();
            State.Reset(); Unloaded = true;
        }
        public long[,] Results() => Unloaded ? pendingResults : State.Corrupt ? null : State.Snapshot();
    }
}
