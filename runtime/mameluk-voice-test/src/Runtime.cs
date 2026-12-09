using BepInEx.Logging;
using HarmonyLib;
using MonoMod.RuntimeDetour;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.Interop;
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Threading;
using UnityEngine;

namespace MamelukVoiceTest
{
    internal sealed unsafe partial class Runtime:IDisposable
    {
        private const string SaveKey="MamelukVoiceTest.ExactEditorUnits.v1";
        internal const string BankHash="3a592ee2bc66ffe19a6da269ebaa3d2a8ac9aa3a43c5525e717fbc78f08bb286";
        private const int Mapper=(int)global::Enums.eMappers.MAPPER_PEOPLE_ARAB_HORSEMAN;
        private delegate int StartMapper(int item);
        private delegate void PlaceMapper(int item,int x,int y,int size,int player,bool inGame,bool construction,int mouse);
        private readonly ManualLogSource log;
        private readonly string directory;
        private readonly VoicePack pack;
        private readonly Identities ids=new Identities();
        private readonly object gate=typeof(EngineInterface).GetField("threadLock",BindingFlags.Static|BindingFlags.NonPublic)?.GetValue(null)
            ?? throw new MissingFieldException("EngineInterface.threadLock");
        private readonly List<IDisposable> events=new List<IDisposable>();
        private readonly Dictionary<int,uint> deleting=new Dictionary<int,uint>();
        private readonly Dictionary<string,AudioClip> clips=new Dictionary<string,AudioClip>(StringComparer.Ordinal);
        private readonly EditorPanel panel;
        private readonly Harmony harmony=new Harmony("MamelukVoiceTest.ManagedVoiceComposition");
        private readonly string dllHash=Plugin.Hash(File.ReadAllBytes(typeof(Runtime).Assembly.Location));
        private Hook startHook,placeHook;
        private StartMapper startOriginal;
        private PlaceMapper placeOriginal;
        private bool arming,armed,registered,failed;
        private bool cleanedUp;
        private int depth,placementThread,routes,defaults;
        private float nextCounter,bindDeadline;
        private Type bridgeType;
        private MethodInfo resolveMethod,loadMethod;
        internal bool Ready {get;private set;}
        internal Runtime(ManualLogSource log,string directory)
        {
            this.log=log; this.directory=directory; panel=new EditorPanel(this,log);
            byte[] raw=File.ReadAllBytes(Path.Combine(directory,"MamelukRiderVoices.dat"));
            if(Plugin.Hash(raw)!=BankHash) throw new InvalidDataException("Mameluk voice bank hash differs");
            pack=VoicePack.Parse(raw);
            log.LogInfo("[MMVOX] bank=verified clips="+pack.Count+" sha256="+BankHash+" no_stock_files_replaced=true");
        }
        private void Evidence(string kind,string text)=>log.LogInfo("BZSTAT schema=1 kind="+kind+" plugin=MamelukVoiceTest version="+
            typeof(Runtime).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>().InformationalVersion+" dll="+dllHash+
            " tick=na utc="+DateTime.UtcNow.ToString("o")+" "+text);
        internal void Install()
        {
            Type carrierType=typeof(GameUnit).GetField("r_UnitChimp")?.FieldType;
            if(carrierType==null || !carrierType.IsEnum || Convert.ToInt32(Enum.Parse(carrierType,"CHIMP_TYPE_ARAB_HORSEMAN"))!=VoicePolicy.Carrier)
                throw new InvalidOperationException("Horse Archer enum contract differs");
            if(!ModSaveDataAPI.Instance.RegisterModDataHandler(SaveKey,
                c=>{lock(gate) return ids.Save();},
                (bytes,c)=>{lock(gate){armed=false;paidSpeech.Clear();try{ids.Load(bytes);Evidence("profile","key=Mameluk source=save identities="+ids.Count+" stats=native");}
                    catch(Exception ex){ids.Clear();Fail(ex);}}},
                ()=>{lock(gate){ids.Clear();deleting.Clear();paidSpeech.Clear();armed=false;Evidence("profile","key=Mameluk source=clear identities=0 stats=native");}}))
                throw new InvalidOperationException("Duplicate Mameluk save owner");
            registered=true;
            events.Add(UnitR3EventHooks.OnUnitCreate.Observable.Subscribe(a=>
            {
                if(a.Phase!=EventHookPhase.Post || a.ReturnValue<=0 || a.ReturnValue>int.MaxValue) return;
                lock(gate)
                {
                    int id=(int)a.ReturnValue;
                    if(probePlacing) probeCreated.Add(id);
                    if(failed || depth<=0 || placementThread!=Thread.CurrentThread.ManagedThreadId || (int)a.UnitType!=VoicePolicy.Carrier ||
                        GameNetworkAPI.IsMultiplayerGame() || !GameUnitManagerAPI.Instance.TryGetUnitById(id,out GameUnit* u) || u==null ||
                        !VoicePolicy.NewEditorIdentity(u->r_GlobalId,(int)u->r_UnitChimp,(int)u->r_AliveState) || !ids.Add(u->r_GlobalId)) return;
                    Evidence("sight",$"key=Mameluk source=editor slot={id} global={u->r_GlobalId} carrier={(int)u->r_UnitChimp} owner={u->r_ControllableForPlayerId} alive={(int)u->r_AliveState} hp={u->r_CurrentHealth} maxhp={u->r_MaxHealth} speed={u->r_CurrentSpeed} writes=saved_identity_only readback={ids.Has(u->r_GlobalId,(int)u->r_UnitChimp)} recruit_audio=false");
                }
            }));
            events.Add(UnitR3EventHooks.OnUnitDelete.Observable.Subscribe(a=>
            {
                lock(gate)
                {
                    int id=(int)a.UnitId;
                    if(a.Phase==EventHookPhase.Pre) deleting[id]=GameUnitManagerAPI.Instance.TryGetUnitById(id,out GameUnit* u)&&u!=null?u->r_GlobalId:0;
                    else if(deleting.TryGetValue(id,out uint global))
                    { deleting.Remove(id); if(!GameUnitManagerAPI.Instance.TryGetUnitById(id,out GameUnit* u)||u==null||u->r_GlobalId!=global||u->r_AliveState==0) ids.Remove(global); }
                }
            }));
            startHook=new Hook(typeof(EngineInterface).GetMethod("StartMapperItem",BindingFlags.Public|BindingFlags.Static,null,new[]{typeof(int)},null),(StartMapper)StartDetour);
            startOriginal=startHook.GenerateTrampoline<StartMapper>();
            placeHook=new Hook(typeof(EngineInterface).GetMethod("PlaceMapperItem",BindingFlags.Public|BindingFlags.Static),(PlaceMapper)PlaceDetour);
            placeOriginal=placeHook.GenerateTrampoline<PlaceMapper>();
            bindDeadline=Time.realtimeSinceStartup+45;
            Evidence("registry","key=Mameluk fields=saved_identity_only hook=OnUnitCreate.Post;ManagedVoiceBridge composition=after_existing_voice_owner stats_written=none art_written=none");
            Evidence("profile","key=Mameluk carrier=74 art=awaiting_bank_check stats=native recruitment=awaiting_bank_check");
        }
        private int StartDetour(int item)
        { armed=false; int result=startOriginal(item); if(arming&&item==Mapper&&result>=0) armed=true; return result; }
        private void PlaceDetour(int item,int x,int y,int size,int player,bool inGame,bool construction,int mouse)
        {
            bool own=Ready&&!failed&&armed&&panel.Active&&item==Mapper&&!inGame&&!construction&&mouse==3&&!GameNetworkAPI.IsMultiplayerGame()&&
                MainControls.instance!=null&&MainControls.instance.CurrentAction==7&&MainControls.instance.CurrentSubAction==Mapper;
            if(!own){placeOriginal(item,x,y,size,player,inGame,construction,mouse);return;}
            lock(gate){depth++;placementThread=Thread.CurrentThread.ManagedThreadId;try{placeOriginal(item,x,y,size,player,inGame,construction,mouse);}finally{if(--depth==0)placementThread=0;}}
        }
        internal void Arm()
        {
            if(!Ready||failed||!panel.Active||GameNetworkAPI.IsMultiplayerGame()||EditorDirector.instance==null)return;
            armed=false;arming=true;try{EditorDirector.instance.placeBuildingInteraction((global::Enums.eMappers)Mapper);}finally{arming=false;}
        }
        internal void Update()
        {
            if (failed)
            {
                if (!cleanedUp)
                {
                    cleanedUp = true;
                    DisposeRecruitment();
                    panel.Detach();
                }
                return;
            }
            try
            {
                if(!Ready) Bind();
                if (Ready) UpdateRecruitment();
                panel.Update();
                if(!panel.Active||MainControls.instance==null||MainControls.instance.CurrentAction!=7||MainControls.instance.CurrentSubAction!=Mapper) armed=false;
                Probe();
                if(Time.realtimeSinceStartup>=nextCounter){nextCounter=Time.realtimeSinceStartup+10;Evidence("counter",$"key=Mameluk identities={ids.Count} routes={routes} native_passthrough={defaults} state={(Ready?"ready":"waiting_bridge")}");}
            }
            catch(Exception ex){Fail(ex);}
        }
        private void Bind()
        {
            Assembly assembly=Array.Find(AppDomain.CurrentDomain.GetAssemblies(),a=>a.GetName().Name=="ByzantinePreview");
            if(assembly==null){if(Time.realtimeSinceStartup>bindDeadline)throw new MissingMemberException("ByzantinePreview not loaded");return;}
            bridgeType=assembly.GetType("ByzantinePreview.ByzantineVoiceBridge",true);
            resolveMethod=bridgeType.GetMethod("Resolve",BindingFlags.NonPublic|BindingFlags.Instance,null,new[]{typeof(string),typeof(int),typeof(int)},null);
            loadMethod=bridgeType.GetMethod("LoadClip",BindingFlags.NonPublic|BindingFlags.Instance,null,new[]{typeof(string)},null);
            if(resolveMethod?.ReturnType!=typeof(string)||loadMethod?.ReturnType!=typeof(AudioClip))throw new MissingMethodException("Voice bridge contract differs");
            try
            {
                harmony.Patch(resolveMethod,postfix:new HarmonyMethod(typeof(Runtime).GetMethod(nameof(ResolvePost),BindingFlags.NonPublic|BindingFlags.Static)));
                harmony.Patch(loadMethod,prefix:new HarmonyMethod(typeof(Runtime).GetMethod(nameof(LoadPre),BindingFlags.NonPublic|BindingFlags.Static)));
            }
            catch {harmony.UnpatchSelf();throw;}
            Ready=true;
            log.LogInfo("[MMVOX] bridge=bound managed_postfix=true native_speech_owner=ByzantinePreview existing_results_win=true preview_sha256="+Plugin.Hash(File.ReadAllBytes(assembly.Location)));
        }
        private static void ResolvePost(string nativeFile,int chimpType,int clickedUnit,ref string __result)
        {
            Runtime r=Plugin.Current;if(r==null||!r.Ready||r.failed||__result!=null||chimpType!=VoicePolicy.Carrier||VoicePolicy.Map(nativeFile)==null)return;
            try
            {
                lock(r.gate)
                {
                    int id=clickedUnit>0?clickedUnit:r.FirstSelectedLocal(chimpType);
                    bool exact=r.IsSpeaker(id);
                    __result=VoicePolicy.Route(__result,nativeFile,chimpType,exact);
                    if(__result!=null)
                    {
                        if(++r.routes<=24 && GameUnitManagerAPI.Instance.TryGetUnitById(id,out GameUnit* speaker) && speaker!=null)
                            r.log.LogInfo($"[MMVOX] route=custom slot={id} global={speaker->r_GlobalId} native={nativeFile} token={__result}");
                    }
                    else if(++r.defaults<=8)r.log.LogInfo("[MMVOX] route=native slot="+id+" carrier="+chimpType);
                }
            }
            catch(Exception ex){r.Fail(ex);}
        }
        private static bool LoadPre(string token,ref AudioClip __result)
        {
            if(token==null||!token.StartsWith(VoicePolicy.Prefix,StringComparison.Ordinal))return true;
            Runtime r=Plugin.Current;
            try{__result=r!=null&&r.Ready&&!r.failed?r.Clip(token.Substring(VoicePolicy.Prefix.Length)):null;}
            catch(Exception ex){__result=null;r?.Fail(ex);}
            return false;
        }
        private bool IsSpeaker(int id)
        {
            if(id<=0||!GameUnitManagerAPI.Instance.TryGetUnitById(id,out GameUnit* u)||u==null)return false;
            return VoicePolicy.Speaker(GameNetworkAPI.IsMultiplayerGame(),ids.Has(u->r_GlobalId,(int)u->r_UnitChimp),u->r_GlobalId,(int)u->r_UnitChimp,
                (int)u->r_AliveState,u->r_ControllableForPlayerId,GamePlayerManagerAPI.Instance.GetLocalPlayerId(),(ushort)u->r_IsKilledByProjectile!=0);
        }
        private int FirstSelectedLocal(int carrier)
        {
            Span<GameUnit> units=GameUnitManagerAPI.Instance.GetUnitsAsSpan();int owner=GamePlayerManagerAPI.Instance.GetLocalPlayerId();
            for(int i=0;i<units.Length;i++)
            {ref GameUnit u=ref units[i];if((int)u.r_AliveState==2&&(int)u.r_UnitChimp==carrier&&(ushort)u.r_UnitSelected!=0&&(ushort)u.r_IsKilledByProjectile==0&&u.r_ControllableForPlayerId==owner)return i+1;}
            return 0;
        }
        private AudioClip Clip(string name)
        {
            if(!pack.Contains(name))return null;
            if(clips.TryGetValue(name,out AudioClip clip)&&clip!=null)return clip;
            var entry=pack.Get(name);byte[] pcm=pack.DecodePcm(name);float[] samples=new float[entry.Samples];
            for(int i=0;i<samples.Length;i++)samples[i]=BitConverter.ToInt16(pcm,i*2)/32768f;
            clip=AudioClip.Create(name,entry.Samples,entry.Channels,entry.Rate,false);
            if(clip==null||!clip.SetData(samples,0))throw new InvalidOperationException("Unity rejected Mameluk PCM: "+name);
            clips[name]=clip;log.LogInfo("[MMVOX] clip=decoded name="+name+" frames="+entry.Samples+" pcm_sha256="+Plugin.Hash(pcm));return clip;
        }
        private void Fail(Exception ex)
        {
            if (failed) return;
            failed = true;
            Ready = false;
            armed = false;
            log.LogError("[MMVOX] state=faulted " + ex);
            // Detach Unity controls on the next driver frame, even when speech routing failed on a worker.
        }
        public void Dispose()
        {failed=true;Ready=false;armed=false;DisposeRecruitment();panel.Detach();harmony.UnpatchSelf();placeHook?.Dispose();startHook?.Dispose();foreach(var e in events)e.Dispose();if(registered)ModSaveDataAPI.Instance.UnregisterModDataHandler(SaveKey);foreach(var c in clips.Values)if(c!=null)UnityEngine.Object.Destroy(c);clips.Clear();}
    }
}
