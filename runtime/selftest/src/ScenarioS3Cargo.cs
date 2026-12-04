// S3 retained-cargo stages (APIShared #170; harness 0.1.35, opt-in -S3RetainedCargo, default off).
// Runs only after ScenarioS3's complete setup and employment PASS (S3 Full). Everything APIShared goes through
// IS3CargoProbe (runtime/selftest-s3cargo); this file uses only the stock game and named SE members.
//
//   Select     WeaponProduction.RequestSelection for the fixture Armourer; wait until Next/Current is the fixture option.
//   Control    one ordinary fixture batch, no demolition: its Armory credit N is the expected yield of the retained
//              batch (framework-stack/lead 2026-12-04: base 2 passes through SE yield events, the shared production-bonus
//              base/fixed/fear rules, and fractional credits stay with the worker, so base 2 is not guaranteed).
//   Issue      wait until TryGetWorkerBatch shows the employed worker carrying the next fixture batch (phase Cargo).
//   Remove     the stock demolish tool's call (EngineInterface.DeleteBuilding, mouse press; once more held) on the
//              workshop; wait for the matching WorldMutationEvents BuildingRemoval receipt; stock pause at once.
//   Checkpoint the Armory has not been credited yet; save to <run>\s3-saves (S5's route), never the game's Saves.
//   Reload     S5's stock load route; fresh world generation, the same worker and Armory identities, no new home.
//   Credit     resume; sample the Armory's registered-good quantity every frame with the tick count. PASS when N
//              arrives, the first credit leaving a remainder; the worker stays alive with no new home.
//   Final      stock pause, final save with the worker alive, resume.
// The runner reads <run>\s3-cargo.json after the game exits and checks the two saves' Workshop archive rows
// (tools/selftest/s3cargo_archive.py): the checkpoint names the carrier with home-removed custody, the final save does not.
// Intermediate carry is NOTE only: by contract no public read exists once the home is destroyed (framework-stack, 2026-12-04).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using ByzantineSelfTest.S3Cargo;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineSelfTest
{
    internal sealed class S3CargoTarget
    {
        internal int WorkshopSlot, ArmorySlot, WorkerSlot;
        internal uint WorkshopGlobal, ArmoryGlobal, WorkerGlobal;
        internal S3Footprint WorkshopFootprint;
    }

    internal sealed unsafe class ScenarioS3Cargo
    {
        private const int Owner = 1;
        internal const string ArmorerUiGuid = "ByzantineArmorerUI", MediumGoodsGuid = "ByzantineMediumGoods";
        private const float SelectSeconds = 20f, IssueSeconds = 300f, ReceiptSeconds = 20f, QuietLimitSeconds = 10f,
            LoadReadySeconds = 20f, CreditSeconds = 240f;
        private const int IssueTicks = 12000, ReceiptTicks = 300, CreditTicks = 9600, FinalSettleTicks = 20;
        // The control batch is one more issue and delivery.
        internal const float RequiredSeconds = SelectSeconds + 2 * (IssueSeconds + CreditSeconds) + ReceiptSeconds + 2 * QuietLimitSeconds + LoadReadySeconds + 60f;

        private enum Phase { Register, Select, WaitSelected, ControlDeliver, WaitCargo, Demolish, WaitReceipt, Pause, CheckpointSave, Load, PostLoad, Credit, FinalPause, FinalSave, FadedWatch, Done }

        private readonly SelfTestRun run;
        private readonly S3CargoTarget t;
        private readonly Func<string> ordinaryProblem;   // S3EconomicFixture's ordinary Free Build readiness, pause ignored
        private IS3CargoProbe probe;
        private Phase phase;
        private float phaseStart, next, quietSince;
        private int phaseTicks, quietTicks, demolishTries, removalsSeen, baseline, finalSettle = -1;
        private long sessionBefore, generationBefore;
        private bool worldBefore;
        private S3CargoCredits credits, control;
        private int expectedYield, controlBaseline, controlLastCommitTick = -1;
        private readonly List<S3CargoRemoval> removals = new List<S3CargoRemoval>();
        private S3CargoRemoval? receipt;
        private string checkpointPath, finalPath, checkpointSha, finalSha;
        private string homeAfterRemoval, homeAfterLoad, homeAtFinal;
        private readonly List<string> notes = new List<string>();
        private int checksDone;

        internal string Progress => $"S3 cargo {phase}" + (credits != null ? $", credited {credits.Credited}/{expectedYield}" : control != null ? $", control credited {control.Credited}" : "");

        internal ScenarioS3Cargo(SelfTestRun owner, S3CargoTarget target, Func<string> ordinaryReadyProblem)
        {
            run = owner; t = target; ordinaryProblem = ordinaryReadyProblem;
            HookWorker();
        }

        internal bool Tick(float now)
        {
            if (phase == Phase.Done) { Unhook(); return true; }
            try { SampleWorkerEveryFrame(); Step(now); }
            catch (Exception ex) { Refuse(ex.GetType().Name + ": " + ex.Message); }
            if (phase == Phase.Done) Unhook();
            return phase == Phase.Done;
        }

        // ---- 0.1.47: what removes the fixture worker (rig run-20261204-074455 lost it during the control batch)

        private readonly List<IDisposable> hooks = new List<IDisposable>();
        private readonly object workerEventSync = new object();
        private string workerEvent;
        private int workerEvents;

        /// <summary>The SE's unit delete / killed-by-melee / killed-by-projectile hooks (as ByzantineNaval uses them),
        /// filtered to the fixture worker's slot: each event goes to result.jsonl (s3-cargo-worker-event) with the
        /// attacker's identity where the event names one, and the latest is added to a worker-loss stop.</summary>
        private void HookWorker()
        {
            try
            {
                hooks.Add(UnitR3EventHooks.OnUnitDelete.Observable.Subscribe(a =>
                {
                    try { if (a != null && (int)a.UnitId == t.WorkerSlot) WorkerEvent("delete", a.Phase.ToString(), -1, -1); } catch (Exception) { }
                }));
                hooks.Add(UnitR3EventHooks.OnUnitKilledByMelee.Observable.Subscribe(a =>
                {
                    try { if (a != null && a.AttackedUnitId == t.WorkerSlot) WorkerEvent("killed-by-melee", a.Phase.ToString(), a.AttackingUnitId, -1); } catch (Exception) { }
                }));
                hooks.Add(UnitR3EventHooks.OnUnitKilledByProjectile.Observable.Subscribe(a =>
                {
                    try { if (a != null && a.AttackedUnitId == t.WorkerSlot) WorkerEvent("killed-by-projectile", a.Phase.ToString(), -1, a.ProjectileId); } catch (Exception) { }
                }));
                run.Ev.Note("S3 cargo: fixture worker watch armed (UnitR3EventHooks OnUnitDelete, OnUnitKilledByMelee, OnUnitKilledByProjectile; per-frame state samples)");
            }
            catch (Exception ex) { run.Ev.Note("S3 cargo: the worker kill/delete hooks could not be subscribed (" + ex.GetType().Name + ": " + ex.Message + "); samples only"); }
        }

        private void WorkerEvent(string kind, string hookPhase, int attacker, long projectile)
        {
            string who = "none";
            uint attackerGlobal = 0;
            if (attacker > 0 && GameUnitManagerAPI.Instance.TryGetUnitById(attacker, out GameUnit* a) && a != null)
            {
                attackerGlobal = a->r_GlobalId;
                who = $"{attacker}/{a->r_GlobalId} {a->r_UnitChimp} owner p{a->r_ControllableForPlayerId} at {a->r_CurrentTilePositionX},{a->r_CurrentTilePositionY}";
            }
            else if (attacker > 0) who = attacker + " (unreadable)";
            int hp = -1; uint global = 0;
            if (GameUnitManagerAPI.Instance.TryGetUnitById(t.WorkerSlot, out GameUnit* w) && w != null) { hp = (int)w->r_CurrentHealth; global = w->r_GlobalId; }
            string text = $"{kind} ({hookPhase}) at tick {SelfTestDriver.Ticks} in {phase}: worker slot {t.WorkerSlot} global {global} hp {hp}; attacker {who}" +
                (projectile >= 0 ? $"; projectile {projectile}" : "");
            lock (workerEventSync)
            {
                if (global != 0 && global != t.WorkerGlobal) return;   // the slot already holds another unit
                workerEvent = text;
                if (workerEvents++ >= 40) return;
            }
            run.Ev.Json("type", "s3-cargo-worker-event", "kind", kind, "hookPhase", hookPhase, "tick", SelfTestDriver.Ticks, "stage", phase.ToString(),
                "workerSlot", t.WorkerSlot, "workerGlobal", (long)global, "hp", hp, "attacker", attacker, "attackerGlobal", (long)attackerGlobal,
                "attackerDetail", who, "projectile", projectile);
        }

        private void Unhook()
        {
            foreach (var h in hooks) { try { h.Dispose(); } catch (Exception) { } }
            hooks.Clear();
        }

        /// <summary>Every frame from the selection on: sample the worker (the stages themselves poll at 0.25 s).</summary>
        private void SampleWorkerEveryFrame()
        {
            if (phase < Phase.WaitSelected || run.EngineLock == null) return;
            lock (run.EngineLock)
            {
                if (GameUnitManagerAPI.Instance.TryGetUnitById(t.WorkerSlot, out GameUnit* u) && u != null && (u->r_GlobalId == t.WorkerGlobal || lossWatchStart >= 0))
                {
                    // framework-stack: the public #170 reads (WeaponProduction.TryGetWorkerBatch / TryGetSelection through the
                    // fixture probe) give the batch phase and the selection at the moment of a loss.
                    sampleBatch = "batch unread";
                    if (probe != null)
                    {
                        try
                        {
                            sampleBatch = probe.TryReadWorkerBatch(t.WorkerSlot, t.WorkerGlobal, out S3CargoBatch b, out string bd)
                                ? $"batch phase {b.Phase} ({(b.Phase == 0 ? "Manufacturing" : b.Phase == 1 ? "LocalProduct" : b.Phase == 2 ? "Cargo" : "?")}) fixtureOption {b.FixtureOption}"
                                : "no batch";
                            sampleBatch += probe.TryReadSelection(t.WorkshopSlot, t.WorkshopGlobal, out bool nx, out bool cur, out string sd)
                                ? $", selection next {nx} current {cur}" : ", selection unread";
                        }
                        catch (Exception ex) { sampleBatch = "batch read threw " + ex.GetType().Name; }
                    }
                    SampleWorker(u);
                }
            }
        }

        private void Go(Phase p, float now, float delay = 0f)
        {
            phase = p; phaseStart = now; phaseTicks = SelfTestDriver.Ticks; next = now + delay;
        }

        private float Elapsed(float now) => now - phaseStart;
        private int TicksIn => SelfTestDriver.Ticks - phaseTicks;

        private void Step(float now)
        {
            // 0.1.48: WaitCargo polls every frame too (the carrier leaves the workshop about 11 ticks after phase Cargo).
            if (phase != Phase.Credit && phase != Phase.ControlDeliver && phase != Phase.WaitCargo && phase != Phase.WaitReceipt && phase != Phase.FadedWatch && now < next) return;
            switch (phase)
            {
                case Phase.Register: DoRegister(now); break;
                case Phase.Select: DoSelect(now); break;
                case Phase.WaitSelected: DoWaitSelected(now); break;
                case Phase.ControlDeliver: DoControlDeliver(now); break;
                case Phase.WaitCargo: DoWaitCargo(now); break;
                case Phase.Demolish: DoDemolish(now); break;
                case Phase.WaitReceipt: DoWaitReceipt(now); break;
                case Phase.Pause: DoPause(now, Phase.CheckpointSave); break;
                case Phase.CheckpointSave: DoCheckpointSave(now); break;
                case Phase.Load: DoLoad(now); break;
                case Phase.PostLoad: DoPostLoad(now); break;
                case Phase.Credit: DoCredit(now); break;
                case Phase.FinalPause: DoPause(now, Phase.FinalSave); break;
                case Phase.FinalSave: DoFinalSave(now); break;
                case Phase.FadedWatch: DoFadedWatch(now); break;
            }
        }

        // ---- registration and selection

        private void DoRegister(float now)
        {
            probe = S3CargoHost.Probe;
            if (probe == null)
            {
                string why = S3CargoHost.Refusal ?? "no IS3CargoProbe registered (ByzantineSelfTest.S3Cargo.dll not loaded, or its APIShared dependency missing)";
                Fail(S3CargoRules.CheckRegistered, why);
                return;
            }
            if (BepInEx.Bootstrap.Chainloader.PluginInfos.ContainsKey(ArmorerUiGuid))
            {
                Fail(S3CargoRules.CheckRegistered, "ByzantineArmorerUI is loaded: its Armourer producer overlaps the #170 native owners; park it on the rig profile (the runner refuses it too)");
                return;
            }
            if (BepInEx.Bootstrap.Chainloader.PluginInfos.Values.Any(p => p.Location != null &&
                    Path.GetFileName(p.Location).Equals("LandscapeAnimals.dll", StringComparison.OrdinalIgnoreCase)))
            {
                Fail(S3CargoRules.CheckRegistered, "LandscapeAnimals is loaded: it spawns wild animals (a bear spawned when rig run-20261204-074455 lost the worker); park it in the #170 rig profile (the runner refuses it too)");
                return;
            }
            if (BepInEx.Bootstrap.Chainloader.PluginInfos.ContainsKey(MediumGoodsGuid))
                run.Ev.Note("S3 cargo: ByzantineMediumGoods is loaded alongside the #170 fixture (not an Armourer producer; recorded for the review)");
            if (!probe.Registered(out string detail)) { Fail(S3CargoRules.CheckRegistered, detail + "; " + probe.Identity); return; }
            if (probe.Yield <= 0) { Fail(S3CargoRules.CheckRegistered, "the registered option reports no positive yield; " + probe.Identity); return; }
            if (run.SecondsLeft < RequiredSeconds) { Fail(S3CargoRules.CheckRegistered, $"insufficient run time for the bounded cargo stages: {run.SecondsLeft:0} s left, {RequiredSeconds:0} s needed (runner -TimeoutSeconds)"); return; }
            Pass(S3CargoRules.CheckRegistered, detail + "; " + probe.Identity + $"; yield {probe.Yield}");
            if (Vanilla)
            {
                // 0.1.61: the vanilla twin keeps the stock recipe: no selection; the Armory count is the stock metal armour.
                lock (run.EngineLock) controlBaseline = ReadArmory("baseline");
                run.Ev.Json("type", "s3-cargo-baseline", "armory", t.ArmorySlot, "global", t.ArmoryGlobal, "quantity", controlBaseline, "stage", "control batch (vanilla, stock metal armour)");
                control = S3CargoCredits.Recorder(controlBaseline, SelfTestDriver.Ticks);
                Go(Phase.ControlDeliver, now);
                return;
            }
            Go(Phase.Select, now);
        }

        private void DoSelect(float now)
        {
            lock (run.EngineLock) RequireWorkshopAndWorker("before the selection request");
            bool sent = probe.TryRequestSelection(t.WorkshopSlot, t.WorkshopGlobal, out string detail);
            run.Ev.Json("type", "s3-cargo-select", "workshop", t.WorkshopSlot, "global", t.WorkshopGlobal, "sent", sent, "detail", detail);
            if (!sent) { Fail(S3CargoRules.CheckSelected, "WeaponProduction.RequestSelection refused: " + detail); return; }
            Go(Phase.WaitSelected, now, 0.25f);
        }

        private void DoWaitSelected(float now)
        {
            next = now + 0.25f;
            bool ok, nextFixture, currentFixture; string detail;
            lock (run.EngineLock)
            {
                RequireWorkshopAndWorker("while waiting for the selection");
                ok = probe.TryReadSelection(t.WorkshopSlot, t.WorkshopGlobal, out nextFixture, out currentFixture, out detail);
            }
            if (ok && (nextFixture || currentFixture))
            {
                Pass(S3CargoRules.CheckSelected, $"after {Elapsed(now):0.0} s: next={nextFixture}, current={currentFixture}; {detail}");
                lock (run.EngineLock) controlBaseline = ReadArmory("baseline");
                run.Ev.Json("type", "s3-cargo-baseline", "armory", t.ArmorySlot, "global", t.ArmoryGlobal, "quantity", controlBaseline, "stage", "control batch");
                control = S3CargoCredits.Recorder(controlBaseline, SelfTestDriver.Ticks);
                Go(Phase.ControlDeliver, now);
                return;
            }
            if (Elapsed(now) > SelectSeconds)
                Fail(S3CargoRules.CheckSelected, $"the fixture option was not selected within {SelectSeconds:0} s: read={ok}, next={nextFixture}, current={currentFixture}; {detail}");
        }

        // ---- control batch: one ordinary delivery measures the expected yield

        private void DoControlDeliver(float now)
        {
            bool ok; S3CargoBatch batch; string detail; int armory;
            lock (run.EngineLock)
            {
                RequireWorkshopAndWorker("during the control batch");
                ok = probe.TryReadWorkerBatch(t.WorkerSlot, t.WorkerGlobal, out batch, out detail);
                armory = ReadArmory("during the control batch");
            }
            int before = control.Commits.Count;
            control.Observe(SelfTestDriver.Ticks, armory);
            if (control.Commits.Count != before) controlLastCommitTick = SelfTestDriver.Ticks;
            control.Verdict(out string commits);
            if (control.Commits.Any(c => c.Delta < 0)) { Fail(S3CargoRules.CheckControl, "the Armory's fixture good went down during the control batch: " + commits); return; }
            bool carrying = ok && batch.Phase == S3CargoRules.PhaseCargo;
            // Delivered: something was credited, the worker no longer carries, and nothing changed for the settle window.
            if (control.Credited > 0 && !carrying && controlLastCommitTick >= 0 && SelfTestDriver.Ticks - controlLastCommitTick >= FinalSettleTicks)
            {
                expectedYield = control.Credited;
                string vsBase = expectedYield == probe.Yield ? $"equal to the option's base {probe.Yield}" : $"NOT the option's base {probe.Yield}: the worker yield pipeline (yield events, production-bonus rules, fear level, fractional credits) applies";
                Pass(S3CargoRules.CheckControl, $"after {Elapsed(now):0.0} s / {TicksIn} ticks the ordinary fixture batch credited {expectedYield} ({vsBase}); {commits}; now {detail}. Expected yield of the retained batch: {expectedYield}");
                if (expectedYield != probe.Yield) run.Ev.Note($"S3 cargo: the control batch credited {expectedYield}, not the option's base {probe.Yield}; the retained batch is held to {expectedYield}");
                baseline = armory;
                Go(Phase.WaitCargo, now);
                return;
            }
            if (Elapsed(now) > IssueSeconds + CreditSeconds || TicksIn > IssueTicks + CreditTicks)
                Fail(S3CargoRules.CheckControl, $"the ordinary fixture batch was not delivered within {IssueSeconds + CreditSeconds:0} s / {IssueTicks + CreditTicks} ticks: carrying={carrying}; {commits}; {detail}");
        }

        // ---- issue, demolish, receipt

        private void DoWaitCargo(float now)
        {
            next = now + 0.25f;
            bool ok; S3CargoBatch batch; string detail; int armory, wx = -1, wy = -1, ai = -1, tx = -1, ty = -1, armoryAway = int.MaxValue;
            lock (run.EngineLock)
            {
                RequireWorkshopAndWorker("while waiting for the cargo");
                ok = probe.TryReadWorkerBatch(t.WorkerSlot, t.WorkerGlobal, out batch, out detail);
                armory = ReadArmory("while waiting for the cargo");
                if (GameUnitManagerAPI.Instance.TryGetUnitById(t.WorkerSlot, out GameUnit* w) && w != null) { wx = w->r_CurrentTilePositionX; wy = w->r_CurrentTilePositionY; ai = w->r_AIState; tx = w->r_TargetTilePositionX; ty = w->r_TargetTilePositionY; }
                // 0.1.61 (framework-stack): the vanilla twin's walk must target the Armory (its footprint or the tile at its door).
                if (GameBuildingManagerAPI.Instance.TryGetBuildingById(t.ArmorySlot, out GameBuilding* arm) && arm != null && tx >= 0)
                    armoryAway = S3CargoRules.DistanceToFootprint(tx, ty, arm->r_TilePositionXBegin, arm->r_TilePositionYBegin, (int)arm->r_OccupyTileGridSize, (int)arm->r_OccupyTileGridSize);
            }
            var fp = t.WorkshopFootprint;
            int away = wx < 0 ? -1 : S3CargoRules.DistanceToFootprint(wx, wy, fp.X, fp.Y, fp.Width, fp.Height);
            if (armory != baseline)
            {
                Fail(IssuedCheck, $"the Armory was credited ({baseline} -> {armory}) before the harness saw the fixture worker carry the batch: the demolish window was missed; {detail}");
                return;
            }
            bool carrying = ok && batch.Phase == S3CargoRules.PhaseCargo && batch.FixtureOption && batch.FixtureOutput &&
                batch.HomeBuildingId == t.WorkshopSlot && batch.HomeGlobalId == t.WorkshopGlobal;
            // 0.1.61: the vanilla twin carries stock armour: TryGetWorkerBatch has no observation of vanilla-only workers (by
            // contract), so the gate is the delivery walk (AI 8) toward the Armory (target within 2 tiles of its footprint).
            if (Vanilla) carrying = ai == S3CargoRules.DeliveryAiState && armoryAway <= 2;
            if (carrying && cargoSeenTick < 0)
            {
                cargoSeenTick = SelfTestDriver.Ticks;
                run.Ev.Json("type", "s3-cargo-phase-seen", "tick", cargoSeenTick, "x", wx, "y", wy, "tilesFromWorkshop", away, "ai", ai,
                    "note", "phase Cargo seen; the demolish waits until the carrier is outside: AI not " + S3CargoRules.FadeAiState + " (faded in), resumed to " +
                    S3CargoRules.StoredOutputSearchAiState + " or " + S3CargoRules.DeliveryAiState + ", " + S3CargoRules.CarrierClearTiles + " tiles from the workshop footprint");
            }
            if (Faded && carrying && S3CargoRules.CarrierFadedInside(ai))
            {
                Pass(S3CargoRules.CheckFadedIssued, $"after {Elapsed(now):0.0} s / {TicksIn} ticks: carrier faded inside at {wx},{wy} (AI {ai}), {away} tiles from the workshop footprint, {SelfTestDriver.Ticks - cargoSeenTick} ticks after phase Cargo; {detail}");
                Go(Phase.Demolish, now);
                return;
            }
            if (Faded && carrying && ai != S3CargoRules.FadeAiState)
            {
                Fail(S3CargoRules.CheckFadedIssued, $"the carrier had already left the fade state (AI {ai} at {wx},{wy}) when phase Cargo was read; the faded demolish window was missed; {detail}");
                return;
            }
            if (!Faded && carrying && S3CargoRules.CarrierOutside(ai, away))
            {
                Pass(S3CargoRules.CheckIssued, $"after {Elapsed(now):0.0} s / {TicksIn} ticks: carrier outside at {wx},{wy} (AI {ai}), {away} tiles from the workshop footprint, {SelfTestDriver.Ticks - cargoSeenTick} ticks after phase Cargo; worker {t.WorkerSlot}/{t.WorkerGlobal} carries the fixture batch (phase Cargo, fixture option and stored output, home {t.WorkshopSlot}/{t.WorkshopGlobal}); {detail}");
                Go(Phase.Demolish, now);
                return;
            }
            if (Elapsed(now) > IssueSeconds || TicksIn > IssueTicks)
                Fail(IssuedCheck, $"no fixture cargo within {IssueSeconds:0} s / {IssueTicks} ticks: read={ok}, phase={batch.Phase}, fixtureOption={batch.FixtureOption}, fixtureOutput={batch.FixtureOutput}, home={batch.HomeBuildingId}/{batch.HomeGlobalId}; {detail}");
        }

        private int cargoSeenTick = -1;

        // ---- 0.1.49: the faded-carrier variant (-S3CargoDemolishFaded)

        private bool Faded => run.Decision.S3CargoDemolishFaded;
        private bool NoReload => run.Decision.S3CargoNoReload;
        private bool Vanilla => run.Decision.S3CargoVanilla;
        private string IssuedCheck => Faded ? S3CargoRules.CheckFadedIssued : S3CargoRules.CheckIssued;
        private int fadedWatchStart = -1, fadedReturnTick = -1, fadedReturnAi = -1, fadedArmoryFirst = -1, fadedArmoryLast = -1;
        private string fadedReturn, fadedReturnChimp;

        private void DoFadedWatch(float now)
        {
            AliveState state = AliveState.None; uint global = 0; int ai = -1, x = -1, y = -1; string chimp = "unreadable"; long link = -1; int armory = -1;
            lock (run.EngineLock)
            {
                if (GameUnitManagerAPI.Instance.TryGetUnitById(t.WorkerSlot, out GameUnit* u) && u != null)
                {
                    state = u->r_AliveState; global = u->r_GlobalId; ai = u->r_AIState; x = u->r_CurrentTilePositionX; y = u->r_CurrentTilePositionY;
                    chimp = u->r_UnitChimp.ToString(); link = u->r_LinkedProductionBuildingId;
                }
                try { armory = ReadArmory("during the faded watch"); } catch (S3CargoStop) { armory = -1; }
            }
            string now1 = $"slot {t.WorkerSlot}: global {global}, {chimp}, AliveState {state} ({(int)state}), AI {ai}, link {link}, at {x},{y}; Armory fixture good {armory} (baseline {baseline})";
            if (armory >= 0)
            {
                if (fadedArmoryFirst < 0) fadedArmoryFirst = armory;
                if (armory != fadedArmoryLast && fadedArmoryLast >= 0)
                    run.Ev.Json("type", "s3-cargo-faded-watch", "result", "Armory changed", "tick", SelfTestDriver.Ticks, "from", fadedArmoryLast, "to", armory, "baseline", baseline);
                fadedArmoryLast = armory;
            }
            // 0.1.53 (framework-stack): the most carrier-like return is kept (a carrier return outranks any other return).
            if (global == t.WorkerGlobal && state == AliveState.IsAlive &&
                (fadedReturnTick < 0 || (!S3CargoRules.ReturnLooksLikeCarrier(fadedReturnChimp, fadedReturnAi) && S3CargoRules.ReturnLooksLikeCarrier(chimp, ai))))
            {
                fadedReturnTick = SelfTestDriver.Ticks;
                fadedReturn = now1; fadedReturnChimp = chimp; fadedReturnAi = ai;
                run.Ev.Json("type", "s3-cargo-faded-watch", "result", "returned to IsAlive", "ticksAfterReceipt", fadedReturnTick - fadedWatchStart,
                    "carrierState", S3CargoRules.ReturnLooksLikeCarrier(chimp, ai), "detail", now1);
            }
            if (SelfTestDriver.Ticks - fadedWatchStart < S3CargoRules.FadedWatchTicks) return;
            bool credited = fadedArmoryLast >= 0 && fadedArmoryLast > baseline;
            run.Ev.Json("type", "s3-cargo-faded-watch", "result", fadedReturnTick >= 0 ? "returned" : "no return", "ticks", SelfTestDriver.Ticks - fadedWatchStart,
                "armoryBaseline", baseline, "armoryAtReceipt", fadedArmoryFirst, "armoryFinal", fadedArmoryLast, "final", now1);
            string why = S3CargoRules.FadedVerdict(fadedReturnTick >= 0, fadedReturnChimp, fadedReturnAi, credited, out bool fadedPass, out string fadedNote);
            string armoryText = $"Armory fixture good baseline {baseline}, at the receipt {fadedArmoryFirst}, final {fadedArmoryLast}";
            if (!fadedPass)
                Fail(S3CargoRules.CheckFadedOutcome, $"{why}; {(fadedReturnTick >= 0 ? $"return {fadedReturnTick - fadedWatchStart} ticks after the removal receipt ({fadedReturn}); " : "")}{armoryText}; final {now1}");
            else
            {
                if (fadedNote != null) run.Ev.Note("S3 cargo faded carrier: " + fadedNote + $" ({fadedReturnTick - fadedWatchStart} ticks after the receipt: {fadedReturn})");
                Pass(S3CargoRules.CheckFadedOutcome, $"{(fadedNote ?? $"no return to IsAlive within {S3CargoRules.FadedWatchTicks} ticks after the removal receipt")}; {armoryText}; final {now1}; the trail is in s3-cargo-worker records");
            }
            ResumeIfPaused();
            phase = Phase.Done;
        }

        // 0.1.48 (lead, framework-stack): in run-20261204-084155 the worker read AliveState 4 (outside the SE enum) one
        // tick after the demolish and the stop came at once, so whether 4 is a transient stock transition was not
        // observed. A worker that is not IsAlive when the receipt arrives is now watched, unpaused and sampled every
        // frame (whatever its slot then holds), for LossWatchTicks; if it returns to IsAlive with the same identity the
        // stages continue, otherwise the ordinary RequireWorker stop (#170's own IsReallyAlive predicate also requires
        // IsAlive) follows with the whole post-removal trail.
        private const int LossWatchTicks = 120;
        private int lossWatchStart = -1;

        private bool WorkerSettledAfterRemoval()
        {
            AliveState state; uint global;
            lock (run.EngineLock)
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(t.WorkerSlot, out GameUnit* u) || u == null) return true;   // RequireWorker names it
                state = u->r_AliveState; global = u->r_GlobalId;
            }
            if (global != t.WorkerGlobal || state == AliveState.IsAlive)
            {
                if (lossWatchStart >= 0)
                    run.Ev.Json("type", "s3-cargo-loss-watch", "result", state == AliveState.IsAlive && global == t.WorkerGlobal ? "returned to IsAlive" : "slot holds another unit",
                        "ticks", SelfTestDriver.Ticks - lossWatchStart, "state", state.ToString(), "global", (long)global);
                return true;
            }
            if (lossWatchStart < 0)
            {
                lossWatchStart = SelfTestDriver.Ticks;
                run.Ev.Json("type", "s3-cargo-loss-watch", "result", "watching", "tick", lossWatchStart, "state", state.ToString(), "stateValue", (int)state,
                    "note", "worker not IsAlive at the removal receipt; unpaused and sampled every frame for " + LossWatchTicks + " ticks before the verdict");
                return false;
            }
            if (SelfTestDriver.Ticks - lossWatchStart < LossWatchTicks) return false;
            run.Ev.Json("type", "s3-cargo-loss-watch", "result", "still not IsAlive", "ticks", SelfTestDriver.Ticks - lossWatchStart, "state", state.ToString(), "stateValue", (int)state);
            return true;
        }

        private void DoDemolish(float now)
        {
            int x = t.WorkshopFootprint.X + 1, y = t.WorkshopFootprint.Y + 1;
            int mouseState = demolishTries == 0 ? 1 : 2;   // the demolish tool's press, then held (CrusaderDEHandicap self-test, measured 2026-10-12)
            removalsSeen = probe.CopyRemovals(0, new List<S3CargoRemoval>());
            int armoryBefore;
            lock (run.EngineLock) armoryBefore = ReadArmory("right before the demolish");
            run.Ev.Json("type", "s3-cargo-armory-before-demolish", "tick", SelfTestDriver.Ticks, "armory", armoryBefore, "baseline", baseline, "vanilla", Vanilla);
            if (armoryBefore != baseline) { Fail(IssuedCheck, $"the Armory changed ({baseline} -> {armoryBefore}) right before the demolish; the window was missed"); return; }
            global::EngineInterface.DeleteBuilding(x, y, Owner, inGameNotEditor: true, mouseState: mouseState);
            demolishTries++;
            run.Ev.Json("type", "s3-cargo-demolish", "workshop", t.WorkshopSlot, "global", t.WorkshopGlobal, "x", x, "y", y,
                "mouseState", mouseState, "try", demolishTries, "tick", SelfTestDriver.Ticks, "receiptsBefore", removalsSeen,
                "route", "EngineInterface.DeleteBuilding(x, y, player 1, inGameNotEditor, mouseState): the stock demolish tool's call");
            Go(Phase.WaitReceipt, now);
        }

        private void DoWaitReceipt(float now)
        {
            removals.Clear();
            probe.CopyRemovals(removalsSeen, removals);
            foreach (var r in removals)
            {
                run.Ev.Json("type", "s3-cargo-removal-receipt", "receipt", S3CargoRules.Describe(r));
                if (S3CargoRules.IsTerminalRemoval(r, t.WorkshopSlot, t.WorkshopGlobal, (int)eStructs.STRUCT_ARMOURERS_WORKSHOP, Owner)) { receipt = r; break; }
            }
            removalsSeen += removals.Count;
            if (receipt.HasValue && Faded)
            {
                Pass(S3CargoRules.CheckRemoved, $"{S3CargoRules.Describe(receipt.Value)} after {demolishTries} demolish call(s), {TicksIn} ticks; faded variant: the world stays unpaused while the worker slot is watched for {S3CargoRules.FadedWatchTicks} ticks");
                fadedWatchStart = SelfTestDriver.Ticks;
                lossWatchStart = fadedWatchStart;   // samples continue whatever the slot holds
                Go(Phase.FadedWatch, now);
                return;
            }
            if (receipt.HasValue && !WorkerSettledAfterRemoval()) return;
            if (receipt.HasValue && NoReload)
            {
                // 0.1.58: the same world keeps running to the credit (no checkpoint save, no reload).
                string worker; int armory;
                lock (run.EngineLock) { worker = RequireWorker("after the removal", out homeAfterRemoval); armory = ReadArmory("after the removal"); }
                if (armory != baseline) { Fail(S3CargoRules.CheckRemoved, $"the Armory was already credited ({baseline} -> {armory}) when the removal receipt arrived"); return; }
                Pass(S3CargoRules.CheckRemoved, $"{S3CargoRules.Describe(receipt.Value)} after {demolishTries} demolish call(s), {TicksIn} ticks; {worker}; {homeAfterRemoval}; no-reload variant: the world keeps running to the credit");
                credits = new S3CargoCredits(baseline, expectedYield, SelfTestDriver.Ticks);
                Go(Phase.Credit, now);
                return;
            }
            if (receipt.HasValue)
            {
                // Hold the world still at once: the checkpoint must precede the first credit.
                global::Director.instance.SetPausedState(true);
                string worker; int armory;
                lock (run.EngineLock) { worker = RequireWorker("after the removal", out homeAfterRemoval); armory = ReadArmory("after the removal"); }
                bool batchRead;
                lock (run.EngineLock) batchRead = probe.TryReadWorkerBatch(t.WorkerSlot, t.WorkerGlobal, out _, out _);
                notes.Add($"after removal: TryGetWorkerBatch {(batchRead ? "still reads a batch" : "unavailable (home destroyed, by contract)")}");
                run.Ev.Note($"S3 cargo: after the terminal removal the worker batch read is {(batchRead ? "still available" : "unavailable, as the #170 contract states for a destroyed home")}; intermediate carry is not observable through the public API");
                if (armory != baseline)
                {
                    Fail(S3CargoRules.CheckRemoved, $"the Armory was already credited ({baseline} -> {armory}) when the removal receipt arrived; the checkpoint between removal and first credit cannot be taken");
                    return;
                }
                Pass(S3CargoRules.CheckRemoved, $"{S3CargoRules.Describe(receipt.Value)} after {demolishTries} demolish call(s), {TicksIn} ticks; {worker}; {homeAfterRemoval}; stock pause set");
                Go(Phase.Pause, now, 0.1f);
                quietTicks = SelfTestDriver.Ticks; quietSince = now;
                return;
            }
            next = now + 0.1f;
            if (Elapsed(now) > ReceiptSeconds || TicksIn > ReceiptTicks)
            {
                if (demolishTries == 1) { Go(Phase.Demolish, now); return; }
                Fail(S3CargoRules.CheckRemoved, $"no matching BuildingRemoval receipt within {ReceiptSeconds:0} s / {ReceiptTicks} ticks after {demolishTries} demolish calls; {removalsSeen} receipt(s) seen (see s3-cargo-removal-receipt lines)");
            }
        }

        // ---- pause, save, load (ScenarioS5Stress's stock route; saves in the run folder)

        private void DoPause(float now, Phase then)
        {
            next = now + 0.1f;
            var director = global::Director.instance;
            if (!director.Paused) director.SetPausedState(true);
            if (SelfTestDriver.Ticks != quietTicks) { quietTicks = SelfTestDriver.Ticks; quietSince = now; }
            if (Elapsed(now) > QuietLimitSeconds)
            {
                Fail(then == Phase.CheckpointSave ? S3CargoRules.CheckCheckpointSave : S3CargoRules.CheckFinalSave, $"the simulation did not stop ticking within {QuietLimitSeconds:0} s of the stock pause");
                return;
            }
            if (now - quietSince < 0.5f || !director.Paused) return;
            Go(then, now);
        }

        private string Save(string name, out string sha, out string problem)
        {
            string dir = Path.Combine(run.Decision.RunDir, "s3-saves");
            Directory.CreateDirectory(dir);
            string path = Path.Combine(dir, name);
            var sw = Stopwatch.StartNew();
            DateTime started = DateTime.UtcNow;
            problem = null; sha = null;
            try { global::EditorDirector.instance.SaveSaveGameOrMap(path, ""); }   // the in-game save's own call (HUD_IngameMenu Save)
            catch (Exception ex) { problem = "threw " + ex.GetType().Name + ": " + ex.Message; }
            sw.Stop();
            var fi = new FileInfo(path);
            if (problem == null && !(fi.Exists && fi.Length > 0 && fi.LastWriteTimeUtc >= started.AddSeconds(-2))) problem = "wrote no new file";
            if (problem == null) sha = Evidence.Sha256File(path);
            run.Ev.Bz("counter", problem != null, "topic", "s3-cargo-save", "file", name, "ok", problem == null, "ms", Math.Round(sw.Elapsed.TotalMilliseconds, 1), "bytes", fi.Exists ? fi.Length : 0);
            return path;
        }

        private void DoCheckpointSave(float now)
        {
            int armory; string worker;
            lock (run.EngineLock) { worker = RequireWorker("at the checkpoint", out _); armory = ReadArmory("at the checkpoint"); }
            if (armory != baseline) { Fail(S3CargoRules.CheckCheckpointSave, $"the Armory was credited ({baseline} -> {armory}) before the checkpoint save"); return; }
            worldBefore = probe.TryReadWorld(out sessionBefore, out generationBefore);
            checkpointPath = Save("s3-cargo-checkpoint.sav", out checkpointSha, out string problem);
            if (problem != null) { Fail(S3CargoRules.CheckCheckpointSave, $"EditorDirector.SaveSaveGameOrMap({checkpointPath}) {problem}"); return; }
            WriteManifest("checkpoint");
            Pass(S3CargoRules.CheckCheckpointSave, $"{new FileInfo(checkpointPath).Length} bytes sha256 {checkpointSha} at {checkpointPath} (paused; Armory {armory} = baseline; {worker}; world {(worldBefore ? $"{sessionBefore}/{generationBefore}" : "unreadable")})");
            Go(Phase.Load, now);
        }

        private void DoLoad(float now)
        {
            var director = global::Director.instance;
            if (director.MultiplayerGame) { Fail(S3CargoRules.CheckReload, "Director.MultiplayerGame is true: the single-player load route is not available"); return; }
            var header = global::MapFileManager.Instance.GetFileInfoFromFileName(checkpointPath, checkpointPath, 0, false);
            if (header == null) { Fail(S3CargoRules.CheckReload, "the real header parser returned no header for the checkpoint save"); return; }
            var sw = Stopwatch.StartNew();
            string error = null;
            try
            {
                // The stock in-game Load (KeyManager / HUD_IngameMenu Normal), as ScenarioS5Stress.DoLoad.
                director.SetPausedState(false);
                global::EditorDirector.instance.stopGameSim();
                global::Platform_Multiplayer.Instance.gameMembers = null;
                global::EditorDirector.instance.loadSaveGame(header.filePath, header.standAlone_filename, header);
                global::CrusaderDE.MainViewModel.Instance.InitObjectiveGoodsPanelDelayed();
            }
            catch (Exception ex) { error = ex.GetType().Name + ": " + ex.Message; }
            sw.Stop();
            bool running = director.SimRunning;
            if (running) director.SetPausedState(true);   // hold the loaded state still for the identity read
            run.Ev.Bz("counter", !running || error != null, "topic", "s3-cargo-load", "ok", error == null && running, "ms", Math.Round(sw.Elapsed.TotalMilliseconds, 1));
            if (error != null || !running)
            {
                Fail(S3CargoRules.CheckReload, $"the stock load route {(error != null ? "threw " + error : "returned without a running simulation")} after {sw.Elapsed.TotalMilliseconds:0} ms");
                return;
            }
            Go(Phase.PostLoad, now, 0.25f);
        }

        private void DoPostLoad(float now)
        {
            next = now + 0.25f;
            string problem = ordinaryProblem();
            if (problem != null)
            {
                if (Elapsed(now) > LoadReadySeconds) Fail(S3CargoRules.CheckReload, $"the loaded world was not ready within {LoadReadySeconds:0} s: {problem}");
                return;
            }
            bool worldAfter = probe.TryReadWorld(out long sessionAfter, out long generationAfter);
            string worker; int armory;
            lock (run.EngineLock)
            {
                worker = RequireWorker("after the reload", out homeAfterLoad);
                RequireArmory("after the reload");
                armory = ReadArmory("after the reload");
            }
            string world;
            if (worldBefore && worldAfter)
            {
                if (sessionAfter == sessionBefore && generationAfter == generationBefore)
                {
                    Fail(S3CargoRules.CheckReload, $"no fresh world: WorldMutationEvents reads the same world {sessionAfter}/{generationAfter} before the save and after the load");
                    return;
                }
                world = $"world {sessionBefore}/{generationBefore} -> {sessionAfter}/{generationAfter}";
            }
            else
            {
                // TryGetCurrentWorld is documented for a publisher context; from the Unity thread it may read false.
                world = $"world generation unreadable here (before {(worldBefore ? $"{sessionBefore}/{generationBefore}" : "false")}, after {(worldAfter ? $"{sessionAfter}/{generationAfter}" : "false")}); the stock load route returned a running simulation";
                run.Ev.Note("S3 cargo: " + world);
            }
            if (armory != baseline) { Fail(S3CargoRules.CheckReload, $"the Armory reads {armory} after the reload, not the saved {baseline}"); return; }
            Pass(S3CargoRules.CheckReload, $"{world}; {worker}; {homeAfterLoad}; Armory {t.ArmorySlot}/{t.ArmoryGlobal} holds {armory} (baseline)");
            credits = new S3CargoCredits(baseline, expectedYield, SelfTestDriver.Ticks);
            global::Director.instance.SetPausedState(false);
            Go(Phase.Credit, now);
        }

        // ---- credits

        // 0.1.60 (framework-stack, lead): during delivery a worker that leaves IsAlive is watched unpaused for LossWatchTicks
        // (every frame sampled) before the stop, and each Armory credit records the carrier's AI state and tile (arrival).
        private int creditLossStart = -1, creditCommitsSeen;

        private void DoCredit(float now)
        {
            int armory; string worker, home;
            AliveState alive = AliveState.None; uint global = 0; int ai = -1, wx = -1, wy = -1;
            lock (run.EngineLock)
            {
                if (GameUnitManagerAPI.Instance.TryGetUnitById(t.WorkerSlot, out GameUnit* u) && u != null)
                { alive = u->r_AliveState; global = u->r_GlobalId; ai = u->r_AIState; wx = u->r_CurrentTilePositionX; wy = u->r_CurrentTilePositionY; }
            }
            if (global == t.WorkerGlobal && alive != AliveState.IsAlive)
            {
                if (creditLossStart < 0)
                {
                    creditLossStart = SelfTestDriver.Ticks;
                    lossWatchStart = creditLossStart;   // samples continue whatever the slot holds
                    run.Ev.Json("type", "s3-cargo-loss-watch", "result", "watching", "stage", "Credit", "tick", creditLossStart, "state", alive.ToString(), "stateValue", (int)alive,
                        "note", "worker not IsAlive during delivery; unpaused and sampled every frame for " + LossWatchTicks + " ticks before the verdict");
                }
                if (SelfTestDriver.Ticks - creditLossStart < LossWatchTicks) return;
                int armoryNow;
                lock (run.EngineLock) armoryNow = ReadArmory("after the delivery loss watch");
                run.Ev.Json("type", "s3-cargo-loss-watch", "result", "still not IsAlive", "stage", "Credit", "ticks", SelfTestDriver.Ticks - creditLossStart,
                    "state", alive.ToString(), "stateValue", (int)alive, "armory", armoryNow, "baseline", baseline);
            }
            else if (creditLossStart >= 0 && global == t.WorkerGlobal && alive == AliveState.IsAlive)
            {
                string chimpBack = "unreadable";
                lock (run.EngineLock) if (GameUnitManagerAPI.Instance.TryGetUnitById(t.WorkerSlot, out GameUnit* back) && back != null) chimpBack = back->r_UnitChimp.ToString();
                run.Ev.Json("type", "s3-cargo-loss-watch", "result", S3CargoRules.IsUnemployment(t.WorkerGlobal, global, true, chimpBack) ? "un-employed (converted, same global id)" : "returned to IsAlive",
                    "stage", "Credit", "ticks", SelfTestDriver.Ticks - creditLossStart, "ai", ai, "chimp", chimpBack);
                creditLossStart = -1; lossWatchStart = -1;
            }
            lock (run.EngineLock) { worker = RequireWorker("during delivery", out home); armory = ReadArmory("during delivery"); }
            credits.Observe(SelfTestDriver.Ticks, armory);
            if (credits.Commits.Count > creditCommitsSeen)
            {
                for (int i = creditCommitsSeen; i < credits.Commits.Count; i++)
                    run.Ev.Json("type", "s3-cargo-credit-commit", "tick", SelfTestDriver.Ticks, "delta", credits.Commits[i].Delta, "carrierAi", ai, "carrierX", wx, "carrierY", wy,
                        "armory", armory, "baseline", baseline);
                creditCommitsSeen = credits.Commits.Count;
            }
            var state = credits.Verdict(out string detail);
            if (state == S3CreditState.Waiting)
            {
                if (Elapsed(now) > CreditSeconds || TicksIn > CreditTicks)
                    Fail(S3CargoRules.CheckCredited, $"the full yield was not credited within {CreditSeconds:0} s / {CreditTicks} ticks after the reload: {detail}; {worker}; {home}");
                return;
            }
            if (state == S3CreditState.Fail) { Fail(S3CargoRules.CheckCredited, detail + "; " + worker + "; " + home); return; }
            if (state == S3CreditState.NotSeparable)
            {
                Skip(S3CargoRules.CheckCredited, "the whole yield appeared between two samples several ticks apart, so separate commits cannot be told apart: " + detail);
                return;
            }
            if (finalSettle < 0) { finalSettle = SelfTestDriver.Ticks; return; }
            if (SelfTestDriver.Ticks - finalSettle < FinalSettleTicks) return;   // let anything extra show before the verdict
            Pass(S3CargoRules.CheckCredited, detail + $"; stable {FinalSettleTicks} ticks after the final credit; {worker}; {home}");
            homeAtFinal = home;
            Go(Phase.FinalPause, now, 0.1f);
            quietTicks = SelfTestDriver.Ticks; quietSince = now;
        }

        private void DoFinalSave(float now)
        {
            string worker;
            lock (run.EngineLock) worker = RequireWorker("at the final save", out homeAtFinal);
            finalPath = Save("s3-cargo-final.sav", out finalSha, out string problem);
            if (problem != null) { Fail(S3CargoRules.CheckFinalSave, $"EditorDirector.SaveSaveGameOrMap({finalPath}) {problem}"); return; }
            WriteManifest("final");
            Pass(S3CargoRules.CheckFinalSave, $"{new FileInfo(finalPath).Length} bytes sha256 {finalSha} at {finalPath}; {worker}; {homeAtFinal}");
            global::Director.instance.SetPausedState(false);
            phase = Phase.Done;
        }

        // ---- reads (callers hold the engine monitor)

        // 0.1.47: rig run-20261204-074455 (0.1.45) lost the worker during the control batch (MarkedForDeletion) with no
        // trace of why. Every read of the worker now samples its state; a change of alive state, AI state, health or
        // 4-tile cell goes to result.jsonl (s3-cargo-worker, at most 300), the last 8 stay in memory, and a lost worker
        // adds them plus every unit within 16 tiles of its last cell (s3-cargo-worker-loss) to the stop.
        private readonly Queue<string> workerTrail = new Queue<string>();
        private string lastWorkerKey, sampleBatch = "batch unread";
        private int workerRecords, lastWorkerX = -1, lastWorkerY = -1;

        private void SampleWorker(GameUnit* u)
        {
            int x = u->r_CurrentTilePositionX, y = u->r_CurrentTilePositionY;
            if (u->r_AliveState == AliveState.IsAlive) { lastWorkerX = x; lastWorkerY = y; }
            string key = $"{u->r_AliveState}|{u->r_AIState}|{u->r_ResumeAIState}|{u->r_GlobalId}|{u->r_UnitChimp}|{u->r_LinkedProductionBuildingId}|{u->r_CurrentHealth}|{u->r_IsKilledByProjectile}|{x / 4}|{y / 4}|{sampleBatch}";
            if (key == lastWorkerKey) return;
            lastWorkerKey = key;
            workerTrail.Enqueue($"t{SelfTestDriver.Ticks} {phase} g{u->r_GlobalId} {u->r_UnitChimp} {u->r_AliveState}({(int)u->r_AliveState}) AI {u->r_AIState}/{u->r_ResumeAIState} link {u->r_LinkedProductionBuildingId} hp {u->r_CurrentHealth}/{u->r_MaxHealth} at {x},{y} to {u->r_TargetTilePositionX},{u->r_TargetTilePositionY} stateTimer {u->r_TimeSinceDeathTicker} killedByProjectile {u->r_IsKilledByProjectile} attacking {u->r_AttackingUnitId}; {sampleBatch}");
            while (workerTrail.Count > 24) workerTrail.Dequeue();
            if (workerRecords >= 300) return;
            workerRecords++;
            run.Ev.Json("type", "s3-cargo-worker", "tick", SelfTestDriver.Ticks, "stage", phase.ToString(), "global", (long)u->r_GlobalId, "alive", u->r_AliveState.ToString(), "aliveValue", (int)u->r_AliveState,
                "ai", (int)u->r_AIState, "resumeAi", (int)u->r_ResumeAIState, "hp", (long)u->r_CurrentHealth, "maxHp", (long)u->r_MaxHealth,
                "x", x, "y", y, "targetX", (int)u->r_TargetTilePositionX, "targetY", (int)u->r_TargetTilePositionY,
                "stateTimer", (int)u->r_TimeSinceDeathTicker, "killedByProjectile", (int)u->r_IsKilledByProjectile, "attacking", (int)u->r_AttackingUnitId, "chimp", u->r_UnitChimp.ToString(),
                "link", (long)u->r_LinkedProductionBuildingId, "batch", sampleBatch);
        }

        /// <summary>Every live or dying unit within 16 tiles of the worker's last live cell (at most 24), for a lost worker.</summary>
        private string WorkerLoss(string what)
        {
            var near = new List<string>();
            int total = 0;
            if (lastWorkerX >= 0)
            {
                var api = GameUnitManagerAPI.Instance;
                int span = api.GetUnitArray().Length;
                for (int id = 1; id <= span; id++)
                {
                    if (!api.TryGetUnitById(id, out GameUnit* n) || n == null || (int)n->r_AliveState == 0) continue;
                    if (Math.Abs(n->r_CurrentTilePositionX - lastWorkerX) > 16 || Math.Abs(n->r_CurrentTilePositionY - lastWorkerY) > 16) continue;
                    total++;
                    if (near.Count < 24)
                        near.Add($"{id}/{n->r_GlobalId} {n->r_UnitChimp} p{n->r_ControllableForPlayerId} {n->r_AliveState} hp {n->r_CurrentHealth}/{n->r_MaxHealth} AI {n->r_AIState} at {n->r_CurrentTilePositionX},{n->r_CurrentTilePositionY} attacking {n->r_AttackingUnitId}");
                }
            }
            string ev;
            lock (workerEventSync) ev = workerEvent;
            run.Ev.Json("type", "s3-cargo-worker-loss", "what", what, "lastX", lastWorkerX, "lastY", lastWorkerY, "nearbyUnits", total,
                "nearby", string.Join(" | ", near), "trail", string.Join(" | ", workerTrail), "lastHookEvent", ev);
            return $"; hook event: {ev ?? "none (no delete or kill hook fired for the worker slot)"}; last worker samples: {string.Join(" | ", workerTrail.Skip(Math.Max(0, workerTrail.Count - 4)))}; {total} unit(s) within 16 tiles of {lastWorkerX},{lastWorkerY} (s3-cargo-worker-loss)";
        }

        private string RequireWorker(string when, out string home)
        {
            if (!GameUnitManagerAPI.Instance.TryGetUnitById(t.WorkerSlot, out GameUnit* u) || u == null)
                throw new S3CargoStop($"the worker slot {t.WorkerSlot} is unreadable {when}" + WorkerLoss("unreadable"));
            if (u->r_GlobalId != t.WorkerGlobal) throw new S3CargoStop($"the worker {t.WorkerSlot}/{t.WorkerGlobal} is gone {when}: the slot now holds global {u->r_GlobalId}" + WorkerLoss("gone"));
            SampleWorker(u);
            if (u->r_AliveState != AliveState.IsAlive) throw new S3CargoStop($"the worker {t.WorkerSlot}/{t.WorkerGlobal} is not alive {when} (state {u->r_AliveState})" + WorkerLoss("not alive"));
            if (u->r_ControllableForPlayerId != Owner) throw new S3CargoStop($"the worker {t.WorkerSlot}/{t.WorkerGlobal} changed owner {when} ({u->r_ControllableForPlayerId})");
            int linkId = (int)u->r_LinkedProductionBuildingId; uint linkGlobal = (uint)u->r_LinkedProductionBuildingGlobalId;
            var cls = S3CargoRules.ClassifyHome(linkId, linkGlobal, t.WorkshopSlot, t.WorkshopGlobal);
            home = S3CargoRules.Describe(cls, linkId, linkGlobal);
            if (cls == S3CargoHome.NewHome)
            {
                string chimpNow = u->r_UnitChimp.ToString();
                if (S3CargoRules.IsUnemployment(t.WorkerGlobal, u->r_GlobalId, u->r_AliveState == AliveState.IsAlive, chimpNow))
                    throw new S3CargoStop($"the worker {t.WorkerSlot}/{t.WorkerGlobal} was {S3CargoRules.DescribeUnemployment(chimpNow, linkId, u->r_AIState)} {when}; {home}" + WorkerLoss("un-employed"));
                throw new S3CargoStop($"the worker {t.WorkerSlot}/{t.WorkerGlobal} got a new home {when}: {home}");
            }
            return $"worker {t.WorkerSlot}/{t.WorkerGlobal} alive, {u->r_UnitChimp}, owner {Owner}";
        }

        private void RequireWorkshopAndWorker(string when)
        {
            if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(t.WorkshopSlot, out GameBuilding* b) || b == null || b->r_GlobalId != t.WorkshopGlobal ||
                b->r_AliveState != AliveState.IsAlive || b->r_BuildingType != eStructs.STRUCT_ARMOURERS_WORKSHOP || b->r_PlayerIdOwner != Owner)
                throw new S3CargoStop($"the fixture Armourer {t.WorkshopSlot}/{t.WorkshopGlobal} is not alive with its identity {when}");
            RequireWorker(when, out string home);
            if (!home.StartsWith("home link retained", StringComparison.Ordinal))
                throw new S3CargoStop($"the employed worker left the fixture Armourer {when}: {home}");
            RequireArmory(when);
        }

        private void RequireArmory(string when)
        {
            if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(t.ArmorySlot, out GameBuilding* b) || b == null || b->r_GlobalId != t.ArmoryGlobal ||
                b->r_AliveState != AliveState.IsAlive || b->r_BuildingType != eStructs.STRUCT_ARMOURY || b->r_PlayerIdOwner != Owner)
                throw new S3CargoStop($"the fixture Armory {t.ArmorySlot}/{t.ArmoryGlobal} is not alive with its identity {when}");
        }

        private int ReadArmory(string when)
        {
            if (Vanilla) return (int)GamePlayerManagerAPI.Instance.GetGoodAmount(Owner, eGoods.STORED_METAL_ARMOUR);   // 0.1.61: the vanilla twin
            if (!probe.TryReadArmoryQuantity(t.ArmorySlot, out int quantity, out string detail))
                throw new S3CargoStop($"the Armory's registered good is unreadable {when}: {detail}");
            return quantity;
        }

        // ---- results

        private void WriteManifest(string stage)
        {
            var o = new S5Obj();
            o.Add("schema", "byz-selftest-s3-cargo/1").Add("stage", stage).Add("issuing_player", Owner)
             .Add("worker_slot", t.WorkerSlot).Add("worker_global", (long)t.WorkerGlobal)
             .Add("home_slot", t.WorkshopSlot).Add("home_global", (long)t.WorkshopGlobal)
             .Add("armory_slot", t.ArmorySlot).Add("armory_global", (long)t.ArmoryGlobal)
             .Add("option_base", probe.Yield).Add("yield", expectedYield).Add("baseline", baseline)
             .Add("control_baseline", controlBaseline)
             .Add("control_commits", control == null ? new List<object>() : control.Commits.Select(c => (object)new S5Obj().Add("tick_before", c.TickBefore).Add("tick_after", c.TickAfter).Add("delta", c.Delta).Add("quantity", c.Quantity)).ToList())
             .Add("checkpoint", checkpointPath == null ? null : Path.GetFileName(checkpointPath)).Add("checkpoint_sha256", checkpointSha)
             .Add("final", finalPath == null ? null : Path.GetFileName(finalPath)).Add("final_sha256", finalSha)
             .Add("home_after_removal", homeAfterRemoval).Add("home_after_load", homeAfterLoad).Add("home_at_final", homeAtFinal)
             .Add("commits", credits == null ? new List<object>() : credits.Commits.Select(c => (object)new S5Obj().Add("tick_before", c.TickBefore).Add("tick_after", c.TickAfter).Add("delta", c.Delta).Add("quantity", c.Quantity)).ToList())
             .Add("notes", notes.Cast<object>().ToList())
             .Add("probe", probe.Identity);
            string path = Path.Combine(run.Decision.RunDir, "s3-cargo.json");
            File.WriteAllText(path + ".tmp", S5JsonOut.Write(o));
            if (File.Exists(path)) File.Delete(path);
            File.Move(path + ".tmp", path);
        }

        private void Pass(string check, string detail) { run.Ev.Pass(check, detail); checksDone++; }

        private void Fail(string check, string detail) { run.Ev.Fail(check, detail); Stop(check, "FAIL"); }

        private void Skip(string check, string detail) { run.Ev.Skip(check, detail); Stop(check, "SKIP"); }

        private void Stop(string at, string status)
        {
            foreach (string c in S3CargoRules.ChecksFor(Faded, NoReload, Vanilla).SkipWhile(c => c != at).Skip(1))
                run.Ev.Skip(c, $"not reached: the stage '{at}' ended {status}");
            ResumeIfPaused();
            phase = Phase.Done;
        }

        private static void ResumeIfPaused()
        {
            try { var d = global::Director.instance; if (d != null && d.Paused) d.SetPausedState(false); } catch (Exception) { }
        }

        /// <summary>A bounded stop: the current stage's check fails with this reason and the rest are SKIP.</summary>
        internal void Refuse(string detail)
        {
            if (phase == Phase.Done) return;
            string current = CurrentCheck();
            run.Ev.Fail(current, detail);
            Stop(current, "FAIL");
        }

        private string CurrentCheck()
        {
            switch (phase)
            {
                case Phase.Register: return S3CargoRules.CheckRegistered;
                case Phase.Select: case Phase.WaitSelected: return S3CargoRules.CheckSelected;
                case Phase.ControlDeliver: return S3CargoRules.CheckControl;
                case Phase.WaitCargo: return IssuedCheck;
                case Phase.Demolish: case Phase.WaitReceipt: return S3CargoRules.CheckRemoved;
                case Phase.Pause: case Phase.CheckpointSave: return S3CargoRules.CheckCheckpointSave;
                case Phase.Load: case Phase.PostLoad: return S3CargoRules.CheckReload;
                case Phase.Credit: return S3CargoRules.CheckCredited;
                case Phase.FadedWatch: return S3CargoRules.CheckFadedOutcome;
                default: return S3CargoRules.CheckFinalSave;
            }
        }

        private sealed class S3CargoStop : Exception { internal S3CargoStop(string m) : base(m) { } }
    }
}
