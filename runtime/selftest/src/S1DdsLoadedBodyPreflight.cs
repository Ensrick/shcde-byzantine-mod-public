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
        private static readonly int[] TargetTokens = { 0x06000031, 0x06000013, 0x06000503, 0x06000029, 0x06001153, 0x0600115a };

        [MethodImpl(MethodImplOptions.NoInlining)]
        internal static bool Run(SelfTestRun run)
        {
            Evidence ev = run.Ev;
            string stage = "activation", reason = "preflight-refused:selftest:metadata-api-unavailable";
            bool mono = false, helperEntered = false, helperReturned = false;
            int ownersVerified = 0;
            try
            {
                if (run != SelfTestRun.Current || run.Decision.Mode != GuardMode.Active ||
                    !run.Decision.S1DdsBodyPreflight || run.Decision.Scenario != "S1" || run.Decision.GraphicsStartup)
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
                    bool verified = false;
                    try
                    {
                        if (count != 1) throw Refusal(expected.Name, count == 0 ? "owner-not-loaded" : "owner-duplicate");
                        AdmitOwner(selected[i], expected, run.GameRoot); verified = true; ownersVerified++;
                    }
                    catch (PreflightRefusal refusal) { ownerReason = refusal.Reason; if (first == null) first = refusal; }
                    ev.Json("type", "s1-dds-owner", "owner", expected.Name, "loaded_count", count,
                        "verified", verified, "expected_identity", expected.Identity, "expected_mvid", expected.Mvid,
                        "disk_sha256", verified ? expected.Sha : "unknown", "reason", ownerReason);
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
                    targets[i] = module.ResolveMethod(TargetTokens[i]) as MethodInfo;
                    if (targets[i] == null || targets[i].Module != module || targets[i].MetadataToken != TargetTokens[i])
                        throw Refusal(Owners[TargetOwners[i]].Name, "method-resolution");
                }
                stage = "bodies";
                RequireBodies(targets, ref helperEntered);
                helperReturned = true;
                reason = "selected-eleven-metadata-qualified";
                ev.Pass(CheckName, reason + "; metadata only; no entry-added Hook or target invocation");
                return true;
            }
            catch (PreflightRefusal refusal) { reason = refusal.Reason; }
            catch (DdsLoadedBodyRefusal refusal) { reason = refusal.Reason; }
            catch (Exception) { reason = "preflight-refused:selftest:metadata-api-unavailable"; }
            finally
            {
                ev.Json("type", "s1-dds-preflight", "requested", true, "checkpoint", "post-census-before-s1-editor-map",
                    "stage", stage, "owners_verified", ownersVerified, "owners_expected", 6, "mono_runtime_present", mono,
                    "helper_entered", helperEntered, "helper_returned", helperReturned,
                    "methods_validated", helperReturned ? 11 : -1, "manual_apply_field_qualified", helperReturned, "reason", reason,
                    "method_signature_mode", "decoded-runtime-types-and-modifiers", "raw_methoddef_blob_checked", false,
                    "entry_target_invocations", 0, "entry_hook_constructors", 0, "entry_hook_apply", 0);
            }
            ev.Fail(CheckName, reason); return false;
        }

        // The caller contains no frozen-helper type initializer access. This separate
        // dispatch is reached only after the complete already-loaded owner admission.
        // helper_entered means this dispatch reached the unchanged RequireAll attempt;
        // only normal return proves all eleven methods and ManualApply qualified.
        [MethodImpl(MethodImplOptions.NoInlining)]
        private static void RequireBodies(MethodInfo[] targets, ref bool entered)
        { entered = true; DdsFactoryLoadedBodies.RequireAll(targets); }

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
