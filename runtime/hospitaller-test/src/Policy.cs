using System;
using System.Collections.Generic;
using System.IO;

namespace HospitallerTest
{
    internal sealed class Identities
    {
        private readonly HashSet<uint> ids = new HashSet<uint>();
        internal int Count => ids.Count;
        internal bool Has(uint global, int carrier) => global != 0 && carrier == 27 && ids.Contains(global);
        internal bool Add(uint global) => global != 0 && ids.Add(global);
        internal void Remove(uint global) => ids.Remove(global);
        internal void Clear() => ids.Clear();
        internal byte[] Save()
        {
            using (var stream = new MemoryStream())
            using (var writer = new BinaryWriter(stream))
            {
                writer.Write(0x48535031); writer.Write(ids.Count);
                var sorted = new List<uint>(ids); sorted.Sort();
                foreach (uint id in sorted) writer.Write(id);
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
                if (reader.ReadInt32() != 0x48535031) throw new InvalidDataException("Unknown identity schema");
                int count = reader.ReadInt32();
                if (count < 0 || count > 65535 || stream.Length != 8 + count * 4L)
                    throw new InvalidDataException("Invalid identity length");
                var loaded = new HashSet<uint>();
                for (int i = 0; i < count; i++)
                {
                    uint id = reader.ReadUInt32();
                    if (id == 0 || !loaded.Add(id)) throw new InvalidDataException("Invalid duplicate identity");
                }
                foreach (uint id in loaded) ids.Add(id);
            }
        }
    }

    internal static class Policy
    {
        // Cheer occupies (284,44,64,34); the landscape toggle (360,44,150,27).
        internal const float SpawnPanelLeft=284, SpawnPanelTop=84, SpawnPanelWidth=164, SpawnPanelHeight=35;
        internal static readonly string[] Clips = { "ready", "rest", "walk", "sprint", "overhead",
            "diagonal_right", "diagonal_left", "thrust_left", "thrust_right", "death_forward",
            "death_arrow", "victory", "to_rest", "to_ready" };
        internal static readonly string[] Attacks = { "overhead", "diagonal_right", "diagonal_left", "thrust_left", "thrust_right" };
        internal static uint DoubleHealth(uint hp) => (uint)Math.Min(int.MaxValue, (ulong)hp * 2);
        internal static int DoubleDamage(int damage) => damage <= 0 ? damage : (int)Math.Min(int.MaxValue, (long)damage * 2);
        internal static int Frame(double t, double seconds, int count, bool loop)
        {
            if (count <= 0 || seconds <= 0 || double.IsNaN(t)) throw new ArgumentOutOfRangeException();
            t = Math.Max(0, t);
            if (loop) t %= seconds;
            return Math.Min(count - 1, (int)(Math.Min(1, t / seconds) * (loop ? count : count - 1)));
        }
        internal static int Phase(int phase, int phases, int count) =>
            (int)Math.Round(Math.Max(0, Math.Min(phases - 1, phase)) * (count - 1.0) / (phases - 1));
        internal static int AttackFrame(string key,double phase,int count)
        {
            // Initial native-hit alignment from exported chronological pose review, not
            // a weapon/target collision measurement. Native damage phase7 is zero-based6.
            double contact=key=="overhead" ? .34 : key=="diagonal_right" ? .45 : key=="diagonal_left" ? .62 : .5;
            phase=Math.Max(0,Math.Min(11,phase));
            double t=phase<=6 ? phase*contact/6 : contact+(phase-6)*(1-contact)/5;
            return Math.Min(count-1,(int)Math.Round(t*(count-1)));
        }
        internal static bool Active(bool editor, bool hud, int menu, int sub, int screen) =>
            editor && hud && menu == 1 && ((sub == 26 && screen == 16) ||
                (sub == 29 && screen == 12) || (sub == 51 && screen == 20));
        internal static bool CanPlace(bool armed,bool panel,int item,bool inGame,bool construction,int mouse,bool multiplayer,int action,int sub) =>
            armed && panel && item==275 && !inGame && !construction && mouse==3 && !multiplayer && action==7 && sub==275;
    }

    internal sealed class Playback
    {
        internal int LastState = 1, LastPhase = -1, LastGroup = -1, AttackNumber = -1, Stride;
        internal long Entered, IdleEntered, PhaseEntered;
        internal string Death = "death_forward";
        internal void Reset(long tick)
        {
            LastState=1; LastPhase=LastGroup=AttackNumber=-1; Stride=0;
            Entered=IdleEntered=PhaseEntered=tick; Death="death_forward";
        }
        internal void State(int state, long tick)
        {
            if (state == 0 || state == LastState) return;
            LastState = state; Entered = tick;
            if (state == 1) IdleEntered = tick;
            if (state == 111) Death = "death_arrow";
            else if (state >= 112 && state <= 116) Death = "death_forward";
            LastPhase = LastGroup = -1;
        }
        internal string Action(int slot, bool sprint, long tick, out double seconds, out int nativePhase)
        {
            seconds = Math.Max(0, tick - Entered) / 40.0; nativePhase = -1;
            if (slot >= 0 && slot < 128)
            {
                int phase = slot / 8;
                if (LastPhase >= 12 && phase <= 3) Stride++;
                LastPhase = phase;
                nativePhase = phase;
                return sprint ? "sprint" : "walk";
            }
            if (slot >= 224 && slot < 416)
            {
                int group = (slot - 224) / 96, phase = (slot - 224) % 96 / 8;
                if (LastGroup != group || (LastPhase >= 8 && phase <= 2)) AttackNumber++;
                if(LastGroup!=group || LastPhase!=phase) PhaseEntered=tick;
                LastGroup = group; LastPhase = phase; nativePhase = phase;
                return Policy.Attacks[Math.Max(0, AttackNumber) % Policy.Attacks.Length];
            }
            if (LastState == 110) return Death;
            if (slot >= 896 && slot < 1088) { nativePhase = (slot - 896) / 8; Death = "death_arrow"; return Death; }
            if (slot >= 512 && slot < 896) { nativePhase = (slot - 512) % 192 / 8; Death = "death_forward"; return Death; }
            if (slot >= 448 && slot < 512) return "victory";
            seconds = Math.Max(0, tick - IdleEntered) / 40.0;
            return "ready";
        }
        internal int AttackPhaseTicks(int phase)
        {
            int entry=LastState==107 ? 4 : 3;
            if(LastGroup==0) return entry*(phase==3?2:phase==8?3:1);
            return entry*(phase==6?2:1);
        }
    }
}
