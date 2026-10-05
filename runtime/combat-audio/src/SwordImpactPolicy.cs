using System;
using System.IO;

namespace ByzantineCombatAudio
{
    /// <summary>
    /// Native sword-impact clips: SFXManager banks 65 and 66. The game decides when a sword
    /// contact is audible and plays one of these. A custom clip may fill that one slot; it never
    /// adds a second sound. 0.1.x added a sound per damage event instead (about 245 per second in a
    /// mid-size Swordsman fight), filled all 20 SFX channels and dropped 87% of native sword sounds.
    /// </summary>
    internal static class SwordImpactPolicy
    {
        internal static readonly string[] NativeImpactNames =
        {
            "swclang1", "swclang2", "swclang3", "swcombi1", "swcombi4", "swhit1", "swhit11", "swhit15", // bank 65
            "swhit3", "swhit8", "swhit9", "swscrape1", "swclang4", "swclang5", "swcombi8", "swcombi9",   // bank 66
        };

        internal static bool IsImpact(string name)
        {
            if (string.IsNullOrEmpty(name)) return false;
            name = name.Replace('\\', '/'); name = name.Substring(name.LastIndexOf('/') + 1).ToLowerInvariant();
            if (name.EndsWith(".wav", StringComparison.Ordinal)) name = name.Substring(0, name.Length - 4);
            return Array.IndexOf(NativeImpactNames, name) >= 0;
        }
    }

    /// <summary>Chooses what fills one native sword-impact slot: -1 keeps the game's clip, otherwise a custom index.</summary>
    internal sealed class SwordImpactSelector
    {
        private readonly HurtSoundChance chance;
        private readonly BowShotShuffle shuffle;
        private readonly int percent;

        internal SwordImpactSelector(int customCount, int percent, int seed)
        {
            if (percent < 0 || percent > 100) throw new ArgumentOutOfRangeException(nameof(percent));
            this.percent = percent;
            chance = new HurtSoundChance(new Random(seed));
            shuffle = new BowShotShuffle(customCount, seed ^ 0x5eed);
        }

        internal int Next() => chance.Keep(percent) ? shuffle.Next() : -1;
    }

    internal static class ShieldHitPack
    {
        internal static (int Rate, short[] Samples)[] Read(string path)
        {
            using (var reader = new BinaryReader(File.OpenRead(path)))
            {
                if (System.Text.Encoding.ASCII.GetString(reader.ReadBytes(8)) != "SHLDSFX1") throw new InvalidDataException("Invalid shield hit header.");
                int count = reader.ReadInt32();
                if (count < 2 || count > 64) throw new InvalidDataException("Invalid shield hit count.");
                var result = new (int Rate, short[] Samples)[count];
                for (int i = 0; i < count; i++)
                {
                    int rate = reader.ReadInt32(), frames = reader.ReadInt32(), length = reader.ReadInt32();
                    if (rate != 48000 || frames < 2400 || frames > 48000 || length != frames * 2)
                        throw new InvalidDataException("Invalid shield hit dimensions.");
                    byte[] pcm = reader.ReadBytes(length);
                    if (pcm.Length != length) throw new EndOfStreamException("Truncated shield hit PCM.");
                    var values = new short[frames]; Buffer.BlockCopy(pcm, 0, values, 0, length); result[i] = (rate, values);
                }
                if (reader.BaseStream.Position != reader.BaseStream.Length) throw new InvalidDataException("Trailing shield hit data.");
                return result;
            }
        }
    }
}
