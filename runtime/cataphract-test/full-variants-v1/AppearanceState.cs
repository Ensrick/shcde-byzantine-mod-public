using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;

namespace ByzantineCataphractVariants
{
    // Stable on-disk values: append rather than reorder these lists.
    internal enum Coat : byte { Bay, Black, IronGrey, Chestnut, Palomino, White }
    internal enum Weapon : byte { Mace, Lance, Native }
    internal enum Armor : byte { Lamellar, Scale }
    internal enum Finish : byte { Steel, FireGilded }
    internal struct Appearance
    {
        internal readonly Coat Coat;
        internal readonly Weapon Weapon;
        internal readonly Armor Armor;
        internal readonly Finish Finish;
        internal readonly byte Shield;
        internal Appearance(Coat coat, Weapon weapon, Armor armor, Finish finish, byte shield)
        { Coat=coat; Weapon=weapon; Armor=armor; Finish=finish; Shield=shield; }
        internal int Pair => (int)Coat*2+(int)Weapon;
        internal static Appearance FirstTest(Weapon weapon) => new Appearance(Coat.Black,weapon,Armor.Scale,Finish.Steel,10);
        internal void Validate()
        {
            if ((byte)Coat>5 || (byte)Weapon>2 || (byte)Armor>1 || (byte)Finish>1 || Shield>22)
                throw new InvalidDataException("Invalid Cataphract appearance.");
        }
    }

    /// <summary>
    /// Plugin-owned exact-global-ID appearance extension. Does not modify the shared
    /// Units save key or its old enum/assembly contract. Register its own SE save key
    /// at integration. Enrollment must follow exact saved recruitment identities,
    /// not the visibility/render order. Owner colour is deliberately absent.
    /// </summary>
    internal sealed class AppearanceState
    {
        private const int Magic=0x31564143, Version=1, MaxUnits=100000;
        private readonly object gate=new object();
        private readonly Random random;
        private Dictionary<int,Appearance> units=new Dictionary<int,Appearance>();
        private Dictionary<int,Deck> players=new Dictionary<int,Deck>();
        private sealed class Bag
        {
            internal readonly byte[] Order; internal int Next;
            internal Bag(byte[] order,int next=0) { Order=order; Next=next; }
        }
        private sealed class Deck { internal Bag Main,Styles,Shields; }
        internal AppearanceState(Random random) { this.random=random??throw new ArgumentNullException(nameof(random)); }
        internal AppearanceState():this(new Random()) { }
        internal int Count { get { lock(gate)return units.Count; } }
        internal bool TryGet(int global,out Appearance result) { lock(gate)return units.TryGetValue(global,out result); }
        internal Appearance Assign(int global,int player)
        {
            if(global<=0)throw new ArgumentOutOfRangeException(nameof(global));
            if(player<1||player>8)throw new ArgumentOutOfRangeException(nameof(player));
            lock(gate)
            {
                if(units.TryGetValue(global,out var existing))return existing;
                if(units.Count>=MaxUnits)throw new InvalidOperationException("Cataphract appearance capacity exceeded.");
                if(!players.TryGetValue(player,out var deck))players.Add(player,deck=new Deck());
                if(deck.Main==null||deck.Main.Next==84)deck.Main=new Bag(NewCycle());
                if(deck.Styles==null||deck.Styles.Next==2)deck.Styles=new Bag(Shuffle(new byte[]{0,1}));
                if(deck.Shields==null||deck.Shields.Next==23)deck.Shields=new Bag(Shuffle(Enumerable.Range(0,23).Select(i=>(byte)i).ToArray()));
                byte card=deck.Main.Order[deck.Main.Next++];
                var value=new Appearance((Coat)(card/4),(Weapon)((card/2)%2),(Armor)deck.Styles.Order[deck.Styles.Next++],(Finish)(card%2),deck.Shields.Order[deck.Shields.Next++]);
                units.Add(global,value); return value;
            }
        }
        // The accepted first-test art was uniform Black/steel/scale/round flower.
        // Preserve that visible appearance on pre-extension units without consuming
        // a new recruitment draw; retain the old exact saved weapon choice.
        internal void ImportFirstTest(int global,Weapon weapon)
        {
            if(global<=0||(byte)weapon>2)throw new ArgumentOutOfRangeException();
            lock(gate)if(!units.ContainsKey(global))
            { if(units.Count>=MaxUnits)throw new InvalidOperationException("Cataphract appearance capacity exceeded.");units.Add(global,Appearance.FirstTest(weapon)); }
        }
        internal bool Remove(int global) { lock(gate)return units.Remove(global); }
        internal void Clear() { lock(gate){units.Clear();players.Clear();} }
        private byte[] Shuffle(byte[] values)
        { for(int i=values.Length-1;i>0;i--){int j=random.Next(i+1);byte t=values[i];values[i]=values[j];values[j]=t;}return values; }
        private byte[] NewCycle()
        {
            // Seven independently shuffled 12-card blocks. Each six-card bag has
            // every coat; each pair has both weapons; each 12 has every coat/weapon.
            var pairs=new byte[84];
            for(int block=0;block<7;block++)
            {
                byte[] coats=Shuffle(new byte[]{0,1,2,3,4,5});
                for(int pair=0;pair<3;pair++)
                {
                    int w=random.Next(2);pairs[block*12+pair*2]=(byte)(coats[pair*2]*2+w);
                    pairs[block*12+pair*2+1]=(byte)(coats[pair*2+1]*2+1-w);
                }
                byte[] zero=Shuffle(pairs.Skip(block*12).Take(6).Where(c=>c%2==1).Select(c=>(byte)(c^1)).ToArray());
                byte[] one=Shuffle(pairs.Skip(block*12).Take(6).Where(c=>c%2==0).Select(c=>(byte)(c^1)).ToArray());
                for(int pair=0;pair<3;pair++)
                { int w=random.Next(2);pairs[block*12+6+pair*2]=w==0?zero[pair]:one[pair];pairs[block*12+7+pair*2]=w==0?one[pair]:zero[pair]; }
            }
            // Bipartite matching: each fresh seven-entry finish bag has one gold,
            // and the 12 gold selections cover all 12 coat/weapon combinations.
            // Randomized candidate order avoids the former fixed modulo-7 phase.
            byte[][] candidates=new byte[12][];
            for(int b=0;b<12;b++)candidates[b]=Shuffle(Enumerable.Range(b*7,7).Select(i=>(byte)i).ToArray());
            int[] match=Enumerable.Repeat(-1,12).ToArray();
            Func<int,bool[],bool> augment=null;
            augment=(block,seen)=>
            {
                foreach(int position in candidates[block])
                {
                    int combination=pairs[position];if(seen[combination])continue;seen[combination]=true;
                    if(match[combination]<0||augment(match[combination]/7,seen)){match[combination]=position;return true;}
                }
                return false;
            };
            foreach(int b in Shuffle(Enumerable.Range(0,12).Select(i=>(byte)i).ToArray()))
                if(!augment(b,new bool[12]))throw new InvalidOperationException("Unmatchable balanced finish cycle.");
            var result=pairs.Select(c=>(byte)(c*2)).ToArray();foreach(int i in match)result[i]|=1;
            if(!ValidCycle(result))throw new InvalidOperationException("Invalid generated variant cycle.");
            return result;
        }
        private static bool ValidCycle(byte[] a)
        {
            if(a.Length!=84||a.Any(v=>v>=24))return false;
            for(int i=0;i<84;i+=2)if(a[i]/2%2==a[i+1]/2%2)return false;
            for(int i=0;i<84;i+=6)if(a.Skip(i).Take(6).Select(v=>v/4).Distinct().Count()!=6)return false;
            for(int i=0;i<84;i+=7)if(a.Skip(i).Take(7).Count(v=>v%2==1)!=1)return false;
            for(int i=0;i<84;i+=12)if(a.Skip(i).Take(12).Select(v=>v/2).Distinct().Count()!=12)return false;
            for(int p=0;p<12;p++)if(a.Count(v=>v/2==p)!=7||a.Count(v=>v/2==p&&v%2==1)!=1)return false;
            return true;
        }
        internal byte[] Save()
        {
            lock(gate)using(var s=new MemoryStream())using(var w=new BinaryWriter(s))
            {
                w.Write(Magic);w.Write(Version);w.Write(units.Count);
                foreach(var pair in units.OrderBy(p=>p.Key))
                { var a=pair.Value;w.Write(pair.Key);w.Write((byte)a.Coat);w.Write((byte)a.Weapon);w.Write((byte)a.Armor);w.Write((byte)a.Finish);w.Write(a.Shield); }
                w.Write(players.Count);
                foreach(var p in players.OrderBy(p=>p.Key))
                { w.Write((byte)p.Key);WriteBag(w,p.Value.Main);WriteBag(w,p.Value.Styles);WriteBag(w,p.Value.Shields); }
                w.Flush();byte[] body=s.ToArray();using(var sha=SHA256.Create())return body.Concat(sha.ComputeHash(body)).ToArray();
            }
        }
        private static void WriteBag(BinaryWriter w,Bag b) { w.Write((byte)b.Next);w.Write(b.Order); }
        internal void Load(byte[] data)
        {
            if(data==null||data.Length<48||data.Length>1000000)throw new InvalidDataException("Invalid variant payload size.");
            byte[] body=data.Take(data.Length-32).ToArray();
            using(var sha=SHA256.Create())if(!sha.ComputeHash(body).SequenceEqual(data.Skip(body.Length)))throw new InvalidDataException("Variant checksum mismatch.");
            var loaded=new Dictionary<int,Appearance>();var decks=new Dictionary<int,Deck>();
            using(var s=new MemoryStream(body,false))using(var r=new BinaryReader(s))
            {
                try
                {
                    if(r.ReadInt32()!=Magic||r.ReadInt32()!=Version)throw new InvalidDataException("Unknown variant format.");
                    int n=r.ReadInt32();if(n<0||n>MaxUnits)throw new InvalidDataException("Invalid identity count.");
                    for(int i=0;i<n;i++)
                    {
                        int id=r.ReadInt32();var a=new Appearance((Coat)r.ReadByte(),(Weapon)r.ReadByte(),(Armor)r.ReadByte(),(Finish)r.ReadByte(),r.ReadByte());a.Validate();
                        if(id<=0||loaded.ContainsKey(id))throw new InvalidDataException("Invalid or duplicate global identity.");loaded.Add(id,a);
                    }
                    int players=r.ReadInt32();if(players<0||players>8)throw new InvalidDataException("Invalid player count.");
                    for(int i=0;i<players;i++)
                    {
                        int player=r.ReadByte();if(player<1||player>8||decks.ContainsKey(player))throw new InvalidDataException("Invalid or duplicate player.");
                        var d=new Deck{Main=ReadBag(r,84),Styles=ReadBag(r,2),Shields=ReadBag(r,23)};
                        if(!ValidCycle(d.Main.Order)||!Permutation(d.Styles.Order,2)||!Permutation(d.Shields.Order,23))throw new InvalidDataException("Invalid remaining variant bag.");decks.Add(player,d);
                    }
                    if(s.Position!=s.Length)throw new InvalidDataException("Trailing variant bytes.");
                }
                catch(EndOfStreamException e){throw new InvalidDataException("Truncated variant data.",e);}
            }
            lock(gate){units=loaded;players=decks;}
        }
        private static Bag ReadBag(BinaryReader r,int size)
        { int n=r.ReadByte();byte[] order=r.ReadBytes(size);if(n>size||order.Length!=size)throw new InvalidDataException("Invalid bag cursor.");return new Bag(order,n); }
        private static bool Permutation(byte[] a,int size)=>a.Length==size&&a.All(v=>v<size)&&a.Distinct().Count()==size;
    }
}
