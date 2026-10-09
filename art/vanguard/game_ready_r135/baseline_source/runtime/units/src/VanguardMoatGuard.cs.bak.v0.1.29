using BepInEx.Logging;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Tribes;
using System;
using System.Collections.Generic;

namespace ByzantineUnits
{
    /// <summary>
    /// Keeps tagged Vanguards out of moat work (MoatRule). The Script Extender raises the tribe order
    /// event synchronously around the native order (its c_game_tribe_issueorder_withtarget detour).
    /// After a dig or fill order, each tagged Vanguard in that tribe gets back the "move here" command
    /// the order's own move gave it, before any unit updates, so it walks with its group and then
    /// stands, like a unit type that cannot dig. Stock Skirmishers keep the order. A sweep about once
    /// a second catches moat work that came another way (UnitPlacement.StopVanguardMoatWork). Both
    /// stay off in multiplayer, where every client must run the same simulation.
    /// </summary>
    internal sealed class VanguardMoatGuard : IDisposable
    {
        private const int SweepFrames = 60;
        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly IDisposable subscription;
        private int frames;
        private bool loggedOrder, loggedSweep, loggedError;

        internal VanguardMoatGuard(ManualLogSource log, UnitPlacement placement)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.placement = placement ?? throw new ArgumentNullException(nameof(placement));
            subscription = TribeR3EventHooks.OnTribeIssueOrderWithTarget.Observable.Subscribe(OnTribeOrder);
            log.LogInfo("Vanguard moat rule ready: tagged Vanguards take no dig or fill order; stock Skirmishers still dig.");
        }

        private void OnTribeOrder(TribeIssueOrderWithTargetEventArgs args)
        {
            // Inside the native order: never throw back into it.
            try
            {
                if (args == null || args.Phase != EventHookPhase.Post || !MoatRule.IsMoatCommand((int)args.AICommand) ||
                    GameNetworkAPI.IsMultiplayerGame()) return;
                var members = new List<int>();
                if (!GameTribeManagerAPI.Instance.GetUnits(args.TribeId, members)) return;
                int withheld = placement.WithholdMoatOrders(members);
                if (withheld > 0 && !loggedOrder)
                {
                    loggedOrder = true;
                    log.LogInfo($"Vanguard: a {((int)args.AICommand == MoatRule.DigCommand ? "dig" : "fill")} moat order " +
                        $"left {withheld} tagged Vanguard(s) of tribe {args.TribeId} standing; later ones are not logged.");
                }
            }
            catch (Exception ex) { Warn("moat order", ex); }
        }

        /// <summary>Unity thread, every frame; sweeps about once a second.</summary>
        internal void Tick()
        {
            if (++frames < SweepFrames) return;
            frames = 0;
            try
            {
                if (GameNetworkAPI.IsMultiplayerGame()) return;
                int stopped = placement.StopVanguardMoatWork();
                if (stopped > 0 && !loggedSweep)
                {
                    loggedSweep = true;
                    log.LogInfo($"Vanguard: stopped moat work that bypassed the order check on {stopped} tagged Vanguard(s); " +
                        "later ones are not logged.");
                }
            }
            catch (Exception ex) { Warn("moat sweep", ex); }
        }

        private void Warn(string operation, Exception ex)
        {
            if (loggedError) return;
            loggedError = true;
            log.LogWarning($"Vanguard {operation} failed; tagged Vanguards may dig until the next check. {ex}");
        }

        public void Dispose() => subscription?.Dispose();
    }
}
