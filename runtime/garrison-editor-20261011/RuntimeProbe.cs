using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using BepInEx.Logging;
using R3;

internal static class RuntimeProbe
{
    private static readonly Dictionary<string,string> dependencies = new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
    private static readonly List<string> messages = new List<string>();
    private static Action<object> eventTarget;
    private static int nativeCalls, nativeResult;
    private static bool nativeThrow;
    private static int[] placed;
    private static int Main(string[] args)
    {
        foreach (string directory in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed" })
            foreach (string file in Directory.GetFiles(Path.Combine(args[0],directory),"*.dll"))
                try { string name = AssemblyName.GetAssemblyName(file).Name; if (!dependencies.ContainsKey(name)) dependencies[name] = file; } catch (BadImageFormatException) { }
        AppDomain.CurrentDomain.AssemblyResolve += (_, e) => { string name = new AssemblyName(e.Name).Name; return dependencies.TryGetValue(name,out string path) ? Assembly.LoadFrom(path) : null; };
        return Run(Path.GetFullPath(args[1]),args[2]);
    }
    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    private static int Run(string path,string mode)
    {
        // No plugin/managed-detour constructors, Unity methods or native calls run.
        Assembly sdk = Assembly.LoadFrom(path);
        Type helper = sdk.GetType("ByzantineSdkDiagnostics.MapperTrace", false);
        if (mode == "baseline") Require(helper == null,"Baseline unexpectedly instrumented"); else Require(helper != null,"Candidate instrumentation missing");
        var logger = new ManualLogSource("Garrison mapper offline probe");
        EventHandler<LogEventArgs> capture = (_, e) => messages.Add(e.Data.ToString()); logger.LogEvent += capture;
        sdk.GetType("ByzantineSdk.LogHelper",true).GetField("Source",BindingFlags.Static|BindingFlags.NonPublic).SetValue(null,logger);
        Type hooks = sdk.GetType("ByzantineSdk.ManagedHooks",true), api = sdk.GetType("ByzantineSdk.GameMapperAPI",true);
        BindFakeDetour(hooks,"startMapper",nameof(Start)); BindFakeDetour(hooks,"placeMapper",nameof(Place));
        if(helper != null) {
            MethodInfo ordinaryStart = hooks.GetMethod("StartMapperHook",BindingFlags.Static|BindingFlags.NonPublic), ordinaryPlace = hooks.GetMethod("PlaceMapperHook",BindingFlags.Static|BindingFlags.NonPublic);
            nativeResult = 87; messages.Clear();
            for(int i=0;i<200;i++) { ordinaryStart.Invoke(null,new object[] { 87 }); ordinaryPlace.Invoke(null,new object[] { 87,31,32,5,4,true,false,1 }); }
            Require(messages.Count == 0 && (int)helper.GetField("count",BindingFlags.Static|BindingFlags.NonPublic).GetValue(null) == 0,"Ordinary Barracks exhausted inactive probe before first Garrison attempt");
            helper.GetMethod("Identity",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,new object[] { 87 });
            helper.GetMethod("Gate",BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,new object[] { 1,"sdk-available",87 });
            Require(messages.Any(m=>m.Contains("stage=sdk-available mapper=87 value=1")),"First explicit SDK attempt lost discriminant after ordinary Barracks use");
            Console.WriteLine("PASS first-attempt budget:200 actual ordinary Barracks starts+committed placements do not activate/log/count; explicit SDK entry then records availability.");
        }
        Type startedType = sdk.GetType("ByzantineSdk.MapperStartedEventArgs",true);
        int seen = 0, seenMapper = 0, seenResult = 0;
        eventTarget = value => { seen++; seenMapper = (int)startedType.GetProperty("Mapper").GetValue(value); seenResult = (int)startedType.GetProperty("Result").GetValue(value); };
        IDisposable startedSubscription = Subscribe(api,"OnStarted",startedType);
        MethodInfo start = hooks.GetMethod("StartMapperHook",BindingFlags.Static|BindingFlags.NonPublic);
        foreach (int mapper in new[] { 87,272 }) foreach (int result in new[] { -1,0,87 }) {
            nativeCalls = seen = 0; nativeResult = result; messages.Clear();
            Require((int)start.Invoke(null,new object[] { mapper }) == result,"Native start result changed");
            Require(nativeCalls == 1 && seen == 1 && seenMapper == mapper && seenResult == result,"Native start/event forwarding changed");
            if (helper != null && mapper == 87) Require(messages.Any(m=>m.Contains("stage=hook-enter")) && messages.Any(m=>m.Contains("stage=native-result mapper=87 value="+result)) && messages.Any(m=>m.Contains("stage=event-raised")),"Exact start boundary stages missing");
            else Require(messages.Count == 0,"Foreign/baseline start logged");
        }
        nativeCalls = seen = 0; nativeThrow = true;
        ExpectNativeThrow(() => start.Invoke(null,new object[] { 87 }));
        Require(nativeCalls == 1 && seen == 0,"Native start exception incorrectly swallowed/raised an event"); nativeThrow = false;
        startedSubscription.Dispose();
        Console.WriteLine("PASS actual SDK StartMapperHook: six exact native results/events; native trampoline stubbed, installed R3 event delivery actual.");
        Type placementType = sdk.GetType("ByzantineSdk.MapperPlacementEventArgs",true);
        MethodInfo place = hooks.GetMethod("PlaceMapperHook",BindingFlags.Static|BindingFlags.NonPublic);
        int placementSeen = 0; bool claim = false; var phases = new List<int>(); var claims = new List<bool>();
        eventTarget = value => { placementSeen++; int phase = Convert.ToInt32(placementType.GetProperty("Phase").GetValue(value)); phases.Add(phase); if(phase == 0) placementType.GetProperty("SkipOriginal").SetValue(value,claim); claims.Add((bool)placementType.GetProperty("SkipOriginal").GetValue(value)); };
        IDisposable placementSubscription = Subscribe(api,"OnPlacement",placementType);
        foreach (int mapper in new[] { 87,272 }) foreach (bool claimed in new[] { false,true }) foreach (bool constructing in new[] { false,true }) foreach (int mouse in new[] { 0,1,3 }) {
            nativeCalls = placementSeen = 0; claim = claimed; phases.Clear(); claims.Clear(); messages.Clear();
            place.Invoke(null,new object[] { mapper,31,32,5,4,true,constructing,mouse });
            Require(nativeCalls == (claimed ? 0 : 1) && placementSeen == 2 && phases.SequenceEqual(new[] { 0,1 }) && claims.All(x=>x == claimed),"Actual placement pre/native/post forwarding changed");
            if (!claimed) Require(placed.SequenceEqual(new[] { mapper,31,32,5,4,1,constructing?1:0,mouse }),"Native placement arguments changed");
            if (helper != null && mapper == 87 && !constructing && mouse == 1) Require(messages.Any(m=>m.Contains("stage=placement-enter")) && messages.Any(m=>m.Contains("stage=placement-skiporiginal mapper=87 value="+(claimed?1:0))),"Committed placement stages missing");
            else Require(messages.Count == 0,"Preview/foreign/baseline placement logged");
        }
        claim = false; nativeCalls = placementSeen = 0; phases.Clear(); claims.Clear(); nativeThrow = true;
        ExpectNativeThrow(() => place.Invoke(null,new object[] { 87,31,32,5,4,true,false,1 }));
        Require(nativeCalls == 1 && placementSeen == 2 && phases.SequenceEqual(new[] { 0,1 }),"Native placement exception lost existing finally/Post"); nativeThrow = false;
        placementSubscription.Dispose();
        Console.WriteLine("PASS actual SDK PlaceMapperHook:48 argument/claim/preview/mouse cases preserve exact pre/native/post and SkipOriginal; native trampoline stubbed.");
        Console.WriteLine("PASS actual native-trampoline exception boundaries: start propagates without event; placement propagates after exactly one finally/Post.");
        Action<Exception> priorErrorHandler = ObservableSystem.GetUnhandledExceptionHandler();
        try {
            ObservableSystem.RegisterUnhandledExceptionHandler(e => { throw e; });
            eventTarget = value => { throw new InvalidOperationException("Injected observer failure"); };
            IDisposable badStart = Subscribe(api,"OnStarted",startedType); nativeCalls = 0; nativeResult = 87; messages.Clear();
            Require((int)start.Invoke(null,new object[] { 87 }) == 87 && nativeCalls == 1 && messages.Any(m=>m.Contains("Mapper start observer failed")),"Existing start observer-error handling changed"); badStart.Dispose();
            IDisposable badPlacement = Subscribe(api,"OnPlacement",placementType); nativeCalls = 0; messages.Clear();
            place.Invoke(null,new object[] { 87,31,32,5,4,true,false,1 });
            Require(nativeCalls == 1 && messages.Any(m=>m.Contains("Mapper placement observer failed")) && messages.Any(m=>m.Contains("Mapper placement completion observer failed")),"Existing placement observer-error/finally behavior changed"); badPlacement.Dispose();
        } finally { ObservableSystem.RegisterUnhandledExceptionHandler(priorErrorHandler); }
        Console.WriteLine("PASS actual R3 observer failure injection: native start result and placement forwarding preserved; original error catches/finally execute.");
        if(helper != null) {
            FieldInfo budget = helper.GetField("count",BindingFlags.Static|BindingFlags.NonPublic);
            MethodInfo emit = helper.GetMethod("Emit",BindingFlags.Static|BindingFlags.NonPublic), gate = helper.GetMethod("Gate",BindingFlags.Static|BindingFlags.NonPublic), identity = helper.GetMethod("Identity",BindingFlags.Static|BindingFlags.NonPublic);
            budget.SetValue(null,0); messages.Clear();
            for (int i=0;i<200;i++) emit.Invoke(null,new object[] { 9,"probe",87 });
            Require(messages.Count == 64,"64-record budget failed");
            Require(messages.Take(63).All(m=>m == "GARRISON_MAPPER schema=1 stage=probe mapper=87 value=9") && messages.Last() == "GARRISON_MAPPER schema=1 stage=budget-exhausted mapper=87 value=64","Schema/budget marker mismatch");
            budget.SetValue(null,0); messages.Clear();
            identity.Invoke(null,new object[] { 87 }); Require(messages.Count == 2 && messages[0].Contains("stage=game-mvid=") && messages[1].Contains("stage=sdk-mvid="),"Actual loaded metadata identities missing");
            logger.LogEvent -= capture; logger.LogEvent += (_, __) => { throw new InvalidOperationException("Injected logger failure"); };
            budget.SetValue(null,0);
            foreach (int value in new[] { 0,1,-1,87 }) Require((int)gate.Invoke(null,new object[] { value,"throw",87 }) == value,"Throwing diagnostic altered gate value");
            nativeCalls = 0; nativeResult = 87; Require((int)start.Invoke(null,new object[] { 87 }) == 87 && nativeCalls == 1,"Throwing diagnostic altered native start");
            sdk.GetType("ByzantineSdk.LogHelper",true).GetField("Source",BindingFlags.Static|BindingFlags.NonPublic).SetValue(null,null);
            Require((int)gate.Invoke(null,new object[] { 1,"missing",87 }) == 1,"Missing logger altered gate");
            Console.WriteLine("PASS actual helper:64/200 budget, actual game/SDK MVID metadata, missing/throwing logger containment and untouched gate/native result.");
        } else Console.WriteLine("RED actual baseline: behavior forwarding passes but no boundary diagnostics exist.");
        return 0;
    }
    private static void BindFakeDetour(Type hooks,string field,string callback)
    {
        FieldInfo member = hooks.GetField(field,BindingFlags.Static|BindingFlags.NonPublic);
        object fake = FormatterServices.GetUninitializedObject(member.FieldType);
        PropertyInfo trampoline = member.FieldType.GetProperty("Trampoline");
        trampoline.SetValue(fake,Delegate.CreateDelegate(trampoline.PropertyType,typeof(RuntimeProbe).GetMethod(callback,BindingFlags.Static|BindingFlags.NonPublic)));
        member.SetValue(null,fake);
    }
    private static IDisposable Subscribe(Type api,string name,Type args)
    {
        object hook = api.GetField(name).GetValue(null), observable = hook.GetType().GetProperty("Observable").GetValue(hook);
        MethodInfo subscribe = typeof(ObservableSubscribeExtensions).GetMethods(BindingFlags.Static|BindingFlags.Public).First(m=>m.Name=="Subscribe" && m.IsGenericMethodDefinition && m.GetParameters().Length==2 && m.GetParameters()[1].ParameterType.IsGenericType && m.GetParameters()[1].ParameterType.GetGenericTypeDefinition()==typeof(Action<>)).MakeGenericMethod(args);
        Delegate listener = Delegate.CreateDelegate(typeof(Action<>).MakeGenericType(args),typeof(RuntimeProbe).GetMethod(nameof(Relay),BindingFlags.Static|BindingFlags.NonPublic).MakeGenericMethod(args));
        return (IDisposable)subscribe.Invoke(null,new[] { observable,(object)listener });
    }
    private static void Relay<T>(T value) => eventTarget(value);
    private static int Start(int mapper) { nativeCalls++; if(nativeThrow) throw new InvalidOperationException("Injected native trampoline failure"); return nativeResult; }
    private static void Place(int mapper,int x,int y,int size,int player,bool game,bool constructing,int mouse) { nativeCalls++; placed=new[] {mapper,x,y,size,player,game?1:0,constructing?1:0,mouse}; if(nativeThrow) throw new InvalidOperationException("Injected native trampoline failure"); }
    private static void ExpectNativeThrow(Action action) { bool failed=false; try { action(); } catch(TargetInvocationException e) { failed=e.InnerException is InvalidOperationException && e.InnerException.Message == "Injected native trampoline failure"; } Require(failed,"Expected unchanged native exception missing"); }
    private static void Require(bool pass,string why) { if (!pass) throw new InvalidOperationException(why); }
}
