using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.Interop;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineBorderRiderActions
{
 // Read-only native discovery plus our own public SE save handler. No changes
 // to Preview's four-coat save, global identities, unit stats or native orders.
 internal sealed class VariantRuntime:IDisposable
 {
  internal const string SaveKey="ByzantineBorderRiderActions.Appearance";
  private readonly PreviewBridge bridge;
  private readonly object engineLock;
  private readonly ManualLogSource log;
  private readonly VariantState state;
  private readonly List<int> ids=new List<int>();
  private int lastScan=int.MinValue;
  private bool registered;
  private Exception loadError;
  internal VariantRuntime(PreviewBridge bridge,object engineLock,ManualLogSource log,ulong seed=0)
  {
   this.bridge=bridge;this.engineLock=engineLock;this.log=log;
   state=new VariantState(seed==0?BitConverter.ToUInt64(Guid.NewGuid().ToByteArray(),0):seed);
   registered=ModSaveDataAPI.Instance.RegisterModDataHandler(SaveKey,
    context=>Save(),(bytes,context)=>Load(bytes),Clear);
   if(!registered)throw new InvalidOperationException("Border Rider appearance save key is already owned.");
   log.LogInfo("[BZSTAT] profile writer=BorderRiderAppearance coats=6 shields=7 pools=independent remaining-first saved=choices+bags+rng nativeWrites=none sharedPools=untouched");
  }
  private void Check(){if(loadError!=null)throw new InvalidDataException("Appearance save was rejected; do not reroll units.",loadError);}
  internal unsafe void Sync(bool force=false)
  {
   lock(engineLock)
   {
    Check();int tick=GameTimeManagerAPI.Instance.GetElapsedMapTicks();if(!force&&tick==lastScan)return;
    ids.Clear();GameUnitManagerAPI.Instance.GetAllUnits(ids,unitType:(eChimps)74);
    var pending=new List<(int Global,int Owner)>();
    foreach(int id in ids)
    {
     if(!bridge.Exact(id,out int global)||!GameUnitManagerAPI.Instance.TryGetUnitById(id,out GameUnit* unit)||unit==null||
        unit->r_GlobalId!=(uint)global||(int)unit->r_UnitChimp!=74||unit->r_ControllableForPlayerId>8)continue;
     pending.Add((global,unit->r_ControllableForPlayerId));
    }
    // Discover the complete tagged set, including offscreen recruits, before
    // any render asks for a choice. Native global creation IDs order the batch;
    // camera order must not consume the remaining pool.
    foreach(var unit in pending.OrderBy(u=>u.Global))state.Assign(unit.Global,unit.Owner);
    lastScan=tick;
   }
  }
  internal bool TryAppearance(int id,int expectedGlobal,out Appearance value)
  {
   lock(engineLock)
   {
    Check();value=default;
    if(!bridge.Exact(id,out int actual)||actual!=expectedGlobal)return false;
    if(!state.TryGet(actual,out value))Sync(true);
    return state.TryGet(actual,out value);
   }
  }
  private byte[] Save()
  {lock(engineLock){Check();Sync(true);return state.Save();}}
  private void Load(byte[] bytes)
  {
   lock(engineLock)
   {
    try{state.Load(bytes);lastScan=int.MinValue;loadError=null;}
    catch(Exception error)
    {
     loadError=error;
     // Do not mutate SE's handler collection during its load enumeration.
     // The next driver/access fails closed and performs ordinary cleanup.
     log.LogError("[BZSTAT] fault writer=BorderRiderAppearance stage=load reroll=refused reason="+error.Message);
    }
   }
  }
  private void Clear(){lock(engineLock){state.Clear();lastScan=int.MinValue;loadError=null;}}
  public void Dispose()
  {if(registered){ModSaveDataAPI.Instance.UnregisterModDataHandler(SaveKey);registered=false;}}
 }
}
