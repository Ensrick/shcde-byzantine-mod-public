using System;
using System.Collections.Generic;

namespace ByzantineOrdnance
{
    internal sealed partial class ArsenalUi
    {
        private bool disposed, disposing, cleanupComplete;

        private void Detach()
        {
            var failures = new List<Exception>();
            try
            {
                if (build != null) buildHost?.Children.Remove(build);
                build = null; buildHost = null;
            }
            catch (Exception e) { failures.Add(e); }
            try
            {
                if (supplies != null) commandHost?.Children.Remove(supplies);
                supplies = null; counts = null; commandHost = null;
            }
            catch (Exception e) { failures.Add(e); }
            if (build == null && supplies == null) hud = null;
            if (failures.Count != 0) throw new AggregateException(
                "Arsenal controls could not all detach; failed controls retained for retry.", failures);
        }

        public void Dispose()
        {
            disposed = true;
            if (cleanupComplete || disposing) return;
            disposing = true;
            var failures = new List<Exception>();
            try
            {
                try { Detach(); }
                catch (Exception e) { failures.Add(e); }
                if (buildingPanel != null)
                    try { buildingPanel.Dispose(); buildingPanel = null; }
                    catch (Exception e) { failures.Add(e); }
                cleanupComplete = failures.Count == 0;
                if (!cleanupComplete) throw new AggregateException(
                    "Arsenal UI cleanup incomplete; failed resources retained for retry.", failures);
            }
            finally { disposing = false; }
        }
    }
}
