using System;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using BepInEx.Logging;

namespace ByzantineArmorerUI
{
    // BZSTAT schema=1 lines (CONVENTIONS.md section 9) with the plugin's InformationalVersion and the DLL
    // SHA-256 computed at load. The Medium storage owner is logged once at startup and once per load.
    internal sealed class MediumEvidence
    {
        private readonly ManualLogSource log;
        private readonly string identity;
        internal MediumEvidence(ManualLogSource log, string dllPath)
        {
            this.log = log;
            string version = typeof(MediumEvidence).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion ?? "unknown";
            string hash = "unknown";
            try { using (var sha = SHA256.Create()) using (var file = File.OpenRead(dllPath)) hash = BitConverter.ToString(sha.ComputeHash(file)).Replace("-", ""); }
            catch (Exception ex) { hash = "unavailable:" + ex.GetType().Name; }
            identity = " plugin=ByzantineArmorerUI version=" + version + " dll=" + hash;
        }
        internal void Line(string kind, string text, bool warn)
        {
            string line = "BZSTAT schema=1 kind=" + kind + identity + " tick=na utc=" + DateTime.UtcNow.ToString("o") + " " + text;
            if (warn) log.LogWarning(line); else log.LogInfo(line);
        }
    }
}
