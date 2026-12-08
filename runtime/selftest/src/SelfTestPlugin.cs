// runtime/selftest/src/SelfTestPlugin.cs
//
// PURPOSE: Entry point of the TEST-ONLY plugin byzantine.selftest (folder ByzantineSelfTest), the windowless
//          background verification harness of CONVENTIONS.md section 10. Never shipped: the runner
//          tools/selftest/run_headless.ps1 installs it for one run under the install lock and moves it to
//          BepInEx\plugins_archive afterwards.
//
// GUARD (src/SelfTestGuard.cs):
//   - no -byz-selftest flag: Awake returns at once; nothing is hooked, subscribed or logged;
//   - nonbatch is allowed only for explicit S0 graphics startup on the exact independently checked private desktop;
//   - any unauthorized activation logs one error and quits; no flag remains completely inactive.
//
// ORDER: exactly ONE dependency, hard, on the Script Extender (000shcdese, the only plugin the harness
//   cannot run without; it already sorts first). NO soft dependencies: BepInEx 5 orders plugins by a
//   depth-first topological sort over the GUIDs in case-insensitive order, so every soft dependency
//   pulls the named plugins forward and changes the Awake order of the author's other plugins (review
//   2026-10-12: 18 soft dependencies reordered ten Byzantine plugins). Without them the harness sorts
//   after byzantine.sdk and before ByzantineArmorerUI and nothing else moves; the runner checks this
//   ("BepInEx load order equals the author's last session"). The harness needs nothing from the other
//   plugins' Awake: it waits for LibraryLoaded and the main menu, binds their members late (S1) and reads
//   the lines logged before its own Awake from LogOutput.log. tools/selftest/BindingCheck FAILs any
//   soft dependency.
//
using System;
using System.IO;
using BepInEx;
using UnityEngine;

namespace ByzantineSelfTest
{
    [BepInPlugin(Guid, Name, Version)]
    [BepInDependency("000shcdese", BepInDependency.DependencyFlags.HardDependency)]
    public sealed class SelfTestPlugin : BaseUnityPlugin
    {
        public const string Guid = "byzantine.selftest";
        public const string Name = "Byzantine self-test (never shipped)";
        public const string Version = "0.1.10";

        private static bool _armed;

        private void Awake()
        {
            GuardDecision decision;
            try
            {
                decision = SelfTestGuard.Decide(Environment.GetCommandLineArgs(), Application.isBatchMode,
                    Environment.GetEnvironmentVariable, Directory.Exists, PrivateDesktopIdentity.CurrentThreadDesktopName);
            }
            catch (Exception ex)
            {
                decision = new GuardDecision { Mode = GuardMode.RefuseAndQuit, Reason = "the guard threw: " + ex.Message };
            }

            if (decision.Mode == GuardMode.Inactive) return;   // a normal launch: nothing at all

            if (decision.Mode == GuardMode.RefuseAndQuit)
            {
                Logger.LogError("[ByzSelfTest] " + decision.Reason + "; the self-test does not run and the game quits now.");
                Application.Quit();
                return;
            }

            if (_armed) return;
            _armed = true;
            // 0.1.35: before the S3 cargo fixture plugin's Awake (it depends on this plugin); an unrequested fixture stays inert.
            if (decision.S3RetainedCargo) S3Cargo.S3CargoHost.Request();
            // 0.1.51: the #204 mapper-start fixture, before its Awake, only for M1/M2 (0.1.74: not for the M1 baseline control).
            if ((decision.Scenario == "M1" && !decision.M1Baseline) || decision.Scenario == "M2") M1Mapper.M1MapperHost.Request();
            Logger.LogWarning($"[ByzSelfTest] {(decision.GraphicsStartup ? "PRIVATE-DESKTOP GRAPHICS STARTUP" : "BATCHMODE")} SELF-TEST RUN {decision.RunId}; NOT AN AUTHOR SESSION");
            try
            {
                SelfTestRun.Arm(decision, Logger, Info);
            }
            catch (Exception ex)
            {
                Logger.LogError("[ByzSelfTest] could not arm the self-test; quitting: " + ex);
                Application.Quit();
            }
        }
    }
}
