using System;
using System.IO;

namespace ByzantineCombatAudio
{
    internal readonly struct CombatEquipment
    {
        internal readonly bool Sword, Shield, Axe;
        internal bool CanStrikeShield => Sword || Axe;
        internal CombatEquipment(bool sword, bool shield, bool axe = false) { Sword = sword; Shield = shield; Axe = axe; }
    }

    internal static class SwordShieldPolicy
    {
        internal static CombatEquipment Stock(int type, int demolisherShieldHealth = 0)
        {
            bool sword = type == 27 || type == 55 || type == 73 || type == 74 || type == 75 || type == 80 || type == 82;
            bool shield = type == 26 || type == 27 || type == 28 || type == 75 || type == 82 ||
                (type == 85 && demolisherShieldHealth > 0);
            return new CombatEquipment(sword, shield);
        }

        internal static CombatEquipment Tagged(string key, string loadout)
        {
            switch (key)
            {
                case "byzantine:hoplite": return new CombatEquipment(false, true);
                case "byzantine:border_rider": return new CombatEquipment(false, false);
                case "byzantine:vanguard": return new CombatEquipment(true, true);
                case "byzantine:sentinel": return new CombatEquipment(false, true, true); // His melee weapon is a beaked axe.
                case "byzantine:cataphract": return new CombatEquipment(false, true); // Mace/lance, never a sword.
                case "byzantine:varangian":
                    if (loadout == "sword_shield") return new CombatEquipment(true, true);
                    if (loadout == "danish_axe" || loadout == "one_hand_axe") return new CombatEquipment(false, true, true);
                    return default;
                default: return default;
            }
        }

        internal static bool Eligible(CombatEquipment attacker, CombatEquipment defender,
            uint before, uint after, bool sameAttacker, bool sameDefender) =>
            attacker.CanStrikeShield && defender.Shield && sameAttacker && sameDefender && before > after && after > 0;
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
