// PRIVATE test-only metadata entry. Does not load missing owners or invoke their methods.
using System;
using System.IO;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;

namespace ByzantineSelfTest
{
    internal static class S1DdsLoadedBodyPreflight
    {
        internal const string CheckName = "S1 DDS loaded Mono bodies (no Hooks)";
        private sealed class Owner
        {
            internal readonly string Name, Identity, Mvid, RelativePath, Sha;
            internal readonly long Bytes;
            internal Owner(string name, string identity, string mvid, string path, long bytes, string sha)
            { Name = name; Identity = identity; Mvid = mvid; RelativePath = path; Bytes = bytes; Sha = sha; }
        }
        private sealed class PreflightRefusal : InvalidOperationException
        {
            internal readonly string Reason;
            internal PreflightRefusal(string owner, string reason) : base("S1 DDS metadata preflight refused.")
            { Reason = "preflight-refused:" + owner + ":" + reason; }
        }
        // Fixed six owners from the v3 decoded-signature helper and frozen original PE contracts.
        // Strings only: no owner type anchors, constructors, delegates or dependency resolver.
        private static readonly Owner[] Owners = {
            new Owner("ByzantineUnits", "ByzantineUnits, Version=0.1.74.0, Culture=neutral, PublicKeyToken=null", "a4a3d07f-d625-4070-92e2-9c414c223332", @"BepInEx\plugins\ByzantineUnits\ByzantineUnits.dll", 406016, "9a49091d9cd87de59951607d6dc7e0bb1cad28bae5ccd57813661fa9b216cb21"),
            new Owner("ByzantinePreview", "ByzantinePreview, Version=0.1.15.0, Culture=neutral, PublicKeyToken=null", "88586319-879d-41d1-b113-39dbc535a516", @"BepInEx\plugins\ByzantinePreview\ByzantinePreview.dll", 349184, "6d904c3e4c730ae14e7e2978c81d9f962b91c1982909fc470ec5d38fe85e0daa"),
            new Owner("SHCDESE", "SHCDESE, Version=2.14.3.0, Culture=neutral, PublicKeyToken=null", "aab7af1d-dabf-4f55-a7a6-dd67c8f06853", @"BepInEx\plugins\000shcdese\SHCDESE.dll", 1585152, "5cb1c33be5463086505a17f5c48aaa357d733cfff7240e101c821f0e3c668498"),
            new Owner("Pfim", "Pfim, Version=0.11.4.0, Culture=neutral, PublicKeyToken=c0ebc20d008ae134", "679109de-736b-4814-9549-a25804720658", @"BepInEx\plugins\000shcdese\Pfim.dll", 93696, "5041386a568bd5729b416998fd7b6dffe4c01affbdd0e443ca5c80a975883499"),
            new Owner("UnityEngine.CoreModule", "UnityEngine.CoreModule, Version=0.0.0.0, Culture=neutral, PublicKeyToken=null", "806021f9-55ec-43bb-97cd-1adca41e00da", @"Stronghold Crusader Definitive Edition_Data\Managed\UnityEngine.CoreModule.dll", 1275640, "e468e19789d608b41e2c7fe4f367c7082fece7d1883f568e75870f6c5384cc86"),
            new Owner("MonoMod.RuntimeDetour", "MonoMod.RuntimeDetour, Version=22.1.29.1, Culture=neutral, PublicKeyToken=null", "4e2760c7-517c-4ea7-9c63-3d67e84b319f", @"BepInEx\core\MonoMod.RuntimeDetour.dll", 105984, "40e49bb314391cd7bddc2644f8553eeba92c194b940836b103df16955c464e0c")
        };
        private static readonly int[] TargetOwners = { 0, 1, 2, 3, 4, 4 };
        // Canonical Core 1153/115a serialize to these exact audited runtime rows.
        private static readonly int[] TargetTokens = { 0x06000031, 0x06000013, 0x06000503, 0x06000029, 0x06001154, 0x0600115b };
        private static readonly Owner PreloaderOwner = new Owner("BepInEx.Preloader", "BepInEx.Preloader, Version=5.4.23.5, Culture=neutral, PublicKeyToken=null", "79f09773-f5a2-4b6e-9759-c0f39217b691", @"BepInEx\core\BepInEx.Preloader.dll", 43008, "55d3895351a9d16b63b6f35f1c01b44ac650979e853d0bd3a442b92a082af64f");
        private static readonly Owner CecilOwner = new Owner("Mono.Cecil", "Mono.Cecil, Version=0.10.4.0, Culture=neutral, PublicKeyToken=50cebf1cceb9d05e", "6034b380-a22b-41a5-96c9-dc29d282c0a9", @"BepInEx\core\Mono.Cecil.dll", 339456, "7ae470288fff4a402899c254d0a76cefef55877f5c54f96e83c797cc5bb6e2f6");

        [MethodImpl(MethodImplOptions.NoInlining)]
        internal static bool Run(SelfTestRun run)
        {
            MethodInfo[] methods; Assembly[] owners; string reason;
            return TryQualify(run, false, out methods, out owners, out reason);
        }

        // A fresh, same-process admission. No historical PASS or cached target set is accepted.
        // The capability factory cannot construct a value before this complete gate returns.
        [MethodImpl(MethodImplOptions.NoInlining)]
        internal static bool TryQualifyForProfile(SelfTestRun run, out DdsQualifiedTargets targets)
        { return DdsQualifiedTargets.TryCreateForProfile(run, out targets); }

        internal static bool TryQualifyProfileTargets(SelfTestRun run, out MethodInfo[] methods, out Assembly[] owners)
        {
            string reason;
            return TryQualify(run, true, out methods, out owners, out reason);
        }

        private static bool TryQualify(SelfTestRun run, bool forProfile, out MethodInfo[] qualifiedMethods,
            out Assembly[] qualifiedOwners, out string reason)
        {
            qualifiedMethods = null; qualifiedOwners = null;
            Evidence ev = run.Ev;
            string stage = "activation"; reason = "preflight-refused:selftest:metadata-api-unavailable";
            bool mono = false, helperEntered = false, helperReturned = false;
            int ownersVerified = 0;
            try
            {
                if (run != SelfTestRun.Current || run.Decision.Mode != GuardMode.Active ||
                    run.Decision.Scenario != "S1" || run.Decision.GraphicsStartup ||
                    (forProfile ? (!run.Decision.S1DdsFactoryProfile || run.Decision.S1DdsBodyPreflight) :
                        (!run.Decision.S1DdsBodyPreflight || run.Decision.S1DdsFactoryProfile)))
                    throw Refusal("selftest", "activation-state");
                stage = "owners";
                Assembly[] loaded = AppDomain.CurrentDomain.GetAssemblies();
                var selected = new Assembly[Owners.Length];
                PreflightRefusal first = null;
                for (int i = 0; i < Owners.Length; i++)
                {
                    Owner expected = Owners[i]; int count = 0; string ownerReason = "qualified";
                    foreach (Assembly assembly in loaded)
                        if (string.Equals(assembly.GetName().Name, expected.Name, StringComparison.OrdinalIgnoreCase))
                        { count++; selected[i] = assembly; }
                    // Diagnostics do not participate in admission and never substitute expected values.
                    OwnerDiagnostics observed = CaptureOwnerDiagnostics(count == 1 ? selected[i] : null, run.GameRoot, expected.RelativePath);
                    bool verified = false;
                    try
                    {
                        if (count != 1) throw Refusal(expected.Name, count == 0 ? "owner-not-loaded" : "owner-duplicate");
                        // This explicit Core route is independent of reported Location.
                        if (i == 4) AdmitRewrittenCore(selected[i], expected, loaded, run.GameRoot, ev);
                        else AdmitOwner(selected[i], expected, run.GameRoot);
                        verified = true; ownersVerified++;
                    }
                    catch (PreflightRefusal refusal) { ownerReason = refusal.Reason; if (first == null) first = refusal; }
                    ev.Json("type", "s1-dds-owner", "owner", expected.Name, "loaded_count", count,
                        "verified", verified, "expected_identity", expected.Identity, "expected_mvid", expected.Mvid,
                        "owner_mode", i == 4 ? "qualified-preloader-rewritten-core" : "canonical-location", "loaded_image_sha256_checked", false, "disk_verification_kind", "canonical-file-size-and-sha256",
                        "disk_sha256", verified ? expected.Sha : "unknown", "disk_sha256_scope", "canonical-disk-file", "reason", ownerReason,
                        "actual_assembly_location", observed.Location.Value, "actual_assembly_location_state", observed.Location.State, "actual_assembly_location_length", observed.Location.Length,
                        "actual_assembly_codebase", observed.CodeBase.Value, "actual_assembly_codebase_state", observed.CodeBase.State, "actual_assembly_codebase_length", observed.CodeBase.Length,
                        "actual_module_fully_qualified_name", observed.ModulePath.Value, "actual_module_fully_qualified_name_state", observed.ModulePath.State, "actual_module_fully_qualified_name_length", observed.ModulePath.Length,
                        "actual_module_scope_name", observed.ScopeName.Value, "actual_module_scope_name_state", observed.ScopeName.State, "actual_module_scope_name_length", observed.ScopeName.Length,
                        "actual_assembly_identity", observed.Identity.Value, "actual_assembly_identity_state", observed.Identity.State, "actual_assembly_identity_length", observed.Identity.Length,
                        "actual_module_mvid", observed.Mvid.Value, "actual_module_mvid_state", observed.Mvid.State, "actual_module_mvid_length", observed.Mvid.Length,
                        "expected_canonical_path", observed.ExpectedPath.Value, "expected_canonical_path_state", observed.ExpectedPath.State, "expected_canonical_path_length", observed.ExpectedPath.Length);
                }
                if (first != null) throw first;
                stage = "runtime";
                mono = Type.GetType("Mono.Runtime", false) != null;
                if (!mono) throw Refusal("selftest", "runtime-not-mono");
                stage = "targets";
                var targets = new MethodInfo[6];
                for (int i = 0; i < targets.Length; i++)
                {
                    Module module = selected[TargetOwners[i]].ManifestModule;
                    targets[i] = i < 4 ? module.ResolveMethod(TargetTokens[i]) as MethodInfo : ResolveRewrittenCoreTarget(module, i == 5);
                    if (i >= 4) ev.Json("type", "s1-dds-core-target", "owner", "UnityEngine.CoreModule", "method", i == 4 ? "LoadRawTextureData" : "Apply",
                        "canonical_token", (i == 4 ? 0x06001153 : 0x0600115a).ToString("x8"), "runtime_token", targets[i].MetadataToken.ToString("x8"),
                        "loaded_mvid", module.ModuleVersionId.ToString(), "mode", "qualified-preloader-rewritten-core", "loaded_image_sha256_checked", false);
                    if (targets[i] == null || targets[i].Module != module || targets[i].MetadataToken != TargetTokens[i])
                        throw Refusal(Owners[TargetOwners[i]].Name, "method-resolution");
                }
                stage = "bodies";
                RequireBodies(targets, ref helperEntered);
                helperReturned = true;
                reason = "selected-eleven-metadata-qualified";
                if (!forProfile) ev.Pass(CheckName, reason + "; metadata only; no entry-added Hook or target invocation");
                qualifiedMethods = targets; qualifiedOwners = selected;
                return true;
            }
            catch (PreflightRefusal refusal) { reason = refusal.Reason; }
            catch (DdsLoadedBodyRefusal refusal) { reason = refusal.Reason; }
            catch (Exception) { reason = "preflight-refused:selftest:metadata-api-unavailable"; }
            finally
            {
                ev.Json("type", "s1-dds-preflight", "requested", true, "checkpoint", "post-census-before-s1-editor-map",
                    "qualification_mode", forProfile ? "factory-profile" : "metadata-only",
                    "stage", stage, "owners_verified", ownersVerified, "owners_expected", 6, "mono_runtime_present", mono,
                    "helper_entered", helperEntered, "helper_returned", helperReturned,
                    "methods_validated", helperReturned ? 11 : -1, "manual_apply_field_qualified", helperReturned, "reason", reason,
                    "method_signature_mode", "decoded-runtime-types-and-modifiers", "raw_methoddef_blob_checked", false,
                    "entry_target_invocations", 0, "entry_hook_constructors", 0, "entry_hook_apply", 0);
            }
            qualifiedMethods = null; qualifiedOwners = null;
            if (!forProfile) ev.Fail(CheckName, reason);
            return false;
        }

        // The caller contains no frozen-helper type initializer access. This separate
        // dispatch is reached only after the complete already-loaded owner admission.
        // helper_entered means this dispatch reached the unchanged RequireAll attempt;
        // only normal return proves all eleven methods and ManualApply qualified.
        [MethodImpl(MethodImplOptions.NoInlining)]
        private static void RequireBodies(MethodInfo[] targets, ref bool entered)
        { entered = true; DdsFactoryLoadedBodies.RequireAll(targets); }

        // A fixed seven-field diagnostic snapshot. Each getter is isolated; admission below
        // continues to read and enforce its original strict predicates independently.
        internal sealed class OwnerText
        {
            internal readonly string Value, State;
            internal readonly int Length;
            internal OwnerText(string value, string state, int length) { Value = value; State = state; Length = length; }
        }
        internal sealed class OwnerDiagnostics
        {
            internal readonly OwnerText Location, CodeBase, ModulePath, ScopeName, Identity, Mvid, ExpectedPath;
            internal OwnerDiagnostics(OwnerText location, OwnerText codeBase, OwnerText modulePath, OwnerText scopeName, OwnerText identity, OwnerText mvid, OwnerText expectedPath)
            { Location = location; CodeBase = codeBase; ModulePath = modulePath; ScopeName = scopeName; Identity = identity; Mvid = mvid; ExpectedPath = expectedPath; }
        }
        internal static OwnerDiagnostics CaptureOwnerDiagnostics(Assembly assembly, string gameRoot, string relativePath)
        {
            return ReadOwnerDiagnostics(
                assembly == null ? (Func<string>)null : () => assembly.Location,
                assembly == null ? (Func<string>)null : () => assembly.CodeBase,
                assembly == null ? (Func<string>)null : () => assembly.ManifestModule.FullyQualifiedName,
                assembly == null ? (Func<string>)null : () => assembly.ManifestModule.ScopeName,
                assembly == null ? (Func<string>)null : () => assembly.FullName,
                assembly == null ? (Func<string>)null : () => assembly.ManifestModule.ModuleVersionId.ToString(),
                () => Path.GetFullPath(Path.Combine(gameRoot, relativePath)));
        }
        internal static OwnerDiagnostics ReadOwnerDiagnostics(Func<string> location, Func<string> codeBase, Func<string> modulePath,
            Func<string> scopeName, Func<string> identity, Func<string> mvid, Func<string> expectedPath)
        {
            return new OwnerDiagnostics(ReadOwnerText(location), ReadOwnerText(codeBase), ReadOwnerText(modulePath),
                ReadOwnerText(scopeName), ReadOwnerText(identity), ReadOwnerText(mvid), ReadOwnerText(expectedPath));
        }
        private static OwnerText ReadOwnerText(Func<string> read)
        {
            if (read == null) return new OwnerText(null, "not-selected", -1);
            try
            {
                string value = read();
                if (value == null) return new OwnerText(null, "null", -1);
                if (value.Length > 512) return new OwnerText(value.Substring(0, 512), "truncated", value.Length);
                return new OwnerText(value, value.Length == 0 ? "empty" : "value", value.Length);
            }
            catch (Exception) { return new OwnerText(null, "read-error", -1); }
        }

        // Fixed selected route: exact canonical Core bytes + exact loaded metadata,
        // preloader/Cecil provenance and six effective config values. Location is diagnostic only.
        private static void AdmitRewrittenCore(Assembly assembly, Owner expected, Assembly[] loaded, string gameRoot, Evidence ev)
        {
            try
            {
                Module module = assembly.ManifestModule;
                if (assembly.FullName != expected.Identity || module.ModuleVersionId != new Guid(expected.Mvid) ||
                    !ReferenceEquals(module.Assembly, assembly) || module.ScopeName != Path.GetFileName(expected.RelativePath))
                    throw Refusal(expected.Name, "owner-identity-or-module");
                string canonical = Path.GetFullPath(Path.Combine(gameRoot, expected.RelativePath));
                using (var stream = new FileStream(canonical, FileMode.Open, FileAccess.Read, FileShare.Read))
                using (SHA256 sha = SHA256.Create())
                    if (stream.Length != expected.Bytes || Hex(sha.ComputeHash(stream)) != expected.Sha)
                        throw Refusal(expected.Name, "canonical-core-bytes");
                Assembly preloader = RequireUniqueLoadedOwner(loaded, PreloaderOwner.Name);
                AdmitOwner(preloader, PreloaderOwner, gameRoot);
                Assembly cecil = RequireUniqueLoadedOwner(loaded, CecilOwner.Name);
                AdmitOwner(cecil, CecilOwner, gameRoot);
                RequirePreloaderConfig(gameRoot, ev);
                ev.Json("type", "s1-dds-rewritten-core-route", "mode", "qualified-preloader-rewritten-core",
                    "canonical_core_sha256", expected.Sha, "canonical_core_bytes", expected.Bytes,
                    "preloader_identity", preloader.FullName, "preloader_mvid", preloader.ManifestModule.ModuleVersionId.ToString(), "preloader_canonical_sha256", PreloaderOwner.Sha,
                    "cecil_identity", cecil.FullName, "cecil_mvid", cecil.ManifestModule.ModuleVersionId.ToString(), "cecil_canonical_sha256", CecilOwner.Sha,
                    "runtime_body_specs_required", true, "loaded_image_sha256_checked", false, "location_origin_claimed", false);
            }
            catch (PreflightRefusal) { throw; }
            catch (Exception) { throw Refusal(expected.Name, "rewritten-core-metadata-or-file"); }
        }
        internal static Assembly RequireUniqueLoadedOwner(Assembly[] loaded, string name)
        {
            Assembly selected = null; int count = 0;
            foreach (Assembly assembly in loaded)
                if (string.Equals(assembly.GetName().Name, name, StringComparison.OrdinalIgnoreCase)) { selected = assembly; count++; }
            if (count != 1) throw Refusal(name, count == 0 ? "loader-not-loaded" : "loader-duplicate");
            return selected;
        }
        internal static MethodInfo ResolveRewrittenCoreTarget(Module module, bool apply)
        {
            Type texture = module.GetType("UnityEngine.Texture2D", false, false);
            if (texture == null || texture.Module != module) throw Refusal("UnityEngine.CoreModule", "rewritten-target-type");
            Type[] arguments = apply ? new[] { typeof(bool), typeof(bool) } : new[] { typeof(IntPtr), typeof(int) };
            MethodInfo method = texture.GetMethod(apply ? "Apply" : "LoadRawTextureData", BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly, null, arguments, null);
            if (method == null || method.DeclaringType != texture || method.Module != module || method.IsStatic || !method.IsPublic ||
                method.IsGenericMethod || method.ContainsGenericParameters || method.ReturnType != typeof(void))
                throw Refusal("UnityEngine.CoreModule", "rewritten-target-signature");
            ParameterInfo[] parameters = method.GetParameters();
            if (parameters.Length != 2 || parameters[0].ParameterType != arguments[0] || parameters[1].ParameterType != arguments[1])
                throw Refusal("UnityEngine.CoreModule", "rewritten-target-signature");
            if (method.MetadataToken != (apply ? 0x0600115b : 0x06001154)) throw Refusal("UnityEngine.CoreModule", "rewritten-target-token");
            return method;
        }
        private static void RequirePreloaderConfig(string gameRoot, Evidence ev)
        {
            byte[] bytes = null; string[] values = null; string reason = "config-read-error";
            try
            {
                string path = Path.GetFullPath(Path.Combine(gameRoot, @"BepInEx\config\BepInEx.cfg"));
                using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
                {
                    if (stream.Length < 1 || stream.Length > 65536) throw Refusal("BepInEx.cfg", "selected-config-size");
                    var buffer = new byte[(int)stream.Length]; int at = 0;
                    while (at < buffer.Length) { int count = stream.Read(buffer, at, buffer.Length - at); if (count == 0) throw Refusal("BepInEx.cfg", "selected-config-read"); at += count; }
                    if (stream.ReadByte() != -1) throw Refusal("BepInEx.cfg", "selected-config-read");
                    bytes = buffer; // Only a complete read may be hashed/reported as observed bytes.
                }
                values = RequireSelectedPreloaderConfig(bytes); reason = "qualified-six-selected-values";
            }
            catch (PreflightRefusal failure) { reason = failure.Reason; throw; }
            catch (Exception) { throw Refusal("BepInEx.cfg", "selected-config-read"); }
            finally
            {
                string sha = null; if (bytes != null) using (SHA256 hash = SHA256.Create()) sha = Hex(hash.ComputeHash(bytes));
                ev.Json("type", "s1-dds-preloader-config", "policy", "six-selected-effective-values", "qualified", values != null,
                    "read_bytes", bytes == null ? -1 : bytes.Length, "read_sha256", sha, "whole_config_hash_admitted", false,
                    "DumpAssemblies", values == null ? null : values[0], "LoadDumpedAssemblies", values == null ? null : values[1],
                    "ApplyRuntimePatches", values == null ? null : values[2], "Assembly", values == null ? null : values[3],
                    "Type", values == null ? null : values[4], "Method", values == null ? null : values[5], "reason", reason);
            }
        }
        internal static string[] RequireSelectedPreloaderConfig(byte[] bytes)
        {
            if (bytes == null || bytes.Length < 1 || bytes.Length > 65536) throw Refusal("BepInEx.cfg", "selected-config-size");
            string text;
            try { int skip = bytes.Length >= 3 && bytes[0] == 0xef && bytes[1] == 0xbb && bytes[2] == 0xbf ? 3 : 0; text = new System.Text.UTF8Encoding(false, true).GetString(bytes, skip, bytes.Length - skip); }
            catch (Exception) { throw Refusal("BepInEx.cfg", "selected-config-format"); }
            if (text.IndexOf('\0') >= 0) throw Refusal("BepInEx.cfg", "selected-config-format");
            string[] keys = { "DumpAssemblies", "LoadDumpedAssemblies", "ApplyRuntimePatches", "Assembly", "Type", "Method" };
            string[] required = { "false", "false", "true", "UnityEngine.CoreModule.dll", "Application", ".cctor" };
            string[] values = new string[6]; string section = ""; bool preloaderSeen = false, entrySeen = false; int lines = 0;
            using (var reader = new StringReader(text))
            {
                string line;
                while ((line = reader.ReadLine()) != null)
                {
                    if (++lines > 2048 || line.Length > 2048) throw Refusal("BepInEx.cfg", "selected-config-format");
                    line = line.Trim(); if (line.Length == 0 || line[0] == '#' || line[0] == ';') continue;
                    if (line[0] == '[')
                    {
                        if (line.Length < 3 || line[line.Length - 1] != ']' || line.IndexOf(']') != line.Length - 1) throw Refusal("BepInEx.cfg", "selected-config-format");
                        section = line.Substring(1, line.Length - 2);
                        if (section.Length == 0 || section != section.Trim()) throw Refusal("BepInEx.cfg", "selected-config-format");
                        if (section == "Preloader") { if (preloaderSeen) throw Refusal("BepInEx.cfg", "selected-config-duplicate"); preloaderSeen = true; }
                        if (section == "Preloader.Entrypoint") { if (entrySeen) throw Refusal("BepInEx.cfg", "selected-config-duplicate"); entrySeen = true; }
                        continue;
                    }
                    if (section != "Preloader" && section != "Preloader.Entrypoint") continue;
                    int equals = line.IndexOf('='); if (equals < 1) throw Refusal("BepInEx.cfg", "selected-config-format");
                    string key = line.Substring(0, equals).Trim(), value = line.Substring(equals + 1).Trim();
                    for (int i = section == "Preloader" ? 0 : 3; i < (section == "Preloader" ? 3 : 6); i++)
                        if (key == keys[i]) { if (values[i] != null) throw Refusal("BepInEx.cfg", "selected-config-duplicate"); values[i] = value; }
                }
            }
            for (int i = 0; i < values.Length; i++)
            {
                if (values[i] == null) throw Refusal("BepInEx.cfg", "selected-config-missing");
                if (!string.Equals(values[i], required[i], i < 3 ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal)) throw Refusal("BepInEx.cfg", "selected-config-value");
            }
            return values;
        }

        private static void AdmitOwner(Assembly assembly, Owner expected, string gameRoot)
        {
            try
            {
                string path = Path.GetFullPath(Path.Combine(gameRoot, expected.RelativePath));
                Module module = assembly.ManifestModule;
                if (assembly.FullName != expected.Identity || module.ModuleVersionId != new Guid(expected.Mvid) ||
                    !ReferenceEquals(module.Assembly, assembly) || module.ScopeName != Path.GetFileName(expected.RelativePath))
                    throw Refusal(expected.Name, "owner-identity-or-module");
                if (string.IsNullOrEmpty(assembly.Location) || !string.Equals(Path.GetFullPath(assembly.Location), path, StringComparison.OrdinalIgnoreCase))
                    throw Refusal(expected.Name, "owner-path");
                using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
                using (SHA256 sha = SHA256.Create())
                    if (stream.Length != expected.Bytes || Hex(sha.ComputeHash(stream)) != expected.Sha)
                        throw Refusal(expected.Name, "owner-file-bytes");
            }
            catch (PreflightRefusal) { throw; }
            catch (Exception) { throw Refusal(expected.Name, "owner-metadata-or-file-api"); }
        }
        private static string Hex(byte[] data) { return BitConverter.ToString(data).Replace("-", "").ToLowerInvariant(); }
        private static PreflightRefusal Refusal(string owner, string reason) { return new PreflightRefusal(owner, reason); }
    }
}
