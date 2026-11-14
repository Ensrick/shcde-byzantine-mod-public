using System;
using System.Collections.Generic;

namespace ByzantineOrdnance
{
    internal sealed partial class OrdnanceRuntime
    {
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private ArsenalUi ui;
        private Action detachTick, unregisterSave;
        private bool disposed, disposing, transientReset;
        internal bool IsStopped => disposed;
        internal bool CleanupComplete { get; private set; }
        internal Exception CleanupFailure { get; private set; }

        // Registration owns archive synchronization until unregister succeeds.
        // Keep the original passive load/unload behavior even when gameplay is
        // stopped, or a later save could write the previous world's ledger.
        // Registered callers hold GameSimulationAPI.SyncRoot.
        private void LoadSavedData(byte[] data) { ResetTransient(); Ledger.Load(data); }
        private void ClearSavedData() { ResetTransient(); Ledger.Clear(); }

        // Initialize rethrows its original exception. Cleanup's aggregate remains on
        // this published owner for reporting and a later explicit lifecycle retry.
        private void CleanupAfterInitializationFailure()
        {
            try { Dispose(); }
            catch (Exception) { }
        }

        public void Dispose()
        {
            disposed = true; // Stop callbacks before any native removal can fail.
            if (CleanupComplete || disposing) return;
            disposing = true;
            var failures = new List<Exception>();
            try
            {
                if (detachTick != null)
                    try { detachTick(); detachTick = null; }
                    catch (Exception e) { failures.Add(e); }
                if (ui != null)
                    try { ui.Dispose(); ui = null; }
                    catch (Exception e) { failures.Add(e); }
                for (int i = subscriptions.Count - 1; i >= 0; i--)
                    try { subscriptions[i].Dispose(); subscriptions.RemoveAt(i); }
                    catch (Exception e) { failures.Add(e); }
                if (unregisterSave != null)
                    try { unregisterSave(); unregisterSave = null; }
                    catch (Exception e) { failures.Add(e); }
                if (!transientReset)
                    try { ResetTransient(); transientReset = true; }
                    catch (Exception e) { failures.Add(e); }
                CleanupComplete = failures.Count == 0;
                CleanupFailure = CleanupComplete ? null : new AggregateException(
                    "Arsenal cleanup incomplete; failed resources retained for retry.", failures);
                if (CleanupFailure != null) throw CleanupFailure;
            }
            finally { disposing = false; }
        }
    }
}
