using System;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text.Json;
using System.Threading;
using BepInEx.Logging;
using VM = CrusaderDE.MainViewModel;

namespace ByzantineSelfTest.GuardTests
{
    // Compiles the actual helper AND actual LogCapture, with only their declared
    // game/logger boundary doubled. These are managed host tests, not a Mono run.
    internal static class RolloverFieldWitnessTests
    {
        private static int passed, failed, serial;
        private static string output;
        private const string Stack = "NullReferenceException: Object reference not set to an instance of an object\r\n  at CrusaderDE.MainViewModel.CrossThreadRolloverUpdate () [0x00015] in <29ade4eff587422fa1ebf81dff066e0a>:0 \r\n  at FatControler.Update () [0x004ab] in <29ade4eff587422fa1ebf81dff066e0a>:0 \r\n";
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
            w.ObserveLog("Unity Log", "Error", Stack, frame, 2000, stamp, thread);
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
            var w = new RolloverFieldWitness(); Pre(w, vm, 20); Event(w); Event(w); Post(w, vm, 8);
            T("callback and samples never touch lazy accessor or constructor", VM.GetterCalls == 0 && VM.Constructions == 0);
            T("no event-side formatting or file writes", Directory.GetFiles(output).Length == 0);
            using (var d = Emit(w, "stable"))
            {
                var r = d.RootElement;
                T("exact metadata available with fixed issue token", Flag(r, "contract_available") && r.GetProperty("contract_issue").GetString() == "none");
                T("bounded recent 16 and post 4", r.GetProperty("recent_count").GetInt32() == 16 && r.GetProperty("post_count").GetInt32() == 4);
                T("ring trims oldest and keeps chronological records", r.GetProperty("recent")[0].GetProperty("frame").GetInt32() == 4 && r.GetProperty("recent")[15].GetProperty("frame").GetInt32() == 19);
                T("repeat match counted without recapture", r.GetProperty("matching_logs").GetInt32() == 2);
                T("stable complete same-thread window has no reported transition", !Flag(r, "state_transition") && !Flag(r, "inconclusive"));
                T("event-only private scalar facts match", Flag(r, "scalars_available") && !Flag(r, "show_hud_troops") && r.GetProperty("structure").GetInt32() == 7 && r.GetProperty("siege_structure").GetInt32() == 80);
                T("string contents absent, only null and length retained", !d.RootElement.GetRawText().Contains("PRIVATE-CONTENT-SENTINEL") && !Flag(r, "string_null") && r.GetProperty("string_length").GetInt32() == 24);
                T("different read scopes do not count as transitions", r.GetProperty("recent")[0].GetProperty("read_scope").GetInt32() == 1 && r.GetProperty("at_log").GetProperty("read_scope").GetInt32() == 2);
                T("no per-sample private scalar expansion", !r.GetProperty("recent")[0].TryGetProperty("structure", out _));
            }
            T("second output attempt refused", !w.WriteOnce(Path.Combine(output, "must-not-exist.json")) && !File.Exists(Path.Combine(output, "must-not-exist.json")));

            VM.Reset(true); w = new RolloverFieldWitness(); Pre(w, null); Event(w); Post(w, null);
            using (var d = Emit(w, "unpublished"))
            {
                var r = d.RootElement;
                T("true flag unpublished callback returns null without lazy construction", Flag(r.GetProperty("at_log"), "vm_null") && VM.GetterCalls == 0 && VM.Constructions == 0);
                T("unavailable callback scalar facts serialize null and inconclusive", !Flag(r, "scalars_available") && Flag(r, "inconclusive") && Null(r, "show_hud_troops") && Null(r, "structure") && Null(r, "string_length"));
                T("unread HUD and absent identity tags are null", Null(r.GetProperty("at_log"), "hud_null") && Null(r.GetProperty("at_log"), "vm_identity_tag"));
            }
            VM.Reset(false); w = new RolloverFieldWitness(); Pre(w, null); Event(w); Post(w, null);
            using (var d = Emit(w, "not-loaded"))
            {
                var at = d.RootElement.GetProperty("at_log");
                T("false loaded flag does not read static instance", !Flag(at, "loaded") && at.GetProperty("read_scope").GetInt32() == 0 && Null(at, "vm_null") && Null(at, "hud_null") && VM.GetterCalls == 0 && VM.Constructions == 0);
            }
            vm = Ready(); vm.ConfigureRollover(true, -7, 84, null); w = new RolloverFieldWitness(); Pre(w, vm); Event(w); Post(w, vm);
            using (var d = Emit(w, "null-hud-string"))
            {
                var r = d.RootElement;
                T("HUD managed-null is distinct from VM absence", !Flag(r.GetProperty("at_log"), "vm_null") && Flag(r.GetProperty("at_log"), "hud_null") && Null(r.GetProperty("at_log"), "hud_identity_tag"));
                T("true branch raw fields and string-null are recorded", Flag(r, "show_hud_troops") && r.GetProperty("structure").GetInt32() == -7 && Flag(r, "string_null") && Null(r, "string_length"));
            }
            vm = Ready(true); w = new RolloverFieldWitness(); Pre(w, vm); Event(w); vm.HUDmain = null; Post(w, vm);
            using (var d = Emit(w, "hud-transition")) T("HUD availability transition marks inconclusive", Flag(d.RootElement, "state_transition") && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = new RolloverFieldWitness(); Pre(w, vm); VM.Published = new VM(); Event(w); Post(w, VM.Published);
            using (var d = Emit(w, "vm-transition")) T("VM identity transition marks inconclusive", Flag(d.RootElement, "state_transition") && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = new RolloverFieldWitness(); Pre(w, vm); VM.viewModelLoaded = false; Event(w); Post(w, null);
            using (var d = Emit(w, "loaded-transition")) T("loaded transition marks inconclusive", Flag(d.RootElement, "state_transition") && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = new RolloverFieldWitness(); Pre(w, vm); Event(w); Post(w, vm, 1);
            using (var d = Emit(w, "partial")) T("partial post window records actual count and inconclusive", d.RootElement.GetProperty("post_count").GetInt32() == 1 && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = new RolloverFieldWitness(); Pre(w, vm, 2);
            using (var d = Emit(w, "no-target")) T("Finish without target emits available recent and null event", !Flag(d.RootElement, "target_seen") && d.RootElement.GetProperty("recent_count").GetInt32() == 2 && Null(d.RootElement, "at_log") && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = new RolloverFieldWitness(); Event(w); Post(w, vm);
            using (var d = Emit(w, "no-pre")) T("no pre-event sample is explicit inconclusive", Flag(d.RootElement, "no_pre_sample") && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = new RolloverFieldWitness(); Pre(w, vm); Event(w, 20, 120, 2); Post(w, vm);
            using (var d = Emit(w, "other-thread")) T("other callback managed thread is inconclusive", Flag(d.RootElement, "other_thread") && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = new RolloverFieldWitness(); Pre(w, vm); Event(w); w.Observe(vm, true, 21, 2001, 119, 1); Post(w, vm);
            using (var d = Emit(w, "order")) T("post earlier than event is inconclusive", Flag(d.RootElement, "out_of_order") && Flag(d.RootElement, "inconclusive"));

            vm = Ready(true); w = new RolloverFieldWitness(); Pre(w, vm); Event(w); w.Observe(vm, false, 21, 2001, 121, 1); Post(w, vm);
            using (var d = Emit(w, "inconsistent")) T("loaded flag and reused VM result inconsistency is explicit", Flag(d.RootElement, "inconsistent_sample") && Flag(d.RootElement, "inconclusive"));
            vm = Ready(true); w = new RolloverFieldWitness(); Pre(w, vm);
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
            vm = Ready(true); w = new RolloverFieldWitness(); Pre(w, vm, 100);
            long allocated = GC.GetAllocatedBytesForCurrentThread();
            for (int i = 0; i < 1000; i++) w.Observe(vm, true, i + 100, 1000 + i, 1000 + i, 1);
            allocated = GC.GetAllocatedBytesForCurrentThread() - allocated;
            T("warmed managed-host sample loop allocates zero bytes", allocated == 0);
            using (var d = Emit(w, "allocation")) T("sample allocation test remains non-causal diagnostic", !Flag(d.RootElement, "target_seen"));

            // Exercise actual LogCapture placement before its unchanged Byzantine filter.
            VM vmLog = Ready(true); LogCapture.Instance = null; Logger.Listeners.Clear();
            var capture = LogCapture.Install("ByzantineSelfTest", true);
            int currentThread = Thread.CurrentThread.ManagedThreadId;
            capture.RolloverWitness.Observe(vmLog, true, 1, DateTime.UtcNow.Ticks, LogCapture.Clock.ElapsedTicks, currentThread);
            SelfTestDriver.FrameNumber = 2;
            capture.LogEvent(null, new LogEventArgs(Stack, LogLevel.Error, new ManualLogSource("Unity Log")));
            T("actual stock raw count retained without adding filtered captured line", capture.CountsSnapshot()["Unity Log"][1] == 1 && capture.Lines().Count == 0);
            capture.LogEvent(null, new LogEventArgs("Byzantine existing companion failure", LogLevel.Error, new ManualLogSource("Unity Log")));
            T("existing Byzantine cross-source error behavior retained", capture.Lines().Count == 1 && capture.Lines()[0].Cross);
            bool callbackEscaped = false;
            try { capture.LogEvent(null, new LogEventArgs(new ThrowingText(), LogLevel.Error, new ManualLogSource("Unity Log"))); } catch { callbackEscaped = true; }
            T("actual callback contains existing text-conversion fault", !callbackEscaped && capture.CountsSnapshot()["Unity Log"][1] == 3);
            using (var d = Emit(capture.RolloverWitness, "actual-logcapture")) T("actual callback reached witness before stock filter", Flag(d.RootElement, "target_seen") && d.RootElement.GetProperty("matching_logs").GetInt32() == 1);
            LogCapture.Instance = null; Logger.Listeners.Clear();

            vm = Ready(true); var concurrent = new RolloverFieldWitness(); Exception escapedA = null, escapedB = null;
            var a = new Thread(() => { try { for (int i = 0; i < 32; i++) concurrent.Observe(vm, true, i, i, i, Thread.CurrentThread.ManagedThreadId); } catch (Exception ex) { escapedA = ex; } });
            var b = new Thread(() => { try { for (int i = 0; i < 4; i++) concurrent.ObserveLog("Unity Log", "Error", Stack, i, i, i, Thread.CurrentThread.ManagedThreadId); } catch (Exception ex) { escapedB = ex; } });
            a.Start(); b.Start(); bool joinedA = a.Join(2000), joinedB = b.Join(2000);
            T("concurrent producers finish without escaping callback faults", joinedA && joinedB && escapedA == null && escapedB == null);
            using (var d = Emit(concurrent, "concurrent")) T("concurrent record bounds and inconclusive status", d.RootElement.GetProperty("recent_count").GetInt32() <= 16 && d.RootElement.GetProperty("post_count").GetInt32() <= 4 && Flag(d.RootElement, "inconclusive"));
            AuditCallSites();
            Console.WriteLine($"RolloverFieldWitnessTests: {passed} PASS, {failed} FAIL");
            return (passed, failed);
        }
        private sealed class ThrowingText { public override string ToString() => throw new InvalidOperationException("test-only text conversion"); }
        private static void AuditCallSites()
        {
            using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("ByzantineSelfTest.GuardTests.SelfTestRunSource"))
            using (var reader = new StreamReader(stream))
            {
                string source = reader.ReadToEnd();
                int read = source.IndexOf("var vm = ViewModelReadiness.ReadLoaded();", StringComparison.Ordinal);
                int observe = source.IndexOf("Capture.RolloverWitness?.Observe(vm,", StringComparison.Ordinal);
                int finish = source.IndexOf("internal void Finish(", StringComparison.Ordinal);
                int emit = source.IndexOf("Capture.RolloverWitness?.WriteOnce(Ev.PathOf(\"rollover-witness.json\"))", StringComparison.Ordinal);
                int end = source.IndexOf("Ev.End();", finish, StringComparison.Ordinal);
                T("embedded actual Tick reuses its existing guarded read", read >= 0 && observe > read && observe - read < 250);
                T("embedded actual Finish emits available witness before END", finish >= 0 && emit > finish && end > emit);
            }
        }
    }
}
