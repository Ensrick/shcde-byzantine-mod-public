using System.Collections.Generic;
namespace ByzantineCataphractTest
{
 // Each Unity caller completes Begin/Keep/Prune in one callback-free region
 // after drawing. Retain integer capacity only, never bindings or clock values.
 internal sealed class ClockRetention
 {
  private readonly HashSet<int> live=new HashSet<int>();
  private readonly List<int> stale=new List<int>();
  internal void Begin(){live.Clear();}
  internal void Keep(int global){live.Add(global);}
  internal void Prune(Dictionary<int,ActionClock> clocks)
  {
   stale.Clear();
   foreach(int global in clocks.Keys)if(!live.Contains(global))stale.Add(global);
   // Remove only after enumeration; the shipped net481 dictionary invalidates
   // its enumerator on removal. Retained clocks keep their existing instances.
   foreach(int global in stale)clocks.Remove(global);
  }
 }
}
