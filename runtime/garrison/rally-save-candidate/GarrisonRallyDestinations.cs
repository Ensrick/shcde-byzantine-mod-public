using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;

namespace StrongholdStaticPreview
{
    // Garrison-owned saved destinations. The caller serializes access with the
    // mission lock and confirms the live origin, mapper session and flag admission.
    internal sealed class GarrisonRallyDestinations
    {
        private const int Magic = 0x44525247;
        private const int Version = 1;
        private const int MaxOfferBytes = 64;
        private const int MaxDestinations = 4000 * 8;
        private const int HeaderBytes = 3 * sizeof(int);
        private const int ShortestRow = 2 * sizeof(int) + sizeof(byte) + 1 + 2 * sizeof(ushort);
        private const int MaxBytes = HeaderBytes + MaxDestinations * (ShortestRow - 1 + MaxOfferBytes);
        private static readonly UTF8Encoding Utf8 = new UTF8Encoding(false, true);

        private readonly GarrisonIdentityStore identities;
        private readonly Dictionary<string, byte[]> offers = new Dictionary<string, byte[]>(StringComparer.Ordinal);
        private Dictionary<(int Player, int Origin, string Offer), (int X, int Y)> targets =
            new Dictionary<(int Player, int Origin, string Offer), (int X, int Y)>();

        internal GarrisonRallyDestinations(GarrisonIdentityStore identities, IEnumerable<string> stableOfferKeys)
        {
            this.identities = identities ?? throw new ArgumentNullException(nameof(identities));
            if (stableOfferKeys == null) throw new ArgumentNullException(nameof(stableOfferKeys));
            foreach (string key in stableOfferKeys)
            {
                if (string.IsNullOrWhiteSpace(key) || Utf8.GetByteCount(key) > MaxOfferBytes)
                    throw new ArgumentException("Invalid Garrison rally offer key.", nameof(stableOfferKeys));
                offers.Add(key, Utf8.GetBytes(key));
            }
        }

        // Persist only after the mapper owner has admitted this flag from the
        // selected live origin. The map callback must describe the same mission.
        internal bool TryStoreAdmitted(int player, int origin, string offer, int x, int y, Func<int, int, bool> inMap)
        {
            if (!ValidPlayer(player) || !ValidCoordinate(x, y) || offer == null || !offers.ContainsKey(offer) ||
                !identities.IsBuilding(origin) || !inMap(x, y)) return false;
            var key = (player, origin, offer);
            if (targets.Count == MaxDestinations && !targets.ContainsKey(key)) return false;
            targets[key] = (x, y);
            return true;
        }

        internal bool Remove(int player, int origin, string offer) => targets.Remove((player, origin, offer));

        // Use current snapshots from the selector's live unit and origin records.
        // Stored owner, origin and stable offer must still match identity and map
        // bounds. The caller separately applies current native admission rules.
        internal bool TryGetForUnit(int unitOwner, uint unitGlobal, int originOwner, uint originGlobal,
            Func<int, int, bool> inMap, out (int X, int Y) destination)
        {
            destination = default;
            if (!ValidPlayer(unitOwner) || unitOwner != originOwner || unitGlobal == 0 || unitGlobal > int.MaxValue ||
                originGlobal == 0 || originGlobal > int.MaxValue || !identities.IsBuilding((int)originGlobal) ||
                !identities.TryGetUnit((int)unitGlobal, out string offer, out int savedOrigin) || savedOrigin != (int)originGlobal ||
                !targets.TryGetValue((unitOwner, savedOrigin, offer), out var saved) || !inMap(saved.X, saved.Y)) return false;
            destination = saved;
            return true;
        }

        internal void Clear() => targets.Clear();

        internal byte[] Save()
        {
            using (var stream = new MemoryStream())
            using (var writer = new BinaryWriter(stream))
            {
                writer.Write(Magic);
                writer.Write(Version);
                writer.Write(targets.Count);
                foreach (var row in targets.OrderBy(row => row.Key.Player).ThenBy(row => row.Key.Origin)
                    .ThenBy(row => row.Key.Offer, StringComparer.Ordinal))
                {
                    byte[] key = offers[row.Key.Offer];
                    writer.Write(row.Key.Player);
                    writer.Write(row.Key.Origin);
                    writer.Write((byte)key.Length);
                    writer.Write(key);
                    writer.Write((ushort)row.Value.X);
                    writer.Write((ushort)row.Value.Y);
                }
                return stream.ToArray();
            }
        }

        internal void Load(byte[] data)
        {
            if (data == null) throw new ArgumentNullException(nameof(data));
            if (data.Length < HeaderBytes || data.Length > MaxBytes)
                throw new InvalidDataException("Invalid Garrison rally block length.");
            var loaded = new Dictionary<(int Player, int Origin, string Offer), (int X, int Y)>();
            using (var stream = new MemoryStream(data, false))
            using (var reader = new BinaryReader(stream))
            {
                if (reader.ReadInt32() != Magic || reader.ReadInt32() != Version)
                    throw new InvalidDataException("Unsupported Garrison rally data.");
                int count = reader.ReadInt32();
                if (count < 0 || count > MaxDestinations || count > (data.Length - HeaderBytes) / ShortestRow)
                    throw new InvalidDataException("Invalid Garrison rally destination count.");
                for (int i = 0; i < count; i++)
                {
                    if (stream.Length - stream.Position < ShortestRow)
                        throw new InvalidDataException("Truncated Garrison rally destination.");
                    int player = reader.ReadInt32();
                    int origin = reader.ReadInt32();
                    int length = reader.ReadByte();
                    if (length < 1 || length > MaxOfferBytes || length + 2 * sizeof(ushort) > stream.Length - stream.Position)
                        throw new InvalidDataException("Invalid Garrison rally offer length.");
                    string offer;
                    try { offer = Utf8.GetString(reader.ReadBytes(length)); }
                    catch (DecoderFallbackException error) { throw new InvalidDataException("Invalid Garrison rally offer text.", error); }
                    int x = reader.ReadUInt16(), y = reader.ReadUInt16();
                    var key = (player, origin, offer);
                    if (!ValidPlayer(player) || origin <= 0 || !offers.ContainsKey(offer) || !ValidCoordinate(x, y) || loaded.ContainsKey(key))
                        throw new InvalidDataException("Invalid or duplicate Garrison rally destination.");
                    loaded.Add(key, (x, y));
                }
                if (stream.Position != stream.Length) throw new InvalidDataException("Trailing Garrison rally data.");
            }
            targets = loaded;
        }

        private static bool ValidPlayer(int player) => player >= 1 && player <= 8;
        private static bool ValidCoordinate(int x, int y) => x > 0 && x < 800 && y >= 0 && y < 800;
    }
}
