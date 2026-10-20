// S3 is a native employment/setup probe, not a Medium production or delivery test.
// It creates only a disposable editor fixture. No unit, population, worker link,
// production choice, timer or native stock field is written directly.
using System;
using System.Collections.Generic;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Buildings;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineSelfTest
{
    internal sealed unsafe class ScenarioS3 : IDisposable
    {
        internal const string CheckSetup = "S3 native economic fixture initialized";
        internal const string CheckEmployment = "S3 native Armorer employment observed";
        private const int Owner = 1, MaxCreated = 24, MaxTicks = 4800, MaxSnapshots = 26;
        private const float ReadySeconds = 15f, EmploymentSeconds = 120f;
        private enum Phase { Place, Ready, Supply, Employ, Done }
        private sealed class Created
        {
            internal int Slot;
            internal uint Global;
            internal eStructs Type;
        }
        private static readonly (eMappers Mapper, eStructs Type, int X, int Y)[] Buildings =
        {
            (eMappers.MAPPER_KEEP1, eStructs.STRUCT_KEEP_ONE, 60, 60), (eMappers.MAPPER_HOVEL, eStructs.STRUCT_HOVEL, 68, 60),
            (eMappers.MAPPER_STORES, eStructs.STRUCT_GOODS_YARD, 60, 67), (eMappers.MAPPER_GRANARY, eStructs.STRUCT_GRANARY, 68, 68),
            (eMappers.MAPPER_ARMOURY, eStructs.STRUCT_ARMOURY, 74, 68), (eMappers.MAPPER_ARMOURER, eStructs.STRUCT_ARMOURERS_WORKSHOP, 74, 60),
        };
        private readonly SelfTestRun run;
        private readonly List<Created> created = new List<Created>(MaxCreated);
        private readonly List<int> captured = new List<int>(MaxCreated);
        private IDisposable spawn;
        private Phase phase;
        private int cursor, startTicks, snapshots, firstWorkerTick;
        private uint firstWorkerGlobal;
        private bool placing, overflow, setupPassed;
        private float started = -1f, nextPoll, nextSnapshot;
        internal string Progress => $"S3 {phase}, prefabs {cursor}/{Buildings.Length}";
        internal ScenarioS3(SelfTestRun owner) { run = owner; }

        internal bool Tick(float now)
        {
            if (phase == Phase.Done) return true;
            try
            {
                if (started < 0f)
                {
                    if (run.EngineLock == null) throw new InvalidOperationException("Actual EngineInterface.threadLock is unavailable; no fixture mutation permitted.");
                    if (run.SecondsLeft < ReadySeconds + EmploymentSeconds + 10f)
                        throw new InvalidOperationException("Insufficient run time for the bounded native employment probe.");
                    started = now;
                    spawn = BuildingR3EventHooks.OnBuildingSpawn.Observable.Subscribe(OnSpawn);
                }
                if (now < nextPoll) return false;
                nextPoll = now + 0.5f;
                lock (run.EngineLock)
                {
                    switch (phase)
                    {
                        case Phase.Place:
                            Place();
                            if (++cursor == Buildings.Length) { Dispose(); phase = Phase.Ready; started = now; }
                            break;
                        case Phase.Ready:
                            if (!FixtureReady(out string waiting))
                            {
                                if (now - started >= ReadySeconds) throw new InvalidOperationException("Native fixture did not initialize: " + waiting);
                                break;
                            }
                            phase = Phase.Supply;
                            break;
                        case Phase.Supply:
                            Supply();
                            setupPassed = true;
                            run.Ev.Pass(CheckSetup, $"Six native CreatePrefab calls, {created.Count} identity-pinned buildings; native Keep/housing, bread and iron verified. This is setup only.");
                            started = now; startTicks = SelfTestDriver.Ticks; nextSnapshot = now;
                            phase = Phase.Employ;
                            break;
                        case Phase.Employ:
                            bool linked = Observe(now, out string detail);
                            if (linked)
                            {
                                run.Ev.Pass(CheckEmployment, detail + "; same live reciprocal worker identity observed on two distinct simulation ticks. Production/delivery remains untested.");
                                phase = Phase.Done;
                            }
                            else if (now - started >= EmploymentSeconds || SelfTestDriver.Ticks - startTicks >= MaxTicks)
                            {
                                run.Ev.Fail(CheckEmployment, "Native employment not demonstrated within 120 s / 4800 OnTick events: " + detail);
                                phase = Phase.Done;
                            }
                            break;
                    }
                }
            }
            catch (Exception ex)
            {
                run.Ev.Fail(setupPassed ? CheckEmployment : CheckSetup, ex.GetType().Name + ": " + ex.Message);
                if (!setupPassed) run.Ev.Skip(CheckEmployment, "Native setup failed; no employment conclusion.");
                phase = Phase.Done;
            }
            if (phase == Phase.Done) Dispose();
            return phase == Phase.Done;
        }

        private void OnSpawn(BuildingSpawnEventArgs args)
        {
            if (!placing || args == null || args.Phase != EventHookPhase.Post || args.PlayerId != Owner || args.ReturnValue <= 0 || args.ReturnValue > int.MaxValue) return;
            if (captured.Count >= MaxCreated) { overflow = true; return; }
            captured.Add((int)args.ReturnValue);
        }

        private void Place()
        {
            var item = Buildings[cursor];
            int scale = BuildingScales.GetScale(item.Mapper);
            if (scale < 1) throw new InvalidOperationException("Native building scale missing for " + item.Mapper);
            captured.Clear(); placing = true;
            long result;
            try { result = GameBuildingManagerAPI.Instance.CreatePrefab(Owner, item.X, item.Y, item.Mapper, scale, 0, true, false); }
            finally { placing = false; }
            if (overflow || captured.Count == 0 || created.Count + captured.Count > MaxCreated)
                throw new InvalidOperationException($"CreatePrefab {item.Mapper} failed or exceeded the {MaxCreated}-building capture bound: return={result}, spawns={captured.Count}.");
            bool primary = false;
            foreach (int slot in captured)
            {
                if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(slot, out GameBuilding* b) || b == null || b->r_GlobalId == 0 || b->r_PlayerIdOwner != Owner)
                    throw new InvalidOperationException("Spawned building identity is unavailable: " + slot);
                foreach (var old in created) if (old.Slot == slot) throw new InvalidOperationException("Duplicate fixture building slot: " + slot);
                created.Add(new Created { Slot = slot, Global = b->r_GlobalId, Type = b->r_BuildingType });
                primary |= b->r_BuildingType == item.Type;
                run.Ev.Json("type", "s3-prefab", "mapper", item.Mapper.ToString(), "callReturn", result, "slot", slot, "global", b->r_GlobalId, "owner", b->r_PlayerIdOwner, "building", b->r_BuildingType.ToString(), "x", item.X, "y", item.Y);
            }
            if (!primary) throw new InvalidOperationException("Native placement did not create the requested primary building: " + item.Mapper);
        }

        private bool FixtureReady(out string detail)
        {
            bool armory = false, workshop = false, keep = false;
            if (!GamePlayerManagerAPI.Instance.TryGetPlayerResourcesById(Owner, out GamePlayerResources* player) || player == null)
            { detail = "native player resources unavailable"; return false; }
            foreach (var record in created)
            {
                if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(record.Slot, out GameBuilding* b) || b == null || b->r_GlobalId != record.Global || b->r_BuildingType != record.Type || b->r_PlayerIdOwner != Owner || b->r_AliveState != AliveState.IsAlive)
                { detail = "building not alive with its captured identity: " + record.Slot; return false; }
                keep |= player->r_KeepId == record.Slot;
                armory |= b->r_BuildingType == eStructs.STRUCT_ARMOURY;
                workshop |= b->r_BuildingType == eStructs.STRUCT_ARMOURERS_WORKSHOP;
            }
            detail = $"keep={keep}, housing={player->r_CivilianHousingSpace}, civilians={player->r_TotalCivilians}, armory={armory}, workshop={workshop}";
            return keep && player->r_CivilianHousingSpace > 0 && armory && workshop;
        }

        private void Supply()
        {
            var players = GamePlayerManagerAPI.Instance;
            players.SetRationsMode(Owner, RationsMode.Full);
            players.SetTaxesMode(Owner, TaxesMode.None);
            if (!players.SetPlayerPopularity(Owner, 10000) || !players.TryAddGood(Owner, eGoods.STORED_FOOD_BREAD, 100) || !players.TryAddGood(Owner, eGoods.STORED_IRON_INGOTS, 10) ||
                players.GetGoodAmount(Owner, eGoods.STORED_FOOD_BREAD) < 100 || players.GetGoodAmount(Owner, eGoods.STORED_IRON_INGOTS) < 10)
                throw new InvalidOperationException("Native popularity/food/iron setup failed; no population or worker link was fabricated.");
        }

        private bool Observe(float now, out string detail)
        {
            if (!FixtureReady(out detail)) throw new InvalidOperationException("Fixture identity changed: " + detail);
            var players = GamePlayerManagerAPI.Instance;
            if (!players.TryGetPlayerResourcesById(Owner, out GamePlayerResources* player) || player == null)
                throw new InvalidOperationException("Native player resources disappeared.");
            bool valid = false; int workerSlot = 0, state = -1; uint workerGlobal = 0, iron = 0, heavy = 0;
            foreach (var record in created)
            {
                if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(record.Slot, out GameBuilding* b) || b == null || b->r_GlobalId != record.Global || b->r_BuildingType != record.Type || b->r_PlayerIdOwner != Owner || b->r_AliveState != AliveState.IsAlive)
                    throw new InvalidOperationException("Building re-acquisition failed its captured identity: " + record.Slot);
                if (b->r_BuildingType != eStructs.STRUCT_ARMOURERS_WORKSHOP) continue;
                workerSlot = b->r_WorkerId_1; iron = b->r_IronIngotsAmount; heavy = b->r_ArmouryMetalArmorAmount;
                if (workerSlot > 0 && b->r_TotalCurrentWorkers > 0 && GameUnitManagerAPI.Instance.TryGetUnitById(workerSlot, out GameUnit* u) && u != null)
                {
                    workerGlobal = u->r_GlobalId; state = u->r_AIState;
                    valid = workerGlobal != 0 && u->r_AliveState == AliveState.IsAlive && u->r_UnitChimp == eChimps.CHIMP_TYPE_ARMOURER && u->r_ControllableForPlayerId == Owner &&
                        u->r_LinkedProductionBuildingId == record.Slot && u->r_LinkedProductionBuildingGlobalId == record.Global;
                }
                break;
            }
            int tick = SelfTestDriver.Ticks;
            detail = $"worker={workerSlot}/{workerGlobal}, linked={valid}, AI={state}, workshopIron={iron}, workshopHeavy={heavy}, peasants={player->r_TotalPeasants}, ready={player->r_ReadyPeasants}, popularity={player->r_CurrentPopularity}, ticks={tick - startTicks}";
            if ((now >= nextSnapshot || valid) && snapshots < MaxSnapshots)
            {
                snapshots++; nextSnapshot = now + 5f;
                run.Ev.Json("type", "s3-employment", "sample", snapshots, "utc", Evidence.Utc(), "detail", detail, "playerIron", players.GetGoodAmount(Owner, eGoods.STORED_IRON_INGOTS), "playerHeavy", players.GetGoodAmount(Owner, eGoods.STORED_METAL_ARMOUR), "editorTimePaused", GameData.Instance.lastGameState?.editor_time_paused);
            }
            bool stable = valid && workerGlobal == firstWorkerGlobal && tick != firstWorkerTick;
            if (!valid || workerGlobal != firstWorkerGlobal) { firstWorkerGlobal = valid ? workerGlobal : 0; firstWorkerTick = tick; }
            return stable;
        }

        public void Dispose() { spawn?.Dispose(); spawn = null; placing = false; }
    }
}
