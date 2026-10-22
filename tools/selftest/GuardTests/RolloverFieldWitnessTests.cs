using System;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text;
using System.Text.Json;
using System.Threading;
using BepInEx.Logging;
using VM = CrusaderDE.MainViewModel;
using App = UnityEngine.Application;
using LogType = UnityEngine.LogType;

namespace ByzantineSelfTest.GuardTests
{
    // Compiles the actual helper AND actual LogCapture, with only their declared
    // game/logger boundary doubled. These are managed host tests, not a Mono run.
    internal static class RolloverFieldWitnessTests
    {
        private static int passed, failed, serial;
        private static string output;
        private const string Stack = "NullReferenceException: Object reference not set to an instance of an object\r\n  at CrusaderDE.MainViewModel.CrossThreadRolloverUpdate () [0x00015] in <29ade4eff587422fa1ebf81dff066e0a>:0 \r\n  at FatControler.Update () [0x004ab] in <29ade4eff587422fa1ebf81dff066e0a>:0 \r\n";
        // Exact separate arguments from closed G0 witness 0512fda8d97d; not rendered unity.log.
        private const string CapturedUnityCondition = "NullReferenceException: Object reference not set to an instance of an object";
        private const string CapturedUnityFrames = "CrusaderDE.MainViewModel.CrossThreadRolloverUpdate () (at <29ade4eff587422fa1ebf81dff066e0a>:0)\nFatControler.Update () (at <29ade4eff587422fa1ebf81dff066e0a>:0)\n";
        private static string Condition => Stack.Substring(0, Stack.IndexOf('\n')).TrimEnd('\r');
        private static string Frames => Stack.Substring(Stack.IndexOf('\n') + 1);
        private static RolloverFieldWitness Witness()
        {
            var value = new RolloverFieldWitness();
            value.SubscribeG0();
            return value;
        }
        private static void T(string name, bool ok)
        {
            if (ok) passed++; else failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} ROLLOVER {name}");
        }
        private static VM Ready(bool hud = false)
        {
            VM.Reset(true);
            var vm = new VM();
            VM.Published = vm;
            vm.HUDmain = hud ? new CrusaderDE.HUD_Main() : null;
            vm.ConfigureRollover(false, 7, 80, "PRIVATE-CONTENT-SENTINEL");
            VM.GetterCalls = VM.Constructions = 0;
            VM.GetterFailure = new Exception("lazy getter must not run");
            return vm;
        }
        private static void Pre(RolloverFieldWitness w, VM vm, int count = 16)
        {
            for (int i = 0; i < count; i++) w.Observe(vm, VM.viewModelLoaded, i, 1000 + i, 100 + i, 1);
        }
        private static void Event(RolloverFieldWitness w, int frame = 20, long stamp = 120, int thread = 1) =>
            w.ObserveUnityLog(Condition, Frames, LogType.Exception, frame, 2000, stamp, thread);
        private static void Post(RolloverFieldWitness w, VM vm, int count = 4)
        {
            for (int i = 0; i < count; i++) w.Observe(vm, VM.viewModelLoaded, 21 + i, 2001 + i, 121 + i, 1);
        }
        private static JsonDocument Emit(RolloverFieldWitness w, string name)
        {
            string path = Path.Combine(output, (++serial).ToString(CultureInfo.InvariantCulture) + "-" + name + ".json");
            T(name + " emitted once within 16 KiB", w.WriteOnce(path) && File.Exists(path) && new FileInfo(path).Length <= RolloverFieldWitness.OutputLimit);
            return JsonDocument.Parse(File.ReadAllBytes(path));
        }
        private static bool Flag(JsonElement r, string name) => r.GetProperty(name).GetBoolean();
        private static bool Null(JsonElement r, string name) => r.GetProperty(name).ValueKind == JsonValueKind.Null;
        internal static (int Passed, int Failed) Run()
        {
            passed = failed = serial = 0;
            App.Reset();
            output = Path.Combine(Path.GetTempPath(), "byzantine-rollover-witness-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(output);
            Console.WriteLine("Rollover witness managed test outputs: " + output);
            T("exact saved Unity Error record matches", RolloverFieldWitness.Matches("Unity Log", "Error", Stack));
            T("exact saved Unity Fatal record matches", RolloverFieldWitness.Matches("Unity Log", "Fatal", Stack));
            T("wrong source refused", !RolloverFieldWitness.Matches("Console", "Error", Stack));
            T("warning refused", !RolloverFieldWitness.Matches("Unity Log", "Warning", Stack));
            T("mention or requote prefix refused", !RolloverFieldWitness.Matches("Unity Log", "Error", "quoted record: " + Stack));
            T("method mention without actual stack line refused", !RolloverFieldWitness.Matches("Unity Log", "Error", "NullReferenceException: CrusaderDE.MainViewModel.CrossThreadRolloverUpdate FatControler.Update"));
            T("nearby method suffix refused", !RolloverFieldWitness.Matches("Unity Log", "Error", Stack.Replace("RolloverUpdate ()", "RolloverUpdateExtra ()")));
            T("missing caller refused", !RolloverFieldWitness.Matches("Unity Log", "Error", Stack.Replace("FatControler.Update", "Other.Update")));
            T("null and oversize records refused", !RolloverFieldWitness.Matches("Unity Log", "Error", null) && !RolloverFieldWitness.Matches("Unity Log", "Error", Stack + new string('x', 16384)));

            VM vm = Ready(true);
            var w = Witness(); Pre(w, vm, 20); Event(w); Event(w); Post(w, vm, 8);
            T("callback and samples never touch lazy accessor or constructor", VM.GetterCalls == 0 && VM.Constructions == 0);
            T("no event-side formatting or file writes", Directory.GetFiles(output).Length == 0);
            using (var d = Emit(w, "stable"))
            {
                var r = d.RootElement;
                T("exact metadata available with fixed issue token", Flag(r, "contract_available") && r.GetProperty("contract_issue").GetString() == "none");
                T("bounded recent 16 and post 4", r.GetProperty("recent_count").GetInt32() == 16 && r.GetProperty("post_count").GetInt32() == 4);
                T("ring trims oldest and keeps chronological records", r.GetProperty("recent")[0].GetProperty("frame").GetInt32() == 4 && r.GetProperty("recent")[15].GetProperty("frame").GetInt32() == 19);
                T("repeat match counted without recapture", r.GetProperty("matching_logs").GetInt32() == 2);
                T("stable complete same-thread window has no reported transition", !Flag(r, "state_transition") && !Flag(r, "inconclusive") && r.GetProperty("status").GetString() == "complete");
                T("event-only private scalar facts match", Flag(r, "scalars_available") && !Flag(r, "show_hud_troops") && r.GetProperty("structure").GetInt32() == 7 && r.GetProperty("siege_structure").GetInt32() == 80);
                T("string contents absent, only null and length retained", !d.RootElement.GetRawText().Contains("PRIVATE-CONTENT-SENTINEL") && !Flag(r, "string_null") && r.GetProperty("string_length").GetInt32() == 24);
                T("different read scopes do not count as transitions", r.GetProperty("recent")[0].GetProperty("read_scope").GetInt32() == 1 && r.GetProperty("at_log").GetProperty("read_scope").GetInt32() == 2);
                T("no per-sample private scalar expansion", !r.GetProperty("recent")[0].TryGetProperty("structure", out _));
            }
            T("second output attempt refused", !w.WriteOnce(Path.Combine(output, "must-not-exist.json")) && !File.Exists(Path.Combine(output, "must-not-exist.json")));

            VM.Reset(true); w = Witness(); Pre(w, null); Event(w); Post(w, null);
            using (var d = Emit(w, "unpublished"))
            {
                var r = d.RootElement;
                T("true flag unpublished callback returns null without lazy construction", Flag(r.GetProperty("at_log"), "vm_null") && VM.GetterCalls == 0 && VM.Constructions == 0);
                T("unavailable callback scalar facts serialize null and inconclusive", !Flag(r, "scalars_available") && Flag(r, "inconclusive") && Null(r, "show_hud_troops") && Null(r, "structure") && Null(r, "string_length"));
                T("unread HUD and absent identity tags are null", Null(r.GetProperty("at_log"), "hud_null") && Null(r.GetProperty("at_log"), "vm_identity_tag"));
            }
            VM.Reset(false); w = Witness(); Pre(w, null); Event(w); Post(w, null);
            using (var d = Emit(w, "not-loaded"))
            {
                var at = d.RootElement.GetProperty("at_log");
                T("false loaded flag does not read static instance", !Flag(at, "loaded") && at.GetProperty("read_scope").GetInt32() == 0 && Null(at, "vm_null") && Null(at, "hud_null") && VM.GetterCalls == 0 && VM.Constructions == 0);
            }
            vm = Ready(); vm.ConfigureRollover(true, -7, 84, null); w = Witness(); Pre(w, vm); Event(w); Post(w, vm);
            using (var d = Emit(w, "null-hud-string"))
            {
                var r = d.RootElement;
                T("HUD managed-null is distinct from VM absence", !Flag(r.GetProperty("at_log"), "vm_null") && Flag(r.GetProperty("at_log"), "hud_null") && Null(r.GetProperty("at_log"), "hud_identity_tag"));
                T("true branch raw fields and string-null are recorded", Flag(r, "show_hud_troops") && r.GetProperty("structure").GetInt32() == -7 && Flag(r, "string_null") && Null(r, "string_length"));
            }
            vm = Ready(true); w = Witness(); Pre(w, vm); Event(w); vm.HUDmain = null; Post(w, vm);
            using (var d = Emit(w, "hud-transition")) T("HUD availability transition marks inconclusive", Flag(d.RootElement, "state_transition") && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = Witness(); Pre(w, vm); VM.Published = new VM(); Event(w); Post(w, VM.Published);
            using (var d = Emit(w, "vm-transition")) T("VM identity transition marks inconclusive", Flag(d.RootElement, "state_transition") && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = Witness(); Pre(w, vm); VM.viewModelLoaded = false; Event(w); Post(w, null);
            using (var d = Emit(w, "loaded-transition")) T("loaded transition marks inconclusive", Flag(d.RootElement, "state_transition") && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = Witness(); Pre(w, vm); Event(w); Post(w, vm, 1);
            using (var d = Emit(w, "partial")) T("partial post window records actual count and inconclusive", d.RootElement.GetProperty("post_count").GetInt32() == 1 && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = Witness(); Pre(w, vm, 2);
            using (var d = Emit(w, "no-target")) T("Finish without target emits available recent and null event", !Flag(d.RootElement, "target_seen") && d.RootElement.GetProperty("recent_count").GetInt32() == 2 && Null(d.RootElement, "at_log") && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = Witness(); Event(w); Post(w, vm);
            using (var d = Emit(w, "no-pre")) T("no pre-event sample is explicit inconclusive", Flag(d.RootElement, "no_pre_sample") && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = Witness(); Pre(w, vm); Event(w, 20, 120, 2); Post(w, vm);
            using (var d = Emit(w, "other-thread")) T("other callback managed thread is inconclusive", Flag(d.RootElement, "other_thread") && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = Witness(); Pre(w, vm); Event(w); w.Observe(vm, true, 21, 2001, 119, 1); Post(w, vm);
            using (var d = Emit(w, "order")) T("post earlier than event is inconclusive", Flag(d.RootElement, "out_of_order") && Flag(d.RootElement, "inconclusive"));

            vm = Ready(true); w = Witness(); Pre(w, vm); Event(w); w.Observe(vm, false, 21, 2001, 121, 1); Post(w, vm);
            using (var d = Emit(w, "inconsistent")) T("loaded flag and reused VM result inconsistency is explicit", Flag(d.RootElement, "inconsistent_sample") && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = Witness(); Pre(w, vm);
            // Inject a broken cached metadata handle only in the host test. This
            // exercises the actual callback catch, not a mirrored fault adapter.
            typeof(RolloverFieldWitness).GetField("_text", BindingFlags.Instance | BindingFlags.NonPublic).SetValue(w, null);
            bool diagnosticEscaped = false;
            try { Event(w); } catch { diagnosticEscaped = true; }
            Post(w, vm);
            using (var d = Emit(w, "diagnostic-fault")) T("diagnostic reflection fault is contained and inconclusive", !diagnosticEscaped && Flag(d.RootElement, "diagnostic_fault") && Flag(d.RootElement, "inconclusive") && !Flag(d.RootElement, "scalars_available"));

            var t = typeof(VM); const BindingFlags fields = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly;
            var f = t.GetField("xThreadStruct", fields);
            T("field contract accepts actual private int", RolloverFieldWitness.FieldMatches(f, t, typeof(int), false, true));
            T("field contract rejects absent/wrong owner/type/static/privacy", !RolloverFieldWitness.FieldMatches(null, t, typeof(int), false, true) && !RolloverFieldWitness.FieldMatches(f, typeof(object), typeof(int), false, true) && !RolloverFieldWitness.FieldMatches(f, t, typeof(string), false, true) && !RolloverFieldWitness.FieldMatches(f, t, typeof(int), true, true) && !RolloverFieldWitness.FieldMatches(f, t, typeof(int), false, false));
            bool onlyValues = true;
            foreach (var member in typeof(RolloverFieldWitness).GetNestedType("Sample", BindingFlags.NonPublic).GetFields(fields)) onlyValues &= member.FieldType.IsValueType;
            T("retained sample has only value fields", onlyValues);
            vm = Ready(true); w = Witness(); Pre(w, vm, 100);
            long allocated = GC.GetAllocatedBytesForCurrentThread();
            for (int i = 0; i < 1000; i++) w.Observe(vm, true, i + 100, 1000 + i, 1000 + i, 1);
            allocated = GC.GetAllocatedBytesForCurrentThread() - allocated;
            T("warmed managed-host sample loop allocates zero bytes", allocated == 0);
            using (var d = Emit(w, "allocation")) T("sample allocation test remains non-causal diagnostic", !Flag(d.RootElement, "target_seen"));

            // Exercise actual LogCapture converted-input evidence and the public Unity event separately.
            VM vmLog = Ready(true); LogCapture.Instance = null; Logger.Listeners.Clear();
            App.Reset();
            var capture = LogCapture.Install("ByzantineSelfTest", true);
            T("actual G0 install subscribes once to public Unity event", App.SubscriberCount == 1 && App.AddCalls == 1);
            T("duplicate actual capture install keeps one subscription", ReferenceEquals(capture, LogCapture.Install("ByzantineSelfTest", true)) && App.SubscriberCount == 1 && App.AddCalls == 1);
            int currentThread = Thread.CurrentThread.ManagedThreadId;
            capture.RolloverWitness.Observe(vmLog, true, 1, DateTime.UtcNow.Ticks, LogCapture.Clock.ElapsedTicks, currentThread);
            typeof(SelfTestDriver).GetField("_frame", System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic).SetValue(null, 2);
            capture.LogEvent(null, new LogEventArgs(Stack, LogLevel.Error, new ManualLogSource("Unity Log")));
            T("actual stock raw count retained without adding filtered captured line", capture.CountsSnapshot()["Unity Log"][1] == 1 && capture.Lines().Count == 0);
            capture.LogEvent(null, new LogEventArgs("Byzantine existing companion failure", LogLevel.Error, new ManualLogSource("Unity Log")));
            T("existing Byzantine cross-source error behavior retained", capture.Lines().Count == 1 && capture.Lines()[0].Cross);
            bool callbackEscaped = false;
            try { capture.LogEvent(null, new LogEventArgs(new ThrowingText(), LogLevel.Error, new ManualLogSource("Unity Log"))); } catch { callbackEscaped = true; }
            T("actual callback contains existing text-conversion fault", !callbackEscaped && capture.CountsSnapshot()["Unity Log"][1] == 3);
            T("actual converted Bep input alone leaves target unset", !(bool)typeof(RolloverFieldWitness).GetField("_seen", BindingFlags.Instance | BindingFlags.NonPublic).GetValue(capture.RolloverWitness));
            string convertedPath = Path.Combine(output, "converted-input-only.json");
            // No write yet: public emission must remain possible after converted evidence.
            T("converted input callback performs no artifact IO", !File.Exists(convertedPath));
            App.Emit(Condition, Frames, LogType.Exception);
            using (var d = Emit(capture.RolloverWitness, "actual-logcapture"))
            {
                var r = d.RootElement;
                T("actual callback reached witness before stock filter", Flag(r, "target_seen") && r.GetProperty("matching_logs").GetInt32() == 1);
                T("actual converted evidence and Unity preconversion remain distinct", HasOrigin(r, "bepinex-converted") && HasOrigin(r, "unity-preconversion"));
                T("actual output owns exact public-event detach", Flag(r, "subscription_attempted") && Flag(r, "subscribed_at_freeze") && Flag(r, "detached") && !Flag(r, "detach_failed") && App.SubscriberCount == 0 && App.RemoveCalls == 1);
            }
            capture.Dispose();
            T("actual dispose after output is idempotent", App.SubscriberCount == 0 && App.RemoveCalls == 1);
            LogCapture.Instance = null; Logger.Listeners.Clear();

            vm = Ready(true); var concurrent = Witness(); Exception escapedA = null, escapedB = null;
            var a = new Thread(() => { try { for (int i = 0; i < 32; i++) concurrent.Observe(vm, true, i, i, i, Thread.CurrentThread.ManagedThreadId); } catch (Exception ex) { escapedA = ex; } });
            var b = new Thread(() => { try { for (int i = 0; i < 4; i++) concurrent.ObserveUnityLog(Condition, Frames, LogType.Exception, i, i, i, Thread.CurrentThread.ManagedThreadId); } catch (Exception ex) { escapedB = ex; } });
            a.Start(); b.Start(); bool joinedA = a.Join(2000), joinedB = b.Join(2000);
            T("concurrent producers finish without escaping callback faults", joinedA && joinedB && escapedA == null && escapedB == null);
            using (var d = Emit(concurrent, "concurrent")) T("concurrent record bounds and inconclusive status", d.RootElement.GetProperty("recent_count").GetInt32() <= 16 && d.RootElement.GetProperty("post_count").GetInt32() <= 4 && Flag(d.RootElement, "inconclusive"));
            TransportCases();
            CapturedUnityFrameCases();
            LifecycleCases();
            BlockedRemoveCase();
            BudgetCases();
            UnicodePrefixCases();
            AuditCallSites();
            App.Reset();
            Console.WriteLine($"RolloverFieldWitnessTests: {passed} PASS, {failed} FAIL");
            return (passed, failed);
        }
        private sealed class ThrowingText { public override string ToString() => throw new InvalidOperationException("test-only text conversion"); }
        private static bool HasOrigin(JsonElement root, string origin)
        {
            foreach (var item in root.GetProperty("transport_candidates").EnumerateArray())
                if (item.GetProperty("origin").GetString() == origin) return true;
            return false;
        }
        private static void CapturedUnityFrameCases()
        {
            T("actual captured Unity condition and separate frame stack match", RolloverFieldWitness.MatchesUnity(CapturedUnityCondition, CapturedUnityFrames));
            string[] lines = CapturedUnityFrames.Split('\n');
            T("raw Unity frame order and complete method identities remain strict",
                !RolloverFieldWitness.MatchesUnity(CapturedUnityCondition, lines[1] + "\n" + lines[0] + "\n") &&
                !RolloverFieldWitness.MatchesUnity(CapturedUnityCondition, CapturedUnityFrames.Replace("RolloverUpdate ()", "RolloverUpdateExtra ()")) &&
                !RolloverFieldWitness.MatchesUnity(CapturedUnityCondition, CapturedUnityFrames.Replace("FatControler.Update ()", "FatControler.UpdateExtra ()")));
            T("raw Unity frame prefix suffix and control additions are refused",
                !RolloverFieldWitness.MatchesUnity(CapturedUnityCondition, "quoted: " + CapturedUnityFrames) &&
                !RolloverFieldWitness.MatchesUnity(CapturedUnityCondition, CapturedUnityFrames + "Other.Update ()\n") &&
                !RolloverFieldWitness.MatchesUnity(CapturedUnityCondition, CapturedUnityFrames.Replace("RolloverUpdate ()", "RolloverUpdate\t ()")));
            T("raw Unity frame module IDs are complete hex and equal",
                !RolloverFieldWitness.MatchesUnity(CapturedUnityCondition, CapturedUnityFrames.Replace("29ade4eff587422fa1ebf81dff066e0a", "z9ade4eff587422fa1ebf81dff066e0a")) &&
                !RolloverFieldWitness.MatchesUnity(CapturedUnityCondition, lines[0] + "\n" + lines[1].Replace("29ade4eff587422fa1ebf81dff066e0a", "39ade4eff587422fa1ebf81dff066e0a") + "\n"));
            T("raw Unity frame location and final LF remain exact",
                !RolloverFieldWitness.MatchesUnity(CapturedUnityCondition, CapturedUnityFrames.Replace(":0)", ":1)")) &&
                !RolloverFieldWitness.MatchesUnity(CapturedUnityCondition, CapturedUnityFrames.TrimEnd('\n')));
            var vm = Ready(true); var w = Witness(); Pre(w, vm);
            w.ObserveUnityLog(CapturedUnityCondition, CapturedUnityFrames, LogType.Exception, 20, 2000, 120, 1);
            Post(w, vm);
            using (var d = Emit(w, "actual-captured-unity-frames"))
            {
                var root = d.RootElement; var raw = root.GetProperty("transport_candidates")[0];
                T("actual captured Exception arguments drive first target scalar capture",
                    Flag(root, "target_seen") && Flag(root, "scalars_available") && root.GetProperty("matching_logs").GetInt32() == 1 &&
                    raw.GetProperty("log_type").GetInt32() == 4 && Flag(raw, "exact_target") && VM.GetterCalls == 0 && VM.Constructions == 0);
                T("actual captured raw argument boundaries stay byte-for-character unchanged",
                    raw.GetProperty("condition_text").GetString() == CapturedUnityCondition && raw.GetProperty("stack_text").GetString() == CapturedUnityFrames &&
                    !Flag(raw, "condition_truncated") && !Flag(raw, "stack_truncated") && !Flag(raw, "condition_prefix_sanitized") && !Flag(raw, "stack_prefix_sanitized"));
            }
        }
        private static void TransportCases()
        {
            T("modeled separate-argument fixture from saved rendered stack match", RolloverFieldWitness.MatchesUnity(Condition, Frames));
            T("separate Unity matcher refuses null arguments", !RolloverFieldWitness.MatchesUnity(null, Frames) && !RolloverFieldWitness.MatchesUnity(Condition, null));
            T("separate matcher refuses quoted condition and method mention", !RolloverFieldWitness.MatchesUnity("quoted: " + Condition, Frames) && !RolloverFieldWitness.MatchesUnity(Condition, "CrusaderDE.MainViewModel.CrossThreadRolloverUpdate FatControler.Update"));
            T("separate matcher refuses incomplete caller and nearby name", !RolloverFieldWitness.MatchesUnity(Condition, Frames.Replace("FatControler.Update", "Other.Update")) && !RolloverFieldWitness.MatchesUnity(Condition, Frames.Replace("RolloverUpdate ()", "RolloverUpdateExtra ()")));
            T("separate matcher refuses guessed alternate frame syntax", !RolloverFieldWitness.MatchesUnity(Condition, Frames.Replace("  at ", "at ").Replace(" () [", "()[")));
            T("separate matcher refuses oversize raw input", !RolloverFieldWitness.MatchesUnity(Condition + new string('x', 16384), Frames) && !RolloverFieldWitness.MatchesUnity(Condition, Frames + new string('x', 16384)));
            foreach (var type in new[] { LogType.Error, LogType.Assert, LogType.Exception })
            {
                var vm = Ready(true); var w = Witness(); Pre(w, vm);
                w.ObserveUnityLog(Condition, Frames, type, 20, 2000, 120, 1); Post(w, vm);
                using (var d = Emit(w, "typed-unity-" + type))
                {
                    var r = d.RootElement; var candidate = r.GetProperty("transport_candidates")[0];
                    T("exact " + type + " keeps original Unity LogType and classified scalar snapshot", Flag(r, "target_seen") && Flag(r, "scalars_available") && candidate.GetProperty("log_type").GetInt32() == (int)type && Flag(candidate, "exact_target") && candidate.GetProperty("condition_text").GetString() == Condition && candidate.GetProperty("stack_text").GetString() == Frames);
                }
            }
            foreach (var type in new[] { LogType.Log, LogType.Warning })
            {
                var vm = Ready(true); var w = Witness(); Pre(w, vm);
                w.ObserveUnityLog(Condition, Frames, type, 20, 2000, 120, 1);
                using (var d = Emit(w, "ignored-unity-" + type)) T("non-error Unity " + type + " is not target or raw candidate", !Flag(d.RootElement, "target_seen") && d.RootElement.GetProperty("transport_candidates").GetArrayLength() == 0);
            }
            foreach (string converted in new[] { Condition, Condition + "\nStack trace:\n" + Frames })
            {
                var vm = Ready(true); var w = Witness(); Pre(w, vm);
                // Injecting this broken scalar handle proves converted input cannot
                // reach private scalar reflection, even when its rendered text matches.
                typeof(RolloverFieldWitness).GetField("_text", BindingFlags.Instance | BindingFlags.NonPublic).SetValue(w, null);
                w.ObserveBepInExLog("Unity Log", "Error", converted, 20, 2000, 120, 1);
                using (var d = Emit(w, converted == Condition ? "bep-error-assert" : "bep-exception"))
                {
                    var r = d.RootElement; var candidate = r.GetProperty("transport_candidates")[0];
                    T("converted Bep input alone never triggers scalar reads or target", !Flag(r, "target_seen") && !Flag(r, "scalars_available") && !Flag(r, "diagnostic_fault") && r.GetProperty("status").GetString() == "no-match");
                    T("converted Bep evidence preserves unknown Unity type and argument boundary", candidate.GetProperty("origin").GetString() == "bepinex-converted" && Null(candidate, "log_type") && Null(candidate, "stack_text") && Flag(candidate, "stack_null") && candidate.GetProperty("stack_original_length").GetInt32() == 0);
                }
            }
            {
                var vm = Ready(true); var w = Witness(); Pre(w, vm);
                typeof(RolloverFieldWitness).GetField("_text", BindingFlags.Instance | BindingFlags.NonPublic).SetValue(w, null);
                w.ObserveUnityLog(null, null, LogType.Error, 20, 2000, 120, 1);
                w.ObserveUnityLog("unmatched", "no managed target frame", LogType.Assert, 21, 2001, 121, 1);
                using (var d = Emit(w, "unmatched-null"))
                {
                    var r = d.RootElement; var first = r.GetProperty("transport_candidates")[0];
                    T("unmatched and null Unity input is retained without scalar reads", !Flag(r, "target_seen") && !Flag(r, "diagnostic_fault") && !Flag(r, "scalars_available") && r.GetProperty("transport_candidates").GetArrayLength() == 2);
                    T("original Unity null flags and lengths remain explicit", Flag(first, "condition_null") && Flag(first, "stack_null") && first.GetProperty("condition_original_length").GetInt32() == 0 && first.GetProperty("stack_original_length").GetInt32() == 0 && Null(first, "condition_text") && Null(first, "stack_text"));
                }
            }
        }
        private static void LifecycleCases()
        {
            App.Reset(); LogCapture.Instance = null; Logger.Listeners.Clear();
            var nong0 = LogCapture.Install("ByzantineSelfTest", false);
            T("actual batch capture never subscribes public Unity event", nong0.RolloverWitness == null && App.SubscriberCount == 0 && App.AddCalls == 0);
            nong0.Dispose(); LogCapture.Instance = null; Logger.Listeners.Clear();
            var eventInfo = typeof(App).GetEvent("logMessageReceived", BindingFlags.Public | BindingFlags.Static | BindingFlags.DeclaredOnly);
            T("public event metadata accepts exact cached boundary", RolloverFieldWitness.PublicEventMatches(eventInfo));
            T("public event metadata rejects absent and foreign owner", !RolloverFieldWitness.PublicEventMatches(null) && !RolloverFieldWitness.PublicEventMatches(typeof(ForeignEventOwner).GetEvent("logMessageReceived")));
            var vm = Ready(true); var w = Witness(); Pre(w, vm);
            w.SubscribeG0();
            T("direct public subscription is idempotent", App.AddCalls == 1 && App.SubscriberCount == 1);
            bool escaped = false;
            try { App.Emit(Condition, Frames, LogType.Exception); } catch { escaped = true; }
            Post(w, vm);
            using (var d = Emit(w, "public-event")) T("actual public event invokes guarded core and detaches", !escaped && Flag(d.RootElement, "target_seen") && Flag(d.RootElement, "detached") && App.SubscriberCount == 0);
            int adds = App.AddCalls, removes = App.RemoveCalls; w.StopG0(); w.SubscribeG0();
            T("frozen witness cannot resubscribe or double-detach", App.AddCalls == adds && App.RemoveCalls == removes && App.SubscriberCount == 0);
            vm = Ready(true); w = Witness(); Pre(w, vm);
            w.StopG0(); w.StopG0(); App.Emit(Condition, Frames, LogType.Exception);
            using (var d = Emit(w, "early-stop")) T("early stop detaches and prevents later public capture", Flag(d.RootElement, "subscription_attempted") && Flag(d.RootElement, "detached") && !Flag(d.RootElement, "target_seen") && App.SubscriberCount == 0);
            foreach (bool afterAdd in new[] { false, true })
            {
                App.Reset(); App.ThrowOnSubscribe = !afterAdd; App.ThrowAfterSubscribe = afterAdd;
                vm = Ready(true); w = new RolloverFieldWitness(); escaped = false;
                try { w.SubscribeG0(); } catch { escaped = true; }
                App.ThrowOnSubscribe = App.ThrowAfterSubscribe = false;
                using (var d = Emit(w, afterAdd ? "post-add-failure" : "pre-add-failure")) T("public event " + (afterAdd ? "post-add" : "pre-add") + " failure stays unavailable and leak-free", !escaped && Flag(d.RootElement, "subscription_attempted") && d.RootElement.GetProperty("status").GetString() == "unavailable" && Flag(d.RootElement, "inconclusive") && App.SubscriberCount == 0);
            }
            App.Reset(); vm = Ready(true); w = Witness(); Pre(w, vm); App.ThrowOnRemove = true;
            using (var d = Emit(w, "detach-failure")) T("public event removal fault is explicit and contained", Flag(d.RootElement, "detach_failed") && !Flag(d.RootElement, "detached") && Flag(d.RootElement, "inconclusive") && d.RootElement.GetProperty("status").GetString() == "unavailable");
            App.Reset(); vm = Ready(true); w = Witness(); Pre(w, vm);
            typeof(RolloverFieldWitness).GetField("_text", BindingFlags.Instance | BindingFlags.NonPublic).SetValue(w, null);
            escaped = false; try { App.Emit(Condition, Frames, LogType.Error); } catch { escaped = true; }
            using (var d = Emit(w, "public-callback-fault")) T("actual public callback contains diagnostic failure", !escaped && Flag(d.RootElement, "diagnostic_fault") && Flag(d.RootElement, "inconclusive") && App.SubscriberCount == 0);
            App.Reset(); LogCapture.Instance = null; Logger.Listeners.Clear();
            var capture = LogCapture.Install("ByzantineSelfTest", true); capture.Dispose(); capture.Dispose();
            T("actual LogCapture disposal removes exact public delegate once", App.SubscriberCount == 0 && App.AddCalls == 1 && App.RemoveCalls == 1);
            LogCapture.Instance = null; Logger.Listeners.Clear(); App.Reset();
        }
        private static void BlockedRemoveCase()
        {
            App.Reset();
            var vm = Ready(true); var w = Witness(); Pre(w, vm); Event(w); Post(w, vm);
            App.RemoveEntered = new ManualResetEventSlim(false);
            App.RemoveRelease = new ManualResetEventSlim(false);
            Exception escaped = null;
            var remover = new Thread(() => { try { w.StopG0(); } catch (Exception ex) { escaped = ex; } }) { IsBackground = true };
            bool joined = false;
            remover.Start();
            try
            {
                bool entered = App.RemoveEntered.Wait(1000);
                T("owned remove reaches its bounded test gate", entered);
                if (entered)
                {
                    using (var d = Emit(w, "remove-in-progress"))
                    {
                        var r = d.RootElement;
                        T("WriteOnce returns while owned exact remove is still blocked", remover.IsAlive && !App.RemoveRelease.IsSet && App.SubscriberCount == 1 && App.RemoveCalls == 1);
                        T("in-progress removal freezes unavailable without a false detached claim", r.GetProperty("status").GetString() == "unavailable" && Flag(r, "inconclusive") && !Flag(r, "detached") && !Flag(r, "detach_failed") && Flag(r, "target_seen") && r.GetProperty("post_count").GetInt32() == 4);
                    }
                }
                else T("blocked-remove output prerequisite failed", false);
            }
            finally
            {
                App.RemoveRelease.Set();
                joined = remover.Join(2000);
                T("released owned removal joins without a subscription leak", joined && escaped == null && App.SubscriberCount == 0 && App.RemoveCalls == 1);
                App.Reset();
            }
        }
        private sealed class ForeignEventOwner
        {
            public static event App.LogCallback logMessageReceived { add { } remove { } }
        }
        private static int EscapedBytes(JsonElement value) => value.ValueKind == JsonValueKind.Null ? 0 : Encoding.UTF8.GetByteCount(value.GetRawText()) - 2;
        private static void BudgetCases()
        {
            var vm = Ready(true); var w = Witness(); Pre(w, vm);
            string condition = "raw \"\\\n\t snowman \u2603 " + new string('x', 4096);
            string stack = "raw \"\\\r\n\t musical \U0001D11E " + new string('y', 8192);
            for (int i = 0; i < 10; i++) w.ObserveUnityLog(condition, stack, LogType.Error, 20 + i, 2000 + i, 120 + i, 1);
            for (int i = 0; i < 10; i++) w.ObserveBepInExLog("Unity Log", "Error", condition + stack, 30 + i, 2010 + i, 130 + i, 1);
            using (var d = Emit(w, "raw-budget"))
            {
                var r = d.RootElement; int unity = 0, bep = 0; bool capped = true, rowCapped = true, original = true, truncated = true;
                foreach (var item in r.GetProperty("transport_candidates").EnumerateArray())
                {
                    if (item.GetProperty("origin").GetString() == "unity-preconversion")
                    {
                        unity++; original &= item.GetProperty("condition_original_length").GetInt32() == condition.Length && item.GetProperty("stack_original_length").GetInt32() == stack.Length;
                        truncated &= Flag(item, "condition_truncated") && Flag(item, "stack_truncated");
                    }
                    else if (item.GetProperty("origin").GetString() == "bepinex-converted") bep++;
                    else original = false;
                    capped &= EscapedBytes(item.GetProperty("condition_text")) <= 256 && EscapedBytes(item.GetProperty("stack_text")) <= 1024;
                    rowCapped &= Encoding.UTF8.GetByteCount(item.GetRawText()) <= 2048;
                }
                T("fixed raw transport slots retain three Unity and one Bep input", unity == 3 && bep == 1 && r.GetProperty("transport_candidates").GetArrayLength() == 4);
                T("raw escaped UTF8 budgets hold for quotes control and nonascii", capped);
                T("each full raw transport row including metadata stays within 2 KiB", rowCapped);
                T("raw original lengths and truncation survive fixed buffers", original && truncated);
                T("unmatched budget records never become a target", !Flag(r, "target_seen") && !Flag(r, "scalars_available"));
            }
            vm = Ready(true); w = Witness();
            for (int i = 0; i < 16; i++) w.Observe(vm, true, int.MaxValue - 20 + i, long.MaxValue - 100 + i, long.MaxValue - 100 + i, int.MaxValue);
            condition = new string('x', 4096); stack = new string('y', 8192);
            for (int i = 0; i < 3; i++) w.ObserveUnityLog(condition, stack, LogType.Error, int.MaxValue - 4, long.MaxValue - 60, long.MaxValue - 60, int.MaxValue);
            w.ObserveBepInExLog("Unity Log", "Error", condition + stack, int.MaxValue - 4, long.MaxValue - 60, long.MaxValue - 60, int.MaxValue);
            w.ObserveUnityLog(Condition, Frames, LogType.Exception, int.MaxValue - 4, long.MaxValue - 50, long.MaxValue - 50, int.MaxValue);
            for (int i = 0; i < 4; i++) w.Observe(vm, true, int.MaxValue - 3 + i, long.MaxValue - 49 + i, long.MaxValue - 49 + i, int.MaxValue);
            // Exercise the actual metadata-preserving formatter branch directly.
            // This is not a claim that natural bounded input exceeds the writer cap.
            string omitted = (string)typeof(RolloverFieldWitness).GetMethod("Format", BindingFlags.Instance | BindingFlags.NonPublic).Invoke(w, new object[] { false, true, false });
            using (var d = JsonDocument.Parse(omitted))
            {
                var r = d.RootElement; bool explicitOmission = true;
                foreach (var item in r.GetProperty("transport_candidates").EnumerateArray())
                    explicitOmission &= Flag(item, "omitted_by_output_budget") && Null(item, "condition_text") && Null(item, "stack_text") && item.GetProperty("condition_original_length").GetInt32() > 0 && Flag(item, "condition_truncated");
                T("actual omission formatter retains lengths and explicit flags", Flag(r, "output_budget_truncated") && explicitOmission && r.GetProperty("transport_candidates").GetArrayLength() == 4);
            }
            using (var d = Emit(w, "worst-output-budget"))
            {
                var r = d.RootElement; bool consistent = true;
                bool budgetTruncated = Flag(r, "output_budget_truncated");
                foreach (var item in r.GetProperty("transport_candidates").EnumerateArray())
                    consistent &= Flag(item, "omitted_by_output_budget") == budgetTruncated &&
                        (!budgetTruncated || (Null(item, "condition_text") && Null(item, "stack_text"))) &&
                        item.GetProperty("condition_original_length").GetInt32() > 0 &&
                        EscapedBytes(item.GetProperty("condition_text")) <= 256 && EscapedBytes(item.GetProperty("stack_text")) <= 1024;
                T("full maximum-width window remains an artifact with consistent budget flags", consistent && r.GetProperty("recent_count").GetInt32() == 16 && r.GetProperty("post_count").GetInt32() == 4 && Flag(r, "target_seen"));
            }
        }
        private static void UnicodePrefixCases()
        {
            const string pair = "\uD83D\uDE03";
            var vm = Ready(true); var w = Witness();
            string condition = new string('c', 244) + pair;
            string stack = new string('s', 1012) + pair;
            w.ObserveUnityLog(condition, stack, LogType.Error, 20, 2000, 120, 1);
            using (var d = Emit(w, "surrogate-pair-fit"))
            {
                var r = d.RootElement.GetProperty("transport_candidates")[0];
                T("valid surrogate pairs roundtrip together at both exact escaped caps", r.GetProperty("condition_text").GetString() == condition && r.GetProperty("stack_text").GetString() == stack && EscapedBytes(r.GetProperty("condition_text")) == 256 && EscapedBytes(r.GetProperty("stack_text")) == 1024);
                T("valid copied pairs keep original lengths without sanitization or truncation", r.GetProperty("condition_original_length").GetInt32() == condition.Length && r.GetProperty("stack_original_length").GetInt32() == stack.Length && !Flag(r, "condition_prefix_sanitized") && !Flag(r, "stack_prefix_sanitized") && !Flag(r, "condition_truncated") && !Flag(r, "stack_truncated"));
            }
            for (int remaining = 6; remaining <= 11; remaining++)
            {
                vm = Ready(true); w = Witness();
                string conditionPrefix = new string('c', 256 - remaining);
                string stackPrefix = new string('s', 1024 - remaining);
                condition = conditionPrefix + pair; stack = stackPrefix + pair;
                w.ObserveUnityLog(condition, stack, LogType.Error, 20, 2000, 120, 1);
                using (var d = Emit(w, "surrogate-pair-refused-" + remaining.ToString(CultureInfo.InvariantCulture)))
                {
                    var r = d.RootElement.GetProperty("transport_candidates")[0];
                    T("surrogate pair is wholly refused with " + remaining + " escaped bytes remaining", r.GetProperty("condition_text").GetString() == conditionPrefix && r.GetProperty("stack_text").GetString() == stackPrefix && Flag(r, "condition_truncated") && Flag(r, "stack_truncated") && !Flag(r, "condition_prefix_sanitized") && !Flag(r, "stack_prefix_sanitized") && r.GetProperty("condition_original_length").GetInt32() == condition.Length && r.GetProperty("stack_original_length").GetInt32() == stack.Length);
                }
            }
            vm = Ready(true); w = Witness();
            condition = "C\uD800D"; stack = "S\uDC00T";
            w.ObserveUnityLog(condition, stack, LogType.Error, 20, 2000, 120, 1);
            using (var d = Emit(w, "unpaired-prefix-replacement"))
            {
                var r = d.RootElement.GetProperty("transport_candidates")[0];
                T("originally unpaired copied units parse as replacement characters", r.GetProperty("condition_text").GetString() == "C\uFFFDD" && r.GetProperty("stack_text").GetString() == "S\uFFFDT");
                T("replacement flags describe copied prefixes while original lengths remain intact", Flag(r, "condition_prefix_sanitized") && Flag(r, "stack_prefix_sanitized") && !Flag(r, "condition_truncated") && !Flag(r, "stack_truncated") && r.GetProperty("condition_original_length").GetInt32() == 3 && r.GetProperty("stack_original_length").GetInt32() == 3);
            }
            vm = Ready(true); w = Witness();
            condition = new string('c', 256) + "\uD800"; stack = new string('s', 1024) + "\uDC00";
            w.ObserveUnityLog(condition, stack, LogType.Error, 20, 2000, 120, 1);
            using (var d = Emit(w, "uncopied-tail-validity-unknown"))
            {
                var r = d.RootElement.GetProperty("transport_candidates")[0];
                T("uncopied invalid tail does not claim copied-prefix sanitization", r.GetProperty("condition_text").GetString() == new string('c', 256) && r.GetProperty("stack_text").GetString() == new string('s', 1024) && !Flag(r, "condition_prefix_sanitized") && !Flag(r, "stack_prefix_sanitized") && Flag(r, "condition_truncated") && Flag(r, "stack_truncated") && r.GetProperty("condition_original_length").GetInt32() == 257 && r.GetProperty("stack_original_length").GetInt32() == 1025);
            }
        }
        private static void AuditCallSites()
        {
            using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("ByzantineSelfTest.GuardTests.SelfTestRunSource"))
            using (var reader = new StreamReader(stream))
            {
                string source = reader.ReadToEnd();
                int tick = source.IndexOf("private void Tick()", StringComparison.Ordinal);
                int read = source.IndexOf("var vm = ViewModelReadiness.ReadLoaded();", tick, StringComparison.Ordinal);
                int observe = source.IndexOf("Capture.RolloverWitness?.Observe(vm,", tick, StringComparison.Ordinal);
                int finish = source.IndexOf("internal void Finish(", StringComparison.Ordinal);
                int emit = source.IndexOf("Capture.RolloverWitness?.WriteOnce(Ev.PathOf(\"rollover-witness.json\"))", StringComparison.Ordinal);
                int end = source.IndexOf("Ev.End();", finish, StringComparison.Ordinal);
                T("embedded actual Tick reuses its existing guarded read", read >= 0 && observe > read && observe - read < 250);
                T("embedded actual Finish emits available witness before END", finish >= 0 && emit > finish && end > emit);
                int graphics = source.IndexOf("if (graphicsStage)", observe, StringComparison.Ordinal);
                int notDue = source.IndexOf("if (now < _next)", tick, StringComparison.Ordinal);
                int notDueReturn = source.IndexOf("return;", notDue, StringComparison.Ordinal);
                int notDueProgress = source.IndexOf("TickGraphicsStartup();", notDue, StringComparison.Ordinal);
                T("embedded actual due graphics dispatch follows common witness sample", observe > tick && graphics > observe);
                T("embedded actual nondue graphics frame still advances graphics progress", notDue > tick && notDueProgress > notDue && notDueProgress < notDueReturn && notDueReturn < read);
                int arm = source.IndexOf("internal static void Arm(", StringComparison.Ordinal);
                int begin = source.IndexOf("private void Begin(", arm, StringComparison.Ordinal);
                string armSource = source.Substring(arm, begin - arm);
                T("embedded actual Arm failure stops partially installed G0 witness", armSource.Contains("catch") && armSource.Contains("LogCapture.Instance") && armSource.Contains("StopG0()") && armSource.Contains("throw;"));
                int done = source.IndexOf("_done = true;", finish, StringComparison.Ordinal);
                int stop = source.IndexOf("StopG0()", done, StringComparison.Ordinal);
                int stageDone = source.IndexOf("_stage = Stage.Done;", done, StringComparison.Ordinal);
                T("embedded actual Finish stops G0 transport before remaining cleanup", done > finish && stop > done && stop < stageDone && stop < emit);
            }
        }
    }
}
