#nullable disable
// Recovered from the committed durable-owner source (5f2c749829); behavior retained.
using System;
using System.Threading;
using UnityEngine;

namespace ByzantineSdkLifetime
{
    // Unity owns this independent hidden host. Managed delegates retain only the
    // original SDK's ordinary fields; never use Unity equality on its dead shell.
    public sealed class PersistentOwner : MonoBehaviour
    {
        private static readonly object gate = new object();
        private static Action cleanup;
        private static Action<string> log;
        private static bool active, stopping, shellLogged;
        private static int callbackDepth;
        private static string stopReason;

        internal static bool Start(Action onStop, Action<string> report)
        {
            lock (gate)
            {
                if (active || stopping) return false;
                cleanup = onStop; log = report;
                try
                {
                    CreateHost();
                    if (stopping) throw new InvalidOperationException("SDK owner lost during allocation");
                    active = true;
                    Write("started immediate SDK initialization retained");
                    if (stopping) throw new InvalidOperationException("SDK owner lost during activation");
                    return true;
                }
                catch
                {
                    Write("allocation-failed no new hooks installed");
                    Shutdown("allocation-failed");
                    throw;
                }
            }
        }

        private static void CreateHost()
        {
            var host = new GameObject("ByzantineSdk.Owner");
            try
            {
                host.hideFlags = HideFlags.HideAndDontSave;
                DontDestroyOnLoad(host);
                if (ReferenceEquals(host.AddComponent(typeof(PersistentOwner)), null))
                    throw new InvalidOperationException("SDK owner component allocation failed");
            }
            catch { Destroy(host); throw; }
        }

        internal static void ShellDestroyed(Action fallback)
        {
            lock (gate)
            {
                if (active && !stopping)
                {
                    if (!shellLogged) { shellLogged = true; Write("shell-destroyed persistent owner retained"); }
                    return;
                }
                // Contracts can fail before Start. Preserve that prior cleanup
                // path; a failed host allocation occurs before hook installation.
                if (!stopping) { stopping = true; fallback(); }
            }
        }

        internal static bool EnterCallback()
        {
            Monitor.Enter(gate);
            if (active && !stopping) { callbackDepth++; return true; }
            Monitor.Exit(gate);
            return false;
        }
        internal static void ExitCallback()
        {
            try
            {
                callbackDepth--;
                if (callbackDepth == 0 && stopping) CleanupLocked();
            }
            finally { Monitor.Exit(gate); }
        }
        internal static void StartupFailed() { Shutdown("startup-failure"); }

        private static void Shutdown(string reason)
        {
            lock (gate)
            {
                if (stopping) return;
                stopping = true;
                active = false;
                stopReason = reason;
                // A synchronous logger/initializer may destroy this owner while
                // its callback still holds the reentrant monitor. Finish that
                // callback first, then clean once from its finally boundary.
                if (callbackDepth != 0) { Write("stop-deferred reason=" + reason); return; }
                CleanupLocked();
            }
        }
        private static void CleanupLocked()
        {
            Action previous = cleanup; cleanup = null;
            if (previous == null) return;
            try { previous(); }
            catch (Exception ex) { Write("cleanup-failed " + ex.GetType().Name); }
            Write("stopped reason=" + stopReason);
        }

        private void OnApplicationQuit() { Shutdown("application-quit"); }
        private void OnDestroy() { Shutdown("owner-destroyed"); }
        private static void Write(string value)
        {
            try { log?.Invoke("GARRISON_OWNER " + value); } catch { }
        }
    }
}
