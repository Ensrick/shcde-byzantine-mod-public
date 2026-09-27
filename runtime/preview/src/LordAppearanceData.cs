using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

namespace ByzantinePreview
{
    internal enum LordAppearanceKind : byte
    {
        PlayerChoice = 1,
        Isaac = 2,
        Logothete = 3,
        Strategos = 4,
        Alexios = 5
    }

    internal readonly struct LordAppearanceTag
    {
        internal LordAppearanceTag(byte owner, LordAppearanceKind kind)
        { Owner = owner; Kind = kind; }
        internal byte Owner { get; }
        internal LordAppearanceKind Kind { get; }
    }

    /// <summary>
    /// Pure Lord identity policy and map-save codec. No game state is touched here, so the
    /// binary format and exact key rules can be tested without launching the game.
    /// </summary>
    internal static class LordAppearanceData
    {
        internal const int MaxTags = 8;
        // The game's building UI uses lord_Type 1/2/6/7 for mosque names and
        // sketches. Byzantine art uses the native Crusader type for cathedrals.
        internal const int ByzantineBaseLordType = 0;
        internal const int CrusaderTileCommand = -18;
        // The game takes custom lordName from the local package folder name. Keep these
        // Windows-folder-safe and require the complete registered name, not a suffix.
        internal const string IsaacKey = "Byzantine_Isaac_II_Angelos";
        internal const string LogotheteKey = "Byzantine_Logothete";
        internal const string StrategosKey = "Byzantine_Strategos";
        internal const string AlexiosKey = "Byzantine_Alexios_I_Komnenos";
        internal static readonly (int Gm, string EnumName)[] NativeGMContract =
        {
            (100, "GM_BODY_LORD"),
            (205, "GM_BODY_ARABIC_LORD"),
            (226, "GM_BODY_BEDOUIN_LORD"),
            (227, "GM_BODY_SCRIBE_LORD"),
            (228, "GM_BODY_LORD_FEMALE"),
            (230, "GM_BODY_LORD_BESSY"),
            (231, "GM_BODY_ARABIC_LORD_FEMALE"),
            (232, "GM_BODY_BEDOUIN_LORD_FEMALE"),
        };
        private const byte Version = 1;
        private static readonly byte[] Magic = Encoding.ASCII.GetBytes("BYZL");

        internal static bool IsNativeLordType(int value) => value >= 0 && value <= 7;

        internal static bool UsesMosqueBuildings(int nativeLordType) =>
            nativeLordType == 1 || nativeLordType == 2 ||
            nativeLordType == 6 || nativeLordType == 7;

        internal static bool IsNativeTileCommand(int value)
        {
            switch (value)
            {
                case -18: case -19: case -199: case -198:
                case -197: case -196: case -195: case -194:
                    return true;
                default: return false;
            }
        }

        // Scribe Lord is locked until newsletter signup. Clicking its locked tile opens the
        // signup prompt without changing the native LordType, so it must not clear our overlay.
        internal static bool AppliesNativeLordChoice(int command, bool scribeUnlocked) =>
            IsNativeTileCommand(command) && (command != -198 || scribeUnlocked);

        // The Byzantine tile forwards the Crusader command through the native UI so
        // the game saves and sends LordType 0. That internal click must not clear the
        // separate Byzantine appearance choice.
        internal static bool ClearsByzantineChoice(int command, bool scribeUnlocked,
            bool singlePlayer, bool internalCrusaderBaseClick) =>
            singlePlayer && !(internalCrusaderBaseClick && command == CrusaderTileCommand) &&
            AppliesNativeLordChoice(command, scribeUnlocked);

        internal static bool IsLordGM(int gm)
        {
            switch (gm)
            {
                case 100: case 205: case 226: case 227:
                case 228: case 230: case 231: case 232:
                    return true;
                default: return false;
            }
        }

        internal static bool IsCompleteAtlas(IEnumerable<(int Slot, bool Alternate)> entries)
        {
            var normal = new bool[1680];
            var alternate = new bool[256];
            int count = 0;
            foreach ((int slot, bool alt) in entries)
            {
                if (alt)
                {
                    if (slot < 0 || slot >= alternate.Length || alternate[slot]) return false;
                    alternate[slot] = true;
                }
                else
                {
                    if (slot < 0 || slot >= normal.Length || normal[slot]) return false;
                    normal[slot] = true;
                }
                count++;
            }
            if (count != 1936) return false;
            foreach (bool present in normal) if (!present) return false;
            foreach (bool present in alternate) if (!present) return false;
            return true;
        }

        internal static bool TryAIKey(string name, out LordAppearanceKind kind)
        {
            kind = default;
            if (string.Equals(name, IsaacKey, StringComparison.OrdinalIgnoreCase))
                kind = LordAppearanceKind.Isaac;
            else if (string.Equals(name, LogotheteKey, StringComparison.OrdinalIgnoreCase))
                kind = LordAppearanceKind.Logothete;
            else if (string.Equals(name, StrategosKey, StringComparison.OrdinalIgnoreCase))
                kind = LordAppearanceKind.Strategos;
            else if (string.Equals(name, AlexiosKey, StringComparison.OrdinalIgnoreCase))
                kind = LordAppearanceKind.Alexios;
            else return false;
            return true;
        }

        internal static byte[] Encode(IReadOnlyDictionary<uint, LordAppearanceTag> tags)
        {
            if (tags.Count > MaxTags) throw new InvalidDataException("Too many Lord appearance tags.");
            var globals = new List<uint>(tags.Keys);
            globals.Sort();
            using (var stream = new MemoryStream())
            using (var writer = new BinaryWriter(stream))
            {
                writer.Write(Magic);
                writer.Write(Version);
                writer.Write((byte)globals.Count);
                foreach (uint global in globals)
                {
                    LordAppearanceTag tag = tags[global];
                    ValidateEntry(global, tag.Owner, tag.Kind);
                    writer.Write(global);
                    writer.Write(tag.Owner);
                    writer.Write((byte)tag.Kind);
                }
                return stream.ToArray();
            }
        }

        internal static Dictionary<uint, LordAppearanceTag> Decode(byte[] bytes)
        {
            var parsed = new Dictionary<uint, LordAppearanceTag>();
            if (bytes == null) throw new InvalidDataException("Missing Lord appearance data.");
            try
            {
                using (var stream = new MemoryStream(bytes, false))
                using (var reader = new BinaryReader(stream))
                {
                    byte[] header = reader.ReadBytes(4);
                    if (header.Length != Magic.Length) throw new InvalidDataException("Truncated Lord appearance data.");
                    for (int i = 0; i < Magic.Length; i++)
                        if (header[i] != Magic[i]) throw new InvalidDataException("Unsupported Lord appearance data.");
                    if (reader.ReadByte() != Version)
                        throw new InvalidDataException("Unsupported Lord appearance version.");
                    int count = reader.ReadByte();
                    if (count > MaxTags) throw new InvalidDataException("Invalid Lord tag count.");
                    for (int i = 0; i < count; i++)
                    {
                        uint global = reader.ReadUInt32();
                        byte owner = reader.ReadByte();
                        LordAppearanceKind kind = (LordAppearanceKind)reader.ReadByte();
                        ValidateEntry(global, owner, kind);
                        if (parsed.ContainsKey(global))
                            throw new InvalidDataException("Duplicate Lord global ID.");
                        parsed.Add(global, new LordAppearanceTag(owner, kind));
                    }
                    if (stream.Position != stream.Length)
                        throw new InvalidDataException("Trailing Lord appearance data.");
                }
            }
            catch (EndOfStreamException ex)
            { throw new InvalidDataException("Truncated Lord appearance data.", ex); }
            return parsed;
        }

        private static void ValidateEntry(uint global, byte owner, LordAppearanceKind kind)
        {
            if (global == 0 || owner < 1 || owner > 8 ||
                kind < LordAppearanceKind.PlayerChoice || kind > LordAppearanceKind.Alexios)
                throw new InvalidDataException("Invalid Lord identity entry.");
        }
    }
}
