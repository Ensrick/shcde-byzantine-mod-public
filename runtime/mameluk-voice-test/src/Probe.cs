using CrusaderDE;
using SHCDESE.API;
using SHCDESE.Interop;
using System;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;

namespace MamelukVoiceTest
{
    internal sealed unsafe partial class Runtime
    {
        private bool probePlacing,probeDone;
        private int probeCustom,probeStock;
        private float probeSettleBy;
        private readonly List<int> probeCreated=new List<int>();
        // Inert in normal sessions. The maintained private-desktop runner owns this
        // exact-run token, disposable map, process/job and restoration transaction.
        private static string ProbeFolder(string scenario)
        {
            if(!Application.isBatchMode)return null;
            string run=Environment.GetEnvironmentVariable("BYZ_SELFTEST_RUN");
            string[] args=Environment.GetCommandLineArgs();
            int i=Array.IndexOf(args,"-byz-run"),s=Array.IndexOf(args,"-byz-scenario");
            int folder=Array.IndexOf(args,"-byz-selftest");
            return !string.IsNullOrWhiteSpace(run)&&i>=0&&i+1<args.Length&&args[i+1]==run&&s>=0&&s+1<args.Length&&args[s+1]==scenario&&
                folder>=0&&folder+1<args.Length&&System.IO.Path.IsPathRooted(args[folder+1])?args[folder+1]:null;
        }
        private void Check(bool ok,string text)
        {if(!ok)throw new InvalidOperationException("[MMVOX_TEST] FAIL "+text);log.LogInfo("[MMVOX_TEST] PASS "+text);}
        private int ProbePlace(bool custom,int x,int y)
        {
            probeCreated.Clear();
            if(custom)typeof(EditorPanel).GetMethod("OnSpawn",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(panel,new object[]{null,null});
            else EditorDirector.instance.placeBuildingInteraction((global::Enums.eMappers)Mapper);
            Check(custom?armed:!armed,"placement tool identity custom="+custom);
            probePlacing=true;
            try{EngineInterface.PlaceMapperItem(Mapper,x,y,0,EditorDirector.instance.ActivePlayerID,false,false,3);}
            finally{probePlacing=false;}
            Check(probeCreated.Count==1,"actual native create count="+probeCreated.Count+" custom="+custom);
            return probeCreated[0];
        }
        private void Probe()
        {
            if(probeDone||!Ready||!panel.Active||GameMap.instance==null||EditorDirector.instance==null||ProbeFolder("S1")==null)return;
            try
            {
                lock(gate)
                {
                    if (probeCustom == 0)
                    {
                        int local=GamePlayerManagerAPI.Instance.GetLocalPlayerId();EditorDirector.instance.SetEditorPlayerID(local);
                        int x=GameMap.instance.ScreenCentreTileX,y=GameMap.instance.ScreenCentreTileY;
                        Check(x>0&&y>0,"disposable editor map center available");
                        probeCustom=ProbePlace(true,x+18,y+16);
                        probeStock=ProbePlace(false,x+20,y+16);
                        probeSettleBy=Time.realtimeSinceStartup+4;
                    }
                    int custom=probeCustom,stock=probeStock;
                    if (!IsSpeaker(custom) && Time.realtimeSinceStartup < probeSettleBy) return;
                    probeDone=true;
                    Check(IsSpeaker(custom)&&!IsSpeaker(stock),"native exact identity isolated from ordinary Horse Archer");
                    object bridge=Activator.CreateInstance(bridgeType,BindingFlags.Instance|BindingFlags.NonPublic,null,new object[]{log},null);
                    Func<string,int,string> resolve=(file,id)=>(string)resolveMethod.Invoke(bridge,new object[]{file,VoicePolicy.Carrier,id});
                    foreach(string suffix in VoicePolicy.Suffixes)
                    {
                        string file="Ahorse_"+suffix+".wav";
                        Check(resolve(file,custom)==VoicePolicy.Prefix+VoicePolicy.Map(file),"hooked custom route "+file);
                        Check(resolve(file,stock)==null,"hooked stock native fallback "+file);
                    }
                    Check(resolve("Ahorse_Unknown.wav",custom)==null,"unknown voice stays native");
                    byte[] saved=ids.Save();ids.Clear();
                    Check(resolve("Ahorse_S1.wav",custom)==null,"cleared map identity stays native");
                    ids.Load(saved);Check(IsSpeaker(custom)&&!IsSpeaker(stock),"production save codec restores exact identity only");
                    var selected=new List<Tuple<int,ushort>>();Span<GameUnit> units=GameUnitManagerAPI.Instance.GetUnitsAsSpan();
                    for(int n=0;n<units.Length;n++)if((ushort)units[n].r_UnitSelected!=0){selected.Add(Tuple.Create(n+1,(ushort)units[n].r_UnitSelected));units[n].r_UnitSelected=0;}
                    try
                    {
                        GameUnitManagerAPI.Instance.TryGetUnitById(custom,out GameUnit* cu);GameUnitManagerAPI.Instance.TryGetUnitById(stock,out GameUnit* su);
                        cu->r_UnitSelected=1;Check(resolve("Ahorse_M1.wav",0)==VoicePolicy.Prefix+VoicePolicy.Map("Ahorse_M1.wav"),"selected custom fallback");
                        Check(resolve("Ahorse_M1.wav",stock)==null,"clicked ordinary unit overrides selected custom");
                        cu->r_UnitSelected=0;su->r_UnitSelected=1;Check(resolve("Ahorse_M1.wav",0)==null,"selected ordinary fallback native");
                        su->r_UnitSelected=0;
                    }
                    finally{foreach(var pair in selected)if(GameUnitManagerAPI.Instance.TryGetUnitById(pair.Item1,out GameUnit* u)&&u!=null)u->r_UnitSelected=pair.Item2;}
                    foreach(string name in pack.Names)
                    {
                        var clip=(AudioClip)loadMethod.Invoke(bridge,new object[]{VoicePolicy.Prefix+name});var entry=pack.Get(name);
                        Check(clip!=null&&clip.samples==entry.Samples&&clip.frequency==44100&&clip.channels==1,"hooked Unity clip metadata "+name);
                        var actual=new float[entry.Samples];Check(clip.GetData(actual,0),"Unity PCM readable "+name);
                        byte[] pcm=pack.DecodePcm(name);double worst=0;
                        for(int n=0;n<actual.Length;n++)worst=Math.Max(worst,Math.Abs(actual[n]-BitConverter.ToInt16(pcm,n*2)/32768f));
                        Check(worst<0.000001,"Unity decoded PCM exact "+name+" max_error="+worst.ToString("R"));
                    }
                    log.LogInfo("[MMVOX_TEST] COMPLETE PASS native_units=2 native_slots=19 unity_clips=20 stock_voice_replacements=0 editor_recruit_barks=0 audible_playback=unverified batch_native_speech_detours=not_installed_by_owner");
                }
            }
            catch(Exception ex){probeDone=true;log.LogError("[MMVOX_TEST] FAIL "+ex);}
        }
    }
}
