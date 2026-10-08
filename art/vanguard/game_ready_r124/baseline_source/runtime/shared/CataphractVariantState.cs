using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineHorse
{
    internal enum CataphractWeapon : byte { Mace = 0, Lance = 1, Native = 2 }
    internal enum CataphractLamellar : byte { Steel = 0, Gold = 1 }

    /// <summary>
    /// One Cataphract's persistent appearance. Native is used only when reading an older
    /// horse-coat save: it keeps that already-built unit's original Knight art family.
    /// A future shield iconography choice can be added here as a separate axis, with a
    /// new save version; it does not belong in the 56-card horse/weapon/lamellar cycle.
    /// </summary>
    internal readonly struct CataphractAppearance
    {
        internal readonly HorseCoat Coat;
        internal readonly CataphractWeapon Weapon;
        internal readonly CataphractLamellar Lamellar;

        internal CataphractAppearance(HorseCoat coat, CataphractWeapon weapon, CataphractLamellar lamellar)
        {
            Coat = coat;
            Weapon = weapon;
            Lamellar = lamellar;
        }

        internal int Combination => (int)Coat * 2 + (int)Weapon;
        internal byte Card => (byte)((int)Coat | ((int)Weapon << 2) | ((int)Lamellar << 3));
        internal static CataphractAppearance FromCard(byte card) => new CataphractAppearance(
            (HorseCoat)(card & 3), (CataphractWeapon)((card >> 2) & 1),
            (CataphractLamellar)((card >> 3) & 1));
    }

    /// <summary>
    /// Exact global-ID appearances and a saved 56-card cycle per player. Every aligned
    /// pair has one weapon of each kind, every four have all horse coats, every seven
    /// have one gold set, and every eight have all coat/weapon combinations. In each
    /// complete 56, gold uses each combination once and steel uses each six times.
    /// Assign only after an exact identity is attached; duplicate receipts draw no card.
    /// </summary>
    internal sealed class CataphractVariantState
    {
        private const int Magic = 0x52415643; // CVAR
        private const int Version = 2;
        private const int LegacyMagic = 0x54434F48; // HOCT, HorseCoatState v1
        private const int MaxUnits = 100000;
        private const int Cards = 56;
        private readonly object gate = new object();
        private readonly Random random;
        private Dictionary<int, CataphractAppearance> appearances = new Dictionary<int, CataphractAppearance>();
        private Dictionary<int, Deck> decks = new Dictionary<int, Deck>();

        internal CataphractVariantState() : this(new Random()) { }
        internal CataphractVariantState(Random random) { this.random = random ?? throw new ArgumentNullException(nameof(random)); }
        internal int Count { get { lock (gate) return appearances.Count; } }
        internal bool Has(int global) { lock (gate) return global > 0 && appearances.ContainsKey(global); }

        internal CataphractAppearance GetOrDefault(int global)
        {
            lock (gate) return global > 0 && appearances.TryGetValue(global, out CataphractAppearance value)
                ? value : new CataphractAppearance(HorseCoat.Bay, CataphractWeapon.Native, CataphractLamellar.Steel);
        }

        internal CataphractAppearance Assign(int global, int player)
        {
            if (global <= 0) throw new ArgumentOutOfRangeException(nameof(global));
            if (player < 1 || player > 8) throw new ArgumentOutOfRangeException(nameof(player));
            lock (gate)
            {
                if (appearances.TryGetValue(global, out CataphractAppearance existing)) return existing;
                Deck deck = GetOrCreate(player);
                CataphractAppearance chosen = CataphractAppearance.FromCard(deck.Order[deck.Next]);
                appearances.Add(global, chosen);
                if (++deck.Next == Cards) decks.Remove(player);
                return chosen;
            }
        }

        internal bool Remove(int global) { lock (gate) return appearances.Remove(global); }
        internal void Clear() { lock (gate) { appearances.Clear(); decks.Clear(); } }

        internal byte[] Save()
        {
            lock (gate)
            using (var stream = new MemoryStream())
            using (var writer = new BinaryWriter(stream))
            {
                writer.Write(Magic);
                writer.Write(Version);
                writer.Write(appearances.Count);
                foreach (KeyValuePair<int, CataphractAppearance> pair in appearances.OrderBy(p => p.Key))
                {
                    writer.Write(pair.Key);
                    writer.Write((byte)pair.Value.Coat);
                    writer.Write((byte)pair.Value.Weapon);
                    writer.Write((byte)pair.Value.Lamellar);
                }
                writer.Write(decks.Count);
                foreach (KeyValuePair<int, Deck> pair in decks.OrderBy(p => p.Key))
                {
                    writer.Write((byte)pair.Key);
                    writer.Write((byte)pair.Value.Next);
                    writer.Write(pair.Value.Order);
                }
                writer.Flush();
                return stream.ToArray();
            }
        }

        internal void Load(byte[] bytes)
        {
            if (bytes == null) throw new ArgumentNullException(nameof(bytes));
            var loaded = new Dictionary<int, CataphractAppearance>();
            var loadedDecks = new Dictionary<int, Deck>();
            using (var stream = new MemoryStream(bytes, false))
            using (var reader = new BinaryReader(stream))
            {
                try
                {
                    int magic = reader.ReadInt32(), version = reader.ReadInt32();
                    bool legacy = magic == LegacyMagic && version == 1;
                    if (!legacy && (magic != Magic || version != Version))
                        throw new InvalidDataException("Unknown Cataphract variant save format.");
                    int count = reader.ReadInt32();
                    if (count < 0 || count > MaxUnits) throw new InvalidDataException("Invalid Cataphract identity count.");
                    for (int i = 0; i < count; i++)
                    {
                        int global = reader.ReadInt32();
                        byte coat = reader.ReadByte();
                        byte weapon = legacy ? (byte)CataphractWeapon.Native : reader.ReadByte();
                        byte lamellar = legacy ? (byte)CataphractLamellar.Steel : reader.ReadByte();
                        if (global <= 0 || coat > 3 || weapon > 2 || lamellar > 1 || loaded.ContainsKey(global))
                            throw new InvalidDataException("Invalid or duplicate saved Cataphract appearance.");
                        loaded.Add(global, new CataphractAppearance((HorseCoat)coat,
                            (CataphractWeapon)weapon, (CataphractLamellar)lamellar));
                    }
                    int players = reader.ReadInt32();
                    if (players < 0 || players > 8) throw new InvalidDataException("Invalid Cataphract player count.");
                    for (int i = 0; i < players; i++)
                    {
                        int player = reader.ReadByte(), next = reader.ReadByte();
                        byte[] order = reader.ReadBytes(legacy ? 4 : Cards);
                        if (player < 1 || player > 8 || loadedDecks.ContainsKey(player))
                            throw new InvalidDataException("Invalid Cataphract bag player.");
                        if (legacy)
                        {
                            // Existing coats remain on their exact IDs. New recruits begin a fresh
                            // balanced cycle because v1 recorded no weapon or lamellar history.
                            if (next > 3 || order.Length != 4 || order.Any(n => n > 3) || order.Distinct().Count() != 4)
                                throw new InvalidDataException("Invalid old Cataphract horse-coat bag.");
                        }
                        else
                        {
                            if (next >= Cards || !ValidCycle(order))
                                throw new InvalidDataException("Invalid saved Cataphract variant bag.");
                            loadedDecks.Add(player, new Deck(order, next));
                        }
                    }
                    if (stream.Position != stream.Length) throw new InvalidDataException("Trailing Cataphract save bytes.");
                }
                catch (EndOfStreamException ex) { throw new InvalidDataException("Truncated Cataphract save data.", ex); }
            }
            lock (gate) { appearances = loaded; decks = loadedDecks; }
        }

        private Deck GetOrCreate(int player)
        {
            if (decks.TryGetValue(player, out Deck deck)) return deck;
            deck = new Deck(NewCycle(), 0);
            decks.Add(player, deck);
            return deck;
        }

        private byte[] NewCycle()
        {
            // The seven 8-card blocks keep pairs and horse quartets balanced. A fixed
            // random phase modulo seven gives exactly one gold in each 7-card block.
            // Accept a cycle only when its eight gold positions cover every combination.
            int goldPhase = random.Next(7);
            for (int attempt = 0; attempt < 4096; attempt++)
            {
                byte[] order = new byte[Cards];
                for (int block = 0; block < 7; block++) FillEight(order, block * 8);
                int goldCombos = 0;
                bool unique = true;
                for (int index = goldPhase; index < Cards; index += 7)
                {
                    int combination = CataphractAppearance.FromCard(order[index]).Combination;
                    int bit = 1 << combination;
                    if ((goldCombos & bit) != 0) { unique = false; break; }
                    goldCombos |= bit;
                    order[index] |= 8;
                }
                if (unique && goldCombos == 255) return order;
            }
            // A repeated balanced octet is a guaranteed solution: step 7 visits each
            // position modulo 8 once. This very rare fallback preserves all invariants.
            byte[] fallback = new byte[Cards];
            FillEight(fallback, 0);
            for (int i = 8; i < Cards; i++) fallback[i] = fallback[i % 8];
            for (int i = goldPhase; i < Cards; i += 7) fallback[i] |= 8;
            return fallback;
        }

        private void FillEight(byte[] order, int start)
        {
            byte[] firstHorses = { 0, 1, 2, 3 };
            Shuffle(firstHorses);
            for (int pair = 0; pair < 2; pair++)
            {
                int firstWeapon = random.Next(2);
                for (int within = 0; within < 2; within++)
                {
                    int index = pair * 2 + within;
                    order[start + index] = (byte)(firstHorses[index] | ((firstWeapon ^ within) << 2));
                }
            }
            byte[] secondHorses = (byte[])firstHorses.Clone();
            // Each second-half pair must also hold one mace and one lance, with
            // the opposite weapon for each horse's first-half appearance.
            do { Shuffle(secondHorses); }
            while (FirstWeapon(firstHorses, order, start, secondHorses[0]) ==
                   FirstWeapon(firstHorses, order, start, secondHorses[1]) ||
                   FirstWeapon(firstHorses, order, start, secondHorses[2]) ==
                   FirstWeapon(firstHorses, order, start, secondHorses[3]));
            for (int i = 0; i < 4; i++)
                order[start + 4 + i] = (byte)(secondHorses[i] |
                    ((1 - FirstWeapon(firstHorses, order, start, secondHorses[i])) << 2));
        }

        private static int FirstWeapon(byte[] horses, byte[] order, int start, byte horse)
        {
            for (int i = 0; i < 4; i++) if (horses[i] == horse) return (order[start + i] >> 2) & 1;
            throw new InvalidOperationException("Horse missing from balanced quartet.");
        }

        private void Shuffle(byte[] values)
        {
            for (int i = values.Length - 1; i > 0; i--)
            {
                int j = random.Next(i + 1);
                byte tmp = values[i]; values[i] = values[j]; values[j] = tmp;
            }
        }

        private static bool ValidCycle(byte[] order)
        {
            if (order.Length != Cards || order.Any(card => card > 15)) return false;
            for (int i = 0; i < Cards; i += 2)
                if (((order[i] >> 2) & 1) == ((order[i + 1] >> 2) & 1)) return false;
            for (int i = 0; i < Cards; i += 4)
                if (Enumerable.Range(i, 4).Select(n => order[n] & 3).Distinct().Count() != 4) return false;
            for (int i = 0; i < Cards; i += 7)
                if (Enumerable.Range(i, 7).Count(n => (order[n] & 8) != 0) != 1) return false;
            for (int i = 0; i < Cards; i += 8)
                if (Enumerable.Range(i, 8).Select(n => CataphractAppearance.FromCard(order[n]).Combination)
                    .Distinct().Count() != 8) return false;
            for (int combination = 0; combination < 8; combination++)
            {
                int gold = order.Count(card => (card & 8) != 0 && CataphractAppearance.FromCard(card).Combination == combination);
                if (gold != 1) return false;
            }
            return true;
        }

        private sealed class Deck
        {
            internal readonly byte[] Order;
            internal int Next;
            internal Deck(byte[] order, int next) { Order = order; Next = next; }
        }
    }
}
