using System;
using System.Collections.Generic;

namespace ByzantineOrdnance
{
    // Only the fields/native leaf boundaries needed by the linked production
    // partials are supplied here. This is not an engine or Noesis adapter.
    internal sealed partial class OrdnanceRuntime : IDisposable
    {
        internal readonly SupplyLedger Ledger = new SupplyLedger();
        private readonly Action resetTransient;
        internal int ResetCalls { get; private set; }
        internal bool RetainsTick => detachTick != null;
        internal bool RetainsUi => ui != null;
        internal int RetainedSubscriptions => subscriptions.Count;
        internal bool RetainsSave => unregisterSave != null;

        internal OrdnanceRuntime(Action detachTick, ArsenalUi ui,
            IEnumerable<IDisposable> subscriptions, Action unregisterSave, Action resetTransient = null)
        {
            this.detachTick = detachTick;
            this.ui = ui;
            this.subscriptions.AddRange(subscriptions);
            this.unregisterSave = unregisterSave;
            this.resetTransient = resetTransient;
        }
        private void ResetTransient() { ResetCalls++; resetTransient?.Invoke(); }
        internal void LoadCallback(byte[] data) { LoadSavedData(data); }
        internal void ClearCallback() { ClearSavedData(); }

        // Exercise the same production helper inside a catch/rethrow. The full
        // Initialize method and its native registration calls are not linked.
        internal void FailInitialization(Exception primary)
        {
            try { throw primary; }
            catch { CleanupAfterInitializationFailure(); throw; }
        }
    }

    internal sealed partial class ArsenalUi : IDisposable
    {
        private object hud, build, supplies, counts;
        private FixturePanel buildHost, commandHost;
        private IDisposable buildingPanel;
        internal bool RetainsBuild => build != null && buildHost != null;
        internal bool RetainsSupplies => supplies != null && commandHost != null && counts != null;
        internal bool RetainsHud => hud != null;
        internal bool RetainsPanel => buildingPanel != null;
        internal bool IsStopped => disposed;

        internal ArsenalUi(FixtureRemoval buildRemoval, FixtureRemoval suppliesRemoval, IDisposable panel)
        {
            hud = new object(); build = new object(); supplies = new object(); counts = new object();
            buildHost = new FixturePanel(buildRemoval); commandHost = new FixturePanel(suppliesRemoval);
            buildingPanel = panel;
        }
    }

    internal sealed class FixturePanel
    {
        internal FixtureRemoval Children { get; }
        internal FixturePanel(FixtureRemoval children) { Children = children; }
    }
    internal sealed class FixtureRemoval
    {
        private readonly Action remove;
        internal int Calls { get; private set; }
        internal FixtureRemoval(Action remove = null) { this.remove = remove; }
        internal void Remove(object child)
        {
            if (child == null) throw new ArgumentNullException(nameof(child));
            Calls++; remove?.Invoke();
        }
    }
    internal sealed class FixtureRelease : IDisposable
    {
        private readonly Action release;
        internal int Calls { get; private set; }
        internal FixtureRelease(Action release = null) { this.release = release; }
        public void Dispose() { Calls++; release?.Invoke(); }
    }
}
