using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineBorderRiderActions
{
 internal readonly struct Appearance
 {
  internal readonly int Coat, Shield;
  internal Appearance(int coat,int shield)
  {
   if(coat<0||coat>=6||shield<0||shield>=7)throw new ArgumentOutOfRangeException();
   Coat=coat;Shield=shield;
  }
 }

 // Private Border Rider state. Shared HorseCoatState/Cataphract distributions
 // and their save keys are deliberately not extended or rewritten.
 internal sealed class VariantState
 {
  internal const int CoatCount=6,ShieldCount=7;
  private const int Magic=0x56415242,Version=1,MaxUnits=100000;
  private readonly object gate=new object();
  private ulong seed;
  private Dictionary<int,Appearance> appearances=new Dictionary<int,Appearance>();
  private Dictionary<int,Deck> decks=new Dictionary<int,Deck>();
  internal VariantState(ulong seed){this.seed=seed==0?0x9E3779B97F4A7C15UL:seed;}
  internal int Count{get{lock(gate)return appearances.Count;}}
  internal bool TryGet(int global,out Appearance value){lock(gate)return appearances.TryGetValue(global,out value);}
  internal Appearance Assign(int global,int player)
  {
   if(global<=0||player<0||player>8)throw new ArgumentOutOfRangeException();
   lock(gate)
   {
    if(appearances.TryGetValue(global,out Appearance value))return value;
    if(appearances.Count>=MaxUnits)throw new InvalidDataException("Border Rider appearance limit reached.");
    int coat=GetDeck(player,0).Draw(),shield=GetDeck(player,1).Draw();
    value=new Appearance(coat,shield);appearances.Add(global,value);return value;
   }
  }
  private Deck GetDeck(int player,int axis)
  {
   int key=player*2+axis;
   if(!decks.TryGetValue(key,out Deck deck))
   {
    deck=new Deck(axis==0?CoatCount:ShieldCount,Mix(seed^(ulong)(key+1)*0xD6E8FEB86659FD93UL));
    decks.Add(key,deck);
   }
   return deck;
  }
  internal void Prune(HashSet<int> valid)
  {if(valid==null)throw new ArgumentNullException(nameof(valid));lock(gate)foreach(int id in appearances.Keys.Where(k=>!valid.Contains(k)).ToArray())appearances.Remove(id);}
  internal void Clear()
  {lock(gate){appearances.Clear();decks.Clear();seed=Mix(seed);}}
  internal byte[] Save()
  {
   lock(gate)using(var stream=new MemoryStream())using(var writer=new BinaryWriter(stream))
   {
    writer.Write(Magic);writer.Write(Version);writer.Write(seed);writer.Write(appearances.Count);
    foreach(var pair in appearances.OrderBy(p=>p.Key)){writer.Write(pair.Key);writer.Write((byte)pair.Value.Coat);writer.Write((byte)pair.Value.Shield);}
    writer.Write(decks.Count);
    foreach(var pair in decks.OrderBy(p=>p.Key))
    {writer.Write((byte)(pair.Key/2));writer.Write((byte)(pair.Key%2));writer.Write((byte)pair.Value.Position);writer.Write((byte)pair.Value.Order.Length);writer.Write(pair.Value.RandomState);writer.Write(pair.Value.Order);}
    writer.Flush();return stream.ToArray();
   }
  }
  // Parse completely before replacing any state. Corruption cannot silently
  // reroll previously assigned units or partially advance either option pool.
  internal void Load(byte[] bytes)
  {
   if(bytes==null)throw new ArgumentNullException(nameof(bytes));
   if(bytes.Length>1000000)throw new InvalidDataException("Oversized Border Rider appearance payload.");
   var nextAppearances=new Dictionary<int,Appearance>();var nextDecks=new Dictionary<int,Deck>();ulong nextSeed;
   using(var stream=new MemoryStream(bytes,false))using(var reader=new BinaryReader(stream))
   {
    try
    {
     if(reader.ReadInt32()!=Magic||reader.ReadInt32()!=Version)throw new InvalidDataException("Unknown Border Rider appearance format.");
     nextSeed=reader.ReadUInt64();if(nextSeed==0)throw new InvalidDataException("Invalid appearance seed.");
     int count=reader.ReadInt32();if(count<0||count>MaxUnits)throw new InvalidDataException("Invalid appearance count.");
     for(int i=0;i<count;i++)
     {
      int global=reader.ReadInt32(),coat=reader.ReadByte(),shield=reader.ReadByte();
      if(global<=0||coat>=CoatCount||shield>=ShieldCount||nextAppearances.ContainsKey(global))throw new InvalidDataException("Invalid or duplicate appearance identity.");
      nextAppearances.Add(global,new Appearance(coat,shield));
     }
     int players=reader.ReadInt32();if(players<0||players>18)throw new InvalidDataException("Invalid appearance pool count.");
     for(int i=0;i<players;i++)
     {
      int player=reader.ReadByte(),axis=reader.ReadByte(),position=reader.ReadByte(),size=reader.ReadByte();ulong random=reader.ReadUInt64();
      if(player>8||axis>1||size!=(axis==0?CoatCount:ShieldCount)||position>size||random==0||nextDecks.ContainsKey(player*2+axis))throw new InvalidDataException("Invalid saved appearance pool.");
      byte[] order=reader.ReadBytes(size);
      if(order.Length!=size||order.Any(n=>n>=size)||order.Distinct().Count()!=size)throw new InvalidDataException("Invalid appearance permutation.");
      nextDecks.Add(player*2+axis,new Deck(order,position,random));
     }
     if(stream.Position!=stream.Length)throw new InvalidDataException("Trailing appearance payload.");
    }
    catch(EndOfStreamException error){throw new InvalidDataException("Truncated appearance payload.",error);}
   }
   lock(gate){seed=nextSeed;appearances=nextAppearances;decks=nextDecks;}
  }
  private static ulong Mix(ulong n)
  {unchecked{n+=0x9E3779B97F4A7C15UL;n=(n^(n>>30))*0xBF58476D1CE4E5B9UL;n=(n^(n>>27))*0x94D049BB133111EBUL;n^=n>>31;return n==0?1:n;}}
  private sealed class Deck
  {
   internal readonly byte[] Order;internal int Position;internal ulong RandomState;
   internal Deck(int size,ulong seed){Order=Enumerable.Range(0,size).Select(i=>(byte)i).ToArray();Position=size;RandomState=seed;}
   internal Deck(byte[] order,int position,ulong state){Order=order;Position=position;RandomState=state;}
   private uint Next()
   {unchecked{ulong x=RandomState;x^=x>>12;x^=x<<25;x^=x>>27;RandomState=x;return(uint)((x*2685821657736338717UL)>>32);}}
   internal byte Draw()
   {
    if(Position==Order.Length)
    {
     for(int i=Order.Length-1;i>0;i--){int j=(int)(Next()%(uint)(i+1));byte value=Order[i];Order[i]=Order[j];Order[j]=value;}
     Position=0;
    }
    return Order[Position++];
   }
  }
 }
}
