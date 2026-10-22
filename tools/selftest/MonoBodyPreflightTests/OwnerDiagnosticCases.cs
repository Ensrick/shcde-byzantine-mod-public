// SOURCE ONLY. Production-linked owner diagnostic tests; no selected DDS/Hook target invocation.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using ByzantineSelfTest;
using Snapshot = ByzantineSelfTest.S1DdsLoadedBodyPreflight.OwnerDiagnostics;
using Text = ByzantineSelfTest.S1DdsLoadedBodyPreflight.OwnerText;

internal static class OwnerDiagnosticCases
{
    private static int _passed;
    internal static int Run()
    {
        Case("01-real-owned-assembly-values", () => {
            Assembly a = typeof(OwnerDiagnosticCases).Assembly;
            Snapshot d = S1DdsLoadedBodyPreflight.CaptureOwnerDiagnostics(a, Path.GetDirectoryName(a.Location), Path.GetFileName(a.Location));
            string[] values = { a.Location, a.CodeBase, a.ManifestModule.FullyQualifiedName, a.ManifestModule.ScopeName, a.FullName, a.ManifestModule.ModuleVersionId.ToString(), Path.GetFullPath(a.Location) };
            Text[] fields = Fields(d);
            for (int i = 0; i < values.Length; i++) { Check(values[i].Length <= 512); Check(fields[i].Value == values[i] && fields[i].State == (values[i].Length == 0 ? "empty" : "value") && fields[i].Length == values[i].Length); }
        });
        Case("02-empty-null-unselected-not-inferred", () => {
            var d = S1DdsLoadedBodyPreflight.ReadOwnerDiagnostics(() => "", () => null, null, () => "actual-scope", () => "actual-identity", () => "actual-mvid", () => "expected-path");
            Check(d.Location.State == "empty" && d.Location.Value == "" && d.Location.Length == 0);
            Check(d.CodeBase.State == "null" && d.CodeBase.Value == null && d.CodeBase.Length == -1);
            Check(d.ModulePath.State == "not-selected" && d.ModulePath.Value == null && d.ModulePath.Length == -1);
            Check(d.Identity.Value == "actual-identity" && d.ExpectedPath.Value == "expected-path");
        });
        Case("03-each-getter-fault-is-independent", () => {
            for (int failed = 0; failed < 7; failed++) {
                int[] calls = new int[7]; var getters = new Func<string>[7];
                for (int i = 0; i < getters.Length; i++) { int index = i; getters[i] = () => { calls[index]++; if (index == failed) throw new InvalidOperationException("Unreported fixture sentinel and path."); return "actual-" + index; }; }
                Snapshot d = S1DdsLoadedBodyPreflight.ReadOwnerDiagnostics(getters[0], getters[1], getters[2], getters[3], getters[4], getters[5], getters[6]);
                Text[] fields = Fields(d);
                for (int i = 0; i < 7; i++) { Check(calls[i] == 1); Check(fields[i].State == (i == failed ? "read-error" : "value")); Check(fields[i].Value == (i == failed ? null : "actual-" + i)); }
            }
        });
        Case("04-bounded-512-and-original-length", () => {
            var d = S1DdsLoadedBodyPreflight.ReadOwnerDiagnostics(() => new string('a', 511), () => new string('b', 512), () => new string('c', 513), () => "scope", () => "id", () => "mvid", () => new string('p', 1024));
            Check(d.Location.State == "value" && d.Location.Value.Length == 511 && d.Location.Length == 511);
            Check(d.CodeBase.State == "value" && d.CodeBase.Value.Length == 512 && d.CodeBase.Length == 512);
            Check(d.ModulePath.State == "truncated" && d.ModulePath.Value == new string('c', 512) && d.ModulePath.Length == 513);
            Check(d.ExpectedPath.State == "truncated" && d.ExpectedPath.Value.Length == 512 && d.ExpectedPath.Length == 1024);
        });
        Case("05-observed-versus-expected-distinct", () => {
            var d = S1DdsLoadedBodyPreflight.ReadOwnerDiagnostics(() => "actual-location", () => "actual-codebase", () => "actual-module", () => "actual-scope", () => "actual-id", () => "actual-mvid", () => "expected-canonical");
            Check(d.Location.Value == "actual-location" && d.CodeBase.Value == "actual-codebase" && d.ModulePath.Value == "actual-module" && d.ScopeName.Value == "actual-scope" && d.Identity.Value == "actual-id" && d.Mvid.Value == "actual-mvid" && d.ExpectedPath.Value == "expected-canonical");
        });
        Case("06-actual-entry-six-owner-rows-refuses", () => {
            Check(!AppDomain.CurrentDomain.GetAssemblies().Any(a => a.GetName().Name == "ByzantineUnits"));
            var run = new SelfTestRun(true); SelfTestRun.Current = run;
            Check(!S1DdsLoadedBodyPreflight.Run(run) && run.Ev.Passes == 0 && run.Ev.Failures == 1);
            var owners = run.Ev.Rows.Where(row => Equals(row["type"], "s1-dds-owner")).ToArray(); Check(owners.Length == 6);
            var missing = owners.Single(row => Equals(row["owner"], "ByzantineUnits"));
            Check(Equals(missing["loaded_count"], 0) && Equals(missing["actual_assembly_location_state"], "not-selected") && missing["actual_assembly_location"] == null);
            Check(Equals(missing["expected_canonical_path"], Path.GetFullPath(Path.Combine(run.GameRoot, @"BepInEx\plugins\ByzantineUnits\ByzantineUnits.dll"))));
            foreach (var row in owners) foreach (string key in new[] { "actual_assembly_location", "actual_assembly_codebase", "actual_module_fully_qualified_name", "actual_module_scope_name", "actual_assembly_identity", "actual_module_mvid", "expected_canonical_path" }) { Check(row.ContainsKey(key) && row.ContainsKey(key + "_state") && row.ContainsKey(key + "_length")); Check(row[key] == null || ((string)row[key]).Length <= 512); }
            var terminal = run.Ev.Rows.Single(row => Equals(row["type"], "s1-dds-preflight"));
            Check(Equals(terminal["stage"], "owners") && Equals(terminal["helper_entered"], false) && Equals(terminal["helper_returned"], false));
            SelfTestRun.Current = null;
        });
        Case("07-defensive-default-off-no-owner-read", () => {
            var run = new SelfTestRun(false); SelfTestRun.Current = run;
            Check(!S1DdsLoadedBodyPreflight.Run(run) && run.Ev.Rows.Count == 1 && run.Ev.Failures == 1);
            Check(Equals(run.Ev.Rows[0]["stage"], "activation") && Equals(run.Ev.Rows[0]["helper_entered"], false)); SelfTestRun.Current = null;
        });
        Case("08-unchanged-strict-owner-path-admission", StrictPath);
        Case("09-selected-config-positive", () => { var values = Parse(ValidConfig); Check(values.Length == 6 && values[0] == "false" && values[2] == "true" && values[3] == "UnityEngine.CoreModule.dll" && values[5] == ".cctor"); });
        Case("10-effective-values-not-whole-config-hash", () => {
            Parse("# changed unrelated save text\n[Logging]\nLogLevels=Info\n" + ValidConfig);
            Parse("\ufeff" + ValidConfig.Replace("false", "FALSE").Replace("true", "True"));
            Parse(ValidConfig.Replace("DumpAssemblies=false", " DumpAssemblies = false "));
        });
        Case("11-each-selected-value-refuses-drift", () => {
            foreach (string setting in new[] { "DumpAssemblies=false", "LoadDumpedAssemblies=false", "ApplyRuntimePatches=true", "Assembly=UnityEngine.CoreModule.dll", "Type=Application", "Method=.cctor" })
                RefuseConfig(ValidConfig.Replace(setting, setting.Substring(0, setting.IndexOf('=') + 1) + "wrong"), "selected-config-value");
        });
        Case("12-each-selected-key-is-required", () => {
            foreach (string setting in new[] { "DumpAssemblies=false", "LoadDumpedAssemblies=false", "ApplyRuntimePatches=true", "Assembly=UnityEngine.CoreModule.dll", "Type=Application", "Method=.cctor" })
                RefuseConfig(ValidConfig.Replace(setting + "\n", ""), "selected-config-missing");
        });
        Case("13-selected-duplicates-refuse", () => {
            foreach (string setting in new[] { "DumpAssemblies=false", "LoadDumpedAssemblies=false", "ApplyRuntimePatches=true", "Assembly=UnityEngine.CoreModule.dll", "Type=Application", "Method=.cctor" })
                RefuseConfig(ValidConfig.Replace(setting + "\n", setting + "\n" + setting + "\n"), "selected-config-duplicate");
            RefuseConfig(ValidConfig + "[Preloader]\nDumpAssemblies=false\n", "selected-config-duplicate");
            RefuseConfig(ValidConfig + "[Preloader.Entrypoint]\nMethod=.cctor\n", "selected-config-duplicate");
        });
        Case("14-malformed-selected-section-refuses", () => {
            RefuseConfig(ValidConfig.Replace("[Preloader]", "[ Preloader ]"), "selected-config-format");
            RefuseConfig(ValidConfig.Replace("[Preloader]", "[Preloader"), "selected-config-format");
            RefuseConfig(ValidConfig.Replace("DumpAssemblies=false", "DumpAssemblies"), "selected-config-format");
            RefuseConfig(ValidConfig + "\0", "selected-config-format");
        });
        Case("15-config-input-and-line-bounds", () => {
            RefuseConfigBytes(new byte[] { 0xff }, "selected-config-format");
            RefuseConfigBytes(new byte[0], "selected-config-size"); RefuseConfigBytes(new byte[65537], "selected-config-size");
            RefuseConfig(ValidConfig + new string('a', 2049), "selected-config-format");
            RefuseConfig(ValidConfig + string.Concat(Enumerable.Repeat("# line\n", 2049)), "selected-config-format");
        });
        Case("16-unique-loader-required-no-load-fallback", () => {
            Assembly own = typeof(OwnerDiagnosticCases).Assembly; string name = own.GetName().Name;
            Check(ReferenceEquals(S1DdsLoadedBodyPreflight.RequireUniqueLoadedOwner(new[] { own }, name), own));
            RefuseAction(() => S1DdsLoadedBodyPreflight.RequireUniqueLoadedOwner(new Assembly[0], name), name, "loader-not-loaded");
            RefuseAction(() => S1DdsLoadedBodyPreflight.RequireUniqueLoadedOwner(new[] { own, own }, name), name, "loader-duplicate");
        });
        Case("17-explicit-core-mode-and-other-five-path-mode", () => {
            var run = new SelfTestRun(true); SelfTestRun.Current = run; Check(!S1DdsLoadedBodyPreflight.Run(run));
            var owners = run.Ev.Rows.Where(row => Equals(row["type"], "s1-dds-owner")).ToArray(); Check(owners.Length == 6);
            foreach (var row in owners) {
                bool core = Equals(row["owner"], "UnityEngine.CoreModule");
                Check(Equals(row["owner_mode"], core ? "qualified-preloader-rewritten-core" : "canonical-location") && Equals(row["loaded_image_sha256_checked"], false) && Equals(row["disk_verification_kind"], "canonical-file-size-and-sha256") && Equals(row["disk_sha256_scope"], "canonical-disk-file"));
            }
            Check(DdsFactoryLoadedBodies.Calls == 0); SelfTestRun.Current = null;
        });
        Case("18-exact-parameters-and-known-token-no-fallback", () => {
            // Owned fake Raw takes Int64 (a possible default-binder widening), which must
            // refuse the exact signature. Fake Apply is exact but has the wrong token.
            // Real finalized two-token positive proof belongs to the separate body host.
            Module own = typeof(OwnerDiagnosticCases).Module;
            RefuseAction(() => S1DdsLoadedBodyPreflight.ResolveRewrittenCoreTarget(own, false), "UnityEngine.CoreModule", "rewritten-target-signature");
            RefuseAction(() => S1DdsLoadedBodyPreflight.ResolveRewrittenCoreTarget(own, true), "UnityEngine.CoreModule", "rewritten-target-token");
            Check(DdsFactoryLoadedBodies.Calls == 0);
        });
        Console.WriteLine("OWNER_DIAGNOSTIC_SUMMARY groups=18 passed=" + _passed + " failed=" + (18 - _passed) + " selected_target_calls=0 hooks=0 comparer_calls=" + DdsFactoryLoadedBodies.Calls + " boundary=managed_owned_assembly_Run_Evidence_comparer_stubs");
        return _passed;
    }
    private static void StrictPath()
    {
        // Reflect only our linked entry's exact private data/validator shape. This invokes
        // source-owned admission, not any selected DDS/Hook method or external constructor.
        Type entry = typeof(S1DdsLoadedBodyPreflight), owner = entry.GetNestedType("Owner", BindingFlags.NonPublic);
        Check(owner != null);
        ConstructorInfo ctor = owner.GetConstructor(BindingFlags.Instance | BindingFlags.NonPublic, null, new[] { typeof(string), typeof(string), typeof(string), typeof(string), typeof(long), typeof(string) }, null);
        MethodInfo admit = entry.GetMethod("AdmitOwner", BindingFlags.Static | BindingFlags.NonPublic, null, new[] { typeof(Assembly), owner, typeof(string) }, null); Check(ctor != null && admit != null);
        Assembly own = typeof(OwnerDiagnosticCases).Assembly; string location = own.Location, root = Path.GetDirectoryName(location), sha;
        using (SHA256 algorithm = SHA256.Create()) using (var stream = File.OpenRead(location)) sha = BitConverter.ToString(algorithm.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
        object expected = ctor.Invoke(new object[] { own.GetName().Name, own.FullName, own.ManifestModule.ModuleVersionId.ToString(), Path.GetFileName(location), new FileInfo(location).Length, sha });
        admit.Invoke(null, new object[] { own, expected, root });
        try { admit.Invoke(null, new object[] { own, expected, Path.Combine(root, "different-canonical-root") }); }
        catch (TargetInvocationException failure) {
            Exception actual = failure.InnerException; Check(actual != null && actual.GetType().DeclaringType == entry && actual.GetType().Name == "PreflightRefusal");
            FieldInfo reason = actual.GetType().GetField("Reason", BindingFlags.Instance | BindingFlags.NonPublic); Check(reason != null && Equals(reason.GetValue(actual), "preflight-refused:" + own.GetName().Name + ":owner-path")); return;
        }
        throw new InvalidOperationException("Fixed strict path refusal absent.");
    }
    private const string ValidConfig = "[Preloader]\nDumpAssemblies=false\nLoadDumpedAssemblies=false\nApplyRuntimePatches=true\n[Preloader.Entrypoint]\nAssembly=UnityEngine.CoreModule.dll\nType=Application\nMethod=.cctor\n";
    private static string[] Parse(string text) { return S1DdsLoadedBodyPreflight.RequireSelectedPreloaderConfig(System.Text.Encoding.UTF8.GetBytes(text)); }
    private static void RefuseConfig(string text, string reason) { RefuseConfigBytes(System.Text.Encoding.UTF8.GetBytes(text), reason); }
    private static void RefuseConfigBytes(byte[] bytes, string reason) { RefuseAction(() => S1DdsLoadedBodyPreflight.RequireSelectedPreloaderConfig(bytes), "BepInEx.cfg", reason); }
    private static void RefuseAction(Action action, string owner, string reason)
    {
        try { action(); }
        catch (InvalidOperationException error) {
            Check(error.GetType().DeclaringType == typeof(S1DdsLoadedBodyPreflight) && error.GetType().Name == "PreflightRefusal");
            FieldInfo field = error.GetType().GetField("Reason", BindingFlags.Instance | BindingFlags.NonPublic);
            Check(field != null && Equals(field.GetValue(error), "preflight-refused:" + owner + ":" + reason)); return;
        }
        throw new InvalidOperationException("Fixed owner policy refusal absent.");
    }
    private static Text[] Fields(Snapshot d) { return new[] { d.Location, d.CodeBase, d.ModulePath, d.ScopeName, d.Identity, d.Mvid, d.ExpectedPath }; }
    private static void Check(bool value) { if (!value) throw new InvalidOperationException("Fixed owner diagnostic assertion failed."); }
    private static void Case(string name, Action body) { try { body(); _passed++; Console.WriteLine("OWNER_DIAGNOSTIC_CASE " + name + " PASS"); } catch (Exception error) { Console.WriteLine("OWNER_DIAGNOSTIC_CASE " + name + " FAIL exception=" + error.GetType().FullName); } }
}
