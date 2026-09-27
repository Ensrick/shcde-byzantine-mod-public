using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineHorse
{
    internal enum HorseCoat : byte { Bay = 0, Black = 1, IronGrey = 2, Chestnut = 3 }

    /// <summary>
    /// Exact global-unit-ID horse coats and a saved, four-card shuffled bag per player.
    /// One use of every coat precedes each reshuffle. Call Assign only after a unit's
    /// own exact identity was successfully attached; duplicate receipts do not draw.
    /// Preview and Units compile independent copies for their different cavalry types.
    /// </summary>
    internal sealed class HorseCoatState
    {
        private const int Magic = 0x54434F48; // HOCT
        private const int Version = 1;
        private const int MaxUnits = 100000;
        private readonly object gate = new object();
        private readonly Random random = new Random();
        private Dictionary<int, HorseCoat> coats = new Dictionary<int, HorseCoat>();
        private Dictionary<int, Deck> decks = new Dictionary<int, Deck>();

        internal int Count { get { lock (gate) return coats.Count; } }

        internal HorseCoat GetOrBay(int global)
        {
            lock (gate) return global > 0 && coats.TryGetValue(global, out HorseCoat coat) ? coat : HorseCoat.Bay;
        }

        internal bool Has(int global) { lock (gate) return global > 0 && coats.ContainsKey(global); }

        internal HorseCoat Assign(int global, int player)
        {
            if (global <= 0) throw new ArgumentOutOfRangeException(nameof(global));
            if (player < 1 || player > 8) throw new ArgumentOutOfRangeException(nameof(player));
            lock (gate)
            {
                if (coats.TryGetValue(global, out HorseCoat existing)) return existing;
                Deck deck = GetOrCreate(player);
                HorseCoat result = (HorseCoat)deck.Order[deck.Next];
                coats.Add(global, result);
                if (++deck.Next == 4) decks.Remove(player);
                return result;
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
                foreach (KeyValuePair<int, HorseCoat> pair in coats.OrderBy(p => p.Key))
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
            var loadedCoats = new Dictionary<int, HorseCoat>();
            var loadedDecks = new Dictionary<int, Deck>();
            using (var stream = new MemoryStream(bytes, false))
            using (var reader = new BinaryReader(stream))
            {
                try
                {
                    if (reader.ReadInt32() != Magic || reader.ReadInt32() != Version)
                        throw new InvalidDataException("Unknown horse-coat save format.");
                    int count = reader.ReadInt32();
                    if (count < 0 || count > MaxUnits) throw new InvalidDataException("Invalid horse-coat identity count.");
                    for (int i = 0; i < count; i++)
                    {
                        int global = reader.ReadInt32();
                        byte colour = reader.ReadByte();
                        if (global <= 0 || colour > 3 || loadedCoats.ContainsKey(global))
                            throw new InvalidDataException("Invalid or duplicate saved horse coat.");
                        loadedCoats.Add(global, (HorseCoat)colour);
                    }
                    int players = reader.ReadInt32();
                    if (players < 0 || players > 8) throw new InvalidDataException("Invalid horse-coat player count.");
                    for (int i = 0; i < players; i++)
                    {
                        int player = reader.ReadByte(), next = reader.ReadByte();
                        byte[] order = reader.ReadBytes(4);
                        if (order.Length != 4 || player < 1 || player > 8 || next < 0 || next > 3 ||
                            loadedDecks.ContainsKey(player) || order.Any(n => n > 3) || order.Distinct().Count() != 4)
                            throw new InvalidDataException("Invalid saved horse-coat bag.");
                        loadedDecks.Add(player, new Deck(order, next));
                    }
                    if (stream.Position != stream.Length) throw new InvalidDataException("Trailing horse-coat save bytes.");
                }
                catch (EndOfStreamException ex) { throw new InvalidDataException("Truncated horse-coat save data.", ex); }
            }
            lock (gate) { coats = loadedCoats; decks = loadedDecks; }
        }

        private Deck GetOrCreate(int player)
        {
            if (decks.TryGetValue(player, out Deck deck)) return deck;
            byte[] order = { 0, 1, 2, 3 };
            for (int i = 3; i > 0; i--)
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
