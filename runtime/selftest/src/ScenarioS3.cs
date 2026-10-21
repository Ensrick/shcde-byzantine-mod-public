// S3 is a native employment/setup probe, not a Medium production or delivery test.
// It runs only after S3EconomicFixture admits the ordinary disposable world.
// No unit, population, worker link,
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
        private const float SearchSeconds = 10f;
        internal const float RequiredSeconds = ReadySeconds + EmploymentSeconds + SearchSeconds + 10f;
        private enum Phase { Search, Place, Ready, Supply, Employ, Done }
        private sealed class Created
        {
            internal int Slot;
            internal uint Global;
            internal eStructs Type;
            internal S3Footprint Footprint;
        }
        private static readonly (eMappers Mapper, eStructs Type)[] Buildings =
        {
            (eMappers.MAPPER_KEEP1, eStructs.STRUCT_KEEP_ONE), (eMappers.MAPPER_HOVEL, eStructs.STRUCT_HOVEL),
            (eMappers.MAPPER_GRANARY, eStructs.STRUCT_GRANARY),
            (eMappers.MAPPER_ARMOURY, eStructs.STRUCT_ARMOURY), (eMappers.MAPPER_ARMOURER, eStructs.STRUCT_ARMOURERS_WORKSHOP),
        };
        private readonly SelfTestRun run;
        private readonly List<Created> created = new List<Created>(MaxCreated);
        private readonly List<int> captured = new List<int>(MaxCreated);
        private IDisposable spawn, build;
        private S3Footprint[] plan;
        private int[] scales;
        private Created existingKeep;
        private bool placeKeep = true;
        // Installed577 IsTileInsideMapBounds IL0027 fixes center400 for
        // every map size; world200 narrows radius to100, not center to200.
        private int searchAttempt, seedX = 376, seedY = 386;
        private string lastSearchProblem;
        private int fixtureHeight;
        private const int MaxPlacementEvents = 128;
        private int events, highPre, highPost, highFiltered, corePre, corePost, nullEvents, wrongPhase, wrongOwner, badReturn;
        private Phase phase;
        private int cursor, startTicks, snapshots, firstWorkerTick;
        private uint firstWorkerGlobal;
        private bool placing, overflow, setupPassed;
        private float started = -1f, nextPoll, nextSnapshot;
        internal string Progress => $"S3 {phase}, search {searchAttempt}/{S3FixturePlan.MaximumCandidates}, prefab index {cursor}/{Buildings.Length}, reusedKeep={existingKeep != null}";
        internal ScenarioS3(SelfTestRun owner) { run = owner; }

        internal bool Tick(float now)
        {
            if (phase == Phase.Done) return true;
            try
            {
                if (started < 0f)
                {
                    if (run.EngineLock == null) throw new InvalidOperationException("Actual EngineInterface.threadLock is unavailable; no fixture mutation permitted.");
                    if (run.SecondsLeft < RequiredSeconds)
                        throw new InvalidOperationException("Insufficient run time for the bounded native employment probe.");
                    started = now;
                    lock (run.EngineLock) PrepareBaseline();
                    spawn = BuildingR3EventHooks.OnBuildingSpawn.Observable.Subscribe(OnSpawn);
                    build = BuildingR3EventHooks.OnBuildStructure.Observable.Subscribe(OnBuild);
                }
                if (phase != Phase.Search && now < nextPoll) return false;
                nextPoll = now + (phase == Phase.Search ? 0f : 0.5f);
                lock (run.EngineLock)
                {
                    switch (phase)
                    {
                        case Phase.Search:
                            if (now - started >= SearchSeconds)
                                throw new InvalidOperationException("No complete native fixture reservation found within 64 candidates / 10 s: " + lastSearchProblem);
                            if (TryPlan()) phase = Phase.Place;
                            else if (searchAttempt >= S3FixturePlan.MaximumCandidates)
                                throw new InvalidOperationException("No complete native fixture reservation found within 64 candidates / 10 s: " + lastSearchProblem);
                            break;
                        case Phase.Place:
                            ValidateExistingKeep();
                            Place();
                            if (++cursor == Buildings.Length)
                            {
                                if (created.Count != S3FixturePlan.ExpectedCreatedFor(placeKeep)) throw new InvalidOperationException("Unexpected complete fixture capture count: " + created.Count);
                                Dispose(); phase = Phase.Ready; started = now;
                            }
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
                            run.Ev.Pass(CheckSetup, $"{(placeKeep ? 5 : 4)} native CreatePrefab calls, {created.Count}/{S3FixturePlan.ExpectedCreatedFor(placeKeep)} identity-pinned captured parts; {(placeKeep ? "new nine-part Keep" : "existing Keep main identity retained")}; native Keep/housing, bread and iron verified. Setup only; existing Keep auxiliary topology is not a new capture claim.");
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
                Refuse(ex.GetType().Name + ": " + ex.Message);
            }
            if (phase == Phase.Done) Dispose();
            return phase == Phase.Done;
        }

        internal void Refuse(string detail)
        {
            if (phase == Phase.Done) return;
            run.Ev.Fail(setupPassed ? CheckEmployment : CheckSetup, detail);
            if (!setupPassed) run.Ev.Skip(CheckEmployment, "Native setup failed; no employment conclusion.");
            phase = Phase.Done;
            Dispose();
        }

        private bool CountEvent()
        {
            if (!placing) return false;
            if (events >= MaxPlacementEvents) { overflow = true; return false; }
            events++; return true;
        }

        private void OnBuild(BuildStructureEventArgs args)
        {
            if (!CountEvent()) return;
            if (args == null) { nullEvents++; return; }
            if (args.Phase == EventHookPhase.Pre) highPre++;
            else if (args.Phase == EventHookPhase.Post) highPost++;
            else wrongPhase++;
            var item = Buildings[cursor]; var area = plan[cursor];
            if (args.PlayerId != Owner || args.Mappers != item.Mapper || args.TileX != area.X || args.TileY != area.Y ||
                args.BuildingScaleUnknown != area.Scale || !args.IsFree) highFiltered++;
        }

        private void OnSpawn(BuildingSpawnEventArgs args)
        {
            if (!CountEvent()) return;
            if (args == null) { nullEvents++; return; }
            if (args.Phase == EventHookPhase.Pre) { corePre++; return; }
            if (args.Phase != EventHookPhase.Post) { wrongPhase++; return; }
            corePost++;
            if (args.PlayerId != Owner) { wrongOwner++; return; }
            if (args.ReturnValue <= 0 || args.ReturnValue > int.MaxValue) { badReturn++; return; }
            if (captured.Count >= MaxCreated) { overflow = true; return; }
            captured.Add((int)args.ReturnValue);
        }

        private static S3TileCheck InspectTile(int x, int y)
        {
            var tiles = GameTileManagerAPI.Instance;
            if (!tiles.IsTileInsideMapBounds(x, y)) return new S3TileCheck("outside native map diamond", -1);
            int id = tiles.GetTileId(x, y);
            if (!tiles.IsValidTileId(id)) return new S3TileCheck("invalid native tile id " + id, -1);
            if (tiles.GetTileBuildingId(id) != 0) return new S3TileCheck("occupied native tile", -1);
            if (!tiles.IsTileWalkableAndUnoccupied(id)) return new S3TileCheck("native tile not walkable", -1);
            return new S3TileCheck(null, tiles.GetTileHeight(id));
        }

        private void PrepareBaseline()
        {
            var tiles = GameTileManagerAPI.Instance;
            if (tiles.GetCurrentMapSize() != S3EconomicContract.WorldSize)
                throw new InvalidOperationException("Native loaded world size differs from the pinned map header.");
            if (!GamePlayerManagerAPI.Instance.TryGetPlayerResourcesById(Owner, out GamePlayerResources* player) || player == null)
                throw new InvalidOperationException("Ordinary native player resources are unavailable.");
            if (player->r_KeepId > int.MaxValue) throw new InvalidOperationException("Native Keep slot is outside the managed slot range.");
            int keep = (int)player->r_KeepId;
            placeKeep = keep == 0;
            if (!placeKeep)
            {
                if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(keep, out GameBuilding* b) || b == null ||
                    b->r_GlobalId == 0 || b->r_PlayerIdOwner != Owner || b->r_AliveState != AliveState.IsAlive ||
                    b->r_BuildingType != eStructs.STRUCT_KEEP_ONE || b->r_OccupyTileGridSize != 7)
                    throw new InvalidOperationException("Existing native Keep is not a live owned identity with the audited Keep1 main footprint; no replacement is attempted.");
                existingKeep = new Created { Slot = keep, Global = b->r_GlobalId, Type = b->r_BuildingType,
                    Footprint = new S3Footprint(b->r_TilePositionXBegin, b->r_TilePositionYBegin, (int)b->r_OccupyTileGridSize) };
                for (int y = existingKeep.Footprint.Y; y < existingKeep.Footprint.Y + 7; y++)
                    for (int x = existingKeep.Footprint.X; x < existingKeep.Footprint.X + 7; x++)
                        if (!tiles.IsTileInsideMapBounds(x, y) || !tiles.IsValidTileId(tiles.GetTileId(x, y)))
                            throw new InvalidOperationException("Existing native Keep main footprint includes an invalid map tile.");
                seedX = existingKeep.Footprint.X; seedY = existingKeep.Footprint.Y;
                cursor = 1;
            }
            run.Ev.Json("type", "s3-native-baseline", "scope", "player Keep main identity and native player counts; new reservations inspect actual occupied tiles",
                "keepSlot", keep, "keepGlobal", existingKeep?.Global ?? 0, "reuseKeep", !placeKeep,
                "peasants", player->r_TotalPeasants, "ready", player->r_ReadyPeasants,
                "civilians", player->r_TotalCivilians, "housing", player->r_CivilianHousingSpace,
                "expectedNewPrefabs", placeKeep ? 5 : 4, "expectedCapturedParts", S3FixturePlan.ExpectedCreatedFor(placeKeep));
            scales = new int[Buildings.Length];
            for (int i = 0; i < scales.Length; i++)
            {
                if ((int)Buildings[i].Type != S3FixturePlan.ExpectedType(i)) throw new InvalidOperationException("S3 native primary type contract differs at index " + i);
                scales[i] = BuildingScales.GetScale(Buildings[i].Mapper);
            }
        }

        private void ValidateExistingKeep()
        {
            if (existingKeep == null) return;
            if (!GamePlayerManagerAPI.Instance.TryGetPlayerResourcesById(Owner, out GamePlayerResources* player) || player == null || player->r_KeepId != existingKeep.Slot ||
                !GameBuildingManagerAPI.Instance.TryGetBuildingById(existingKeep.Slot, out GameBuilding* b) || b == null ||
                b->r_GlobalId != existingKeep.Global || b->r_PlayerIdOwner != Owner || b->r_AliveState != AliveState.IsAlive || b->r_BuildingType != existingKeep.Type ||
                b->r_TilePositionXBegin != existingKeep.Footprint.X || b->r_TilePositionYBegin != existingKeep.Footprint.Y || b->r_OccupyTileGridSize != existingKeep.Footprint.Scale)
                throw new InvalidOperationException("Retained native Keep main identity changed; no replacement or rebind is attempted.");
        }

        private bool TryPlan()
        {
            ValidateExistingKeep();
            var candidate = S3FixturePlan.CreateCandidate(scales, searchAttempt++, seedX, seedY);
            lastSearchProblem = S3FixturePlan.ValidateActive(candidate, placeKeep, InspectTile, out int height);
            if (lastSearchProblem != null) return false;
            plan = candidate; fixtureHeight = height;
            run.Ev.Json("type", "s3-fixture-plan", "mapSize", GameTileManagerAPI.Instance.GetCurrentMapSize(),
                "candidate", searchAttempt - 1, "candidateBound", S3FixturePlan.MaximumCandidates,
                "seedX", seedX, "seedY", seedY, "reuseKeep", !placeKeep,
                "cellPitch", S3FixturePlan.Pitch, "clearance", S3FixturePlan.Clearance, "height", fixtureHeight,
                "newEnvelopes", placeKeep ? 5 : 4, "maxTileChecksPerCandidate", S3FixturePlan.MaximumTileChecks);
            return true;
        }

        private void Place()
        {
            if (plan == null) throw new InvalidOperationException("Native placement has no admitted complete reservation.");
            var item = Buildings[cursor]; var area = plan[cursor];
            string problem = S3FixturePlan.ValidateOne(area, InspectTile, fixtureHeight, out _);
            if (problem != null) throw new InvalidOperationException("Next native prefab envelope changed before " + item.Mapper + ": " + problem);
            captured.Clear(); overflow = false;
            events = highPre = highPost = highFiltered = corePre = corePost = nullEvents = wrongPhase = wrongOwner = badReturn = 0;
            placing = true; long result = 0; string callError = null;
            try { result = GameBuildingManagerAPI.Instance.CreatePrefab(Owner, area.X, area.Y, item.Mapper, area.Scale, 0, true, false); }
            catch (Exception ex) { callError = ex.GetType().Name + ": " + ex.Message; throw; }
            finally
            {
                placing = false;
                run.Ev.Json("type", "s3-prefab-events", "mapper", item.Mapper.ToString(), "x", area.X, "y", area.Y, "scale", area.Scale,
                    "opaqueReturn", result, "callError", callError, "events", events, "eventBound", MaxPlacementEvents, "overflow", overflow,
                    "highPre", highPre, "highPost", highPost, "highFiltered", highFiltered, "corePre", corePre, "corePost", corePost,
                    "null", nullEvents, "wrongPhase", wrongPhase, "wrongOwner", wrongOwner, "badReturn", badReturn, "acceptedPost", captured.Count);
            }
            if (overflow || highFiltered != 0 || captured.Count == 0 || created.Count + captured.Count > MaxCreated)
                throw new InvalidOperationException($"CreatePrefab {item.Mapper} had changed request arguments, no accepted spawn or exceeded capture/event bounds: opaqueReturn={result}, acceptedPost={captured.Count}, highFiltered={highFiltered}, corePre={corePre}, corePost={corePost}, wrongOwner={wrongOwner}, badReturn={badReturn}, overflow={overflow}.");
            bool primary = false;
            var parts = new S3FixturePart[captured.Count]; int partIndex = 0;
            foreach (int slot in captured)
            {
                if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(slot, out GameBuilding* b) || b == null || b->r_GlobalId == 0 || b->r_PlayerIdOwner != Owner ||
                    (b->r_AliveState != AliveState.IsAlive && b->r_AliveState != AliveState.NeedsInit))
                    throw new InvalidOperationException("Spawned building identity is unavailable: " + slot);
                if (b->r_OccupyTileGridSize == 0 || b->r_OccupyTileGridSize > S3FixturePlan.MaximumScale)
                    throw new InvalidOperationException("Spawned building footprint exceeds its bounded native reservation: " + slot);
                var actual = new S3Footprint(b->r_TilePositionXBegin, b->r_TilePositionYBegin, (int)b->r_OccupyTileGridSize);
                if (!area.Contains(actual.X, actual.Y, actual.Scale))
                    throw new InvalidOperationException("Spawned footprint spills outside its reserved envelope: " + slot);
                foreach (var old in created)
                    if (old.Slot == slot || old.Global == b->r_GlobalId || old.Footprint.Overlaps(actual))
                        throw new InvalidOperationException("Duplicate or overlapping native fixture identity: " + slot);
                if (existingKeep != null && (existingKeep.Slot == slot || existingKeep.Global == b->r_GlobalId || existingKeep.Footprint.Overlaps(actual)))
                    throw new InvalidOperationException("New native capture overlaps/reuses the retained Keep main identity: " + slot);
                var tiles = GameTileManagerAPI.Instance;
                for (int y = actual.Y; y < actual.Y + actual.Scale; y++)
                    for (int x = actual.X; x < actual.X + actual.Scale; x++)
                        if (!tiles.IsTileInsideMapBounds(x, y) || !tiles.IsValidTileId(tiles.GetTileId(x, y)))
                            throw new InvalidOperationException("Spawned footprint includes an invalid native tile: " + slot + "@" + x + "," + y);
                bool isPrimary = b->r_BuildingType == item.Type;
                if (isPrimary && (actual.X != area.X || actual.Y != area.Y || actual.Scale != area.Scale || primary))
                    throw new InvalidOperationException("Requested primary native footprint differs or is duplicated: " + item.Mapper);
                created.Add(new Created { Slot = slot, Global = b->r_GlobalId, Type = b->r_BuildingType, Footprint = actual });
                primary |= isPrimary;
                parts[partIndex++] = new S3FixturePart((int)b->r_BuildingType, actual);
                run.Ev.Json("type", "s3-prefab", "mapper", item.Mapper.ToString(), "opaqueReturn", result, "slot", slot, "global", b->r_GlobalId,
                    "owner", b->r_PlayerIdOwner, "building", b->r_BuildingType.ToString(), "x", actual.X, "y", actual.Y, "scale", actual.Scale, "primary", isPrimary);
            }
            if (!primary) throw new InvalidOperationException("Native capture has no identity-validated requested primary building: " + item.Mapper);
            string topology = S3FixturePlan.ValidateParts(cursor, area, parts);
            if (topology != null) throw new InvalidOperationException("Native prefab topology differs for " + item.Mapper + ": " + topology);
            run.Ev.Json("type", "s3-prefab-topology", "mapper", item.Mapper.ToString(), "parts", parts.Length, "verified", true, "nativeFile", S3FixturePlan.NativeSha256);
        }

        private bool FixtureReady(out string detail)
        {
            ValidateExistingKeep();
            bool armory = false, workshop = false, keep = false;
            if (!GamePlayerManagerAPI.Instance.TryGetPlayerResourcesById(Owner, out GamePlayerResources* player) || player == null)
            { detail = "native player resources unavailable"; return false; }
            keep = existingKeep != null && player->r_KeepId == existingKeep.Slot;
            foreach (var record in created)
            {
                if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(record.Slot, out GameBuilding* b) || b == null || b->r_GlobalId != record.Global || b->r_BuildingType != record.Type || b->r_PlayerIdOwner != Owner || b->r_AliveState != AliveState.IsAlive ||
                    b->r_TilePositionXBegin != record.Footprint.X || b->r_TilePositionYBegin != record.Footprint.Y || b->r_OccupyTileGridSize != record.Footprint.Scale)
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
                if (!GameBuildingManagerAPI.Instance.TryGetBuildingById(record.Slot, out GameBuilding* b) || b == null || b->r_GlobalId != record.Global || b->r_BuildingType != record.Type || b->r_PlayerIdOwner != Owner || b->r_AliveState != AliveState.IsAlive ||
                    b->r_TilePositionXBegin != record.Footprint.X || b->r_TilePositionYBegin != record.Footprint.Y || b->r_OccupyTileGridSize != record.Footprint.Scale)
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

        public void Dispose()
        {
            placing = false;
            IDisposable oldSpawn = spawn, oldBuild = build;
            spawn = build = null;
            try { oldSpawn?.Dispose(); }
            finally { oldBuild?.Dispose(); }
        }
    }
}
