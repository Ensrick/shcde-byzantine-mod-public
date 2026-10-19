// Finite test boundary only. Actual owner Tick/Restore never enter Get/Sprite/loading.
#pragma warning disable CS0649
using System;
using System.Collections.Generic;
using UnityEngine;
namespace ByzantineBorderRiderActions {
 internal sealed class Row { internal int Page; }
 internal sealed class ArtBank:IDisposable {
  internal sealed class Track { internal readonly List<Row>[] Rows={new(),new()}; }
  internal sealed class Loaded { internal Track Track;internal Material[][][] Materials; }
  internal readonly List<HashSet<string>> TrimInputs=new();
  internal ArtBank(string root){}
  internal Loaded Get(string action)=>throw new InvalidOperationException("This finite retirement fixture must not enter art loading.");
  internal Sprite Sprite(Loaded loaded,int layer,int slot,int lower)=>throw new InvalidOperationException("This fixture must not create action art.");
  internal void Trim(HashSet<string> inUse)=>TrimInputs.Add(new HashSet<string>(inUse));
  public void Dispose(){}
 }
}
namespace ByzantineTroopDds {
 internal static class ArtScopeGuard {
  internal static void BootstrapOwner(object owner,bool start)=>throw new InvalidOperationException("Awake/startup is outside this finite Tick fixture.");
 }
}
