using System;
using System.Collections.Generic;
using System.IO;

namespace MamelukVoiceTest
{
    internal static class VoicePolicy
    {
        internal const int Carrier=74;
        internal const string Prefix="Mmlk|";
        internal static readonly string[] Suffixes={"S1","S2","S3","S4","S5","S6","M1","M2","M3","M4","M5","ATKA1","ATKH1","ATKM1","ATKM2","ATKM3","ATKM4","Disband1","Moat1"};
        internal static string Map(string file)
        {
            if(string.IsNullOrEmpty(file)) return null;
            string name=file.Replace('\\','/'); name=name.Substring(name.LastIndexOf('/')+1);
            foreach(string suffix in Suffixes)
                if(string.Equals(name,"Ahorse_"+suffix+".wav",StringComparison.OrdinalIgnoreCase)) return "MamelukRider_"+suffix+".wav";
            return null;
        }
        internal static bool Expected(string name) => name=="MamelukRider_Recruit1.wav" || Array.Exists(Suffixes,s=>name=="MamelukRider_"+s+".wav");
        internal static bool Speaker(bool multiplayer,bool tagged,uint global,int carrier,int alive,int owner,int local,bool killed) =>
            !multiplayer && tagged && global!=0 && carrier==Carrier && alive==2 && owner==local && !killed;
        // A successful create may still be NeedsInit. Only subsequent live,
        // controllable units can speak; the exact slot's global generation is saved at creation.
        internal static bool NewEditorIdentity(uint global, int carrier, int alive) =>
            global != 0 && carrier == Carrier && (alive == 1 || alive == 2);
        internal static bool Active(bool editor,bool hud,int mode,int sub,int screen) =>
            editor && hud && mode==1 && ((sub==26 && screen==16)||(sub==29 && screen==12)||(sub==51 && screen==20));
        internal static string Route(string existing, string native, int carrier, bool exact)
        {
            if (existing != null || carrier != Carrier || !exact) return existing;
            string name = Map(native);
            return name == null ? null : Prefix + name;
        }
    }

    internal readonly struct MamelukLoadout
    {
        internal MamelukLoadout(byte key) { Key = key; }
        internal byte Key { get; }
        internal bool Lance => (Key & 1) != 0;
        internal bool Lamellar => (Key & 2) != 0;
    }

    internal sealed class Identities
    {
        private const int LegacySchema = 0x4D4D4C31;
        private const int LoadoutSchema = 0x4D4D4C32;
        private const byte FullPool = 3;
        private readonly Dictionary<uint, MamelukLoadout> ids = new Dictionary<uint, MamelukLoadout>();
        private readonly Func<int> randomBit;
        private byte armourPool = FullPool, weaponPool = FullPool;

        internal Identities(Func<int> pick = null)
        {
            var random = new Random();
            randomBit = pick ?? (() => random.Next(2));
        }

        internal int Count => ids.Count;
        internal bool Has(uint gid, int carrier) => gid != 0 && carrier == VoicePolicy.Carrier && ids.ContainsKey(gid);
        internal bool Get(uint gid, int carrier, out MamelukLoadout loadout)
        {
            loadout = default;
            return gid != 0 && carrier == VoicePolicy.Carrier && ids.TryGetValue(gid, out loadout);
        }

        internal bool Add(uint gid)
        {
            if (gid == 0 || ids.ContainsKey(gid)) return false;
            int weapon = Draw(ref weaponPool);
            int armour = Draw(ref armourPool);
            ids.Add(gid, new MamelukLoadout((byte)(weapon | armour << 1)));
            return true;
        }

        private int Draw(ref byte pool)
        {
            int choice = pool == FullPool ? randomBit() : pool == 1 ? 0 : 1;
            pool = (byte)(pool & ~(1 << choice));
            if (pool == 0) pool = FullPool;
            return choice;
        }

        internal void Remove(uint gid) => ids.Remove(gid);
        internal void Clear() { ids.Clear(); armourPool = weaponPool = FullPool; }

        internal byte[] Save()
        {
            using (var stream = new MemoryStream())
            using (var writer = new BinaryWriter(stream))
            {
                writer.Write(LoadoutSchema);
                writer.Write(ids.Count);
                writer.Write(weaponPool);
                writer.Write(armourPool);
                var ordered = new List<uint>(ids.Keys);
                ordered.Sort();
                foreach (uint gid in ordered) { writer.Write(gid); writer.Write(ids[gid].Key); }
                return stream.ToArray();
            }
        }

        internal void Load(byte[] bytes)
        {
            Clear();
            if (bytes == null || bytes.Length == 0) return;
            using (var stream = new MemoryStream(bytes))
            using (var reader = new BinaryReader(stream))
            {
                if (stream.Length < 8) throw new InvalidDataException("Truncated Mameluk identity schema.");
                int schema = reader.ReadInt32();
                if (schema != LegacySchema && schema != LoadoutSchema) throw new InvalidDataException("Unknown Mameluk identity schema.");
                bool legacy = schema == LegacySchema;
                int count = reader.ReadInt32();
                if (count < 0 || count > 65535 || bytes.Length != (legacy ? 8 + count * 4L : 10 + count * 5L))
                    throw new InvalidDataException("Invalid Mameluk identity length.");
                byte weapons = legacy ? FullPool : reader.ReadByte();
                byte armours = legacy ? FullPool : reader.ReadByte();
                if (weapons < 1 || weapons > FullPool || armours < 1 || armours > FullPool)
                    throw new InvalidDataException("Invalid Mameluk appearance pool.");
                var fresh = new Dictionary<uint, MamelukLoadout>();
                for (int i = 0; i < count; i++)
                {
                    uint gid = reader.ReadUInt32();
                    byte key = legacy ? (byte)((gid ^ (gid >> 11)) & FullPool) : reader.ReadByte();
                    if (gid == 0 || key > FullPool || fresh.ContainsKey(gid)) throw new InvalidDataException("Invalid Mameluk identity.");
                    fresh.Add(gid, new MamelukLoadout(key));
                }
                foreach (var entry in fresh) ids.Add(entry.Key, entry.Value);
                weaponPool = weapons;
                armourPool = armours;
            }
        }
    }
}
