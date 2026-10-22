using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using ByzantineTroopDds;
using BepInEx;
using BepInEx.Bootstrap;
using BepInEx.Configuration;
using BepInEx.Logging;
[assembly:AssemblyInformationalVersion("art-checks+runtime-attribute")]

internal sealed class CheckPlugin:BaseUnityPlugin {}
internal sealed class CheckClock:IArtClock
{
    public long Now;public long Rate=1000000;public bool Throw; public int TimestampReads;
    public DateTime Wall=new DateTime(2026,10,13,1,2,3,DateTimeKind.Utc);
    public long Timestamp {get{TimestampReads++;if(Throw)throw new InvalidOperationException("clock fault");return Now;}}
    public long Frequency {get{return Rate;}}
    public DateTime Utc {get{return Wall;}}
}
internal static partial class ArtEvidenceChecks
{
    private static int checks;
    private static string root;
    private static void Check(bool value,string label){checks++;if(!value)throw new InvalidOperationException("CHECK FAILED: "+label);}
    private static string Hash(byte[] data){using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(data)).Replace("-","").ToLowerInvariant();}
    private static ArtEvidenceSession Session(CheckClock clock,List<string> lines,string mode="PerUnit")
    {return new ArtEvidenceSession("checks.plugin","checks+actual",new string('a',64),false,true,(line,warn)=>lines.Add(line),clock,()=>mode){Tick=()=>123,TickContextReady=true,TickContextReason=ArtTimeCapability.Capability};}
    public static void Main(string[] args)
    {
        root=args[0];Directory.CreateDirectory(root);
        ArtTimeCapability.Ready();
        ClockNesting();TemporalEndpoints();Faults();Volume();Escaping();DdsPhases();Bootstrap();StartStamp();OwnerContext();SummaryGate();TimeConsumer();
        Console.WriteLine("ART EVIDENCE CHECKS PASS: "+checks+"; actual sources; named managed BepInEx/SE/Unity doubles; native wiring pending");
    }
    private static void ClockNesting()
    {
        var clock=new CheckClock();var lines=new List<string>();ArtEvidence.SetChecksSession(Session(clock,lines));
        using(var outer=ArtEvidence.Begin("realization","page"))
        {
            using(var child=ArtEvidence.Begin("upload_call","colour")){clock.Now=100000;child.Stop();clock.Now=100001;child.Complete();}
            Check(lines.Count==0,"child emission deferred until enclosing operation finishes");
            clock.Wall=clock.Wall.AddDays(-1);outer.Complete();
        }
        Check(lines.Count==2&&lines[0].Contains("elapsed_ms=100 ")&&lines[0].Contains("slow=0"),"100.0ms is not slow");
        Check(lines[1].Contains("elapsed_ms=100.001 ")&&lines[1].Contains("slow=1"),"100.001ms is slow despite wall-clock reversal");
        Check(lines.All(line=>line.Contains("utc=2026-10-13T01:02:03.0000000Z")),"UTC captured at each operation start before deferred dispatch");
        Check(lines[1].Contains("result=ready")&&lines.All(line=>line.Contains("frame_observed=0")),"completion is explicitly art-only");
        Check(ArtEvidence.GetStatistics().Slow==1&&ArtEvidence.GetStatistics().Completed==2,"precise counters");
        long before=ArtEvidence.GetStatistics().Completed;
        using(var rootOp=ArtEvidence.Begin("read","fresh")){clock.Now+=1;rootOp.Complete();rootOp.Complete();}
        Check(ArtEvidence.GetStatistics().Completed==before+1,"completion/dispose idempotent and restored nesting");
        clock=new CheckClock();lines.Clear();var target=Session(clock,lines);target=new ArtEvidenceSession(target.Plugin,target.Version,target.Digest,false,true,(line,warn)=>{lines.Add(line);clock.Now+=900000;},clock,()=>"PerUnit"){Tick=()=>1,TickContextReady=true};
        ArtEvidence.SetChecksSession(target);
        using(var op=ArtEvidence.Begin("realization","publication")){using(var child=ArtEvidence.Begin("read","r")){clock.Now=1000;child.Complete();}clock.Now=2000;op.Complete();}
        Check(lines[1].Contains("elapsed_ms=2 "),"enclosing elapsed excludes synchronous sink overhead");
        ArtEvidence.SetChecksSession(Session(clock,lines));var early=ArtEvidence.Begin("read","out-of-order");var late=ArtEvidence.Begin("hash","child");early.Complete();late.Complete();
        using(var fresh=ArtEvidence.Begin("read","next-root")){fresh.Complete();}
        Check(ArtEvidence.GetStatistics().ClockFailures==1&&lines.Last().Contains("parent_id=0"),"out-of-order fault releases closed nesting and does not hide later evidence");
    }
    private static void Faults()
    {
        var clock=new CheckClock();var lines=new List<string>();ArtEvidence.SetChecksSession(Session(clock,lines));
        using(var parent=ArtEvidence.Begin("realization","p")){using(var child=ArtEvidence.Begin("hash","x")){child.Fail(new IOException("bad hash"));}parent.Complete();}
        Check(lines[0].Contains("kind=fault")&&lines[1].Contains("result=ready"),"child failure restores parent scalar context");
        using(var op=ArtEvidence.Begin("read","abandoned")){}
        Check(lines.Last().Contains("disposed without completion"),"uncompleted scope is explicit fault");
        var target=new ArtEvidenceSession("p","v",new string('a',64),false,true,(line,warn)=>{throw new IOException("sink");},clock,()=>"PerUnit"){Tick=()=>1,TickContextReady=true};
        ArtEvidence.SetChecksSession(target);using(var op=ArtEvidence.Begin("realization","already-published")){op.Complete();}
        Check(ArtEvidence.GetStatistics().SinkFailures==1,"sink fault does not throw through completed art");
        target=new ArtEvidenceSession("p","v",new string('a',64),false,true,(line,warn)=>ArtEvidence.Summary("recursive"),clock,()=>"PerUnit"){Tick=()=>1,TickContextReady=true};
        ArtEvidence.SetChecksSession(target);using(var op=ArtEvidence.Begin("read","r")){op.Complete();}
        Check(ArtEvidence.GetStatistics().RecursiveDrops==1,"recursive sink is bounded and counted");
        ArtEvidence.SetChecksSession(null);using(var op=ArtEvidence.Begin("read","r")){op.Complete();}
        Check(ArtEvidence.GetStatistics().Unbound==1,"unknown sink counted without Console fallback");
        target=Session(clock,lines);target.Tick=()=>{throw new IOException("tick");};ArtEvidence.SetChecksSession(target);
        using(var op=ArtEvidence.Begin("read","tick")){op.Complete();}
        Check(lines.Last().Contains("tick=unknown")&&ArtEvidence.GetStatistics().TickUnknown==1,"tick failure is explicit unknown");
        clock.Throw=true;using(var op=ArtEvidence.Begin("read","clock")){op.Complete();}clock.Throw=false;
        Check(lines.Last().Contains("clock_valid=0")&&ArtEvidence.GetStatistics().ClockFailures>0,"clock failure cannot produce invented timing");
        ArtEvidence.Summary("faults");Check(lines.Last().Contains("state=faulted"),"faulted summary persists");
        ArtEvidence.SetChecksSession(Session(clock,lines));using(var op=ArtEvidence.Begin("read",new string('x',5000))){op.Complete();}
        Check(ArtEvidence.GetStatistics().TextTruncations==1&&lines.Last().Length<5000,"hostile asset detail is bounded and truncation counted");
    }
    private static void Volume()
    {
        var clock=new CheckClock();var lines=new List<string>();ArtEvidence.SetChecksSession(Session(clock,lines));
        for(int i=0;i<25;i++)using(var op=ArtEvidence.Begin("realization","page"+i)){clock.Now+=1;op.Complete();}
        Check(lines.Count==25&&lines.Last().Contains("page24"),"all realizations retained beyond 16");
        ArtEvidence.SetChecksSession(Session(clock,lines,"Summary"));lines.Clear();
        for(int i=0;i<25;i++)using(var op=ArtEvidence.Begin("read","r")){clock.Now+=1;op.Complete();}
        Check(lines.Count==1&&lines[0].Contains("art-sample-stop")&&ArtEvidence.GetStatistics().Suppressed==25,"Summary sampling has explicit stop and counters");
        using(var op=ArtEvidence.Begin("read","slow-after-cap")){clock.Now+=100001;op.Complete();}
        using(var op=ArtEvidence.Begin("hash","fault-after-cap")){op.Fail(new IOException("bad"));}
        using(var op=ArtEvidence.Begin("realization","ready-after-cap")){op.Complete();}
        Check(lines.Count==4&&lines[1].Contains("slow=1")&&lines[2].Contains("kind=fault")&&lines[3].Contains("result=ready"),"slow/fault/realization bypass sample suppression");
        ArtEvidence.SetChecksSession(Session(clock,lines,"invalid"));using(var op=ArtEvidence.Begin("read","r")){op.Complete();}
        Check(ArtEvidence.GetStatistics().ConfigFailures==1&&lines.Any(line=>line.Contains("event=art-config")),"invalid config explicit fault");
        lines.Clear();ArtEvidence.SetChecksSession(Session(clock,lines));
        using(var parent=ArtEvidence.Begin("realization","bounded-batch"))
        {for(int i=0;i<4097;i++)using(var child=ArtEvidence.Begin("read","scalar")){child.Complete();}parent.Complete();}
        Check(ArtEvidence.GetStatistics().RecordDrops==1&&lines.Count==4097,"scalar buffering is bounded and overflow counted");
        using(var next=ArtEvidence.Begin("read","after-batch")){next.Complete();}
        Check(lines.Last().Contains("parent_id=0"),"completed batch does not retain next operation scope");
    }
    private static void Escaping()
    {
        Check(ArtEvidence.Quote("a b=\"c\"\\d\n\r\t\0")=="\"a b=\\\"c\\\"\\\\d\\n\\r\\t\\u0000\"","reversible quotes/control escapes");
        CultureInfo previous=CultureInfo.CurrentCulture;
        try{CultureInfo.CurrentCulture=new CultureInfo("fr-FR");Check(ArtEvidence.Format(1.25)=="1.25"&&ArtEvidence.Format(true)=="1","invariant numbers and selftest bool grammar");}
        finally{CultureInfo.CurrentCulture=previous;}
    }
    private static void U32(byte[] bytes,int offset,uint value){for(int i=0;i<4;i++)bytes[offset+i]=(byte)(value>>(i*8));}
    private static byte[] Dds()
    {
        var bytes=new byte[164];U32(bytes,0,0x20534444);U32(bytes,4,124);U32(bytes,8,0x81007);U32(bytes,12,4);U32(bytes,16,4);U32(bytes,20,16);U32(bytes,24,1);U32(bytes,28,1);U32(bytes,76,32);U32(bytes,80,4);U32(bytes,84,0x30315844);U32(bytes,108,0x1000);U32(bytes,128,98);U32(bytes,132,3);U32(bytes,140,1);U32(bytes,144,1);return bytes;
    }
    private static void DdsPhases()
    {
        var lines=new List<string>();var clock=new CheckClock();ArtEvidence.SetChecksSession(Session(clock,lines));
        var bytes=Dds();string path=Path.Combine(root,"page.dds");File.WriteAllBytes(path,bytes);
        UnityEngine.Texture2D texture=DdsTexture.Load(path,Hash(bytes),4,4,"page");
        Check(lines.Count==5&&new[]{"stage=read ","stage=hash ","stage=upload_call ","stage=upload ","stage=texture-load "}.All(stage=>lines.Any(line=>line.Contains(stage))),"actual DDS helper separate read/hash/CPU upload phases");
        Check(ReferenceEquals(UnityEngine.Texture2D.LastRawInput,bytes)==false&&UnityEngine.Texture2D.LastRawInput.SequenceEqual(bytes.Skip(148)),"original upload byte content preserved");
        Check(!texture.isReadable&&texture.mipmapCount==1&&DdsTexture.PayloadBytes(texture)==16,"original texture format/lifecycle contract unchanged");
        Check(texture.width==4&&texture.height==4&&texture.format==UnityEngine.TextureFormat.BC7&&!UnityEngine.Texture2D.LastLinear&&!UnityEngine.Texture2D.LastMipmaps&&!UnityEngine.Texture2D.LastApplyMipmaps&&UnityEngine.Texture2D.LastUnreadable&&texture.Kept&&texture.filterMode==UnityEngine.FilterMode.Point&&texture.wrapMode==UnityEngine.TextureWrapMode.Clamp,"current raw constructor payload Apply and retained lifecycle arguments match actual production");
        UnityEngine.Object.Destroy(texture);
        int uploads=UnityEngine.Texture2D.RawCalls;try{DdsTexture.Load(path,new string('0',64),4,4,"bad");throw new Exception("missing failure");}catch(InvalidDataException){}
        Check(UnityEngine.Texture2D.RawCalls==uploads&&lines.Last().Contains("result=failed"),"hash failure logs and performs no upload");
        ArtEvidence.SetChecksSession(new ArtEvidenceSession("p","v",new string('a',64),false,true,(line,warn)=>{throw new IOException("sink");},clock,()=>"PerUnit"){Tick=()=>1,TickContextReady=true});
        texture=DdsTexture.Load(path,Hash(bytes),4,4,"sink-fault");
        Check(!texture.Destroyed&&ArtEvidence.GetStatistics().SinkFailures==5,"logging failure preserves uploaded texture");UnityEngine.Object.Destroy(texture);
    }
    private static void Bootstrap()
    {
        bool library=typeof(DdsTexture).Assembly.GetName().Name=="ByzantineTeamHeraldry";
        ArtEvidence.SetChecksSession(null);Logger.Sources.Clear();Chainloader.PluginInfos.Clear();Logger.Created=0;
        var plugin=new CheckPlugin();var source=new ManualLogSource("Actual friendly name");var lines=new List<string>();
        Logger.ObserveCreated=created=>created.Observe=(line,warn)=>lines.Add("["+(warn?"Warning":"Info")+" : "+created.SourceName+"] "+line);
        source.Observe=(line,warn)=>lines.Add("["+(warn?"Warning":"Info")+" : "+source.SourceName+"] "+line);
        if(!library){Logger.Sources.Add(source);plugin.Info=new PluginInfo{Instance=plugin,Metadata=new BepInPlugin{GUID="actual.guid",Name=source.SourceName},Location=typeof(DdsTexture).Assembly.Location};Chainloader.PluginInfos.Add("actual.guid",plugin.Info);}
        SHCDESE.API.LowLevel.CrusaderLibrary.Instance.Loaded=true;int reads=SHCDESE.API.GameTimeManagerAPI.InstanceReads;
        Check(!ArtEvidence.Bootstrap(false)&&SHCDESE.API.GameTimeManagerAPI.InstanceReads==reads,"no native time initialization before explicit ready context");
        SHCDESE.API.LowLevel.CrusaderLibrary.Instance.Loaded=false;
        ArtTimeCapability.ContractAccepted=false;
        Check(!ArtEvidence.Bootstrap(true)&&SHCDESE.API.GameTimeManagerAPI.InstanceReads==reads,"unavailable guarded capability keeps creating getter untouched regardless of loaded flag");
        ArtTimeCapability.Ready();
        SHCDESE.API.LowLevel.CrusaderLibrary.Instance.Loaded=true;
        if(library)
        {
            source=(ManualLogSource)Logger.Sources.Single();source.Observe=(line,warn)=>lines.Add("["+(warn?"Warning":"Info")+" : "+source.SourceName+"] "+line);
            Check(Logger.Created==1,"explicit library own source only");
        }
        Check(ArtEvidence.Bootstrap(true)&&SHCDESE.API.GameTimeManagerAPI.InstanceReads==reads,"original art context binds noncreating capability without Instance getter");
        Check(Logger.Created==(library?1:0),"no duplicate plugin/library logger fallback");
        ArtEvidence.Summary("identity");string summary=lines.Last();
        Check(summary.Contains("ver=art-checks+runtime-attribute")&&summary.Contains("sha256="+Hash(File.ReadAllBytes(typeof(DdsTexture).Assembly.Location))),"actual runtime version attribute and computed actual DLL hash");
        Check(summary.Contains("owner_kind="+(library?"library":"plugin"))&&ArtEvidence.GetStatistics().Library==library,"actual provider kind attribution");
        if(!library)
        {
            Check(plugin.Config[new ConfigDefinition("Diagnostics","StatEvidence")].SettingType==typeof(string),"compatible string key, no independent enum");
            ArtEvidence.SetChecksSession(null);plugin.Config[new ConfigDefinition("Diagnostics","StatEvidence")]=new ConfigEntry<int>(2);
            Check(!ArtEvidence.Bootstrap(true)&&ArtEvidence.GetStatistics().ConfigFailures==1&&Logger.Created==0,"typed config collision refuses binding without duplicate logger");
            plugin.Config.Clear();ArtEvidence.SetChecksSession(null);Logger.Sources.Add(new ManualLogSource(source.SourceName));
            Check(!ArtEvidence.Bootstrap(true)&&Logger.Created==0,"duplicate own source refuses fallback");Logger.Sources.Remove(Logger.Sources.Last());
        }
        else
        {
            ArtEvidence.SetChecksSession(null);Check(!ArtEvidence.Bootstrap(true)&&Logger.Created==1,"pre-owned library source refuses duplicate");Logger.Sources.Clear();
        }
        ArtEvidence.SetChecksSession(null);lines.Clear();SHCDESE.API.GameTimeManagerAPI.Throw=false;
        Check(ArtEvidence.Bootstrap(true),"clean ready bootstrap");
        string path=Path.Combine(root,"page.dds");byte[] bytes=Dds();File.WriteAllBytes(path,bytes);
        using(var page=ArtEvidence.Begin("realization","gate-page")){var texture=DdsTexture.Load(path,Hash(bytes),4,4,"gate-page");page.Complete();UnityEngine.Object.Destroy(texture);}
        for(int i=0;i<20;i++)using(var page=ArtEvidence.Begin("realization","additional"+i)){page.Complete();}
        // Direct Core fixtures explicitly supply the caller-owned Guard contract;
        // these logs do not prove execution of the separate Guard implementation.
        ArtEvidence.Summary("gate-end;guard_faults=0;guard_unreported=0");File.WriteAllLines(Path.Combine(root,"good.log"),lines);
        File.WriteAllText(Path.Combine(root,"identity.json"),"{\"schema\":\"troop_art_log_expected/1\",\"providers\":[{\"plugin\":\""+(library?"ByzantineTeamHeraldry":"actual.guid")+"\",\"ver\":\"art-checks+runtime-attribute\",\"sha256\":\""+Hash(File.ReadAllBytes(typeof(DdsTexture).Assembly.Location))+"\",\"source_name\":\""+(library?"ByzantineTeamHeraldry":"Actual friendly name")+"\",\"owner_kind\":\""+(library?"library":"plugin")+"\",\"required_stages\":[\"read\",\"hash\",\"upload_call\",\"upload\"],\"realizations\":[\"gate-page\"]}]}");
    }

    private static void TimeConsumer()
    {
        var clock=new CheckClock();var lines=new List<string>();
        var owner=Session(clock,lines);owner.Tick=null;owner.TickContextReady=false;
        owner.TickContextReason="original-art-context-unobserved";
        SHCDESE.API.GameTimeManagerAPI.ResetCold();ArtTimeCapability.ContractAccepted=true;ArtTimeCapability.Queries=0;
        ArtEvidence.SetChecksSession(owner);
        using(var op=ArtEvidence.Begin("material-create","untrusted-stage")){op.Complete();}
        Check(ArtTimeCapability.Queries==0,"generic material-looking Begin never grants time context");
        using(var fault=ArtEvidence.Begin("diagnostic-guard-fault","explicit-test-boundary")){fault.Fail(new IOException("controlled fault emitter"));}
        Check(ArtTimeCapability.Queries==0,"fault emission never grants original-art time context");
        ArtEvidence.ObserveOriginalArtContext();
        Check(ArtTimeCapability.Queries==1&&!owner.TickContextReady&&SHCDESE.API.GameTimeManagerAPI.Constructors==0&&SHCDESE.API.GameTimeManagerAPI.InstanceReads==0,"explicit cold original context is noncreating");
        using(var parent=ArtEvidence.Begin("metadata","nested-context"))
        {ArtEvidence.ObserveOriginalArtContext();parent.Complete();}
        Check(ArtTimeCapability.Queries==1,"nested original contexts cannot become a retry loop");
        ArtTimeCapability.Ready();ArtEvidence.ObserveOriginalArtContext();
        Check(owner.TickContextReady&&ArtTimeCapability.Queries==2&&SHCDESE.API.GameTimeManagerAPI.InstanceReads==0,"later distinct original request may bind an existing constructed provider");
        ArtEvidence.ObserveOriginalArtContext();
        Check(ArtTimeCapability.Queries==2,"bound original context never requeries metadata");
        Check(lines.Any(line=>line.Contains("event=art-tick-ready")&&line.Contains("subscriber_completion_verified=0")&&line.Contains("tick_capability=")),"one narrow capability transition with subscriber false");
        Check(lines.Where(line=>line.Contains("asset=untrusted-stage")).All(line=>line.Contains("tick_capability=unknown")&&line.Contains("phase=preinit")),"buffered early context never relabels its capability");
        owner=Session(clock,lines);owner.Tick=null;owner.TickContextReady=false;ArtEvidence.SetChecksSession(owner);
        ArtEvidence.ObserveOriginalArtContext();lines.Clear();
        int publish=0;SHCDESE.API.GameTimeManagerAPI.Throw=true;
        using(var op=ArtEvidence.Begin("realization","callback-throw")){publish++;op.Complete();}
        Check(publish==1&&ArtEvidence.GetStatistics().Completed==1&&ArtEvidence.GetStatistics().TickUnknown==1,"later capture exception counts unknown and preserves original operation publication");
        Check(lines.Single().Contains("tick=unknown")&&lines.Single().Contains("tick-capture-error:InvalidOperationException")&&lines.Single().Contains("subscriber_completion_verified=0"),"actual consumer preserves bounded returned-delegate failure reason");
        ArtEvidence.Summary("callback-fault;guard_faults=0;guard_unreported=0");
        Check(lines.Last().Contains("state=faulted")&&lines.Last().Contains("full_art_tick_coverage=0"),"future capture failure never claims full coverage");
        ArtTimeCapability.Ready();owner=Session(clock,lines);owner.Tick=null;owner.TickContextReady=false;ArtEvidence.SetChecksSession(owner);
        ArtEvidence.ObserveOriginalArtContext();lines.Clear();SHCDESE.API.GameTimeManagerAPI.Throw=true;
        ArtEvidence.Summary("summary-first-capture-fault;guard_faults=0;guard_unreported=0");
        Check(ArtEvidence.GetStatistics().TickUnknown==1&&lines.Single().Contains("tick_unknown=1")&&lines.Single().Contains("tick=unknown")&&lines.Single().Contains("state=faulted")&&lines.Single().Contains("full_art_tick_coverage=0"),"Summary-only first delegate failure is counted before terminal verdict");
        ArtTimeCapability.Ready();owner=Session(clock,lines,"Summary");owner.Tick=null;owner.TickContextReady=false;ArtEvidence.SetChecksSession(owner);
        ArtEvidence.ObserveOriginalArtContext();lines.Clear();SHCDESE.API.GameTimeManagerAPI.Throw=true;
        int completedWork=0;
        using(var op=ArtEvidence.Begin("hash","summary-fast-tick-fault")){SHCDESE.API.GameTimeManagerAPI.Throw=false;completedWork++;op.Complete();}
        Check(completedWork==1&&ArtEvidence.GetStatistics().Completed==1&&ArtEvidence.GetStatistics().Failed==0&&ArtEvidence.GetStatistics().TickUnknown==1&&ArtEvidence.GetStatistics().Suppressed==0,"Summary cannot sample a fast capturedtick failure after delegate recovery");
        Check(lines.Single().Contains("tick=unknown")&&lines.Single().Contains("tick-capture-error:InvalidOperationException")&&lines.Single().Contains("tick_capability=")&&lines.Single().Contains("subscriber_completion_verified=0"),"Summary retains actual failed stamp and narrow capability after recovery");
        using(var op=ArtEvidence.Begin("hash","summary-fast-known")){op.Complete();}
        Check(ArtEvidence.GetStatistics().Suppressed==1&&ArtEvidence.GetStatistics().SampleStops==1,"known fast hash retains original Summary sampling policy");
        ArtTimeCapability.Ready();owner=Session(clock,lines);owner.Tick=null;owner.TickContextReady=false;ArtEvidence.SetChecksSession(owner);lines.Clear();
        ArtTimeCapability.ContractAccepted=false;ArtTimeCapability.FailureReason=new string('r',500);
        ArtEvidence.ObserveOriginalArtContext();
        Check(owner.TickContextReason.Length==128&&!owner.TickContextReady,"capability refusal reason is bounded scalar state");
        ArtTimeCapability.Throw=true;ArtEvidence.ObserveOriginalArtContext();
        Check(owner.TickContextReason=="time-capability-error:InvalidOperationException"&&!owner.TickContextReady,"capability boundary exception is unknown and cannot escape original art");
        ArtTimeCapability.Ready();SHCDESE.API.GameTimeManagerAPI.Tick=0;ArtEvidence.ObserveOriginalArtContext();
        using(var op=ArtEvidence.Begin("sprite-create","zero-is-real")){op.Complete();}
        Check(lines.Last().Contains("tick=0 ")&&lines.Last().Contains("subscriber_completion_verified=0"),"actual captured tick zero remains valid without broad readiness claim");
        SHCDESE.API.GameTimeManagerAPI.Tick=123;
        owner=Session(clock,lines);owner.Tick=null;owner.TickContextReady=false;ArtEvidence.SetChecksSession(owner);lines.Clear();
        SHCDESE.API.GameTimeManagerAPI.ResetCold();ArtTimeCapability.Queries=0;
        byte[] bytes=Dds();string path=Path.Combine(root,"context-factory.dds");File.WriteAllBytes(path,bytes);
        var texture=DdsTexture.Load(path,Hash(bytes),4,4,"cold-factory");
        Check(ArtTimeCapability.Queries==1&&SHCDESE.API.GameTimeManagerAPI.Constructors==0&&ArtEvidence.GetStatistics().Completed==5,"actual Load entry observes once; nested Upload remains noncreating and preserves original completion");
        UnityEngine.Object.Destroy(texture);
        ArtTimeCapability.Ready();
    }

    private static void StartStamp()
    {
        var clock=new CheckClock();var lines=new List<string>();var target=Session(clock,lines);int tick=12;target.Tick=()=>tick;ArtEvidence.SetChecksSession(target);
        using(var parent=ArtEvidence.Begin("metadata","start-context"))
        {
            using(var child=ArtEvidence.Begin("read","early")){clock.Now=1000;child.Complete();}
            tick=99;clock.Wall=clock.Wall.AddDays(1);parent.Complete();
        }
        Check(lines.All(line=>line.Contains("tick=12 ")&&line.Contains("utc=2026-10-13T01:02:03.0000000Z")),"buffered operations retain actual tick and UTC from their own start");
        lines.Clear();target=Session(clock,lines);target.Tick=null;target.TickContextReady=false;target.TickContextReason="early-actual-refusal";ArtEvidence.SetChecksSession(target);
        using(var op=ArtEvidence.Begin("read","preinit-start")){target.Tick=()=>99;target.TickContextReady=true;target.TickContextReason="later-actual-binding";op.Complete();}
        Check(lines.Single().Contains("phase=preinit")&&lines.Single().Contains("tick=unknown"),"later readiness cannot relabel an earlier preinit operation");
        Check(lines.Single().Contains("tick_capability=unknown")&&lines.Single().Contains("early-actual-refusal")&&!lines.Single().Contains("later-actual-binding"),"buffered earlier capability and reason remain immutable");
        Check(ArtEvidence.GetStatistics().PreinitOperations==1&&ArtEvidence.GetStatistics().PreinitTicks==1,"preinit operation and unknown tick counts reconcile");
        lines.Clear();target=Session(clock,lines,"Summary");target.Tick=null;target.TickContextReady=false;ArtEvidence.SetChecksSession(target);
        using(var op=ArtEvidence.Begin("read","preinit-summary-mode")){op.Complete();}
        Check(lines.Count==1&&lines[0].Contains("event=art-phase")&&ArtEvidence.GetStatistics().Suppressed==0,"Summary mode retains every preinit phase for exact partial accounting");
        lines.Clear();target=Session(clock,lines);target.Tick=()=>{ArtEvidence.Summary("tick-recursion");return 2;};ArtEvidence.SetChecksSession(target);
        using(var op=ArtEvidence.Begin("read","recursive-tick")){op.Complete();}
        Check(ArtEvidence.GetStatistics().RecursiveDrops==1&&lines.Count==1,"reentrant tick capture cannot recurse into evidence");
    }

    private static void OwnerContext()
    {
        bool library=typeof(DdsTexture).Assembly.GetName().Name=="ByzantineTeamHeraldry";
        if(library)
        {
            Logger.Sources.Clear();Logger.Created=0;ArtEvidence.SetChecksSession(null);var libraryLines=new List<string>();
            Logger.ObserveCreated=created=>created.Observe=(line,warn)=>libraryLines.Add("["+(warn?"Warning":"Info")+" : "+created.SourceName+"] "+line);
            int libraryReads=SHCDESE.API.GameTimeManagerAPI.InstanceReads;
            Check(!ArtEvidence.Bootstrap(false)&&Logger.Created==1,"early library creates its one explicitly owned source");
            using(var op=ArtEvidence.Begin("metadata","early-metadata")){using(var read=ArtEvidence.Begin("read","early-read")){read.Complete(148);}op.Complete();}
            Check(SHCDESE.API.GameTimeManagerAPI.InstanceReads==libraryReads,"library preinit metadata never touches native time");
            Check(ArtEvidence.Bootstrap(true)&&Logger.Created==1&&ArtEvidence.GetStatistics().IdentityReads==1,"later library readiness reuses its one source and DLL identity");
            string libraryPath=Path.Combine(root,"page.dds");byte[] libraryBytes=Dds();File.WriteAllBytes(libraryPath,libraryBytes);
            using(var page=ArtEvidence.Begin("realization","gate-page")){var texture=DdsTexture.Load(libraryPath,Hash(libraryBytes),4,4,"gate-page");page.Complete();UnityEngine.Object.Destroy(texture);}
            ArtEvidence.Summary("partial-preinit-end;guard_faults=0;guard_unreported=0");File.WriteAllLines(Path.Combine(root,"partial.log"),libraryLines);WritePartialIdentity();
            Check(libraryLines.Last().Contains("full_art_tick_coverage=0"),"library preinit metadata stays explicitly partial");
            return;
        }
        Logger.Sources.Clear();Chainloader.PluginInfos.Clear();Logger.Created=0;ArtEvidence.SetChecksSession(null);
        var lines=new List<string>();var source=new ManualLogSource("Actual friendly name");source.Observe=(line,warn)=>lines.Add("["+(warn?"Warning":"Info")+" : "+source.SourceName+"] "+line);Logger.Sources.Add(source);
        var plugin=new CheckPlugin();plugin.Info=new PluginInfo{Metadata=new BepInPlugin{GUID="actual.guid",Name=source.SourceName},Location=typeof(DdsTexture).Assembly.Location};Chainloader.PluginInfos.Add("actual.guid",plugin.Info);
        int reads=SHCDESE.API.GameTimeManagerAPI.InstanceReads;SHCDESE.API.LowLevel.CrusaderLibrary.Instance.Loaded=true;
        Check(!ArtEvidence.Bootstrap(false)&&ArtEvidence.GetStatistics().PendingBindings==1&&ArtEvidence.GetStatistics().IdentityFailures==0,"missing registered instance is pending without permanent identity failure");
        Check(!ArtEvidence.BootstrapOwner(plugin,false)&&ArtEvidence.GetStatistics().Bound&&ArtEvidence.GetStatistics().IdentityKnown,"public owner Info and Config bind before registry Instance assignment");
        Check(SHCDESE.API.GameTimeManagerAPI.InstanceReads==reads&&Logger.Created==0&&plugin.Config.BindCalls==1,"early owner bootstrap touches no native time, duplicate logger or repeated config");
        using(var metadata=ArtEvidence.Begin("metadata","early-metadata"))
        {
            using(var read=ArtEvidence.Begin("read","early-read")){read.Complete(148);}
            using(var hash=ArtEvidence.Begin("hash","early-hash")){hash.Complete(164);}
            plugin.Info.Instance=plugin;
            Check(ArtEvidence.Bootstrap(true),"later proven context transitions to ready through delayed registry");
            metadata.Complete();
        }
        Check(ArtEvidence.GetStatistics().IdentityReads==1&&plugin.Config.BindCalls==1&&Logger.Created==0,"runtime DLL identity cached once and successful owner binding reused");
        Check(lines.Count(line=>line.Contains("event=art-tick-ready"))==1&&lines.Where(line=>line.Contains("asset=early-")).All(line=>line.Contains("phase=preinit")&&line.Contains("tick=unknown")),"explicit ready transition does not relabel buffered early metadata");
        string path=Path.Combine(root,"page.dds");byte[] bytes=Dds();File.WriteAllBytes(path,bytes);
        using(var page=ArtEvidence.Begin("realization","gate-page")){var texture=DdsTexture.Load(path,Hash(bytes),4,4,"gate-page");page.Complete();UnityEngine.Object.Destroy(texture);}
        ArtEvidence.Summary("partial-preinit-end;guard_faults=0;guard_unreported=0");
        Check(lines.Last().Contains("state=partial-preinit")&&lines.Last().Contains("full_art_tick_coverage=0"),"partial preinit evidence cannot claim full coverage");
        File.WriteAllLines(Path.Combine(root,"partial.log"),lines);
        WritePartialIdentity();
        var foreign=new CheckPlugin();foreign.Info=new PluginInfo{Metadata=plugin.Info.Metadata,Location=plugin.Info.Location};
        Check(!ArtEvidence.BootstrapOwner(foreign,true)&&ArtEvidence.GetStatistics().IdentityFailures==1,"different public Info record cannot rebind an existing identity");
        ArtEvidence.SetChecksSession(null);plugin.Info.Location="wrong.dll";
        Check(!ArtEvidence.BootstrapOwner(plugin,false)&&ArtEvidence.GetStatistics().IdentityFailures==1,"wrong registered DLL location refuses owner bootstrap");
        plugin.Info.Location=typeof(DdsTexture).Assembly.Location;ArtEvidence.SetChecksSession(null);plugin.Info.Instance=null;
        Check(!ArtEvidence.Bootstrap(false),"fresh delayed fallback initially pending");plugin.Info.Instance=plugin;
        Check(ArtEvidence.Bootstrap(true)&&ArtEvidence.GetStatistics().IdentityFailures==0&&ArtEvidence.GetStatistics().IdentityReads==1,"no-argument bootstrap retries delayed registry using the one cached DLL identity");
    }
    private static void WritePartialIdentity()
    {
        string contract=File.ReadAllText(Path.Combine(root,"identity.json"));
        contract=contract.Replace("\"required_stages\"", "\"preinit_stages\":[\"metadata\",\"read\",\"hash\"],\"required_stages\"");
        File.WriteAllText(Path.Combine(root,"partial-identity.json"),contract);
    }
    private static void SummaryGate()
    {
        if(typeof(DdsTexture).Assembly.GetName().Name=="ByzantineTeamHeraldry")return;
        Logger.Sources.Clear();Chainloader.PluginInfos.Clear();ArtEvidence.SetChecksSession(null);var lines=new List<string>();
        var plugin=new CheckPlugin();var source=new ManualLogSource("Actual friendly name");source.Observe=(line,warn)=>lines.Add("["+(warn?"Warning":"Info")+" : "+source.SourceName+"] "+line);Logger.Sources.Add(source);
        plugin.Info=new PluginInfo{Instance=plugin,Metadata=new BepInPlugin{GUID="actual.guid",Name=source.SourceName},Location=typeof(DdsTexture).Assembly.Location};Chainloader.PluginInfos.Add("actual.guid",plugin.Info);
        plugin.Config.Add(new ConfigDefinition("Diagnostics","StatEvidence"),new ConfigEntry<string>("Summary"));
        Check(ArtEvidence.BootstrapOwner(plugin,true),"Summary fixture uses actual public owner identity/config binding");
        using(var page=ArtEvidence.Begin("realization","summary-page"))
        {using(var read=ArtEvidence.Begin("read","summary-read")){read.Complete();}using(var hash=ArtEvidence.Begin("hash","summary-hash")){hash.Complete();}page.Complete();}
        ArtEvidence.Summary("summary-end;guard_faults=0;guard_unreported=0");File.WriteAllLines(Path.Combine(root,"summary.log"),lines);
        Check(ArtEvidence.GetStatistics().Suppressed==2&&ArtEvidence.GetStatistics().SampleStops==1,"Summary fixture retains explicit sample stop and reconciled scalar counters");
        string contract=File.ReadAllText(Path.Combine(root,"identity.json")).Replace("[\"read\",\"hash\",\"upload_call\",\"upload\"]","[]").Replace("gate-page","summary-page");File.WriteAllText(Path.Combine(root,"summary-identity.json"),contract);
    }
}
