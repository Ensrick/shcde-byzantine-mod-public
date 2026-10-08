using System;
using System.Collections.Generic;
using System.IO;

namespace ByzantineUnits
{
    /// <summary>
    /// A saved three-card bag per player. Each paid Varangian gets one of the three loadouts;
    /// every block of three has each loadout once in a fresh random order. A failed purchase or
    /// rejected receipt does not consume a card. The editor's explicit buttons never use this bag.
    /// </summary>
    internal sealed class VarangianRecruitmentOrder
    {
        private const int Magic = 0x31424756; // VGB1
        private const int Version = 1;
        private static readonly string[] Loadouts = { UnitCatalog.DanishAxe, UnitCatalog.SwordShield, UnitCatalog.OneHandAxe };
        private readonly object gate = new object();
        private readonly Random random = new Random();
        private Dictionary<int, Deck> decks = new Dictionary<int, Deck>();

        internal UnitVariant Peek(int playerId)
        {
            if (playerId < 1 || playerId > 8) throw new ArgumentOutOfRangeException(nameof(playerId));
            lock (gate)
            {
                Deck deck = GetOrCreate(playerId);
                if (!UnitCatalog.TryFind("byzantine:varangian", Loadouts[deck.Order[deck.Next]], out UnitVariant variant))
                    throw new InvalidOperationException("Varangian loadout is missing from the catalog.");
                return variant;
            }
        }

        internal void Commit(int playerId, UnitVariant chosen)
        {
            if (chosen == null || chosen.Key != "byzantine:varangian") throw new ArgumentException("Not a Varangian loadout.", nameof(chosen));
            lock (gate)
            {
                Deck deck = GetOrCreate(playerId);
                if (chosen.Loadout != Loadouts[deck.Order[deck.Next]])
                    throw new InvalidOperationException("Varangian bag changed before a paid receipt could be committed.");
                if (++deck.Next == 3) decks.Remove(playerId); // Next recruit starts a newly shuffled bag.
            }
        }

        internal void Clear() { lock (gate) decks.Clear(); }

        internal byte[] Save()
        {
            lock (gate)
            using (var stream = new MemoryStream())
            using (var writer = new BinaryWriter(stream))
            {
                writer.Write(Magic);
                writer.Write(Version);
                writer.Write(decks.Count);
                foreach (KeyValuePair<int, Deck> pair in decks)
                {
                    writer.Write(pair.Key);
                    writer.Write(pair.Value.Next);
                    for (int i = 0; i < 3; i++) writer.Write(pair.Value.Order[i]);
                }
                writer.Flush();
                return stream.ToArray();
            }
        }

        internal void Load(byte[] bytes)
        {
            if (bytes == null) throw new ArgumentNullException(nameof(bytes));
            var loaded = new Dictionary<int, Deck>();
            using (var stream = new MemoryStream(bytes, false))
            using (var reader = new BinaryReader(stream))
            {
                try
                {
                    if (reader.ReadInt32() != Magic || reader.ReadInt32() != Version)
                        throw new InvalidDataException("Varangian recruitment bag version is unknown.");
                    int count = reader.ReadInt32();
                    if (count < 0 || count > 8) throw new InvalidDataException("Invalid Varangian player count.");
                    for (int n = 0; n < count; n++)
                    {
                        int player = reader.ReadInt32(), next = reader.ReadInt32();
                        int[] order = { reader.ReadInt32(), reader.ReadInt32(), reader.ReadInt32() };
                        if (player < 1 || player > 8 || next < 0 || next > 2 ||
                            order[0] < 0 || order[0] > 2 || order[1] < 0 || order[1] > 2 ||
                            order[2] < 0 || order[2] > 2 || order[0] == order[1] ||
                            order[0] == order[2] || order[1] == order[2] || loaded.ContainsKey(player))
                            throw new InvalidDataException("Invalid Varangian recruitment bag.");
                        loaded.Add(player, new Deck(order, next));
                    }
                    if (stream.Position != stream.Length) throw new InvalidDataException("Trailing Varangian recruitment bytes.");
                }
                catch (EndOfStreamException ex) { throw new InvalidDataException("Truncated Varangian recruitment bag.", ex); }
            }
            lock (gate) decks = loaded;
        }

        private Deck GetOrCreate(int playerId)
        {
            if (decks.TryGetValue(playerId, out Deck deck)) return deck;
            int[] order = { 0, 1, 2 };
            for (int i = 2; i > 0; i--)
            {
                int j = random.Next(i + 1);
                int temp = order[i]; order[i] = order[j]; order[j] = temp;
            }
            deck = new Deck(order, 0);
            decks.Add(playerId, deck);
            return deck;
        }

        private sealed class Deck
        {
            internal readonly int[] Order;
            internal int Next;
            internal Deck(int[] order, int next) { Order = order; Next = next; }
        }
    }
}
