using System;
using System.IO;
using System.Reflection;

// Only the named singleton contract is doubled. The production helper below is
// compiled from runtime/selftest/src/ViewModelReadiness.cs, without Unity/game execution.
namespace CrusaderDE
{
    internal sealed class HUD_Main
    {
        public override int GetHashCode() => throw new InvalidOperationException("HUD hash override must not run");
        public override bool Equals(object value) => throw new InvalidOperationException("HUD equality must not run");
        public static bool operator ==(HUD_Main a, HUD_Main b) => throw new InvalidOperationException("HUD operator must not run");
        public static bool operator !=(HUD_Main a, HUD_Main b) => throw new InvalidOperationException("HUD operator must not run");
    }
    internal sealed class MainViewModel
    {
        public static bool viewModelLoaded;
        internal static int GetterCalls, Constructions;
        private static MainViewModel instance;
        internal static MainViewModel Published { get { return instance; } set { instance = value; } }
        internal static Exception GetterFailure;
        internal static bool ReturnNull;
        public HUD_Main HUDmain;
        private bool _show_HUD_Troops;
        private int xThreadStruct, xThreadSiegeStruct;
        private string xThreadString = "";
        internal bool ConfigureRollover(bool show, int structure, int siege, string text)
        {
            _show_HUD_Troops = show; xThreadStruct = structure; xThreadSiegeStruct = siege; xThreadString = text;
            return _show_HUD_Troops == show && xThreadStruct == structure && xThreadSiegeStruct == siege && ReferenceEquals(xThreadString, text);
        }

        internal MainViewModel() { Constructions++; }
        internal static MainViewModel Instance
        {
            get
            {
                GetterCalls++;
                if (GetterFailure != null) throw GetterFailure;
                if (ReturnNull) return null;
                return instance ?? (instance = new MainViewModel());
            }
        }
        internal static void Reset(bool loaded)
        {
            viewModelLoaded = loaded;
            GetterCalls = Constructions = 0;
            Published = null; GetterFailure = null; ReturnNull = false;
        }
    }
}

namespace ByzantineSelfTest.GuardTests
{
    internal static class ViewModelReadinessTests
    {
        private static int passed, failed;
        private const string Call = "ViewModelReadiness.ReadLoaded()";
        private const string Lazy = "global::CrusaderDE.MainViewModel.Instance";
        private static void T(string name, bool ok)
        {
            if (ok) passed++; else failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} VIEWMODEL {name}");
        }
        internal static (int Passed, int Failed) Run()
        {
            passed = failed = 0;
            varTypeReset(false);
            T("unavailable returns null", ViewModelReadiness.ReadLoaded() == null);
            T("unavailable never invokes lazy accessor", CrusaderDE.MainViewModel.GetterCalls == 0);
            T("unavailable never constructs singleton", CrusaderDE.MainViewModel.Constructions == 0);
            CrusaderDE.MainViewModel.GetterFailure = new InvalidOperationException("must never run");
            T("unavailable throwing accessor is not touched", ViewModelReadiness.ReadLoaded() == null && CrusaderDE.MainViewModel.GetterCalls == 0);

            varTypeReset(true);
            T("loaded flag without published instance returns null", ViewModelReadiness.ReadLoaded() == null);
            T("loaded flag without published instance never invokes lazy accessor", CrusaderDE.MainViewModel.GetterCalls == 0);
            T("loaded flag without published instance never constructs singleton", CrusaderDE.MainViewModel.Constructions == 0);
            var published = new CrusaderDE.MainViewModel();
            CrusaderDE.MainViewModel.Published = published;
            CrusaderDE.MainViewModel.Constructions = 0;
            T("later publication is observed without caching null", ReferenceEquals(ViewModelReadiness.ReadLoaded(), published));
            T("available never invokes lazy accessor", CrusaderDE.MainViewModel.GetterCalls == 0);
            T("available published object is not reconstructed", CrusaderDE.MainViewModel.Constructions == 0);
            CrusaderDE.MainViewModel.viewModelLoaded = false;
            T("unavailable again defers without accessor", ViewModelReadiness.ReadLoaded() == null && CrusaderDE.MainViewModel.GetterCalls == 0);

            varTypeReset(true); CrusaderDE.MainViewModel.ReturnNull = true;
            T("unpublished null remains null without accessor", ViewModelReadiness.ReadLoaded() == null && CrusaderDE.MainViewModel.GetterCalls == 0 && CrusaderDE.MainViewModel.Constructions == 0);
            varTypeReset(true);
            var fault = new InvalidOperationException("lazy accessor must never run");
            CrusaderDE.MainViewModel.GetterFailure = fault;
            Exception observed = null;
            CrusaderDE.MainViewModel result = null;
            try { result = ViewModelReadiness.ReadLoaded(); } catch (Exception ex) { observed = ex; }
            T("loaded unpublished state never touches throwing accessor", observed == null && result == null && CrusaderDE.MainViewModel.GetterCalls == 0 && CrusaderDE.MainViewModel.Constructions == 0);

            // Calibration: the same fake accessor really is constructing when called early.
            varTypeReset(false);
            var unsafeEarly = CrusaderDE.MainViewModel.Instance;
            T("unguarded early accessor is a constructing counterexample", unsafeEarly != null && CrusaderDE.MainViewModel.GetterCalls == 1 && CrusaderDE.MainViewModel.Constructions == 1);
            AuditActualProductionCallSites();
            Console.WriteLine($"ViewModelReadinessTests: {passed} PASS, {failed} FAIL");
            return (passed, failed);
        }
        private static void varTypeReset(bool loaded) { CrusaderDE.MainViewModel.Reset(loaded); }
        private static int Count(string text, string value)
        {
            int count = 0, at = 0;
            while ((at = text.IndexOf(value, at, StringComparison.Ordinal)) >= 0) { count++; at += value.Length; }
            return count;
        }
        private static string Block(string text, string start, string end)
        {
            int a = text.IndexOf(start, StringComparison.Ordinal);
            if (a < 0 || text.IndexOf(start, a + start.Length, StringComparison.Ordinal) >= 0) return "";
            int b = text.IndexOf(end, a + start.Length, StringComparison.Ordinal);
            return b < 0 ? "" : text.Substring(a, b - a);
        }
        private static bool Integrated(string text)
        {
            return Count(text, Lazy) == 0 && Count(text, Call) == 2 &&
                Count(Block(text, "private void Tick()", "private bool GraphicsMenuReady()"), Call) == 1 &&
                Count(Block(text, "private GraphicsMenuSnapshot ReadGraphicsMenuSnapshot()", "private void ReportGraphicsMenuSnapshot(string reason)"), Call) == 1;
        }
        private static void AuditActualProductionCallSites()
        {
            using (Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("ByzantineSelfTest.GuardTests.SelfTestRunSource"))
            {
                T("actual production source is embedded and bounded", stream != null && stream.Length > 0 && stream.Length <= 131072);
                if (stream == null || stream.Length > 131072) return;
                string text;
                using (var reader = new StreamReader(stream)) text = reader.ReadToEnd();
                T("both actual production observers invoke the guarded helper", Integrated(text));
                T("original unavailable HUD readiness criteria remain", text.Contains("vm == null || !global::CrusaderDE.MainViewModel.viewModelLoaded || vm.HUDmain == null || vm.IngameUI == null ||"));
                string preimage = text.Replace(Call, Lazy);
                T("old actual unguarded call-site shape is rejected", !Integrated(preimage));
                string bypass = text.Replace("var vm = " + Call + ";", "var vm = " + Lazy + ";");
                T("a direct-accessor bypass at either observer is rejected", !Integrated(bypass));
            }
        }
    }
}
