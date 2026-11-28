using System;
using System.Collections;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text.Json;
using System.Threading;
using ByzantineSelfTest;

namespace ByzantineSelfTest.GuardTests
{
    // Calls the actual proposed producer. Unity lifecycle/delta are declared managed doubles.
    internal static class DriverIntervalTests
    {
        private static int passed,failed;
        private static readonly Type Driver=typeof(SelfTestDriver);
        private static readonly BindingFlags Static=BindingFlags.Static|BindingFlags.NonPublic;
        private static void Set(string name,object value)=>Driver.GetField(name,Static).SetValue(null,value);
        private static T Get<T>(string name)=>(T)Driver.GetField(name,Static).GetValue(null);
        private static void Invoke(object driver,string name)=>Driver.GetMethod(name,BindingFlags.Instance|BindingFlags.NonPublic).Invoke(driver,null);
        private static void Check(bool ok,string text){if(ok)passed++;else failed++;Console.WriteLine((ok?"PASS ":"FAIL ")+"DriverIntervals "+text);}
        private static void Reset()
        {
            Get<IList>("Frames").Clear();Get<IList>("Gaps").Clear();
            ((System.Collections.Generic.HashSet<int>)Driver.GetField("WatchFramesSet",Static).GetValue(null)).Clear();Get<IDictionary>("WatchedFramesMap").Clear();UnityEngine.Time.frameCount=0;
            foreach(string f in new[]{"_lastUpdate","_thisUpdate","_lastLateUpdateTimestamp","_lastTickAt"})Set(f,0L);
            foreach(string f in new[]{"_frame","_lastUpdateThreadId","_lastLateUpdateThreadId","_lastLateUpdateFrame","_ticks"})Set(f,0);
            Set("_lastScriptMs",0.0);Set("_lastWindow",-1);Set("_tick",null);
            SelfTestDriver.LateTick=null;SelfTestDriver.FramesCapped=false;SelfTestDriver.GapsCapped=false;
            LogCapture.Window=-1;UnityEngine.Time.unscaledDeltaTime=0;
        }
        internal static (int Passed,int Failed) Run()
        {
            try
            {
                Reset();var driver=Activator.CreateInstance(Driver,true);int thread=Thread.CurrentThread.ManagedThreadId;
                Invoke(driver,"Update");Check(SelfTestDriver.FrameNumber==1&&SelfTestDriver.AllFrames().Count==0,"first Update creates no previous-frame record");
                Reset();long start=Stopwatch.GetTimestamp()-Stopwatch.Frequency;Set("_frame",7);Set("_lastUpdate",start);Set("_lastUpdateThreadId",thread);Set("_lastWindow",42);
                UnityEngine.Time.unscaledDeltaTime=0.2f;long before=Stopwatch.GetTimestamp();Invoke(driver,"Update");long after=Stopwatch.GetTimestamp();
                FrameRecord r=SelfTestDriver.AllFrames().Single();
                Check(r.Frame==8&&r.IntervalFrame==7&&r.Window==42,"driver counter names previous interval and preserves placement window");
                Check(r.IntervalStartTimestamp==start&&r.IntervalEndTimestamp>=before&&r.IntervalEndTimestamp<=after,"raw endpoints bracket actual Update boundary");
                Check(r.StopwatchMs==(r.IntervalEndTimestamp-r.IntervalStartTimestamp)*1000.0/Stopwatch.Frequency,"same sampled endpoint gives exact previous duration arithmetic");
                Check(r.IntervalClockValid&&r.ClockDomain=="stopwatch-gettimestamp"&&r.ClockFrequency==Stopwatch.Frequency&&r.IntervalStartThreadId==thread&&r.IntervalEndThreadId==thread,"actual Stopwatch and managed thread domain serialized explicitly");
                Check(!r.PreviousLateUpdateAvailable,"missing LateUpdate stays unavailable");
                long lateCallback=0;LogCapture.Window=77;SelfTestDriver.LateTick=()=>{lateCallback=Stopwatch.GetTimestamp();Set("_thisUpdate",0L);};
                long updateEndpoint=Get<long>("_thisUpdate");Invoke(driver,"LateUpdate");long late=Get<long>("_lastLateUpdateTimestamp");
                Check(late<=lateCallback&&Get<double>("_lastScriptMs")== (late-updateEndpoint)*1000.0/Stopwatch.Frequency,"script endpoint captured before LateTick even if callback changes state");
                Set("_thisUpdate",updateEndpoint);Invoke(driver,"Update");r=SelfTestDriver.AllFrames().Last();
                Check(r.Frame==9&&r.IntervalFrame==8&&r.PreviousLateUpdateAvailable&&r.PreviousLateUpdateTimestamp==late&&r.PreviousLateUpdateThreadId==thread&&r.Window==77,"following Update carries actual prior LateUpdate and captured window");
                Check(r.ScriptMs==(late-updateEndpoint)*1000.0/Stopwatch.Frequency,"script duration retains original LateUpdate sample");
                Set("_lastLateUpdateFrame",-1);Invoke(driver,"Update");Check(!SelfTestDriver.AllFrames().Last().PreviousLateUpdateAvailable,"stale LateUpdate frame is unavailable");
                int frame=SelfTestDriver.FrameNumber;Set("_lastLateUpdateFrame",frame);Set("_lastLateUpdateTimestamp",1L);Invoke(driver,"Update");Check(!SelfTestDriver.AllFrames().Last().PreviousLateUpdateAvailable,"out-of-interval LateUpdate is unavailable");
                frame=SelfTestDriver.FrameNumber;Set("_lastLateUpdateFrame",frame);Set("_lastLateUpdateTimestamp",Get<long>("_lastUpdate"));Set("_lastLateUpdateThreadId",thread+100000);Set("_lastUpdateThreadId",thread+100001);Invoke(driver,"Update");r=SelfTestDriver.AllFrames().Last();
                Check(r.PreviousLateUpdateAvailable&&r.PreviousLateUpdateThreadId!=r.IntervalEndThreadId&&r.IntervalStartThreadId!=r.IntervalEndThreadId,"availability does not conceal separately recorded thread mismatch");
                Set("_lastUpdate",long.MaxValue);Invoke(driver,"Update");Check(!SelfTestDriver.AllFrames().Last().IntervalClockValid,"backward seeded interval is explicitly invalid");
                Reset();Set("_frame",1);Set("_lastUpdate",Stopwatch.GetTimestamp());Set("_lastUpdateThreadId",thread);UnityEngine.Time.unscaledDeltaTime=0;
                // Force the maintained dt threshold, never a machine-speed assertion.
                UnityEngine.Time.unscaledDeltaTime=0.051f;UnityEngine.Time.frameCount=7372;Invoke(driver,"Update");Check(SelfTestDriver.AllFrames().Count==1,"existing Unity delta threshold still controls record emission");
                Check(SelfTestDriver.AllFrames().Single().UnityFrame==7372&&SelfTestDriver.AllFrames().Single().Frame==2,"a long-frame record carries Time.frameCount beside the harness frame (PERF-02 GC rows are matched by it)");UnityEngine.Time.frameCount=0;
                var frames=Get<IList>("Frames");FrameRecord same=SelfTestDriver.AllFrames().Single();while(frames.Count<SelfTestDriver.MaxFrames)frames.Add(same);Invoke(driver,"Update");
                Check(SelfTestDriver.FramesCapped&&frames.Count==SelfTestDriver.MaxFrames,"existing frame cap remains bounded");
                Serialize(same);ConsumerMaps();
                // S1 tab-click baseline (0.1.23): a watched Unity frame is recorded whatever its length, outside the long-frame list.
                Reset();Set("_frame",5);Set("_lastUpdate",Stopwatch.GetTimestamp());Set("_lastUpdateThreadId",thread);UnityEngine.Time.unscaledDeltaTime=0.004f;
                SelfTestDriver.WatchFrames(300,2);UnityEngine.Time.frameCount=301;Invoke(driver,"Update");
                FrameRecord w=SelfTestDriver.WatchedFrame(300);
                Check(w!=null&&w.UnityFrame==301&&SelfTestDriver.AllFrames().Count==0,"a watched short frame (Unity 300, recorded at Update 301) is kept beside the long-frame list, not in it");
                UnityEngine.Time.unscaledDeltaTime=0.08f;UnityEngine.Time.frameCount=302;Invoke(driver,"Update");
                Check(SelfTestDriver.WatchedFrame(301)!=null&&SelfTestDriver.AllFrames().Count==1&&ReferenceEquals(SelfTestDriver.WatchedFrame(301),SelfTestDriver.AllFrames()[0]),"a watched long frame is one record in both");
                UnityEngine.Time.unscaledDeltaTime=0.004f;UnityEngine.Time.frameCount=303;Invoke(driver,"Update");
                Check(SelfTestDriver.WatchedFrame(302)==null&&SelfTestDriver.AllFrames().Count==1,"an unwatched short frame is still not recorded");
            }
            catch(Exception ex){Check(false,"unexpected exception: "+ex);}
            finally{Reset();}
            Console.WriteLine("DriverIntervalTests: "+passed+" PASS, "+failed+" FAIL");return(passed,failed);
        }
        private static object[] Fields(FrameRecord f)=>new object[]{
            "topic","frame","frame",f.Frame,"window",f.Window,"frame_utc",f.Utc,"dt_ms",f.DeltaMs,"sw_ms",f.StopwatchMs,"script_ms",f.ScriptMs,
            "driver_interval",f.IntervalFrame,"clock_domain",f.ClockDomain,"clock_frequency",f.ClockFrequency,
            "interval_start_timestamp",f.IntervalStartTimestamp,"interval_end_timestamp",f.IntervalEndTimestamp,
            "interval_start_thread_id",f.IntervalStartThreadId,"interval_end_thread_id",f.IntervalEndThreadId,"interval_clock_valid",f.IntervalClockValid,
            "previous_late_update_timestamp",f.PreviousLateUpdateTimestamp,"previous_late_update_thread_id",f.PreviousLateUpdateThreadId,"previous_late_update_available",f.PreviousLateUpdateAvailable};
        private static void Serialize(FrameRecord r)
        {
            string dir=Path.Combine(Environment.GetEnvironmentVariable("TEMP"),"driver-evidence");Directory.CreateDirectory(dir);
            var ev=new Evidence(new BepInEx.Logging.ManualLogSource(),dir,"driver-checks","S1","checks",new string('a',64));
            ev.Bz("counter",false,Fields(r));ev.BzQuiet("counter",Fields(r));ev.End();
            string[] lines;
            using(var input=new FileStream(Path.Combine(dir,"result.jsonl"),FileMode.Open,FileAccess.Read,FileShare.ReadWrite|FileShare.Delete))
            using(var reader=new StreamReader(input,new System.Text.UTF8Encoding(false,true)))
                lines=reader.ReadToEnd().Split(new[]{'\n'},StringSplitOptions.RemoveEmptyEntries);
            Check(lines.Length==3,"existing Bz/BzQuiet each emit one JSON row with one terminal row");
            foreach(string line in lines.Take(2))using(JsonDocument json=JsonDocument.Parse(line))
            {
                JsonElement e=json.RootElement;
                Check(e.GetProperty("interval_start_timestamp").GetInt64()==r.IntervalStartTimestamp&&e.GetProperty("interval_end_timestamp").GetInt64()==r.IntervalEndTimestamp&&e.GetProperty("clock_frequency").GetInt64()==Stopwatch.Frequency,"actual Evidence preserves typed Int64 raw endpoints");
                Check(e.GetProperty("interval_clock_valid").GetBoolean()==r.IntervalClockValid&&e.GetProperty("previous_late_update_available").GetBoolean()==r.PreviousLateUpdateAvailable&&e.GetProperty("driver_interval").GetInt32()==r.IntervalFrame,"actual Evidence preserves Boolean and interval identity");
                Check(e.GetProperty("sw_ms").GetDouble()==r.StopwatchMs&&e.GetProperty("script_ms").GetDouble()==r.ScriptMs&&e.GetProperty("dt_ms").GetDouble()==r.DeltaMs&&e.GetProperty("frame_utc").GetString()==r.Utc,"JSON round-trip retains exact original field names and unrounded elapsed values");
            }
        }
        private static void ConsumerMaps()
        {
            string[] names={"driver_interval","clock_domain","clock_frequency","interval_start_timestamp","interval_end_timestamp","interval_start_thread_id","interval_end_thread_id","interval_clock_valid","previous_late_update_timestamp","previous_late_update_thread_id","previous_late_update_available"};
            string[] members={"IntervalFrame","ClockDomain","ClockFrequency","IntervalStartTimestamp","IntervalEndTimestamp","IntervalStartThreadId","IntervalEndThreadId","IntervalClockValid","PreviousLateUpdateTimestamp","PreviousLateUpdateThreadId","PreviousLateUpdateAvailable"};
            foreach(string resource in new[]{"SelfTestRunSource","ScenarioS1Source"})
            {
                string source;
                using(var stream=typeof(DriverIntervalTests).Assembly.GetManifestResourceStream("ByzantineSelfTest.GuardTests."+resource))
                using(var reader=new StreamReader(stream))source=reader.ReadToEnd();
                for(int i=0;i<names.Length;i++)Check(source.Contains("\""+names[i]+"\", f."+members[i]),"supplemental actual consumer map "+resource+" "+names[i]);
            }
        }
    }
}
