using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using BepInEx.Logging;
using ByzantineUnits;
using MonoMod.RuntimeDetour;
using SHCDESE.API;
using ByzantineCataphractVariants;
namespace ByzantineCataphractTest
{
    // Recruitment/enrollment is independent of camera/render order. Hooks are
    // managed identity notifications only: original calls forward exactly once.
    internal sealed class Enrollment : IDisposable
    {
        private const string SaveKey="ByzantineCataphractTest.Appearance.v1";
        private delegate bool Add(UnitIdentities self,int global,UnitVariant variant);
        private delegate bool Remove(UnitIdentities self,int global);
        private delegate void Clear(UnitIdentities self);
        private readonly UnitsBridge bridge;private readonly object engineLock;
        private readonly ManualLogSource log;private readonly AppearanceState state=new AppearanceState();
        private readonly List<Hook> hooks=new List<Hook>();
        private readonly Dictionary<int,UnitIdentities> pending=new Dictionary<int,UnitIdentities>();
        private readonly Queue<int> order=new Queue<int>();
        private Add add;private Remove remove;private Clear clear;
        private bool registered,disposed,corrupt;private string loadedDigest;
        private long enrolled,imported,removed;private int epoch,epochEnrolled;
        internal Enrollment(UnitsBridge bridge,object engineLock,ManualLogSource log)
        {this.bridge=bridge;this.engineLock=engineLock;this.log=log;}
        internal void Install()
        {
            try
            {
                if(!ModSaveDataAPI.Instance.RegisterModDataHandler(SaveKey,context=>
                {lock(engineLock){Drain(100000);if(corrupt)throw new InvalidDataException("Refusing to overwrite rejected Cataphract appearance data.");byte[] bytes=state.Save();log.LogInfo("[CAT_VARIANTS] appearance-serialize epoch="+epoch+" count="+state.Count+" pending="+pending.Count+" sha256="+NativeAssets.Hash(bytes));return bytes;}},
                (bytes,context)=>
                {
                    lock(engineLock)
                    {
                        string digest=NativeAssets.Hash(bytes);if(digest==loadedDigest)return;
                        try{state.Load(bytes);pending.Clear();order.Clear();loadedDigest=digest;corrupt=false;log.LogInfo("[CAT_VARIANTS] appearance-load epoch="+epoch+" count="+state.Count+" sha256="+digest);}
                        catch(Exception error){corrupt=true;log.LogError("[CAT_VARIANTS] appearance data rejected; this map retains first-test fallback; payload-sha256="+digest+" "+error);}
                    }
                },()=>{lock(engineLock)Reset();}))throw new InvalidOperationException("Cataphract appearance save key already registered.");
                registered=true;
                var a=new Hook(typeof(UnitIdentities).GetMethod("Add",new[]{typeof(int),typeof(UnitVariant)}),(Add)AfterAdd);hooks.Add(a);add=a.GenerateTrampoline<Add>();
                var r=new Hook(typeof(UnitIdentities).GetMethod("Remove",new[]{typeof(int)}),(Remove)AfterRemove);hooks.Add(r);remove=r.GenerateTrampoline<Remove>();
                var c=new Hook(typeof(UnitIdentities).GetMethod("Clear",Type.EmptyTypes),(Clear)AfterClear);hooks.Add(c);clear=c.GenerateTrampoline<Clear>();
                log.LogInfo("[CAT_VARIANTS] identity notifications installed; separate-save-key="+SaveKey+" nativeWrites=none offscreen-enrollment=enabled");
            }
            catch{Dispose();throw;}
        }
        private bool AfterAdd(UnitIdentities self,int global,UnitVariant variant)
        {
            bool added=add(self,global,variant);
            try{if(added&&variant?.Key=="byzantine:cataphract"&&bridge.Owns(self))
                lock(engineLock)
                {
                    if(disposed||corrupt)return added;
                    // Successful original Add proves a fresh exact identity,
                    // including recycled/orphan saved appearance IDs.
                    state.Remove(global);pending[global]=self;order.Enqueue(global);Drain();
                }
            }catch(Exception error){Fault(error);}
            return added;
        }
        private bool AfterRemove(UnitIdentities self,int global)
        {bool result=remove(self,global);try{if(result&&bridge.Owns(self))lock(engineLock){pending.Remove(global);if(state.Remove(global))removed++;}}catch(Exception error){Fault(error);}return result;}
        private void AfterClear(UnitIdentities self)
        {clear(self);try{if(bridge.Owns(self))lock(engineLock)Reset();}catch(Exception error){Fault(error);}}
        private void Fault(Exception error)
        {lock(engineLock){if(corrupt)return;corrupt=true;log.LogError("[CAT_VARIANTS] enrollment refused; original identity result preserved, appearance save disabled for this map: "+error);}}
        private void Reset(){state.Clear();pending.Clear();order.Clear();loadedDigest=null;corrupt=false;epochEnrolled=0;epoch++;}
        private static unsafe bool Owner(int global,out int player)
        {
            player=0;int id=GameUnitManagerAPI.Instance.GetByGlobalId(global);
            if(id<=0||!GameUnitManagerAPI.Instance.TryGetUnitById(id,out var unit)||unit==null||unit->r_GlobalId!=(uint)global||(int)unit->r_UnitChimp!=28)return false;
            player=unit->r_ControllableForPlayerId;return player>=1&&player<=8;
        }
        internal void Drain(int maximum=256)
        {
            lock(engineLock)
            {
                if(disposed||corrupt)return;
                // Resolve successful Add notifications independently of camera
                // order. An unresolved/neutral owner cannot block unrelated
                // recruits; it consumes no player bag until a valid owner exists.
                int budget=Math.Min(maximum,order.Count);
                while(order.Count>0&&budget-->0)
                {
                    int global=order.Peek();
                    if(!pending.TryGetValue(global,out var identities)){order.Dequeue();continue;}
                    if(!bridge.Owns(identities)||!identities.TryGet(global,out var variant)||variant?.Key!="byzantine:cataphract")
                    {pending.Remove(global);order.Dequeue();continue;}
                    if(!Owner(global,out int player)){order.Dequeue();order.Enqueue(global);continue;}
                    Appearance look=state.Assign(global,player);pending.Remove(global);order.Dequeue();enrolled++;epochEnrolled++;
                    if(epochEnrolled<=84)log.LogInfo("[BZSTAT] profile writer=CataphractVariants identity=successful-saved-Add global="+global+" owner="+player+" coat="+look.Coat+" weapon="+look.Weapon+" armor="+look.Armor+" finish="+look.Finish+" shield="+look.Shield+" epoch="+epoch+" sequence="+epochEnrolled);
                }
            }
        }
        internal bool TryGet(int global,out Appearance appearance)
        {
            lock(engineLock)
            {
                appearance=default(Appearance);if(corrupt||disposed||pending.ContainsKey(global))return false;
                if(!state.TryGet(global,out appearance))
                {
                    state.ImportFirstTest(global,(Weapon)bridge.LegacyWeapon(global));state.TryGet(global,out appearance);imported++;
                    if(imported<=16)log.LogInfo("[CAT_VARIANTS] accepted-first-test appearance preserved global="+global+" weapon="+appearance.Weapon+" no-bag-draw=true");
                }
                return true;
            }
        }
        internal string Counters(){lock(engineLock)return "enrolled="+enrolled+" legacyImported="+imported+" deleted="+removed+" pending="+pending.Count+" saved="+state.Count+" epoch="+epoch+" corrupt="+corrupt;}
        public void Dispose()
        {
            lock(engineLock)
            {
                if(disposed)return;disposed=true;
                foreach(var hook in hooks)hook.Dispose();hooks.Clear();
                if(registered){ModSaveDataAPI.Instance.UnregisterModDataHandler(SaveKey);registered=false;}
                state.Clear();pending.Clear();order.Clear();
            }
        }
    }
}
