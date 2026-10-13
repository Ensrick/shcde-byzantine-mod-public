// Same bounded consumer scenario compiled with exact old/new ArtEvidence.
// DdsTexture here supplies assembly identity only; no texture/native call runs.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using BepInEx;
using BepInEx.Bootstrap;
using BepInEx.Logging;
using ByzantineTroopDds;
[assembly:AssemblyInformationalVersion("time-consumer-source-control")]
internal sealed class TimeConsumerPlugin:BaseUnityPlugin {}
internal static class TimeConsumerRedGreen
{
    public static int Main(string[] args)
    {
        Directory.CreateDirectory(args[0]);
        var lines=new List<string>();var plugin=new TimeConsumerPlugin();
        plugin.Info=new PluginInfo{Instance=plugin,Metadata=new BepInPlugin{GUID="time.guid",Name="time friendly"},Location=typeof(DdsTexture).Assembly.Location};
        Chainloader.PluginInfos.Add(plugin.Info.Metadata.GUID,plugin.Info);
        var source=new ManualLogSource(plugin.Info.Metadata.Name);
        source.Observe=(line,warn)=>lines.Add("["+(warn?"Warning":"Info")+" : "+source.SourceName+"] "+line);Logger.Sources.Add(source);
        SHCDESE.API.GameTimeManagerAPI.ResetCold();SHCDESE.API.LowLevel.CrusaderLibrary.Instance.Loaded=true;
        ArtEvidence.BootstrapOwner(plugin,false);
        using(var operation=ArtEvidence.Begin("material-create","stage-text-does-not-grant-context")){operation.Complete();}
        if(SHCDESE.API.GameTimeManagerAPI.Constructors!=0||SHCDESE.API.GameTimeManagerAPI.InstanceReads!=0)throw new InvalidDataException("Early/generic context created a manager");
#if NEW_TIME_CONSUMER
        ArtEvidence.ObserveOriginalArtContext();
#else
        ArtEvidence.Bootstrap(true);
#endif
        bool noncreating=SHCDESE.API.GameTimeManagerAPI.Constructors==0&&SHCDESE.API.GameTimeManagerAPI.InstanceReads==0;
        Console.WriteLine("TIME_CONSUMER noncreating="+noncreating+" constructors="+SHCDESE.API.GameTimeManagerAPI.Constructors+" instance_reads="+SHCDESE.API.GameTimeManagerAPI.InstanceReads);
        File.WriteAllLines(Path.Combine(args[0],"cold.log"),lines);
        if(!noncreating)return 17;
#if NEW_TIME_CONSUMER
        if(ArtEvidence.GetStatistics().TickContextReady)throw new InvalidDataException("Cold context claimed tick availability");
        ArtTimeCapability.Ready();SHCDESE.API.LowLevel.CrusaderLibrary.Instance.Loaded=false;
        ArtEvidence.ObserveOriginalArtContext();
        if(!ArtEvidence.GetStatistics().TickContextReady)throw new InvalidDataException("Existing guarded provider could not bind");
        int queries=ArtTimeCapability.Queries;
        using(var parent=ArtEvidence.Begin("read","nested")){ArtEvidence.ObserveOriginalArtContext();parent.Complete();}
        if(ArtTimeCapability.Queries!=queries)throw new InvalidDataException("Nested context requeried time");
        ArtEvidence.SetChecksSession(null);lines.Clear();
        ArtEvidence.BootstrapOwner(plugin,true);
        long unknown=ArtEvidence.GetStatistics().TickUnknown,completed=ArtEvidence.GetStatistics().Completed;int publication=0;
        SHCDESE.API.GameTimeManagerAPI.Throw=true;
        using(var operation=ArtEvidence.Begin("realization","returned-delegate-throw")){publication++;operation.Complete();}
        if(publication!=1||ArtEvidence.GetStatistics().Completed!=completed+1||ArtEvidence.GetStatistics().TickUnknown!=unknown+1)throw new InvalidDataException("Future tick failure changed original publication/counter");
        if(!lines.Last().Contains("tick=unknown")||!lines.Last().Contains("tick-capture-error:InvalidOperationException")||!lines.Last().Contains("subscriber_completion_verified=0"))throw new InvalidDataException("Future capture fault not retained truthfully");
        ArtEvidence.Summary("time-consumer-end;guard_faults=0;guard_unreported=0");
        if(!lines.Last().Contains("state=faulted")||!lines.Last().Contains("full_art_tick_coverage=0"))throw new InvalidDataException("Unknown capture claimed full coverage");
        File.WriteAllLines(Path.Combine(args[0],"callback-throw.log"),lines);
        Console.WriteLine("TIME_CONSUMER returned_delegate_unknown=True original_publication=True subscriber_completion_verified=False");
#endif
        return 0;
    }
}
