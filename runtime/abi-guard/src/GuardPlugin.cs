using BepInEx;
using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;

namespace ByzantineAbiGuard
{
    /// <summary>
    /// Startup backstop for the 2026-10-08 incident (docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md):
    /// a Script Extender update left seven plugins unable to bind their fields and methods, each one
    /// degraded quietly, and the first signal was the author's play session. This plugin checks, once
    /// per launch on a background thread, that every installed plugin assembly links against the
    /// Script Extender and game assemblies actually installed, and says so in one line per plugin.
    /// Read-only: it changes no game state, hooks nothing and shows no UI; it writes
    /// BepInEx/abi-guard.txt with the same result for agents and the author.
    /// </summary>
    [BepInPlugin(Guid, Name, Version)]
    public sealed class GuardPlugin : BaseUnityPlugin
    {
        public const string Guid = "byzantine.abiguard";
        public const string Name = "Byzantine ABI guard";
        public const string Version = "1.0.0";

        private void Awake()
        {
            var log = Logger;
            var thread = new Thread(() =>
            {
                try
                {
                    var started = DateTime.UtcNow;
                    var report = new StringBuilder();
                    int checkedCount = 0, broken = 0;
                    string se;
                    using (var scanner = new LinkScanner(Paths.ManagedPath, Paths.BepInExAssemblyDirectory, Paths.PluginPath))
                    {
                        se = scanner.ScriptExtenderVersion;
                        foreach (var path in scanner.Targets())
                        {
                            LinkScanner.Result r;
                            try { r = scanner.Check(path); }
                            catch (Exception e) { log.LogWarning("ABI guard could not read " + path + ": " + e.Message); continue; }
                            if (r == null) continue;
                            checkedCount++;
                            if (r.Missing.Count == 0) continue;
                            broken++;
                            string line = $"INCOMPATIBLE: {r.Assembly} {r.Version} has {r.Missing.Count} reference(s) Script Extender {se} and the game do not provide; " +
                                          $"every method using them will fail. First: {r.Missing[0]}";
                            log.LogError(line);
                            report.AppendLine(line);
                            foreach (var m in r.Missing.Take(40)) report.AppendLine("    " + m);
                        }
                    }
                    string summary = broken == 0
                        ? $"ABI guard: all {checkedCount} plugin assemblies link against Script Extender {se} ({(DateTime.UtcNow - started).TotalMilliseconds:0} ms)."
                        : $"ABI guard: {broken} of {checkedCount} plugin assemblies are INCOMPATIBLE with Script Extender {se}; their features will not work. Run tools/abi AbiCheck and see docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md.";
                    if (broken == 0) log.LogInfo(summary); else log.LogError(summary);
                    report.Insert(0, DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "  " + summary + Environment.NewLine);
                    File.WriteAllText(Path.Combine(Paths.BepInExRootPath, "abi-guard.txt"), report.ToString());
                }
                catch (Exception e)
                {
                    log.LogWarning("ABI guard did not complete (no game state was changed): " + e);
                }
            })
            { IsBackground = true, Name = "Byzantine ABI guard", Priority = ThreadPriority.BelowNormal };
            thread.Start();
        }
    }
}
