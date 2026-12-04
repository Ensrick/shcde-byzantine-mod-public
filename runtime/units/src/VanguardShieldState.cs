using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineUnits
{
    internal enum VanguardShield : byte { ChevronsWhite=0, ChevronsGold=1, DiagonalWhite=2, DiagonalGold=3, FourB=4, FourDiscs=5, Moon=6, Flower=7, ChiRho=8 }

    /// <summary>
    /// Exact global-unit-ID Vanguard shields and a saved, nine-card shuffled bag per player.
    /// One use of every coat precedes each reshuffle. Call Assign only after a unit's
    /// own exact identity was successfully attached; duplicate receipts do not draw.
    /// Preview and Units compile independent copies for their different cavalry types.
    /// </summary>
    internal sealed class VanguardShieldState
    {
        private const int Magic = 0x44485356; // HOCT
        private const int Version = 1;
        private const int MaxUnits = 100000;
        private readonly object gate = new object();
        private readonly Random random = new Random();
        private Dictionary<int, VanguardShield> coats = new Dictionary<int, VanguardShield>();
        private Dictionary<int, Deck> decks = new Dictionary<int, Deck>();

        internal int Count { get { lock (gate) return coats.Count; } }

        internal VanguardShield GetOrDefault(int global)
        {
            lock (gate) return global > 0 && coats.TryGetValue(global, out VanguardShield coat) ? coat : VanguardShield.ChevronsWhite;
        }

        internal bool Has(int global) { lock (gate) return global > 0 && coats.ContainsKey(global); }

        internal VanguardShield Assign(int global, int player)
        {
            if (global <= 0) throw new ArgumentOutOfRangeException(nameof(global));
            if (player < 1 || player > 8) throw new ArgumentOutOfRangeException(nameof(player));
            lock (gate)
            {
                if (coats.TryGetValue(global, out VanguardShield existing)) return existing;
                Deck deck = GetOrCreate(player);
                VanguardShield result = (VanguardShield)deck.Order[deck.Next];
                coats.Add(global, result);
                if (++deck.Next == 9) decks.Remove(player);
                return result;
            }
        }

        // PERF-02 prefetch (0.1.77.1): the next card this player's existing deck would deal, without dealing a card
        // or creating a deck, so identities, randomness and saved bags are unchanged.
        internal bool TryPeekNext(int player, out int card)
        {
            lock (gate)
            {
                if (decks.TryGetValue(player, out Deck deck) && deck.Next >= 0 && deck.Next < deck.Order.Length)
                { card = deck.Order[deck.Next]; return true; }
                card = -1;
                return false;
            }
        }

        internal bool Remove(int global) { lock (gate) return coats.Remove(global); }
        internal void Clear() { lock (gate) { coats.Clear(); decks.Clear(); } }

        internal byte[] Save()
        {
            lock (gate)
            using (var stream = new MemoryStream())
            using (var writer = new BinaryWriter(stream))
            {
                writer.Write(Magic);
                writer.Write(Version);
                writer.Write(coats.Count);
                foreach (KeyValuePair<int, VanguardShield> pair in coats.OrderBy(p => p.Key))
                {
                    writer.Write(pair.Key);
                    writer.Write((byte)pair.Value);
                }
                writer.Write(decks.Count);
                foreach (KeyValuePair<int, Deck> pair in decks.OrderBy(p => p.Key))
                {
                    writer.Write((byte)pair.Key);
                    writer.Write((byte)pair.Value.Next);
                    foreach (byte value in pair.Value.Order) writer.Write(value);
                }
                writer.Flush();
                return stream.ToArray();
            }
        }

        internal void Load(byte[] bytes)
        {
            if (bytes == null) throw new ArgumentNullException(nameof(bytes));
            var loadedCoats = new Dictionary<int, VanguardShield>();
            var loadedDecks = new Dictionary<int, Deck>();
            using (var stream = new MemoryStream(bytes, false))
            using (var reader = new BinaryReader(stream))
            {
                try
                {
                    if (reader.ReadInt32() != Magic || reader.ReadInt32() != Version)
                        throw new InvalidDataException("Unknown Vanguard-shield save format.");
                    int count = reader.ReadInt32();
                    if (count < 0 || count > MaxUnits) throw new InvalidDataException("Invalid Vanguard-shield identity count.");
                    for (int i = 0; i < count; i++)
                    {
                        int global = reader.ReadInt32();
                        byte colour = reader.ReadByte();
                        if (global <= 0 || colour > 8 || loadedCoats.ContainsKey(global))
                            throw new InvalidDataException("Invalid or duplicate saved Vanguard shield.");
                        loadedCoats.Add(global, (VanguardShield)colour);
                    }
                    int players = reader.ReadInt32();
                    if (players < 0 || players > 8) throw new InvalidDataException("Invalid Vanguard-shield player count.");
                    for (int i = 0; i < players; i++)
                    {
                        int player = reader.ReadByte(), next = reader.ReadByte();
                        byte[] order = reader.ReadBytes(9);
                        if (order.Length != 9 || player < 1 || player > 8 || next < 0 || next > 8 ||
                            loadedDecks.ContainsKey(player) || order.Any(n => n > 8) || order.Distinct().Count() != 9)
                            throw new InvalidDataException("Invalid saved Vanguard-shield bag.");
                        loadedDecks.Add(player, new Deck(order, next));
                    }
                    if (stream.Position != stream.Length) throw new InvalidDataException("Trailing Vanguard-shield save bytes.");
                }
                catch (EndOfStreamException ex) { throw new InvalidDataException("Truncated Vanguard-shield save data.", ex); }
            }
            lock (gate) { coats = loadedCoats; decks = loadedDecks; }
        }

        private Deck GetOrCreate(int player)
        {
            if (decks.TryGetValue(player, out Deck deck)) return deck;
            byte[] order = { 0, 1, 2, 3, 4, 5, 6, 7, 8 };
            for (int i = 8; i > 0; i--)
            {
                int j = random.Next(i + 1);
                byte tmp = order[i]; order[i] = order[j]; order[j] = tmp;
            }
            deck = new Deck(order, 0);
            decks.Add(player, deck);
            return deck;
        }

        private sealed class Deck
        {
            internal readonly byte[] Order;
            internal int Next;
            internal Deck(byte[] order, int next) { Order = order; Next = next; }
        }
    }
}
