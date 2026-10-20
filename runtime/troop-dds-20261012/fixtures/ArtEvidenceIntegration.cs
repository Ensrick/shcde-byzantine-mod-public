using System.Collections;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Mono.Cecil;
using Mono.Cecil.Cil;
using UnityEngine;
using CMethodAttributes=Mono.Cecil.MethodAttributes;
using CTypeAttributes=Mono.Cecil.TypeAttributes;

// Runs the merged production helper and compiled transformed provider methods.
// Only a copied, explicitly NONDEPLOYABLE module gains one controlled clock type.
// Reflection below is an enumerated private diagnostic-state test boundary; it
// does not implement the provider operations, replace their bodies or touch SE.
internal sealed class ArtEvidenceIntegration
{
    private const BindingFlags Members=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
    internal static readonly HashSet<string> BoundaryTypes=new(StringComparer.Ordinal)
    {
        "UnityEngine.Component","UnityEngine.Behaviour","UnityEngine.MonoBehaviour",
        "BepInEx.BaseUnityPlugin","BepInEx.PluginInfo","BepInEx.BepInPlugin",
        "BepInEx.Bootstrap.Chainloader","BepInEx.Configuration.ConfigFile",
        "BepInEx.Configuration.ConfigDefinition","BepInEx.Configuration.ConfigEntryBase",
        "BepInEx.Configuration.ConfigEntry`1","BepInEx.Configuration.ConfigDescription",
        "BepInEx.Logging.ILogSource","BepInEx.Logging.ManualLogSource","BepInEx.Logging.Logger",
        "SHCDESE.API.LowLevel.CrusaderLibrary","SHCDESE.API.GameTimeManagerAPI",
        "SHCDESE.API.Components.Timer.GameTimeStamp","SHCDESE.API.Components.Timer.StrongholdFrameProvider"
    };
    private static readonly string[] ResetFields={
        "started","completed","failed","slow","emitted","suppressed","sampleStops",
        "unbound","identityFailures","tickUnknown","sinkFailures","recursiveDrops","clockFailures","configFailures",
        "recordDrops","textTruncations","detailFailures","pendingBindings","identityReads","preinitTicks","preinitOperations"
    };
    private readonly Assembly assembly;
    private readonly string provider,output;
    private readonly Type evidence;
    private readonly Type guard;
    private readonly bool guardBaselineRed;
    private readonly List<string> lines=new();
    private readonly List<object> observations=new();
    private readonly List<object> sections=new();
    private readonly List<bool> deferredPublications=new();
    private readonly List<bool> borderPublications=new();
    private readonly List<bool> iconPublications=new();
    private object trackedBorderBank;
    private BepInEx.BaseUnityPlugin actualOwner;
    private int borderExpectedSprites=32,iconExpectedSprites=1024;
    private bool sinkThrows,configThrows;
    private string mode="Trace";
    private long sinkAdvance;
    private static string ownerTypeName;
    private ArtEvidenceIntegration(Assembly value,string name,string directory,bool oldGuard)
    { assembly=value;provider=name;output=directory;guardBaselineRed=oldGuard;evidence=value.GetType("ByzantineTroopDds.ArtEvidence",true);guard=value.GetType("ByzantineTroopDds.ArtScopeGuard",true); }

    internal static void AddNondeployableClock(ModuleDefinition module)
    {
        if(module.Types.Any(type=>type.FullName=="NondeployableArtFixture.ControlledClock"))throw new InvalidDataException("Fixture type already present.");
        ownerTypeName=module.Types.FirstOrDefault(type=>type.BaseType?.FullName=="BepInEx.BaseUnityPlugin")?.FullName;
        TypeDefinition contract=module.Types.Single(type=>type.FullName=="ByzantineTroopDds.IArtClock");
        var type=new TypeDefinition("NondeployableArtFixture","ControlledClock",CTypeAttributes.Public|CTypeAttributes.Sealed|CTypeAttributes.Class,module.TypeSystem.Object);
        type.Interfaces.Add(new InterfaceImplementation(contract));module.Types.Add(type);
        var ctor=new MethodDefinition(".ctor",CMethodAttributes.Public|CMethodAttributes.HideBySig|CMethodAttributes.SpecialName|CMethodAttributes.RTSpecialName,module.TypeSystem.Void);
        type.Methods.Add(ctor);var il=ctor.Body.GetILProcessor();il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Call,module.ImportReference(typeof(object).GetConstructor(Type.EmptyTypes)));il.Emit(OpCodes.Ret);
        foreach(string property in new[]{"Timestamp","Frequency","Utc"})
        {
            MethodDefinition original=contract.Methods.Single(method=>method.Name=="get_"+property);
            var method=new MethodDefinition(original.Name,CMethodAttributes.Public|CMethodAttributes.Virtual|CMethodAttributes.Final|CMethodAttributes.NewSlot|CMethodAttributes.HideBySig|CMethodAttributes.SpecialName,original.ReturnType);
            method.Overrides.Add(original);type.Methods.Add(method);il=method.Body.GetILProcessor();
            il.Emit(OpCodes.Call,module.ImportReference(typeof(FixtureArtClock).GetProperty(property).GetMethod));il.Emit(OpCodes.Ret);
        }
    }
    internal static Dictionary<string,string> BodyInventory(ModuleDefinition module)
    {
        var result=new Dictionary<string,string>(StringComparer.Ordinal);
        void Visit(TypeDefinition type)
        {
            foreach(MethodDefinition method in type.Methods.Where(method=>method.HasBody))
            {
                string Operand(object value)=>value switch
                {
                    null=>"-",Instruction instruction=>"instruction:"+method.Body.Instructions.IndexOf(instruction),
                    Instruction[] targets=>"targets:"+string.Join(",",targets.Select(method.Body.Instructions.IndexOf)),
                    _=>value.ToString()
                };
                string Position(Instruction instruction)=>instruction==null?"end":method.Body.Instructions.IndexOf(instruction).ToString();
                string shape=method.Body.InitLocals+"|"+string.Join(";",method.Body.Variables.Select(variable=>variable.VariableType.FullName))+"\n"+
                    string.Join("\n",method.Body.Instructions.Select(instruction=>instruction.OpCode+"|"+Operand(instruction.Operand)))+"\n"+
                    string.Join("\n",method.Body.ExceptionHandlers.Select(handler=>handler.HandlerType+"|"+Position(handler.TryStart)+"|"+Position(handler.TryEnd)+"|"+Position(handler.HandlerStart)+"|"+Position(handler.HandlerEnd)+"|"+Position(handler.FilterStart)+"|"+handler.CatchType?.FullName));
                result.Add(method.FullName,Digest(Encoding.UTF8.GetBytes(shape)));
            }
            foreach(TypeDefinition nested in type.NestedTypes)Visit(nested);
        }
        foreach(TypeDefinition type in module.Types)Visit(type);return result;
    }

    internal static ArtEvidenceIntegration Start(Assembly assembly,string provider,string output,Action<bool,string> check,bool guardBaselineRed=false)
    {
        var audit=new ArtEvidenceIntegration(assembly,provider,output,guardBaselineRed);
        check(assembly.GetType("ByzantineTroopDds.ArtEvidence").GetMethod("SetChecksSession",Members)==null,"art-evidence/production_helper_contains_no_compiled_test_session_hook");
        audit.Reset();BepInEx.Logging.Logger.Sources.Clear();BepInEx.Bootstrap.Chainloader.PluginInfos.Clear();BepInEx.Logging.Logger.Created=0;
        if(!guardBaselineRed)audit.GuardBeforeBootstrap(check);
        SHCDESE.API.LowLevel.CrusaderLibrary.Instance.Loaded=true;
        if(provider=="ByzantineTeamHeraldry")
        {
            BepInEx.Logging.Logger.ObserveCreated=source=>source.Observe=audit.Sink;
            check(!(bool)audit.Invoke("Bootstrap",false),"art-evidence/library_actual_false_bootstrap_binds_identity_without_time_readiness");
        }
        else
        {
            if(ownerTypeName==null)throw new InvalidDataException("Actual owner type missing.");
            Type pluginType=assembly.GetType(ownerTypeName,true);
            var plugin=(BepInEx.BaseUnityPlugin)RuntimeHelpers.GetUninitializedObject(pluginType);
            audit.actualOwner=plugin;
            string guid="offline.actual."+provider;
            plugin.Config=new BepInEx.Configuration.ConfigFile();
            plugin.Info=new BepInEx.PluginInfo { Metadata=new BepInEx.BepInPlugin(guid,provider,"1.0.0"),Location=assembly.Location,Instance=null };
            BepInEx.Bootstrap.Chainloader.PluginInfos.Add(guid,plugin.Info);
            BepInEx.Logging.Logger.Sources.Add(new BepInEx.Logging.ManualLogSource(provider) { Observe=audit.Sink });
            check(!(bool)audit.Invoke("Bootstrap",false)&&audit.Stat("PendingBindings")==1&&audit.Stat("IdentityFailures")==0,
                "art-evidence/actual_registry_lookup_is_pending_before_AddComponent_assigns_Instance");
            check(!(bool)audit.Invoke("BootstrapOwner",plugin,false)&&audit.Flag("IdentityKnown")&&audit.Flag("Bound")&&plugin.Info.Instance==null,
                "art-evidence/actual_public_owner_Info_and_Config_bind_with_registered_Instance_null");
        }
        check(SHCDESE.API.GameTimeManagerAPI.InstanceReads==0&&SHCDESE.API.GameTimeManagerAPI.Constructions==0&&SHCDESE.API.GameTimeManagerAPI.Captures==0,
            "art-evidence/signalled_library_and_false_bootstrap_never_touch_creating_time_API");
        check(audit.lines.Any(line=>line.Contains("phase=preinit",StringComparison.Ordinal)&&line.Contains("tick=unknown",StringComparison.Ordinal)),
            "art-evidence/actual_managed_bootstrap_reports_unknown_preinit_tick");
        audit.SaveSection("actual-public-owner-preinit");
        audit.OwnerFaults(check);
        // Ready below means only the explicit controlled fixture tick, never real
        // subscriber completion. All provider Bootstrap callsites still pass false.
        audit.Session(false);return audit;
    }

    private object GuardInvoke(string name,params object[] args)=>guard.GetMethod(name,Members).Invoke(null,args);
    private long GuardCount(string name)=>(long)guard.GetProperty(name,Members).GetValue(null);
    private void GuardReset()
    {
        foreach(string name in new[]{"faults","unreported"})
        {
            FieldInfo field=guard.GetField(name,Members);
            if(field==null||field.FieldType!=typeof(long)||!field.IsStatic||field.IsPublic)throw new InvalidDataException("Unexpected private fixture guard scalar boundary: "+name);
            field.SetValue(null,0L);
        }
    }
    private long ThrowGuardStream(bool length)
    { using(var stream=new ThrowingDiagnosticStream(length))return (long)GuardInvoke("StreamBytes",stream); }
    private void GuardBeforeBootstrap(Action<bool,string> check)
    {
        foreach(string name in new[]{"GuardFaults","GuardUnreported"})
        {
            PropertyInfo property=guard.GetProperty(name,Members);
            check(property!=null&&property.PropertyType==typeof(long)&&property.CanRead&&!property.CanWrite&&property.GetMethod.IsPublic&&property.GetMethod.IsStatic,
                "art-evidence/actual_guard_"+name+"_is_readonly_public_static_Int64");
        }
        check(GuardCount("GuardFaults")==0&&GuardCount("GuardUnreported")==0&&!Flag("Bound"),"art-evidence/actual_guard_starts_with_zero_counters_and_unbound_helper");
        FixtureSnapshot before=FixtureUnity.Snapshot();
        check(ThrowGuardStream(true)==0&&GuardCount("GuardFaults")==1&&GuardCount("GuardUnreported")==1&&!Flag("Bound"),
            "art-evidence/actual_guard_before_bootstrap_counts_outer_stream_fault_as_unreported");
        GuardInvoke("Summary","guard-before-bootstrap");
        check(lines.Count==0&&GuardCount("GuardFaults")==1&&GuardCount("GuardUnreported")==1&&before==FixtureUnity.Snapshot()&&SHCDESE.API.GameTimeManagerAPI.InstanceReads==0&&SHCDESE.API.GameTimeManagerAPI.Constructions==0&&SHCDESE.API.GameTimeManagerAPI.Captures==0,
            "art-evidence/actual_guard_unusable_helper_emits_no_ready_claim_and_preserves_art_and_time");
        SaveSection("guard-before-bootstrap-unreported");
        GuardReset();Reset();
    }
    private void GuardControls(Action<bool,string> check)
    {
        if(guardBaselineRed)
        {
            Session(true);
            check(guard.GetProperty("GuardFaults",Members)==null&&guard.GetProperty("GuardUnreported",Members)==null,
                "art-evidence/historical_guard_has_no_outer_fault_counters");
            check(ThrowGuardStream(true)==0&&Count("diagnostic-guard-fault")==0&&Stat("Failed")==0,
                "art-evidence/historical_actual_StreamBytes_returns_zero_without_count_or_record");
            SaveSection("historical-guard-unaccounted-red");return;
        }
        foreach(bool length in new[]{true,false})
        {
            Session(true);GuardReset();FixtureSnapshot before=FixtureUnity.Snapshot();
            check(ThrowGuardStream(length)==0&&GuardCount("GuardFaults")==1&&GuardCount("GuardUnreported")==0&&Count("diagnostic-guard-fault","failed")==1,
                "art-evidence/actual_guard_accounts_and_reports_throwing_stream_"+(length?"Length":"Position"));
            check(Records().Single(row=>row["stage"]=="diagnostic-guard-fault")["asset"]=="stream-bytes"&&Stat("Started")==Stat("Completed")&&Stat("Failed")==1,
                "art-evidence/actual_guard_uses_direct_nonrecursive_fault_scope_and_unwinds_once");
            GuardInvoke("Summary","guard-accounted-fault");
            check(lines.Select(Parse).Last()["event"]=="art-summary"&&lines.Select(Parse).Last()["context"]=="guard-accounted-fault;guard_faults=1;guard_unreported=0"&&
                Count("diagnostic-guard-summary")==0&&Stat("Started")==1&&Stat("Completed")==1&&before==FixtureUnity.Snapshot(),
                "art-evidence/actual_guard_summary_reports_fault_totals_without_art_side_effects");
            SaveSection("guard-stream-"+(length?"length":"position")+"-accounted");
        }
        Session(true,"Summary");GuardReset();GuardInvoke("Summary","guard-zero-faults");
        check(GuardCount("GuardFaults")==0&&GuardCount("GuardUnreported")==0&&lines.Count==1&&lines.Select(Parse).Single()["event"]=="art-summary"&&
            lines.Select(Parse).Single()["context"]=="guard-zero-faults;guard_faults=0;guard_unreported=0"&&Count("diagnostic-guard-summary")==0&&Stat("Started")==0&&Stat("Completed")==0,
            "art-evidence/actual_guard_zero_summary_is_explicit_and_scalar");
        SaveSection("guard-zero-fault-summary");
    }

    private void OwnerFaults(Action<bool,string> check)
    {
        if(actualOwner!=null)
        {
            BepInEx.PluginInfo original=actualOwner.Info;
            foreach(string fault in new[]{"null-info","foreign-info-record","missing-own-logger","throwing-own-logger"})
            {
                Reset();BepInEx.Logging.Logger.Sources.Clear();actualOwner.Info=original;
                if(fault!="missing-own-logger")BepInEx.Logging.Logger.Sources.Add(new BepInEx.Logging.ManualLogSource(provider) { Observe=Sink });
                if(fault=="null-info")actualOwner.Info=null;
                if(fault=="foreign-info-record")actualOwner.Info=new BepInEx.PluginInfo { Metadata=original.Metadata,Location=original.Location,Instance=null };
                sinkThrows=fault=="throwing-own-logger";
                bool ready=(bool)Invoke("BootstrapOwner",actualOwner,false);
                if(fault=="throwing-own-logger")
                    check(!ready&&Flag("IdentityKnown")&&Flag("Bound")&&Stat("IdentityFailures")==0&&Stat("SinkFailures")==1,
                        "art-evidence/actual_public_owner_throwing_logger_is_counted_without_claiming_time_ready");
                else
                    check(!ready&&!Flag("IdentityKnown")&&!Flag("Bound")&&Stat("IdentityFailures")==1&&Stat("Unbound")>0,
                        "art-evidence/actual_public_owner_"+fault+"_refuses_identity_with_explicit_failure_and_unbound_counts");
                check(SHCDESE.API.GameTimeManagerAPI.InstanceReads==0&&SHCDESE.API.GameTimeManagerAPI.Constructions==0&&SHCDESE.API.GameTimeManagerAPI.Captures==0,
                    "art-evidence/actual_public_owner_"+fault+"_keeps_false_time_invariance");
                SaveSection("owner-fault-"+fault);
            }
            actualOwner.Info=original;
        }
        else
        {
            Reset();BepInEx.Logging.Logger.Sources.Clear();BepInEx.Logging.Logger.Sources.Add(new BepInEx.Logging.ManualLogSource(provider));
            check(!(bool)Invoke("Bootstrap",false)&&Stat("IdentityFailures")==1&&!Flag("Bound")&&Stat("Unbound")>0,
                "art-evidence/actual_library_duplicate_channel_refuses_identity_with_explicit_counts");
            SaveSection("library-duplicate-channel");
            Reset();BepInEx.Logging.Logger.Sources.Clear();BepInEx.Logging.Logger.ObserveCreated=source=>source.Observe=Sink;sinkThrows=true;
            check(!(bool)Invoke("Bootstrap",false)&&Flag("IdentityKnown")&&Flag("Bound")&&Stat("SinkFailures")==1,
                "art-evidence/actual_library_throwing_owned_logger_is_counted_without_claiming_time_ready");
            check(SHCDESE.API.GameTimeManagerAPI.InstanceReads==0&&SHCDESE.API.GameTimeManagerAPI.Constructions==0&&SHCDESE.API.GameTimeManagerAPI.Captures==0,
                "art-evidence/actual_library_logger_faults_keep_false_time_invariance");
            SaveSection("library-throwing-owned-logger");
        }
    }

    private void Reset()
    {
        foreach(string field in ResetFields)evidence.GetField(field,Members).SetValue(null,0L);
        foreach(string field in new[]{"session","ownerIdentity","current"})evidence.GetField(field,Members).SetValue(null,null);
        foreach(string field in new[]{"emitting","capturing"})evidence.GetField(field,Members).SetValue(null,false);
        FixtureArtClock.Reset();lines.Clear();observations.Clear();deferredPublications.Clear();borderPublications.Clear();iconPublications.Clear();trackedBorderBank=null;borderExpectedSprites=32;iconExpectedSprites=1024;sinkThrows=configThrows=false;sinkAdvance=0;mode="Trace";
    }
    private void Session(bool ready,string selected="Trace")
    {
        Reset();mode=selected;
        Type clock=assembly.GetType("NondeployableArtFixture.ControlledClock",true),sessionType=assembly.GetType("ByzantineTroopDds.ArtEvidenceSession",true);
        object session=sessionType.GetConstructors(Members).Single().Invoke(new object[]{"offline.actual."+provider,assembly.GetName().Version.ToString(),Digest(File.ReadAllBytes(assembly.Location)),provider=="ByzantineTeamHeraldry",true,
            (Action<string,bool>)Sink,Activator.CreateInstance(clock),(Func<string>)(()=>configThrows?throw new IOException("controlled config failure"):mode)});
        sessionType.GetField("Tick",Members).SetValue(session,ready?(Func<int>)(()=>73):null);
        sessionType.GetField("TickContextReady",Members).SetValue(session,ready);
        evidence.GetField("session",Members).SetValue(null,session);
    }
    private void Sink(string line,bool warning)
    {
        if(sinkThrows)throw new IOException("controlled diagnostic sink failure");
        lines.Add(line);observations.Add(new { line,warning,snapshot=FixtureUnity.Snapshot(),published=PublishedState() });
        Dictionary<string,string> row=Parse(line);
        if(row.GetValueOrDefault("stage")=="realization"&&row.GetValueOrDefault("result")=="ready")
        {
            Type deferred=assembly.GetType("ByzantineStartupArt.DeferredArt");
            if(deferred!=null)
            {
                IDictionary frames=(IDictionary)deferred.GetField("frames",Members).GetValue(null);
                object frame=frames.Values.Cast<object>().LastOrDefault(value=>(string)value.GetType().GetField("Name",Members).GetValue(value)==row["asset"]&&value.GetType().GetField("Sprite",Members).GetValue(value)!=null);
                bool published=false;
                if(frame!=null)
                {
                    object page=frame.GetType().GetField("Page",Members).GetValue(frame);
                    published=(bool)page.GetType().GetField("Ready",Members).GetValue(page)&&
                        page.GetType().GetField("Colour",Members).GetValue(page)!=null&&page.GetType().GetField("Mask",Members).GetValue(page)!=null&&
                        ((Array)page.GetType().GetField("Materials",Members).GetValue(page))?.Length==7;
                }
                deferredPublications.Add(published);
            }
        }
        if(row.GetValueOrDefault("stage")=="bank-realization"&&row.GetValueOrDefault("result")=="ok"&&trackedBorderBank!=null)
        {
            IDictionary cache=(IDictionary)trackedBorderBank.GetType().GetField("cache",Members).GetValue(trackedBorderBank);
            object loaded=cache["idle"];
            borderPublications.Add(loaded!=null&&((Sprite[][])loaded.GetType().GetField("Sprites",Members).GetValue(loaded)).Sum(layer=>layer.Count(sprite=>sprite!=null))==borderExpectedSprites&&
                ((Material[][][])loaded.GetType().GetField("Materials",Members).GetValue(loaded)).SelectMany(layer=>layer).All(page=>page.Length==7&&page.All(material=>material!=null)));
        }
        if(provider=="ByzantineIconBearerController"&&row.GetValueOrDefault("stage")=="bank-realization"&&row.GetValueOrDefault("result")=="ok")
            iconPublications.Add(FixtureUnity.Snapshot()==new FixtureSnapshot(2,7,iconExpectedSprites,2,0,iconExpectedSprites+9));
        FixtureArtClock.Now+=sinkAdvance;
    }
    private object PublishedState()
    {
        Type deferred=assembly.GetType("ByzantineStartupArt.DeferredArt");
        if(deferred==null)return null;
        IDictionary frames=(IDictionary)deferred.GetField("frames",Members).GetValue(null);
        return frames.Values.Cast<object>().Select(frame=>
        {
            object page=frame.GetType().GetField("Page",Members).GetValue(frame);
            return new { ready=(bool)page.GetType().GetField("Ready",Members).GetValue(page),
                sprite=frame.GetType().GetField("Sprite",Members).GetValue(frame)!=null,
                colour=page.GetType().GetField("Colour",Members).GetValue(page)!=null,
                mask=page.GetType().GetField("Mask",Members).GetValue(page)!=null,
                materials=((Array)page.GetType().GetField("Materials",Members).GetValue(page))?.Length??0 };
        }).ToArray();
    }
    private object Invoke(string name,params object[] args)=>evidence.GetMethod(name,Members).Invoke(null,args);
    private object Stats()=>Invoke("GetStatistics");
    private long Stat(string name) { object value=Stats();return (long)value.GetType().GetField(name).GetValue(value); }
    private bool Flag(string name) { object value=Stats();return (bool)value.GetType().GetField(name).GetValue(value); }
    private static Dictionary<string,string> Parse(string line)
    {
        var result=new Dictionary<string,string>(StringComparer.Ordinal);
        foreach(Match token in Regex.Matches(line,"(?<key>[A-Za-z_][A-Za-z_0-9]*)=(?<value>\"(?:\\\\.|[^\"\\\\])*\"|[^ ]+)"))
        {
            string value=token.Groups["value"].Value;
            result.Add(token.Groups["key"].Value,value.StartsWith('"')?JsonSerializer.Deserialize<string>(value):value);
        }
        return result;
    }
    private Dictionary<string,string>[] Records()=>lines.Select(Parse).Where(row=>row.ContainsKey("stage")).ToArray();
    private int Count(string stage,string result=null)=>Records().Count(row=>row["stage"]==stage&&(result==null||row["result"]==result));
    private void SaveSection(string name)
    {
        string stem=Path.Combine(output,"art-evidence-"+name);
        File.WriteAllLines(stem+".log",lines,new UTF8Encoding(false));
        File.WriteAllText(stem+".observations.json",JsonSerializer.Serialize(observations,new JsonSerializerOptions{WriteIndented=true})+"\n");
        object stats=Stats();var fields=stats.GetType().GetFields().ToDictionary(field=>field.Name,field=>field.GetValue(stats));
        object guardCounters=guard.GetProperty("GuardFaults",Members)==null?null:new { faults=GuardCount("GuardFaults"),unreported=GuardCount("GuardUnreported") };
        sections.Add(new { name,log=Path.GetFileName(stem+".log"),sha256=Digest(File.ReadAllBytes(stem+".log")),records=lines.Count,statistics=fields,guardCounters });
    }

    internal void Finish(Action<bool,string> check)
    {
        try
        {
            var rows=Records();
            string[] required=provider switch
            {
                "ByzantinePreview" or "ByzantineUnits"=>new[]{"metadata","header-read","read","hash","upload","upload_call","keep","context","capture","material-create","sprite-create","realization"},
                "ByzantineBorderRiderActions"=>new[]{"read","hash","upload","upload_call","keep","material-create","sprite-create","bank-realization"},
                "ByzantineIconBearerController"=>new[]{"read","hash","upload","upload_call","keep","capture","material-create","sprite-create","bank-realization"},
                _=>new[]{"read","hash","upload","upload_call","capture","companion-texture","companion-sprite","sprite-create","material-create","texture-pair","standing-realization"}
            };
            foreach(string stage in required)check(Count(stage)>0,"art-evidence/actual_transformed_entry_emits_"+stage);
            check(rows.Length>16&&rows.Skip(16).Any(row=>row["result"]=="failed"),"art-evidence/actual_fault_records_remain_visible_beyond_original_sixteen_notice_cap");
            check(rows.All(row=>row["phase"]=="preinit"&&row["tick"]=="unknown"),"art-evidence/provider_false_bootstrap_never_fabricates_ready_time");
            check(Stat("Started")==Stat("Completed")&&Stat("RecordDrops")==0&&Stat("SinkFailures")==0,
                "art-evidence/actual_provider_scope_nesting_unwinds_without_uncompleted_or_dropped_records");
            if(provider=="ByzantineUnits"||provider=="ByzantinePreview")
                check(deferredPublications.Count>0&&deferredPublications.All(value=>value),"art-evidence/actual_realization_records_observe_published_Ready_sprite_colour_mask_and_seven_materials");
            check(rows.Where(row=>row["stage"]=="read"||row["stage"]=="hash"||row["stage"]=="header-read")
                .Any(row=>row["result"]=="ok"&&long.Parse(row["bytes"])>0),"art-evidence/actual_read_or_hash_scope_reports_logical_consumed_bytes");
            SaveSection("actual-entries-preinit");
            if(provider=="ByzantineUnits"||provider=="ByzantinePreview")Deferred(check);
            else if(provider=="ByzantineBorderRiderActions")Border(check);
            else if(provider=="ByzantineIconBearerController")Icon(check);
            else Heraldry(check);
            check(SHCDESE.API.GameTimeManagerAPI.InstanceReads==0&&SHCDESE.API.GameTimeManagerAPI.Constructions==0&&SHCDESE.API.GameTimeManagerAPI.Captures==0,
                "art-evidence/all_actual_provider_runs_preserve_zero_creating_time_API_accesses");
            GuardControls(check);
            File.WriteAllText(Path.Combine(output,"art-evidence-report.json"),JsonSerializer.Serialize(new { schema="troop_dds_actual_art_evidence_fixture/1",passed=true,provider,sections,guardBaselineRed,
                fixtureSha256=Digest(File.ReadAllBytes(assembly.Location)),sourceOwnerType=ownerTypeName,privateScalarResetFields=ResetFields,
                boundary="Actual transformed provider and merged production helper method bodies, with appended NONDEPLOYABLE clock implementation and explicit controlled session/state injection. Managed public owner bootstrap executes; Awake/native replay and production readiness success do not. Controlled ready tick is not SE initialization evidence." },new JsonSerializerOptions{WriteIndented=true})+"\n");
        }
        catch
        {
            SaveSection("failed-current-section");throw;
        }
    }

    private void Deferred(Action<bool,string> check)
    {
        CentralPublicationTelemetry(check);
        Type loader=assembly.GetType(provider+(provider=="ByzantineUnits"?".UnitArtLoader":".PreviewArtLoader"),true),helper=assembly.GetType("ByzantineStartupArt.DeferredArt",true),frameType=assembly.GetType(provider+".FrameArt",true);
        string root=Path.Combine(output,"units","diagnostic-deferred");FixtureHost.WriteAtlas(root);
        object New()=>FixtureHost.Load(assembly,loader,root,provider);
        object First(object art)=>((Array)FixtureHost.Get(art,"Normal")).GetValue(0);
        void Release(object art)=>FixtureHost.Release(assembly,art,helper,frameType,provider);
        Dictionary<string,long> DdsCounters()
        {
            object counters=assembly.GetType("ByzantineTroopDds.DdsTexture",true)
                .GetMethod("GetStatistics",Members).Invoke(null,null);
            return new[]{"FileReads","FileBytes","HashAttempts"}.ToDictionary(name=>name,
                name=>(long)counters.GetType().GetField(name,Members).GetValue(counters));
        }
        Dictionary<string,long> ddsBeforeMetadata=(provider=="ByzantineUnits"||provider=="ByzantinePreview")?DdsCounters():null;
        Dictionary<string,long> ddsAfterMetadata=null,ddsAfterDemand=null;
        Session(true);FixtureUnity.Reset();object art=New();
        check(FixtureUnity.Snapshot()==new FixtureSnapshot(0,0,0,0,0,0)&&Count("metadata")>0&&Count("realization")==0,
            "art-evidence/metadata_records_precede_first_request_and_allocate_no_art");
        if(provider=="ByzantineUnits"||provider=="ByzantinePreview")
        {
            ddsAfterMetadata=DdsCounters();
            var hashes=Records().Where(row=>row["stage"]=="hash").ToArray();
            var headers=Records().Where(row=>row["stage"]=="header-read"&&row["result"]=="ok").ToArray();
            long hashBytes=hashes.Sum(row=>long.Parse(row["bytes"],System.Globalization.CultureInfo.InvariantCulture));
            Console.WriteLine("PERF01 "+(provider=="ByzantineUnits"?"units":"preview")+" metadata hash_calls="+hashes.Length+" hash_bytes="+hashBytes+
                " header_calls="+headers.Length);
            check(hashes.Length==0&&hashBytes==0,"perf01/"+(provider=="ByzantineUnits"?"units":"preview")+"_metadata_reads_zero_full_payload_hashes");
            check(headers.Length==4&&headers.All(row=>row["bytes"]=="128"||row["bytes"]=="148"),
                "perf01/"+(provider=="ByzantineUnits"?"units":"preview")+"_metadata_retains_four_bounded_colour_mask_headers");
            check(ddsAfterMetadata.All(pair=>pair.Value==ddsBeforeMetadata[pair.Key]),
                "perf01/"+(provider=="ByzantineUnits"?"units":"preview")+"_metadata_never_calls_ReadVerified");
        }
        object first=First(art);FixtureHost.Get(first,"Sprite");
        check(Count("realization","ready")==1&&FixtureUnity.Snapshot()==new FixtureSnapshot(2,7,1,2,0,10),
            "art-evidence/fresh_actual_page_completion_follows_full_publication");
        if(provider=="ByzantineUnits"||provider=="ByzantinePreview")
        {
            ddsAfterDemand=DdsCounters();
            long bytes=new FileInfo(Path.Combine(root,"page0.dds")).Length+
                       new FileInfo(Path.Combine(root,"page0_m.dds")).Length;
            check(ddsAfterDemand["FileReads"]-ddsAfterMetadata["FileReads"]==2&&
                  ddsAfterDemand["HashAttempts"]-ddsAfterMetadata["HashAttempts"]==2&&
                  ddsAfterDemand["FileBytes"]-ddsAfterMetadata["FileBytes"]==bytes,
                  "perf01/"+(provider=="ByzantineUnits"?"units":"preview")+"_first_demand_ReadVerified_reads_and_hashes_each_pair_member_once");
        }
        int realizations=Count("realization"),sprites=Count("sprite-create"),records=Records().Length;
        FixtureSnapshot before=FixtureUnity.Snapshot();FixtureHost.Get(first,"Sprite");FixtureHost.Get(first,"ChopMaterials");
        check(before==FixtureUnity.Snapshot()&&Count("realization")==realizations&&Records().Length==records,
            "art-evidence/live_cached_frame_emits_no_new_realization_or_phase");
        FixtureHost.Get(((Array)FixtureHost.Get(art,"Alternate")).GetValue(0),"Sprite");
        check(FixtureUnity.Snapshot().Textures==2&&FixtureUnity.Snapshot().Sprites==2&&Count("sprite-create")>sprites&&Count("realization")==realizations+1,
            "art-evidence/new_frame_on_cached_page_times_actual_sprite_without_reupload");
        if(provider=="ByzantineUnits"||provider=="ByzantinePreview")
            check(DdsCounters().All(pair=>pair.Value==ddsAfterDemand[pair.Key]),
                "perf01/"+(provider=="ByzantineUnits"?"units":"preview")+"_cached_sibling_never_rereads_or_rehashes_payloads");
        Release(art);SaveSection("deferred-publication-cache");
        if(provider=="ByzantinePreview")
        {
            foreach(bool mask in new[]{false,true})
            {
                Session(true);FixtureUnity.Reset();FixtureHost.WriteAtlas(root);
                string path=Path.Combine(root,mask?"page0_m.dds":"page0.dds");
                byte[] changed=File.ReadAllBytes(path);changed[^1]^=1;File.WriteAllBytes(path,changed);
                // A forged mutable manifest must never replace the frozen identity.
                string manifestPath=Path.Combine(root,"manifest.json");
                var mutable=System.Text.Json.Nodes.JsonNode.Parse(File.ReadAllText(manifestPath)).AsObject();
                mutable["pages"].AsArray()[0][mask?"maskSha256":"sha256"]=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(changed));
                File.WriteAllText(manifestPath,mutable.ToJsonString());
                art=New();first=First(art);
                check(FixtureUnity.Snapshot().Live==0,"perf01/preview_before_metadata_payload_mutation_is_deferred_"+mask);
                Exception error=Error(()=>FixtureHost.Get(first,"Sprite"));
                check(error!=null&&FixtureUnity.Snapshot().Live==0,"perf01/preview_first_demand_refuses_preexisting_payload_mutation_"+mask);
                check(ReferenceEquals(error,Error(()=>FixtureHost.Get(first,"Sprite"))),"perf01/preview_preexisting_corruption_is_sticky_"+mask);
                Release(art);FixtureHost.WriteAtlas(root);
                foreach(string fault in new[]{"header","length"})
                {
                    Session(true);FixtureUnity.Reset();changed=File.ReadAllBytes(path);
                    if(fault=="header")changed[0]^=1;else Array.Resize(ref changed,changed.Length-1);
                    File.WriteAllBytes(path,changed);
                    check(Error(()=>New())!=null&&FixtureUnity.Snapshot().Live==0,"perf01/preview_metadata_refuses_"+fault+"_"+mask);
                    FixtureHost.WriteAtlas(root);
                }
            }
        }
        foreach(string fault in new[]{"keep","capture","material","sprite","read","hash"})
        {
            Session(true);FixtureUnity.Reset();FixtureHost.WriteAtlas(root);art=New();first=First(art);
            if(fault=="keep")FixtureUnity.FailKeepOrdinal=1;
            if(fault=="capture")FixtureUnity.FailCaptureOrdinal=2;
            if(fault=="material")FixtureUnity.FailMaterialLevel=3;
            if(fault=="sprite")FixtureUnity.FailSprite=true;
            if(fault=="read")File.Move(Path.Combine(root,"page0_m.dds"),Path.Combine(root,"missing.dds"),true);
            if(fault=="hash") { byte[] bytes=File.ReadAllBytes(Path.Combine(root,"page0.dds"));bytes[^1]^=1;File.WriteAllBytes(Path.Combine(root,"page0.dds"),bytes); }
            Exception error=Error(()=>FixtureHost.Get(first,"Sprite"));int phases=Records().Length;before=FixtureUnity.Snapshot();
            check(error!=null&&before.Live==0&&Count("realization","failed")==1&&Stat("Started")==Stat("Completed"),"art-evidence/fault_cleanup_and_scope_unwind_"+fault);
            check(ReferenceEquals(error,Error(()=>FixtureHost.Get(first,"Sprite")))&&before==FixtureUnity.Snapshot()&&phases==Records().Length,
                "art-evidence/original_exception_and_terminal_no_retry_preserved_"+fault);
            Release(art);SaveSection("deferred-fault-"+fault);
        }
        if(provider=="ByzantineUnits"||provider=="ByzantinePreview")
        {
            foreach(string fault in provider=="ByzantineUnits"?new[]{"same-length-restored-mtime","wrong-manifest-sha"}:new[]{"same-length-restored-mtime"})
            {
                Session(true);FixtureUnity.Reset();FixtureHost.WriteAtlas(root);
                string colour=Path.Combine(root,"page0.dds");
                if(fault=="wrong-manifest-sha")
                {
                    string path=Path.Combine(root,"manifest.json");
                    var manifest=System.Text.Json.Nodes.JsonNode.Parse(File.ReadAllText(path)).AsObject();
                    var page=manifest["pages"].AsArray()[0];
                    string expected=page["sha256"].GetValue<string>();
                    page["sha256"]=(expected[0]=='0'?"1":"0")+expected.Substring(1);
                    File.WriteAllText(path,manifest.ToJsonString());
                }
                art=New();first=First(art);
                Dictionary<string,long> countsBefore=DdsCounters();
                if(fault=="same-length-restored-mtime")
                {
                    DateTime stamp=File.GetLastWriteTimeUtc(colour);byte[] bytes=File.ReadAllBytes(colour);
                    long length=bytes.LongLength;bytes[^1]^=1;File.WriteAllBytes(colour,bytes);
                    File.SetLastWriteTimeUtc(colour,stamp);
                    check(new FileInfo(colour).Length==length&&File.GetLastWriteTimeUtc(colour)==stamp,
                        "perf01/controlled_payload_mutation_preserves_length_and_restores_mtime");
                }
                Exception error=Error(()=>FixtureHost.Get(first,"Sprite"));
                check(error is InvalidDataException&&FixtureUnity.Snapshot()==new FixtureSnapshot(0,0,0,0,0,0),
                    "perf01/first_demand_refuses_before_Unity_"+fault);
                Dictionary<string,long> countsAfter=DdsCounters();
                check(countsAfter["FileReads"]-countsBefore["FileReads"]==1&&
                      countsAfter["HashAttempts"]-countsBefore["HashAttempts"]==1,
                    "perf01/full_colour_verification_actually_runs_"+fault);
                int phases=Records().Length;
                check(ReferenceEquals(error,Error(()=>FixtureHost.Get(first,"Sprite")))&&
                      ReferenceEquals(error,Error(()=>FixtureHost.Get(first,"ChopMaterials")))&&
                      phases==Records().Length&&DdsCounters().All(pair=>pair.Value==countsAfter[pair.Key]),
                    "perf01/terminal_integrity_failure_never_retries_"+fault);
                Release(art);SaveSection("perf01-units-"+fault);
            }
        }
        FixtureHost.WriteAtlas(root);
        RunMany(()=>{art=New();FixtureHost.Get(First(art),"Sprite");Release(art);},check,"deferred");
        RunDiagnosticFaults(()=>{art=New();FixtureHost.Get(First(art),"Sprite");return art;},value=>Release(value),check,new FixtureSnapshot(2,7,1,2,0,10));
    }

    // Actual owning loader/getter calls with the existing controlled ArtEvidence sink.
    // Record all three missing signals before the aggregate assertion so baseline
    // RED cannot hide the second or third regression by stopping at the first.
    private void CentralPublicationTelemetry(Action<bool,string> check)
    {
        Type loader=assembly.GetType(provider+(provider=="ByzantineUnits"?".UnitArtLoader":".PreviewArtLoader"),true),
            helper=assembly.GetType("ByzantineStartupArt.DeferredArt",true),frameType=assembly.GetType(provider+".FrameArt",true);
        string root=Path.Combine(output,"units","diagnostic-deferred");
        object New()=>FixtureHost.Load(assembly,loader,root,provider);
        object First(object value)=>((Array)FixtureHost.Get(value,"Normal")).GetValue(0);
        void Release(object value)=>FixtureHost.Release(assembly,value,helper,frameType,provider);
        Session(true);FixtureUnity.Reset();FixtureHost.WriteAtlas(root);object art=New();
        var metadata=lines.Select(Parse).Where(row=>row.GetValueOrDefault("event")=="art-summary"&&
            row.GetValueOrDefault("context")=="metadata-published;guard_faults=0;guard_unreported=0").ToArray();
        bool metadataSignal=metadata.Length==1&&metadata[0]["started"]==metadata[0]["completed"]&&
            Stat("Started")==Stat("Completed")&&evidence.GetField("current",Members).GetValue(null)==null&&
            FixtureUnity.Snapshot()==new FixtureSnapshot(0,0,0,0,0,0);
        FixtureHost.Get(First(art),"Sprite");
        string pageLabel=provider+"_Fixture_body_fixture_page0";
        var ready=lines.Select(Parse).Where(row=>row.GetValueOrDefault("event")=="art-summary"&&
            row.GetValueOrDefault("context")=="page-published/"+pageLabel+"/"+root+";guard_faults=0;guard_unreported=0").ToArray();
        bool readySignal=ready.Length==1&&ready[0]["started"]==ready[0]["completed"]&&
            Stat("Started")==Stat("Completed")&&evidence.GetField("current",Members).GetValue(null)==null&&
            deferredPublications.Count==1&&deferredPublications[0]&&FixtureUnity.Snapshot()==new FixtureSnapshot(2,7,1,2,0,10);
        Release(art);SaveSection("central-publication-success");
        Session(true);FixtureUnity.Reset();FixtureHost.WriteAtlas(root);art=New();object first=First(art);
        File.Move(Path.Combine(root,"page0_m.dds"),Path.Combine(root,"missing.dds"),true);
        Exception original=Error(()=>FixtureHost.Get(first,"Sprite"));int records=Records().Length;
        var failure=Records().Where(row=>row["stage"]=="failure-notice/mask").ToArray();
        bool failureSignal=failure.Length==1&&failure[0]["result"]=="failed"&&failure[0]["asset"]==pageLabel&&
            original is FileNotFoundException&&failure[0]["reason"]==original.GetType().Name+": "+original.Message&&
            Stat("Started")==Stat("Completed")&&evidence.GetField("current",Members).GetValue(null)==null&&FixtureUnity.Snapshot().Live==0&&
            ReferenceEquals(original,Error(()=>FixtureHost.Get(first,"Sprite")))&&Records().Length==records;
        Release(art);SaveSection("central-publication-failure");FixtureHost.WriteAtlas(root);
        var controls=new[]{new {name="metadata-published",passed=metadataSignal},new {name="page-published",passed=readySignal},new {name="failure-notice/mask",passed=failureSignal}};
        File.WriteAllText(Path.Combine(output,"central-publication-controls.json"),JsonSerializer.Serialize(new {
            schema="owning_actual_central_publication_controls/1",provider,controls,metadata,ready,failure,
            finalSnapshot=FixtureUnity.Snapshot(),originalException=original?.GetType().FullName,
            originalExceptionMessage=original?.Message,scopeClosed=evidence.GetField("current",Members).GetValue(null)==null,
            started=Stat("Started"),completed=Stat("Completed")},new JsonSerializerOptions{WriteIndented=true})+"\n");
        check(controls.All(control=>control.passed),"telemetry/actual_metadata_page_and_failure_records_preserve_publication_closed_scopes_and_original_failure");
    }

    private void Border(Action<bool,string> check)
    {
        string root=Path.Combine(output,"border-art");
        // Ancillary fault tests deliberately changed one tiny file. Restore it
        // and its real inventory before reusing the existing complete fixture.
        File.WriteAllBytes(Path.Combine(root,"idle","lower","page0_m.dds"),FixtureHost.Dds(16,16,8,true));
        File.WriteAllLines(Path.Combine(root,"sha256.tsv"),Directory.EnumerateFiles(root,"*",SearchOption.AllDirectories).Where(path=>Path.GetFileName(path)!="sha256.tsv").Select(path=>Digest(File.ReadAllBytes(path))+"\t"+Path.GetRelativePath(root,path)));
        Type type=assembly.GetType("ByzantineBorderRiderActions.ArtBank",true);
        object bank=null;
        object New()=>type.GetConstructor(Members,null,new[]{typeof(string)},null).Invoke(new object[]{root});
        object Load() { trackedBorderBank=bank;return type.GetMethod("Get",Members).Invoke(bank,new object[]{"idle"}); }
        void Dispose(object value)=>type.GetMethod("Dispose",Members).Invoke(value,null);
        Session(true);FixtureUnity.Reset();bank=New();object loaded=Load();
        IDictionary cache=(IDictionary)type.GetField("cache",Members).GetValue(bank);
        check(ReferenceEquals(cache["idle"],loaded)&&Count("bank-realization","ok")==1&&borderPublications.SequenceEqual(new[]{true}),"art-evidence/border_realization_record_observes_actual_cache_publication_and_complete_layers");
        int records=Records().Length;FixtureSnapshot before=FixtureUnity.Snapshot();
        check(ReferenceEquals(loaded,Load())&&before==FixtureUnity.Snapshot()&&Records().Length==records,"art-evidence/border_bank_hit_emits_no_false_realization");
        Dispose(bank);SaveSection("border-publication-cache");
        string catalogPath=Path.Combine(root,"catalog.tsv"),catalog=File.ReadAllText(catalogPath);
        string[] tables=new[]{"lower","upper"}.Select(layer=>Path.Combine(root,"idle",layer,"frames.tsv")).ToArray();
        string[] originalTables=tables.Select(File.ReadAllText).ToArray();
        File.WriteAllText(catalogPath,catalog.Replace("idle\t2\t","idle\t77\t",StringComparison.Ordinal));
        foreach(string table in tables)File.WriteAllText(table,Table(77*8));
        Inventory();Session(true);FixtureUnity.Reset();borderExpectedSprites=1232;bank=New();Load();
        check(FixtureUnity.Snapshot()==new FixtureSnapshot(4,14,1232,4,0,1250)&&borderPublications.SequenceEqual(new[]{true})&&Stat("RecordDrops")==0&&Stat("Started")==Stat("Completed"),
            "art-evidence/border_largest_77_frame_eight_facing_two_layer_bank_fits_pending_scalar_bound");
        Dispose(bank);SaveSection("border-largest-bank");
        File.WriteAllText(catalogPath,catalog);for(int i=0;i<tables.Length;i++)File.WriteAllText(tables[i],originalTables[i]);Inventory();
        RunMany(()=>{bank=New();Load();Dispose(bank);},check,"border");
        RunDiagnosticFaults(()=>{bank=New();Load();return bank;},Dispose,check,new FixtureSnapshot(4,14,32,4,0,50));
        void Inventory()=>File.WriteAllLines(Path.Combine(root,"sha256.tsv"),Directory.EnumerateFiles(root,"*",SearchOption.AllDirectories).Where(path=>Path.GetFileName(path)!="sha256.tsv").Select(path=>Digest(File.ReadAllBytes(path))+"\t"+Path.GetRelativePath(root,path)));
    }

    private void Icon(Action<bool,string> check)
    {
        string root=Path.Combine(output,"icon-art");File.WriteAllBytes(Path.Combine(root,"page0.dds"),FixtureHost.Dds(16,16,7,false));File.WriteAllBytes(Path.Combine(root,"page0_m.dds"),FixtureHost.Dds(16,16,8,true));
        File.WriteAllText(Path.Combine(root,"manifest.json"),JsonSerializer.Serialize(new { unit="IconBearerAttacks",framesSha256=Digest(File.ReadAllBytes(Path.Combine(root,"frames.tsv"))),pages=new[]{new{name="page0.dds",mask="page0_m.dds",width=16,height=16,sha256=Digest(File.ReadAllBytes(Path.Combine(root,"page0.dds"))),maskSha256=Digest(File.ReadAllBytes(Path.Combine(root,"page0_m.dds")))}} }));
        Type type=assembly.GetType("ByzantineIconBearer.AttackArt",true);
        object New()=>type.GetConstructors(Members).Single().Invoke(new object[]{root,"IconBearerAttacks",1024});
        void Dispose(object value)=>type.GetMethod("Dispose",Members).Invoke(value,null);
        Session(true);FixtureUnity.Reset();object art=New();
        check(Count("bank-realization","ok")==1&&iconPublications.SequenceEqual(new[]{true})&&FixtureUnity.Snapshot()==new FixtureSnapshot(2,7,1024,2,0,1033)&&Stat("RecordDrops")==0,
            "art-evidence/icon_whole_1024_frame_bank_completes_without_scalar_pending_overflow");
        Dispose(art);SaveSection("icon-full-bank");
        string framePath=Path.Combine(root,"frames.tsv"),manifestPath=Path.Combine(root,"manifest.json");
        string frameTable=File.ReadAllText(framePath),manifest=File.ReadAllText(manifestPath);
        Session(true);FixtureUnity.Reset();iconExpectedSprites=1088;
        File.WriteAllText(framePath,Table(1088));
        File.WriteAllText(manifestPath,manifest.Replace(Digest(Encoding.UTF8.GetBytes(frameTable)),Digest(File.ReadAllBytes(framePath)),StringComparison.Ordinal).Replace("IconBearerAttacks","IconBearerVictory",StringComparison.Ordinal));
        object largest=type.GetConstructors(Members).Single().Invoke(new object[]{root,"IconBearerVictory",1088});
        check(FixtureUnity.Snapshot()==new FixtureSnapshot(2,7,1088,2,0,1097)&&iconPublications.SequenceEqual(new[]{true})&&Stat("RecordDrops")==0&&Stat("Started")==Stat("Completed"),
            "art-evidence/icon_largest_1088_sprite_bank_fits_pending_scalar_bound");
        Dispose(largest);SaveSection("icon-largest-bank");File.WriteAllText(framePath,frameTable);File.WriteAllText(manifestPath,manifest);
        Session(true);FixtureUnity.Reset();
        File.WriteAllText(framePath,frameTable[..frameTable.LastIndexOf("1023\t",StringComparison.Ordinal)]);
        File.WriteAllText(manifestPath,manifest.Replace(Digest(Encoding.UTF8.GetBytes(frameTable)),Digest(File.ReadAllBytes(framePath)),StringComparison.Ordinal));
        Exception finalValidation=Error(()=>New());
        check(finalValidation!=null&&FixtureUnity.Snapshot().Live==0&&Count("bank-realization","ok")==0&&Count("bank-realization","failed")==1,
            "art-evidence/icon_final_bank_validation_failure_has_no_premature_ready_and_preserves_Dispose");
        File.WriteAllText(framePath,frameTable);File.WriteAllText(manifestPath,manifest);SaveSection("icon-final-validation-fault");
        RunMany(()=>{art=New();Dispose(art);},check,"icon");
        RunDiagnosticFaults(New,Dispose,check,new FixtureSnapshot(2,7,1024,2,0,1033));
    }

    private void Heraldry(Action<bool,string> check)
    {
        // Existing actual normal/yellow, standing assignment, contextual registry
        // and terminal-fault cases above remain the rendering behavior proof.
        // Fresh companion operations below use distinct original texture objects.
        Type artwork=assembly.GetType("ByzantineTeamHeraldry.SpriteArtwork",true);
        byte[] bytes=FixtureHost.Dds(16,16,3,false);string pair=Digest(bytes)+"\tyellow.dds\t"+Digest(File.ReadAllBytes(Path.Combine(output,"yellow.dds")))+"\t16\t16\n";
        File.WriteAllText(Path.Combine(output,"pairs.tsv"),pair);artwork.GetField("pairs",Members).SetValue(null,null);
        object New()
        {
            Texture2D texture=SHCDESE.Extensions.TextureExtensions.LoadDds(bytes);texture.name="fixture";
            artwork.GetMethod("CaptureBytes",Members).Invoke(null,new object[]{texture,bytes});
            Sprite source=Sprite.Create(texture,new Rect(2,3,4,5),new Vector2(.25f,.75f),64,0,SpriteMeshType.FullRect);source.name="fixture-0";
            Sprite yellow=(Sprite)artwork.GetMethod("Resolve",Members).Invoke(null,new object[]{new Color(1,.823f,.137f),source});
            return new[]{(UnityEngine.Object)texture,source,yellow};
        }
        void Dispose(object value)
        {
            var objects=(UnityEngine.Object[])value;UnityEngine.Object.Destroy(objects[1]);UnityEngine.Object.Destroy(objects[0]);artwork.GetMethod("Prune",Members).Invoke(null,null);
        }
        // PERF-01: AncillaryAudit deliberately ends with terminal standing failure.
        // Establish an explicit healthy registry before exercising the shared identity path.
        Type standing=assembly.GetType("ByzantineTeamHeraldry.StandingPreview",true);
        void StandingState()
        {
            byte[] colour=FixtureHost.Dds(16,16,21,false),mask=FixtureHost.Dds(16,16,22,true);
            File.WriteAllBytes(Path.Combine(output,"identity-standing.dds"),colour);File.WriteAllBytes(Path.Combine(output,"identity-standing_m.dds"),mask);
            File.WriteAllText(Path.Combine(output,"standing-pages.tsv"),"identity\tidentity-standing.dds\t"+Digest(colour)+"\tidentity-standing_m.dds\t"+Digest(mask)+"\n");
            File.WriteAllText(Path.Combine(output,"standing-frames.tsv"),string.Concat(Enumerable.Range(0,8).Select(facing=>$"identity\t{facing}\t2\t3\t4\t5\t0.25\t0.75\n")));
            File.WriteAllText(Path.Combine(output,"standing-rules.tsv"),Digest(bytes)+"\tfixture-\t0\t7\tidentity\tunits/fixture\n");
            standing.GetField("rules",Members).SetValue(null,null);standing.GetField("pages",Members).SetValue(null,null);standing.GetField("failure",Members).SetValue(null,null);
            standing.GetMethod("SetContext",Members).Invoke(null,new object[]{Path.Combine(output,"units","fixture")});
        }
        int CaptureHashes(string result)=>Records().Count(row=>row["stage"]=="hash"&&row["result"]==result&&row.GetValueOrDefault("asset")=="SpriteArtwork.Hash");
        StandingState();Session(true);FixtureUnity.Reset();object identityArt=New();
        var identityObjects=(UnityEngine.Object[])identityArt;
        check(((IDictionary)standing.GetField("sources",Members).GetValue(null)).Contains(identityObjects[0])&&CaptureHashes("ok")==1&&Stat("Started")==Stat("Completed"),
            "art-evidence/heraldry_healthy_capture_preserves_standing_registration_and_one_real_identity_hash_scope");
        Dispose(identityArt);check(FixtureUnity.Snapshot().Live==0,"art-evidence/heraldry_healthy_capture_identity_cleanup");SaveSection("heraldry-healthy-capture-identity");

        StandingState();File.WriteAllText(Path.Combine(output,"standing-rules.tsv"),"malformed\n");
        Session(true);FixtureUnity.Reset();identityArt=New();object registryFailure=standing.GetField("failure",Members).GetValue(null);
        check(registryFailure is InvalidDataException&&CaptureHashes("ok")==1&&((IDictionary)standing.GetField("sources",Members).GetValue(null)).Count==0,
            "art-evidence/heraldry_standing_registry_failure_keeps_real_shield_hash_and_publication");
        Dispose(identityArt);identityArt=New();
        check(ReferenceEquals(registryFailure,standing.GetField("failure",Members).GetValue(null))&&CaptureHashes("ok")==2&&Stat("Started")==Stat("Completed"),
            "art-evidence/heraldry_terminal_standing_failure_still_hashes_each_shield_capture");
        Dispose(identityArt);check(FixtureUnity.Snapshot().Live==0,"art-evidence/heraldry_failed_standing_registry_cleanup");SaveSection("heraldry-standing-registry-failure-capture");

        // A real callback hash error must be memoized by standing and retried by
        // the original shield fallback. Neither attempt is replaced by a synthetic event.
        StandingState();Session(true);FixtureUnity.Reset();
        Texture2D invalidCapture=SHCDESE.Extensions.TextureExtensions.LoadDds(bytes);
        Exception callbackFailure=Error(()=>artwork.GetMethod("CaptureBytes",Members).Invoke(null,new object[]{invalidCapture,null}));
        object memoizedCallback=standing.GetField("failure",Members).GetValue(null);
        int failedHashScopes=CaptureHashes("failed");bool sharedEntry=standing.GetMethod("CaptureIdentity",Members)!=null;
        check(callbackFailure is ArgumentNullException&&memoizedCallback is ArgumentNullException&&!ReferenceEquals(callbackFailure,memoizedCallback)&&
            failedHashScopes==(sharedEntry?2:1),"art-evidence/heraldry_callback_error_preserves_standing_memoization_and_shield_retry");
        observations.Add(new{topic="heraldry-capture-hash-attempts",scenario="null-data",failed_hash_scopes=failedHashScopes,shared_identity_entry_present=sharedEntry,
            qualification="Failed scopes are real Hash attempts, not successful digest computations; baseline standing hash is uninstrumented."});
        UnityEngine.Object.Destroy(invalidCapture);artwork.GetMethod("Prune",Members).Invoke(null,null);
        identityArt=New();
        check(ReferenceEquals(memoizedCallback,standing.GetField("failure",Members).GetValue(null))&&CaptureHashes("ok")==1&&Stat("Started")==Stat("Completed"),
            "art-evidence/heraldry_callback_failure_does_not_block_later_valid_shield_capture");
        Dispose(identityArt);check(FixtureUnity.Snapshot().Live==0,"art-evidence/heraldry_callback_failure_capture_cleanup");SaveSection("heraldry-callback-hash-failure-capture");
        StandingState();

        RunMany(()=>Dispose(New()),check,"heraldry");
        RunDiagnosticFaults(New,Dispose,check,new FixtureSnapshot(2,0,2,2,0,4));
    }

    private void RunMany(Action operation,Action<bool,string> check,string label)
    {
        Session(true,"Summary");FixtureUnity.Reset();
        for(int i=0;i<20;i++)operation();
        check(Stat("Suppressed")>16&&Stat("SampleStops")==1&&Stat("RecordDrops")==0,"art-evidence/"+label+"_many_actual_operations_reconcile_explicit_summary_sampling");
        int slowBefore=Records().Count(row=>row.GetValueOrDefault("slow")=="1");
        FixtureArtClock.UploadAdvance=110001;operation();FixtureArtClock.UploadAdvance=0;
        check(Records().Count(row=>row.GetValueOrDefault("slow")=="1")>slowBefore&&Stat("Slow")>0,"art-evidence/"+label+"_actual_upload_over_100ms_is_retained_after_sampling_stop");
        Invoke("Summary","actual-provider-many");
        check(Stat("Started")==Stat("Completed")&&lines.Any(line=>line.Contains("event=art-summary",StringComparison.Ordinal)),"art-evidence/"+label+"_actual_summary_closes_all_scope_counts");
        SaveSection(label+"-many-summary-slow");
    }
    private void RunDiagnosticFaults(Func<object> operation,Action<object> release,Action<bool,string> check,FixtureSnapshot expected)
    {
        foreach(string fault in new[]{"sink","clock","config","sink-time"}.Concat(guardBaselineRed?Array.Empty<string>():new[]{"guard-stream"}))
        {
            Session(true);FixtureUnity.Reset();sinkThrows=fault=="sink";configThrows=fault=="config";FixtureArtClock.Throw=fault=="clock";sinkAdvance=fault=="sink-time"?900000:0;
            if(!guardBaselineRed)GuardReset();
            if(fault=="guard-stream")check(ThrowGuardStream(false)==0&&GuardCount("GuardFaults")==1&&GuardCount("GuardUnreported")==0,
                "art-evidence/actual_outer_guard_fault_precedes_original_art_transaction_without_escaping");
            object art=operation();
            check(FixtureUnity.Snapshot()==expected,"art-evidence/diagnostic_"+fault+"_preserves_actual_art_allocation_and_publication");
            if(fault=="sink")check(Stat("SinkFailures")>0,"art-evidence/sink_failure_is_explicit_and_cannot_escape_art");
            if(fault=="clock")check(Stat("ClockFailures")>0,"art-evidence/clock_failure_is_explicit_and_cannot_escape_art");
            if(fault=="config")check(Stat("ConfigFailures")>0,"art-evidence/config_failure_is_explicit_and_cannot_escape_art");
            if(fault=="guard-stream")check(Count("diagnostic-guard-fault","failed")==1&&GuardCount("GuardFaults")==1&&GuardCount("GuardUnreported")==0,
                "art-evidence/actual_guard_fault_remains_counted_after_unchanged_art_publication");
            if(fault=="sink-time")check(Records().Where(row=>row["stage"] is "realization" or "bank-realization" or "standing-realization" or "companion-texture" or "companion-sprite").All(row=>double.Parse(row["elapsed_ms"],System.Globalization.CultureInfo.InvariantCulture)<900),"art-evidence/realization_timer_excludes_slow_deferred_sink_dispatch");
            release(art);check(FixtureUnity.Snapshot().Live==0,"art-evidence/diagnostic_"+fault+"_preserves_original_cleanup");SaveSection("diagnostic-fault-"+fault);
        }
    }
    private static string Digest(byte[] bytes)=>Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
    private static string Table(int count)=>"slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n"+
        string.Concat(Enumerable.Range(0,count).Select(slot=>$"{slot}\t0\t0\t2\t3\t4\t5\t0.25\t0.75\t64\n"));
    private static Exception Error(Action action)
    {try{action();return null;}catch(Exception error){while(error is TargetInvocationException&&error.InnerException!=null)error=error.InnerException;return error;}}
}
