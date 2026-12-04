using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineUnits
{
    internal enum VanguardShieldShape : byte { Kite=0, Triangular=1 }

    /// <summary>
    /// Exact global-unit-ID Vanguard shields and a saved, two-card shuffled bag per player.
    /// One use of every shield shape precedes each reshuffle. Call Assign only after a unit's
    /// own exact identity was successfully attached; duplicate receipts do not draw.
    /// Independent from the existing nine-pattern pool; no combat/stat changes.
    /// </summary>
    internal sealed class VanguardShapeState
    {
        private const int Magic = 0x50485356; // VSHP
        private const int Version = 1;
        private const int MaxUnits = 100000;
        private readonly object gate = new object();
        private readonly Random random = new Random();
        private Dictionary<int, VanguardShieldShape> coats = new Dictionary<int, VanguardShieldShape>();
        private Dictionary<int, Deck> decks = new Dictionary<int, Deck>();

        internal int Count { get { lock (gate) return coats.Count; } }

        internal VanguardShieldShape GetOrDefault(int global)
        {
            lock (gate) return global > 0 && coats.TryGetValue(global, out VanguardShieldShape coat) ? coat : VanguardShieldShape.Kite;
        }

        internal bool Has(int global) { lock (gate) return global > 0 && coats.ContainsKey(global); }

        internal VanguardShieldShape Assign(int global, int player)
        {
            if (global <= 0) throw new ArgumentOutOfRangeException(nameof(global));
            if (player < 1 || player > 8) throw new ArgumentOutOfRangeException(nameof(player));
            lock (gate)
            {
                if (coats.TryGetValue(global, out VanguardShieldShape existing)) return existing;
                Deck deck = GetOrCreate(player);
                VanguardShieldShape result = (VanguardShieldShape)deck.Order[deck.Next];
                coats.Add(global, result);
                if (++deck.Next == 2) decks.Remove(player);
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
                foreach (KeyValuePair<int, VanguardShieldShape> pair in coats.OrderBy(p => p.Key))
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
            var loadedCoats = new Dictionary<int, VanguardShieldShape>();
            var loadedDecks = new Dictionary<int, Deck>();
            using (var stream = new MemoryStream(bytes, false))
            using (var reader = new BinaryReader(stream))
            {
                try
                {
                    if (reader.ReadInt32() != Magic || reader.ReadInt32() != Version)
                        throw new InvalidDataException("Unknown Vanguard-shape save format.");
                    int count = reader.ReadInt32();
                    if (count < 0 || count > MaxUnits) throw new InvalidDataException("Invalid Vanguard-shape identity count.");
                    for (int i = 0; i < count; i++)
                    {
                        int global = reader.ReadInt32();
                        byte colour = reader.ReadByte();
                        if (global <= 0 || colour > 1 || loadedCoats.ContainsKey(global))
                            throw new InvalidDataException("Invalid or duplicate saved Vanguard shield.");
                        loadedCoats.Add(global, (VanguardShieldShape)colour);
                    }
                    int players = reader.ReadInt32();
                    if (players < 0 || players > 8) throw new InvalidDataException("Invalid Vanguard-shape player count.");
                    for (int i = 0; i < players; i++)
                    {
                        int player = reader.ReadByte(), next = reader.ReadByte();
                        byte[] order = reader.ReadBytes(2);
                        if (order.Length != 2 || player < 1 || player > 8 || next < 0 || next > 1 ||
                            loadedDecks.ContainsKey(player) || order.Any(n => n > 1) || order.Distinct().Count() != 2)
                            throw new InvalidDataException("Invalid saved Vanguard-shape bag.");
                        loadedDecks.Add(player, new Deck(order, next));
                    }
                    if (stream.Position != stream.Length) throw new InvalidDataException("Trailing Vanguard-shape save bytes.");
                }
                catch (EndOfStreamException ex) { throw new InvalidDataException("Truncated Vanguard-shape save data.", ex); }
            }
            lock (gate) { coats = loadedCoats; decks = loadedDecks; }
        }

        private Deck GetOrCreate(int player)
        {
            if (decks.TryGetValue(player, out Deck deck)) return deck;
            byte[] order = { 0, 1 };
            for (int i = 1; i > 0; i--)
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
