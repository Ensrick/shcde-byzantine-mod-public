using BepInEx.Logging;
using BepInEx.Configuration;
using MonoMod.RuntimeDetour;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Reflection;
using System.Threading;
using UnityEngine;

namespace HospitallerTest
{
    internal sealed unsafe class TestRuntime : IDisposable
    {
        private const string SaveKey="HospitallerTest.ExactEditorUnits.v1";
        private delegate int StartMapper(int item);
        private delegate void PlaceMapper(int item,int x,int y,int size,int player,bool inGame,bool construction,int mouse);
        private delegate void Paint(SpriteRenderer renderer,int file,int image,int colour,bool alternate,int chop,int transparency);
        private sealed class Binding
        {
            internal int UnitId, File, Image, Colour, Chop, Transparency;
            internal bool Alternate, HasFrame, Drawn;
            internal uint Global;
            internal UnityEngine.Color NativeColour;
            internal readonly Playback Playback=new Playback();
        }
        private readonly ManualLogSource log;
        private readonly Atlas art;
        private readonly AppearanceBank appearances;
        private readonly Identities ids=new Identities();
        private readonly object gate=typeof(EngineInterface).GetField("threadLock",BindingFlags.Static|BindingFlags.NonPublic)
            ?.GetValue(null) ?? throw new MissingFieldException("EngineInterface.threadLock");
        private readonly List<IDisposable> events=new List<IDisposable>();
        private readonly Dictionary<SpriteRenderer,Binding> bindings=new Dictionary<SpriteRenderer,Binding>();
        private readonly List<SpriteRenderer> stale=new List<SpriteRenderer>();
        private readonly Dictionary<int,uint> deleting=new Dictionary<int,uint>();
        private readonly Dictionary<SpriteRenderer,Tuple<Sprite,Material>> ghosts=new Dictionary<SpriteRenderer,Tuple<Sprite,Material>>();
        private readonly FieldInfo cursor=typeof(GameMap).GetField("mouseCursorGO",BindingFlags.Instance|BindingFlags.NonPublic);
        private readonly FieldInfo cursor2=typeof(GameMap).GetField("mouseCursorGO2",BindingFlags.Instance|BindingFlags.NonPublic);
        private Hook startHook, placeHook, paintHook;
        private StartMapper startOriginal;
        private PlaceMapper placeOriginal;
        private Paint paintOriginal;
        private bool registered, arming, armed, failed;
        private int placementDepth, placementThread;
        private long tick;
        private readonly EditorPanel panel;
        private readonly Voices voices;
        internal bool PanelActive => panel.Active;
        internal TestRuntime(ManualLogSource log,Atlas art,string directory,ConfigEntry<Outfit> outfit)
        {
            this.log=log; this.art=art; panel=new EditorPanel(this,log);
            appearances=new AppearanceBank(art,outfit,directory,log);
            try { voices=new Voices(log,directory,IsLocalVoice); }
            catch(Exception ex) { log.LogWarning("Hospitaller voice pack unavailable; native speech retained: "+ex.Message); }
        }
        internal void Install()
        {
            if (!ModSaveDataAPI.Instance.RegisterModDataHandler(SaveKey,
                context => { lock(gate) return ids.Save(); },
                (bytes,context) =>
                {
                    lock(gate)
                    {
                        try { ids.Load(bytes); }
                        catch(Exception ex) { ids.Clear(); log.LogError("Hospitaller identities rejected: "+ex.Message); }
                        armed=false;
                        voices?.ClearPending();
                    }
                },
                () => { lock(gate) { ids.Clear(); deleting.Clear(); armed=false; voices?.ClearPending(); } }))
                throw new InvalidOperationException("Duplicate Hospitaller save owner");
            registered=true;
            events.Add(UnitR3EventHooks.OnUnitCreate.Observable.Subscribe(a =>
            {
                if (a.Phase!=EventHookPhase.Post || a.ReturnValue<=0 || a.ReturnValue>int.MaxValue) return;
                lock(gate)
                {
                    if (placementDepth<=0 || placementThread!=Thread.CurrentThread.ManagedThreadId ||
                        (int)a.UnitType!=27 || GameNetworkAPI.IsMultiplayerGame() ||
                        !GameUnitManagerAPI.Instance.TryGetUnitById((int)a.ReturnValue,out GameUnit* unit) || unit==null ||
                        (int)unit->r_UnitChimp!=27 || unit->r_GlobalId==0 || unit->r_MaxHealth==0) return;
                    if (!ids.Add(unit->r_GlobalId)) return;
                    uint oldMax=unit->r_MaxHealth, next=Policy.DoubleHealth(oldMax);
                    uint hp=(uint)Math.Min(next,(ulong)unit->r_CurrentHealth*next/oldMax);
                    if (unit->r_CurrentHealth>0 && hp==0) hp=1;
                    unit->r_MaxHealth=next; unit->r_CurrentHealth=hp;
                    unit->r_CurrentHealthPercentage=(ushort)Math.Min(100UL,(ulong)hp*100/next);
                    unit->r_HealthBarBlocks=(uint)(unit->r_CurrentHealthPercentage/10);
                    voices?.QueueRecruit((int)a.ReturnValue,unit->r_GlobalId);
                    log.LogInfo($"Hospitaller placed: slot={a.ReturnValue}, global={unit->r_GlobalId}, HP={oldMax}->{next}. Native speed retained.");
                }
            }));
            events.Add(UnitR3EventHooks.OnUnitDelete.Observable.Subscribe(a =>
            {
                lock(gate)
                {
                    int id=(int)a.UnitId;
                    if (a.Phase==EventHookPhase.Pre)
                    {
                        deleting[id]=GameUnitManagerAPI.Instance.TryGetUnitById(id,out GameUnit* u) && u!=null ? u->r_GlobalId : 0;
                    }
                    else if(deleting.TryGetValue(id,out uint global))
                    {
                        deleting.Remove(id);
                        if (!GameUnitManagerAPI.Instance.TryGetUnitById(id,out GameUnit* u) || u==null ||
                            u->r_GlobalId!=global || u->r_AliveState==0) ids.Remove(global);
                    }
                }
            }));
            events.Add(UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Subscribe(a =>
            {
                if(a.Phase!=EventHookPhase.Pre || a.Damage<0 || GameNetworkAPI.IsMultiplayerGame()) return;
                lock(gate)
                {
                    if (!GameUnitManagerAPI.Instance.TryGetUnitById(a.AttackingUnitId,out GameUnit* attacker) || attacker==null ||
                        !ids.Has(attacker->r_GlobalId,(int)attacker->r_UnitChimp) || attacker->r_AliveState!=AliveState.IsAlive ||
                        !GameUnitManagerAPI.Instance.TryGetUnitById(a.DamagedUnitId,out GameUnit* defender) || defender==null) return;
                    int damage=a.Damage!=0 ? a.Damage : GameUnitManagerAPI.Instance.GetMeleeDamageFromTo(attacker->r_UnitChimp,defender->r_UnitChimp);
                    a.Damage=Policy.DoubleDamage(damage);
                }
            }));
            events.Add(UnitR3EventHooks.OnUnitUnityVisualSpawn.Observable.Subscribe(a =>
            {
                if(a?.SpriteRenderer!=null && a.UnitId>0) bindings[a.SpriteRenderer]=new Binding{UnitId=a.UnitId};
            }));
            events.Add(UnitR3EventHooks.OnUnitUnityVisualInterpolate.Observable.Subscribe(a =>
            {
                Chimp c=a?.Chimp;
                if(c?.sprRenderer==null || c.objectID<=0) return;
                if(!bindings.TryGetValue(c.sprRenderer,out Binding b) || b.UnitId!=c.objectID)
                {
                    if(b!=null && b.Drawn) Restore(c.sprRenderer,b);
                    bindings[c.sprRenderer]=b=new Binding{UnitId=c.objectID};
                }
                if(!b.HasFrame)
                    SpriteMapping.SetBodySprite(c.sprRenderer,c.file1,c.image1,c.colour1,c.altFrame1Set,c.chopFeet,c.transparency);
            }));
            events.Add(UnitR3EventHooks.OnUnitUnityVisualRemove.Observable.Subscribe(a =>
            {
                SpriteRenderer renderer=a?.Chimp?.sprRenderer;
                if(renderer!=null && bindings.TryGetValue(renderer,out Binding b))
                { if(b.Drawn) Restore(renderer,b); bindings.Remove(renderer); }
            }));
            const BindingFlags flags=BindingFlags.Static|BindingFlags.Public;
            startHook=new Hook(typeof(EngineInterface).GetMethod("StartMapperItem",flags),(StartMapper)StartDetour);
            startOriginal=startHook.GenerateTrampoline<StartMapper>();
            placeHook=new Hook(typeof(EngineInterface).GetMethod("PlaceMapperItem",flags),(PlaceMapper)PlaceDetour);
            placeOriginal=placeHook.GenerateTrampoline<PlaceMapper>();
            paintHook=new Hook(typeof(SpriteMapping).GetMethod("SetBodySprite",flags,null,
                new[]{typeof(SpriteRenderer),typeof(int),typeof(int),typeof(int),typeof(bool),typeof(int),typeof(int)},null),(Paint)PaintDetour);
            paintOriginal=paintHook.GenerateTrampoline<Paint>();
            GameTimeManagerAPI.Instance.OnTick+=Tick;
        }
        private void Tick(int _) => Interlocked.Increment(ref tick);
        private bool IsLocalVoice(int id,uint expectedGlobal)
        {
            lock(gate)
            {
                if(failed || id<=0 || !GameUnitManagerAPI.Instance.TryGetUnitById(id,out GameUnit* unit) || unit==null ||
                    (expectedGlobal!=0 && unit->r_GlobalId!=expectedGlobal)) return false;
                return VoicePolicy.IsSpeaker(GameNetworkAPI.IsMultiplayerGame(),ids.Has(unit->r_GlobalId,(int)unit->r_UnitChimp),
                    unit->r_GlobalId,(int)unit->r_UnitChimp,(int)unit->r_AliveState,
                    (byte)unit->r_ControllableForPlayerId | ((byte)(unit->r_ControllableForPlayerId>>8)<<8),GamePlayerManagerAPI.Instance.GetLocalPlayerId());
            }
        }
        internal void Update()
        {
            if(failed) return;
            voices?.Tick();
            appearances.Pump();
            appearances.Options.Update();
            panel.Update();
            if(!panel.Active || MainControls.instance==null || MainControls.instance.CurrentAction!=7 || MainControls.instance.CurrentSubAction!=275)
                armed=false;
        }
        internal void Arm()
        {
            if(!PanelActive || GameNetworkAPI.IsMultiplayerGame() || EditorDirector.instance==null) return;
            armed=false; arming=true;
            try { EditorDirector.instance.placeBuildingInteraction((global::Enums.eMappers)275); }
            finally { arming=false; }
        }
        private int StartDetour(int item)
        {
            armed=false;
            int result=startOriginal(item);
            if(arming && item==275 && result>=0) armed=true;
            return result;
        }
        private void PlaceDetour(int item,int x,int y,int size,int player,bool inGame,bool construction,int mouse)
        {
            bool own=MainControls.instance!=null && Policy.CanPlace(armed,PanelActive,item,inGame,construction,mouse,
                GameNetworkAPI.IsMultiplayerGame(),MainControls.instance.CurrentAction,MainControls.instance.CurrentSubAction);
            if(!own) { placeOriginal(item,x,y,size,player,inGame,construction,mouse); return; }
            lock(gate)
            {
                placementThread=Thread.CurrentThread.ManagedThreadId; placementDepth++;
                try { placeOriginal(item,x,y,size,player,inGame,construction,mouse); }
                finally { if(--placementDepth==0) placementThread=0; }
            }
        }
        private bool IsCursor(SpriteRenderer r)
        {
            GameMap map=GameMap.instance;
            if(map==null) return false;
            foreach(FieldInfo field in new[]{cursor,cursor2})
                if(field?.GetValue(map) is GameObject obj && obj!=null && obj.GetComponent<SpriteRenderer>()==r) return true;
            return false;
        }
        private void PaintDetour(SpriteRenderer r,int file,int image,int colour,bool alt,int chop,int transparency)
        {
            paintOriginal(r,file,image,colour,alt,chop,transparency);
            if(r==null || failed) return;
            try { DrawAfterNative(r,file,image,colour,alt,chop,transparency); }
            catch(Exception ex) { Fail(ex); }
        }
        private void DrawAfterNative(SpriteRenderer r,int file,int image,int colour,bool alt,int chop,int transparency)
        {
            ghosts.Remove(r); // native paint supersedes any old ghost snapshot
            if(IsCursor(r))
            {
                bindings.Remove(r);
                if(armed && PanelActive && file==42)
                {
                    ghosts[r]=Tuple.Create(r.sprite,r.sharedMaterial);
                    appearances.Draw(r,"ready",0,3,chop,r.color);
                }
                return;
            }
            if(!bindings.TryGetValue(r,out Binding b)) return;
            b.File=file; b.Image=image; b.Colour=colour; b.Alternate=alt; b.Chop=chop; b.Transparency=transparency;
            b.NativeColour=r.color; b.HasFrame=true; b.Drawn=false;
            TryDraw(r,b);
        }
        private void Restore(SpriteRenderer r,Binding b)
        {
            if(r!=null && b.HasFrame && paintOriginal!=null)
                paintOriginal(r,b.File,b.Image,b.Colour,b.Alternate,b.Chop,b.Transparency);
            b.Drawn=false;
        }
        private void TryDraw(SpriteRenderer r,Binding b)
        {
            if(!b.HasFrame || b.File!=42 || GameNetworkAPI.IsMultiplayerGame()) return;
            int state,facing,speed; uint global;
            lock(gate)
            {
                if(!GameUnitManagerAPI.Instance.TryGetUnitById(b.UnitId,out GameUnit* u) || u==null ||
                    !ids.Has(u->r_GlobalId,(int)u->r_UnitChimp) || u->r_AliveState==0) return;
                global=u->r_GlobalId; state=u->r_AIState; facing=(int)u->r_Direction&7; speed=u->r_CurrentSpeed;
            }
            if(b.Global!=global) { b.Global=global; b.Playback.Reset(Interlocked.Read(ref tick)); }
            long now=Interlocked.Read(ref tick);
            Playback p=b.Playback; p.State(state,now);
            string key=p.Action(b.Image-1,speed<4,now,out double seconds,out int phase);
            int frame;
            Clip c=art.Clips[key];
            if(key=="walk") frame=(p.Stride%3)*32+Math.Max(0,phase)*2+(b.Alternate?1:0);
            else if(key=="sprint") frame=(p.Stride%6)*32+Math.Max(0,phase)*2+(b.Alternate?1:0);
            else if(key.StartsWith("death_",StringComparison.Ordinal))
                frame=p.LastState==110 ? c.count-1 : Policy.Phase(phase,24,c.count-1);
            else if(phase>=0)
            {
                double subphase=Math.Min(.999,Math.Max(0,now-p.PhaseEntered)/(double)p.AttackPhaseTicks(phase));
                frame=Policy.AttackFrame(key,phase+subphase,c.count);
            }
            else if(key=="ready")
            {
                double ready=art.Clips["ready"].seconds, down=art.Clips["to_rest"].seconds,
                    rest=art.Clips["rest"].seconds, up=art.Clips["to_ready"].seconds;
                double t=seconds%(ready+down+rest+up);
                if(t>=ready+down+rest) { key="to_ready"; t-=ready+down+rest; }
                else if(t>=ready+down) { key="rest"; t-=ready+down; }
                else if(t>=ready) { key="to_rest"; t-=ready; }
                c=art.Clips[key]; frame=Policy.Frame(t,c.seconds,c.count,c.loop);
            }
            else frame=Policy.Frame(seconds,c.seconds,c.count,c.loop);
            appearances.Draw(r,key,frame,facing,b.Chop,b.NativeColour); r.color=b.NativeColour;
            if(p.LastState==110 && now-p.Entered>40)
            { var colour=r.color; colour.a=0; r.color=colour; }
            b.Drawn=true;
        }
        internal void Refresh()
        {
            if(failed) return;
            try
            {
                if(!armed || !PanelActive)
                {
                    foreach(var pair in ghosts) if(pair.Key!=null)
                    { pair.Key.sprite=pair.Value.Item1; pair.Key.sharedMaterial=pair.Value.Item2; }
                    ghosts.Clear();
                }
                stale.Clear();
                foreach(var pair in bindings)
                {
                    if(pair.Key==null) { stale.Add(pair.Key); continue; }
                    bool was=pair.Value.Drawn; pair.Value.Drawn=false;
                    TryDraw(pair.Key,pair.Value);
                    if(was && !pair.Value.Drawn) Restore(pair.Key,pair.Value);
                }
                foreach(var r in stale) bindings.Remove(r);
            }
            catch(Exception ex)
            {
                Fail(ex);
            }
        }
        internal void Fail(Exception ex)
        {
            if(failed) return;
            failed=true; armed=false;
            voices?.Dispose();
            appearances.Options.Dispose();
            try { panel.Detach(); } catch(Exception cleanup) { log.LogWarning(cleanup.Message); }
            foreach(var pair in bindings)
                try { if(pair.Value.Drawn) Restore(pair.Key,pair.Value); }
                catch(Exception cleanup) { log.LogWarning(cleanup.Message); }
            foreach(var pair in ghosts) if(pair.Key!=null)
                try { pair.Key.sprite=pair.Value.Item1; pair.Key.sharedMaterial=pair.Value.Item2; }
                catch(Exception cleanup) { log.LogWarning(cleanup.Message); }
            ghosts.Clear();
            log.LogError("Hospitaller drawing disabled after failure; native art restored: "+ex);
        }
        public void Dispose()
        {
            failed=true; armed=false; panel.Detach();
            voices?.Dispose();
            GameTimeManagerAPI.Instance.OnTick-=Tick;
            paintHook?.Dispose(); placeHook?.Dispose(); startHook?.Dispose();
            foreach(var e in events) e.Dispose(); events.Clear();
            if(registered) ModSaveDataAPI.Instance.UnregisterModDataHandler(SaveKey);
            appearances.Dispose(); art.Dispose();
        }
    }
}
