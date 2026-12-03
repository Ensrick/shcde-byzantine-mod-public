using APIShared;
using BepInEx.Logging;
using System;

namespace ByzantineUnits
{
    /// <summary>
    /// Optional shared-build lifecycle binding. It belongs to UnitPlacement, not
    /// to HUD image/category construction, so an icon failure cannot remove map
    /// cleanup. No new native hook, polling loop, save registration or codec.
    /// </summary>
    internal sealed class SelectionHudMapLifetime : IDisposable
    {
        private readonly object lifecycle = new object();
        private readonly ManualLogSource log;
        private readonly ISelectionHudArchiveState state;
        private readonly ModApiClient client;
        private SelectionHudArchiveObserver observer;
        private bool disposed;

        internal SelectionHudMapLifetime(ManualLogSource log, ISelectionHudArchiveState state)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.state = state ?? throw new ArgumentNullException(nameof(state));
            client = ApiShared.ForMod("ByzantineUnits");
            client.WhenReady(_ =>
            {
                lock (lifecycle)
                {
                    if (disposed) return;
                    if (!client.Ui.TryPost(Bind)) Warn("Unit archive lifecycle dispatch unavailable; no-data map compatibility remains unqualified.");
                }
            });
        }

        private void Bind()
        {
            lock (lifecycle)
            {
                if (disposed || observer != null) return;
                SelectionHudArchiveObserver candidate = null;
                try
                {
                    if (!client.TryGetMissionLifecycle(out var missions, out var diagnostic))
                        throw new InvalidOperationException("Mission lifecycle unavailable: " + diagnostic);
                    if (!client.TryGetNativeWorldReads(out var reads, out diagnostic))
                        throw new InvalidOperationException("Protected native world reader unavailable: " + diagnostic);
                    candidate = new SelectionHudArchiveObserver(missions, state, new World(reads), Warn);
                    if (!candidate.TryInstall(out diagnostic))
                        throw new InvalidOperationException("Unit archive observer refused: " + diagnostic);
                    observer = candidate;
                    Warn("Unit archive lifecycle registered; actual no-data/save-map acceptance pending.");
                }
                catch (Exception error)
                {
                    candidate?.Dispose();
                    Warn("Unit archive lifecycle unavailable; live state retained: " + error);
                }
            }
        }

        private sealed class World : ISelectionHudArchiveWorld
        {
            private readonly NativeWorldReadClient reads;
            internal World(NativeWorldReadClient reads) { this.reads = reads; }
            public object SyncRoot => reads.SyncRoot;
            public bool TryReadReady(long expectedSession, out long worldId, out string reason)
            {
                worldId = 0;
                if (!reads.TryReadCurrent(out var current, out reason)) return false;
                if (current.Mission?.SessionId != expectedSession)
                { reason = "The protected world's ready mission differs from the completed attempt."; return false; }
                worldId = current.WorldId;
                return worldId > 0;
            }
        }
        private void Warn(string message) { try { log.LogWarning(message); } catch { } }
        public void Dispose()
        {
            lock (lifecycle) { disposed = true; observer?.Dispose(); }
        }
    }
}
