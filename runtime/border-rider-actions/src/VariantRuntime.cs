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
  private PreviewBridge bridge;
  private readonly object engineLock;
  private readonly ManualLogSource log;
  private readonly VariantState state;
  private readonly List<int> ids=new List<int>();
  private int lastScan=int.MinValue;
  private bool registered;
  private Exception loadError;
  private byte[] rejectedPayload;
  private bool saveDiscoveryReported;
  private int epoch;
  internal int Epoch{get{lock(engineLock)return epoch;}}
  internal const int DiscoveryTickInterval=10;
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
  internal void BindBridge(PreviewBridge value)
  {lock(engineLock){if(value==null||bridge!=null)throw new InvalidOperationException("Appearance identity bridge must bind exactly once.");bridge=value;}}
  internal unsafe void Sync(bool force=false)
  {
   lock(engineLock)
   {
    Check();int tick=GameTimeManagerAPI.Instance.GetElapsedMapTicks();
    if(bridge==null)throw new InvalidOperationException("Border Rider identity bridge is not qualified; saved appearance retained without discovery.");
    if(!force&&lastScan!=int.MinValue&&tick>=lastScan&&(long)tick-lastScan<DiscoveryTickInterval)return;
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
    if(bridge==null||!bridge.Exact(id,out int actual)||actual!=expectedGlobal)return false;
    if(!state.TryGet(actual,out value))Sync(true);
    return state.TryGet(actual,out value);
   }
  }
  private byte[] Save()
  {
   lock(engineLock)
   {
    // SE catches save callback failures and continues saving the game without
    // that handler's blob. A rendering/discovery fault must not discard valid
    // loaded choices or the remaining pools. Preserve a bounded rejected blob
    // verbatim, too; it remains unusable for drawing until a valid load/clear.
    if(loadError!=null)
    {
     if(rejectedPayload!=null)return (byte[])rejectedPayload.Clone();
     Check();
    }
    try{Sync(true);}
    catch(Exception error)
    {
     if(!saveDiscoveryReported)
     {
      saveDiscoveryReported=true;
      log.LogError("[BZSTAT] fault writer=BorderRiderAppearance stage=save-discovery saved=last-valid-state new-units=unverified reason="+error.Message);
     }
    }
    return state.Save();
   }
  }
  private void Load(byte[] bytes)
  {
   lock(engineLock)
   {
    epoch++;
    try{state.Load(bytes);lastScan=int.MinValue;loadError=null;rejectedPayload=null;saveDiscoveryReported=false;}
    catch(Exception error)
    {
     loadError=error;
     rejectedPayload=bytes!=null&&bytes.Length<=1000000?(byte[])bytes.Clone():null;
     // Do not mutate SE's handler collection during its load enumeration.
     // The next driver/access fails closed. A later save can retain bounded
     // original bytes without treating them as valid or rerolling any unit.
     log.LogError("[BZSTAT] fault writer=BorderRiderAppearance stage=load reroll=refused reason="+error.Message);
    }
   }
  }
  private void Clear(){lock(engineLock){state.Clear();lastScan=int.MinValue;loadError=null;rejectedPayload=null;saveDiscoveryReported=false;epoch++;}}
  public void Dispose()
  {if(registered){ModSaveDataAPI.Instance.UnregisterModDataHandler(SaveKey);registered=false;}}
 }
}
