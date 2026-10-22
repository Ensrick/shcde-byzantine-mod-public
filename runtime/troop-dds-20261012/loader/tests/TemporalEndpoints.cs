using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Threading;
using ByzantineTroopDds;

internal static partial class ArtEvidenceChecks
{
    private static long Number(string line,string key)
    { return long.Parse(line.Split(' ').Single(s=>s.StartsWith(key+"=",StringComparison.Ordinal)).Substring(key.Length+1),CultureInfo.InvariantCulture); }
    private static void TemporalEndpoints()
    {
        var lines=new List<string>();var clock=new CheckClock {Rate=1000};
        ArtEvidence.SetChecksSession(Session(clock,lines));
        var live=ArtEvidence.Begin("read","live-endpoint");int initial=clock.TimestampReads;
        double first,second;clock.Now=10;bool firstValid=live.Elapsed(out first);
        clock.Now=20;bool secondValid=live.Elapsed(out second);
        Check(firstValid&&secondValid&&first==10&&second==20&&clock.TimestampReads==initial+2,"two live elapsed reads advance and sample once each");
        clock.Now=30;live.Complete();live.Dispose();string row=lines.Single();
        Check(clock.TimestampReads==initial+3&&Number(row,"start_timestamp")==0&&Number(row,"end_timestamp")==30&&row.Contains("elapsed_ms=30 "),"completion samples its own same endpoint and unchanged duration arithmetic");
        Check(row.Contains("clock_domain=custom-IArtClock ")&&Number(row,"clock_frequency")==1000&&Number(row,"start_thread_id")==Thread.CurrentThread.ManagedThreadId&&Number(row,"end_thread_id")==Thread.CurrentThread.ManagedThreadId,"custom clock is distinct and records actual thread pair");

        lines.Clear();clock=new CheckClock {Rate=1000};ArtEvidence.SetChecksSession(Session(clock,lines));
        var stopped=ArtEvidence.Begin("upload_call","first-stop");clock.Now=40;stopped.Stop();int reads=clock.TimestampReads;
        clock.Now=50;stopped.Stop();double frozen;Check(stopped.Elapsed(out frozen)&&frozen==40,"first Stop freezes later live elapsed reads");
        clock.Now=60;stopped.Complete();stopped.Dispose();
        Check(clock.TimestampReads==reads&&Number(lines.Single(),"end_timestamp")==40&&lines.Single().Contains("elapsed_ms=40 "),"repeated Stop completion and Dispose never resample frozen endpoint");

        lines.Clear();clock=new CheckClock {Rate=1000};ArtEvidence.SetChecksSession(Session(clock,lines));
        var invalid=ArtEvidence.Begin("read","failed-first-stop");clock.Throw=true;invalid.Stop();reads=clock.TimestampReads;
        clock.Throw=false;clock.Now=80;invalid.Stop();invalid.Complete();invalid.Dispose();
        Check(clock.TimestampReads==reads&&lines.Single().Contains("clock_valid=0 ")&&Number(lines.Single(),"end_timestamp")==0&&Number(lines.Single(),"end_thread_id")==0,"failed first Stop remains invalid and frozen after clock recovery");

        foreach(long frequency in new long[]{0,-1})
        {
            lines.Clear();clock=new CheckClock {Rate=frequency};ArtEvidence.SetChecksSession(Session(clock,lines));
            using(var op=ArtEvidence.Begin("read","invalid-frequency")){clock.Now=9;op.Complete();}
            Check(lines.Single().Contains("clock_valid=0 ")&&Number(lines.Single(),"clock_frequency")==frequency&&Number(lines.Single(),"end_timestamp")==9,"invalid frequency cannot qualify an interval: "+frequency);
        }
        lines.Clear();clock=new CheckClock {Now=20,Rate=1000};ArtEvidence.SetChecksSession(Session(clock,lines));
        using(var op=ArtEvidence.Begin("read","backward")){clock.Now=19;op.Complete();}
        Check(lines.Single().Contains("clock_valid=0 ")&&Number(lines.Single(),"start_timestamp")==20&&Number(lines.Single(),"end_timestamp")==19,"backward raw endpoint remains explicit and invalid");
        lines.Clear();clock=new CheckClock {Throw=true};ArtEvidence.SetChecksSession(Session(clock,lines));
        var badStart=ArtEvidence.Begin("read","throw-start");clock.Throw=false;clock.Now=3;badStart.Complete();
        Check(lines.Single().Contains("clock_valid=0 ")&&Number(lines.Single(),"start_thread_id")==0,"failed start cannot invent valid interval or start thread");

        lines.Clear();clock=new CheckClock {Rate=1000};ArtEvidence.SetChecksSession(Session(clock,lines));
        var fault=ArtEvidence.Begin("hash","explicit-fail");clock.Now=7;reads=clock.TimestampReads;fault.Fail(new InvalidOperationException("expected"));fault.Dispose();
        Check(clock.TimestampReads==reads+1&&Number(lines.Single(),"end_timestamp")==7&&lines.Single().Contains("result=failed"),"Fail samples once at its actual endpoint");
        lines.Clear();var abandoned=ArtEvidence.Begin("read","implicit-dispose");clock.Now=8;reads=clock.TimestampReads;abandoned.Dispose();abandoned.Dispose();
        Check(clock.TimestampReads==reads+1&&Number(lines.Single(),"end_timestamp")==8&&lines.Single().Contains("disposed without completion"),"implicit Dispose samples exactly once");

        lines.Clear();clock=new CheckClock {Rate=1000};
        var target=new ArtEvidenceSession("checks.plugin","v",new string('a',64),false,true,(line,warn)=>{lines.Add(line);clock.Now+=9000;},clock,()=>"PerUnit"){Tick=()=>1,TickContextReady=true};
        ArtEvidence.SetChecksSession(target);
        using(var parent=ArtEvidence.Begin("realization","parent-endpoint"))
        {
            using(var child=ArtEvidence.Begin("read","child-endpoint")){clock.Now=5;child.Complete();}
            Check(lines.Count==0,"nested endpoint publication remains deferred");clock.Now=9;parent.Complete();
        }
        Check(lines.Count==2&&Number(lines[0],"end_timestamp")==5&&Number(lines[1],"end_timestamp")==9&&lines[0].Contains("elapsed_ms=5 ")&&lines[1].Contains("elapsed_ms=9 "),"delayed nested dispatch retains original endpoints before sink advances clock");
        Check(Number(lines[0],"parent_id")==Number(lines[1],"operation_id")&&Number(lines[1],"parent_id")==0,"endpoint addition preserves actual parent ownership");

        lines.Clear();clock=new CheckClock {Rate=1000};ArtEvidence.SetChecksSession(Session(clock,lines));
        var cross=ArtEvidence.Begin("read","thread-transition");clock.Now=11;Exception workerError=null;
        var worker=new Thread(()=>{try{cross.Complete();}catch(Exception ex){workerError=ex;}});worker.IsBackground=true;worker.Start();
        Check(worker.Join(2000)&&workerError==null,"bounded wrong-thread completion returns without target execution");
        Check(lines.Count==1&&Number(lines[0],"start_thread_id")!=Number(lines[0],"end_thread_id"),"wrong-thread operation reports mismatch rather than claiming same-thread occupancy");
        ArtEvidence.SetChecksSession(Session(new CheckClock(),new List<string>()));

        lines.Clear();target=new ArtEvidenceSession("checks.plugin","v",new string('a',64),false,true,(line,warn)=>lines.Add(line),new RuntimeArtClock(),()=>"PerUnit"){Tick=()=>1,TickContextReady=true};
        ArtEvidence.SetChecksSession(target);using(var op=ArtEvidence.Begin("read","runtime-domain")){op.Complete();}
        Check(lines.Single().Contains("clock_domain=stopwatch-gettimestamp ")&&Number(lines.Single(),"clock_frequency")==System.Diagnostics.Stopwatch.Frequency&&Number(lines.Single(),"end_timestamp")>=Number(lines.Single(),"start_timestamp"),"actual runtime clock reports Stopwatch domain without timing-threshold assertion");
    }
}
