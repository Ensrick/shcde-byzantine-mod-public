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
        internal static bool Active(bool editor,bool hud,int mode,int sub,int screen) =>
            editor && hud && mode==1 && ((sub==26 && screen==16)||(sub==29 && screen==12)||(sub==51 && screen==20));
        internal static string Route(string existing,string native,int carrier,bool exact) =>
            existing ?? (carrier==Carrier && exact && Map(native)!=null ? Prefix+Map(native) : null);
    }
    internal sealed class Identities
    {
        private readonly HashSet<uint> ids=new HashSet<uint>();
        internal int Count => ids.Count;
        internal bool Has(uint gid,int carrier) => gid!=0 && carrier==VoicePolicy.Carrier && ids.Contains(gid);
        internal bool Add(uint gid) => gid!=0 && ids.Add(gid);
        internal void Remove(uint gid) => ids.Remove(gid);
        internal void Clear() => ids.Clear();
        internal byte[] Save()
        {
            using(var stream=new MemoryStream()) using(var w=new BinaryWriter(stream))
            { w.Write(0x4D4D4C31); w.Write(ids.Count); var sorted=new List<uint>(ids); sorted.Sort(); foreach(uint gid in sorted) w.Write(gid); return stream.ToArray(); }
        }
        internal void Load(byte[] bytes)
        {
            Clear(); if(bytes==null || bytes.Length==0) return;
            using(var stream=new MemoryStream(bytes)) using(var r=new BinaryReader(stream))
            {
                if(stream.Length<8 || r.ReadInt32()!=0x4D4D4C31) throw new InvalidDataException("Unknown Mameluk identity schema");
                int n=r.ReadInt32(); if(n<0 || n>65535 || bytes.Length!=8+n*4L) throw new InvalidDataException("Invalid Mameluk identity length");
                var fresh=new HashSet<uint>();
                for(int i=0;i<n;i++) { uint gid=r.ReadUInt32(); if(gid==0 || !fresh.Add(gid)) throw new InvalidDataException("Invalid Mameluk identity"); }
                foreach(uint gid in fresh) ids.Add(gid);
            }
        }
    }
}
