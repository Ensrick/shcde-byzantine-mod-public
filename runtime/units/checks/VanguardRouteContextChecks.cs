using System;
using System.Text.Json;
using ByzantineUnits;
using BepInEx.Logging;

internal static class VanguardRouteContextChecks
{
    private static int groups, failed;
    private static void Case(string name, Func<bool> test)
    {
        bool ok;
        try { ok = test(); } catch (Exception e) { Console.WriteLine("DETAIL " + e.GetType().Name); ok = false; }
        groups++; if (!ok) failed++;
        Console.WriteLine("VANGUARD_CONTEXT_CASE name=" + name + " result=" + (ok ? "PASS" : "FAIL"));
    }
    private static bool Add(VanguardRouteLogState s, int global = 28,
        int native = 0, int art = 0, int desired = 2, int reference = 2,
        bool intent = true, bool assigned = true, int owner = 101, bool bank = false, bool alternate = false) =>
        s.TryObserve(global, native, art, owner, bank, alternate,
            desired, reference, intent, assigned, out _, out _);
    // These context facts were available to old Observe but were absent from its state call.
    // The baseline method itself remains the actual original source, with only its class renamed.
    private static bool Old(VanguardRouteLogBaseline s, int native = 0, int art = 0,
        int global = 28, bool intent = true, bool assigned = true) =>
        s.TryObserve(native, art, 101, false, false, out _, out _);
    private static void Log(ManualLogSource log, int global = 28,
        int native = 0, int art = 0, int facing = 0, bool intent = true, bool assigned = true) =>
        VanguardGait.Observe(log, global, native, art, 101, facing, false, 2, 2, intent, false, assigned);
    private static bool Row(string text, int global, int kit, bool intent, bool assigned)
    {
        const string prefix = "VANGUARD_ROUTE ";
        if (!text.StartsWith(prefix, StringComparison.Ordinal)) return false;
        using JsonDocument d = JsonDocument.Parse(text.Substring(prefix.Length));
        var r = d.RootElement;
        return r.GetProperty("global").GetInt32() == global &&
            r.GetProperty("nativeKit").GetInt32() == kit && r.GetProperty("intentRead").GetBoolean() == intent &&
            r.GetProperty("assignedAtHook").GetBoolean() == assigned && r.GetProperty("action").GetString() == "movement" &&
            r.GetProperty("gait").GetString() == "walk" && r.GetProperty("desiredDelay").GetInt32() == 2 &&
            r.GetProperty("crossbowDelay").GetInt32() == 2;
    }
    private static int Main()
    {
        Case("actual_old_cross_unit_baseline_red", () => {
            var s = new VanguardRouteLogBaseline(); bool reproduced = Old(s) && !Old(s,global:29) && s.Count == 1;
            if (reproduced) Console.WriteLine("VANGUARD_CONTEXT_BASELINE requirement=two_units result=RED rows=1 expected=2 source=actual_old_state_no_identity_input");
            return reproduced;
        });
        Case("actual_old_cross_kit_baseline_red", () => {
            var s = new VanguardRouteLogBaseline(); bool reproduced = Old(s) && !Old(s, 128, 128) && s.Count == 1;
            if (reproduced) Console.WriteLine("VANGUARD_CONTEXT_BASELINE requirement=two_kits result=RED rows=1 expected=2 source=actual_old_state");
            return reproduced;
        });
        Case("actual_old_unqualified_then_qualified_baseline_red", () => {
            var s = new VanguardRouteLogBaseline(); bool reproduced = Old(s,intent:false,assigned:false) && !Old(s);
            if (reproduced) Console.WriteLine("VANGUARD_CONTEXT_BASELINE requirement=qualified_context result=RED rows=1 expected=2 source=actual_old_state_no_intent_assignment_input");
            return reproduced;
        });
        Case("global_identity_is_sufficient_not_local_slot", () => { var s = new VanguardRouteLogState(); return Add(s) && !Add(s) && s.Count == 1; });
        Case("global_identity_distinct", () => { var s = new VanguardRouteLogState(); return Add(s) && Add(s, global:29) && !Add(s) && s.Count == 2; });
        Case("same_active_unit_both_native_kits", () => { var s = new VanguardRouteLogState(); return Add(s) && Add(s,native:128,art:128) && !Add(s,native:135,art:135) && s.Count == 2; });
        Case("both_real_s2_identities_capture_walk", () => { var s = new VanguardRouteLogState(); return Add(s,28,128,128) && Add(s,29,0,0) && s.Count == 2; });
        Case("unknown_intent_does_not_hide_known", () => { var s = new VanguardRouteLogState(); return Add(s,intent:false) && Add(s) && !Add(s) && s.Count == 2; });
        Case("unassigned_does_not_hide_assigned", () => { var s = new VanguardRouteLogState(); return Add(s,assigned:false) && Add(s) && !Add(s) && s.Count == 2; });
        Case("desired_delay_changes_same_walk_gait", () => { var s = new VanguardRouteLogState(); return Add(s) && Add(s,desired:3) && !Add(s,desired:3) && s.Count == 2; });
        Case("crossbow_delay_changes_same_walk_gait", () => { var s = new VanguardRouteLogState(); return Add(s) && Add(s,reference:3) && s.Count == 2; });
        Case("phase_facing_not_key", () => { var s = new VanguardRouteLogState(); return Add(s) && !Add(s,native:127,art:127) && s.Count == 1; });
        Case("native_kit_is_only_valid_movement_bank", () => VanguardRouteLogState.NativeKit(-1) == -1 && VanguardRouteLogState.NativeKit(512) == -1 && VanguardRouteLogState.NativeKit(0) == 0 && VanguardRouteLogState.NativeKit(127) == 0 && VanguardRouteLogState.NativeKit(128) == 1 && VanguardRouteLogState.NativeKit(255) == 1 && VanguardRouteLogState.NativeKit(256) == 0 && VanguardRouteLogState.NativeKit(511) == 1);
        Case("signed_identity_not_truncated", () => { var s = new VanguardRouteLogState(); return Add(s,int.MinValue) && Add(s,int.MaxValue) && Add(s,-1) && Add(s,0) && s.Count == 4; });
        var cap = new VanguardRouteLogState();
        Case("global_64th_accepted_65th_silent", () => {
            for (int i=0;i<64;i++) if (!Add(cap,global:i+101)) return false;
            return cap.Count == 64 && !cap.TryObserve(2000,128,128,101,false,false,2,2,true,true,out string a,out string g) && a == null && g == null && cap.Count == 64;
        });
        Case("warm_duplicate_and_capped_calls_allocate_zero", () => {
            var s = new VanguardRouteLogState(); Add(s);
            for(int i=0;i<10000;i++){Add(s);Add(cap,global:i+1000);}
            long before=GC.GetAllocatedBytesForCurrentThread(); int rejected=0;
            for(int i=0;i<100000;i++){if(!Add(s,native:127,art:127))rejected++;if(!Add(cap,global:i+1000))rejected++;}
            return rejected==200000 && GC.GetAllocatedBytesForCurrentThread()-before==0 && s.Count==1 && cap.Count==64;
        });
        var logger = new ManualLogSource();
        Case("actual_observe_null_then_first_row_context", () => { Log(null);Log(logger);return logger.Rows.Count==1 && Row(logger.Rows[0],28,0,true,true); });
        Case("original_public_signature_and_nonmovement_bank_unknown", () => { Log(logger,900,512,512);using JsonDocument d=JsonDocument.Parse(logger.Rows[1].Substring("VANGUARD_ROUTE ".Length));return logger.Rows.Count==2 && d.RootElement.GetProperty("global").GetInt32()==900 && d.RootElement.GetProperty("nativeKit").GetInt32()==-1; });
        Case("actual_observe_second_unit_and_kit_rows", () => { Log(logger,29);Log(logger,28,128,128);return logger.Rows.Count==4 && Row(logger.Rows[2],29,0,true,true) && Row(logger.Rows[3],28,1,true,true); });
        Case("actual_observe_qualification_transition_and_phase_coalescing", () => { Log(logger,30,intent:false,assigned:false);Log(logger,30);Log(logger,30,127,127,7);return logger.Rows.Count==6 && Row(logger.Rows[4],30,0,false,false) && Row(logger.Rows[5],30,0,true,true); });
        Case("actual_observe_process_cap_including_new_logger", () => { for(int i=0;i<100;i++)Log(logger,1000+i);var other=new ManualLogSource();Log(other,20000);return logger.Rows.Count==64 && other.Rows.Count==0; });
        Console.WriteLine("VANGUARD_CONTEXT_SUMMARY groups="+groups+" passed="+(groups-failed)+" failed="+failed+" boundary=actual_old_new_state_and_actual_observe_doubled_log_no_unity_native");
        return failed==0 && groups==21 ? 0:1;
    }
}
