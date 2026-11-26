using System;
using System.Collections.Generic;

namespace ByzantineArmorerUI
{
    // The parts of Armorer UI startup that install hooks, register save data or
    // publish an API. Plugin.LiveParts is the game implementation; the checks
    // project drives the same sequence with failure-injecting fakes.
    internal interface IArmorerStartupParts
    {
        void RegisterSelectionSave();
        void UnregisterSelectionSave();
        IDisposable StartEconomy(ReadOnlySpan<byte> image);   // source diagnostic worker hold; process-lived shared storage/save enrollment
        void BindRecruitment();
        void UnbindRecruitment();
        IDisposable StartRackRoute(ReadOnlySpan<byte> image);   // native Armory display detour
        IDisposable CreatePanel();
        IDisposable StartMarket();                            // managed market command and refresh hooks
        void StartDriver();
        void StopDriver();
    }

    // Consumer startup is one transaction (FWP-D1-02): each part registers its undo
    // before the next starts. Failure runs every undo newest first and is rethrown.
    // This releases consumer resources and the raw selection handler. APIShared's
    // hooks and protected-save enrollment remain process-lived: Economy.Dispose
    // must disable its retained callbacks and refuse checkpoints, not unregister.
    // Partial startup therefore requires a process restart before another attempt.
    internal static class ArmorerStartup
    {
        internal static void Run(IArmorerStartupParts parts, ReadOnlySpan<byte> image, Action<string> rollbackFailure)
        {
            if (parts == null) throw new ArgumentNullException(nameof(parts));
            var transaction = new StartupTransaction();
            try
            {
                parts.RegisterSelectionSave();
                transaction.Undo("Armorer save handler", parts.UnregisterSelectionSave);
                transaction.Own("Medium economy hooks", parts.StartEconomy(image));
                transaction.Undo("Medium recruitment API", parts.UnbindRecruitment);
                parts.BindRecruitment();
                transaction.Own("Medium rack display hook", parts.StartRackRoute(image));
                transaction.Own("Armorer panel", parts.CreatePanel());
                transaction.Own("Medium market hooks", parts.StartMarket());
                transaction.Undo("Armorer driver", parts.StopDriver);
                parts.StartDriver();
                transaction.Commit();
            }
            catch
            {
                foreach (string failure in transaction.Rollback()) rollbackFailure?.Invoke(failure);
                throw;
            }
        }
    }

    internal sealed class StartupTransaction
    {
        private readonly List<KeyValuePair<string, Action>> undo = new List<KeyValuePair<string, Action>>();
        private bool closed;

        internal T Own<T>(string name, T part) where T : class, IDisposable
        {
            if (part == null) throw new InvalidOperationException(name + " was not created.");
            Undo(name, part.Dispose);
            return part;
        }

        internal void Undo(string name, Action action)
        {
            if (closed) throw new InvalidOperationException("The startup transaction is closed.");
            undo.Add(new KeyValuePair<string, Action>(name, action ?? throw new ArgumentNullException(nameof(action))));
        }

        internal void Commit() { closed = true; undo.Clear(); }

        // Runs every undo, newest first; a failing undo is reported and the rest still run.
        internal List<string> Rollback()
        {
            closed = true;
            var failures = new List<string>();
            for (int i = undo.Count - 1; i >= 0; i--)
            {
                try { undo[i].Value(); }
                catch (Exception ex) { failures.Add(undo[i].Key + ": " + ex.GetType().Name + ": " + ex.Message); }
            }
            undo.Clear();
            return failures;
        }
    }
}
