using BepInEx.Logging;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Buildings;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;

namespace StrongholdStaticPreview
{
    internal sealed class RuinsPlacementCapture : IDisposable
    {
        private sealed class Pending
        {
            internal int Token, Index, X, Y, Player, Scale, SpawnId, SpawnCount;
            internal HashSet<int> Before;
            internal bool Complete;
            internal DateTime Expires;
        }

        private readonly ManualLogSource log;
        private readonly RuinsIdentityStore identities;
        private readonly Func<bool> canEdit;
        private readonly object gate = new object();
        private readonly List<Pending> pending = new List<Pending>();
        private readonly IDisposable subscription;
        private int nextToken;
        private bool disposed;

        internal RuinsPlacementCapture(ManualLogSource logger, RuinsIdentityStore store, Func<bool> editorActive)
        {
            log = logger;
            identities = store;
            canEdit = editorActive;
            subscription = BuildingR3EventHooks.OnBuildingSpawn.Observable.Subscribe(OnSpawn);
        }

        internal int TrackClick(int index, int cursorX, int cursorY, int mapperSize, int player)
        {
            if (disposed || !canEdit() || (uint)index >= BuildingPreviewCatalog.Entries.Length) return 0;
            int scale = BuildingPreviewCatalog.Entries[index].Scale;
            if (mapperSize != 0 && mapperSize != scale)
            {
                log.LogWarning("Byzantine ruin click had an unexpected footprint: " + mapperSize);
                return 0;
            }
            GameBuildingManagerAPI manager = GameBuildingManagerAPI.Instance;
            if (manager == null) return 0;
            var before = new List<int>();
            manager.ExecuteQuery(before, GameBuildingManagerAPI.BuildingPredicates.IsAlive, null, null);
            int token;
            lock (gate)
            {
                Prune();
                if (pending.Count >= 64) pending.RemoveAt(0);
                token = ++nextToken;
                if (token <= 0) token = nextToken = 1;
                pending.Add(new Pending {
                    Token = token,
                    Index = index, X = cursorX - scale / 2, Y = cursorY - scale / 2,
                    Player = player, Scale = scale, Before = new HashSet<int>(before),
                    Expires = DateTime.UtcNow.AddSeconds(5)
                });
            }
            log.LogInfo("Byzantine ruin click: " + BuildingPreviewCatalog.Entries[index].Key +
                " topLeft=" + (cursorX - scale / 2) + "," + (cursorY - scale / 2) +
                " footprint=" + scale);
            return token;
        }

        private void OnSpawn(BuildingSpawnEventArgs args)
        {
            if (disposed || !canEdit() || args.Phase != EventHookPhase.Post ||
                args.Building != eStructs.STRUCT_RUINS) return;
            Pending request = null;
            Pending diagnostic = null;
            lock (gate)
            {
                Prune();
                if (pending.Count > 0) diagnostic = pending[pending.Count - 1];
                for (int i = pending.Count - 1; i >= 0; i--)
                    if (pending[i].X == args.TileX && pending[i].Y == args.TileY &&
                        pending[i].Player == args.PlayerId && pending[i].Scale == args.BuildingScale)
                    {
                        request = pending[i];
                        request.SpawnCount++;
                        if (args.ReturnValue > 0 && args.ReturnValue <= int.MaxValue)
                            request.SpawnId = (int)args.ReturnValue;
                        break;
                    }
            }
            if (request == null)
            {
                if (diagnostic != null)
                    log.LogWarning("Byzantine ruin spawn did not match click: spawn=" +
                        args.TileX + "," + args.TileY + "/" + args.BuildingScale +
                        " expected=" + diagnostic.X + "," + diagnostic.Y + "/" + diagnostic.Scale);
                return;
            }
            if (request.SpawnId == 0)
                log.LogWarning("Byzantine ruin spawn returned no building ID: " + args.ReturnValue);
        }

        internal void CompleteClick(int token)
        {
            if (token == 0) return;
            lock (gate)
            {
                for (int i = pending.Count - 1; i >= 0; i--)
                    if (pending[i].Token == token)
                    {
                        pending[i].Complete = true;
                        pending[i].Expires = DateTime.UtcNow.AddSeconds(3);
                        break;
                    }
            }
            Update();
        }

        internal void Update()
        {
            if (disposed) return;
            Pending[] ready;
            lock (gate)
            {
                if (pending.Count == 0) return;
                ready = pending.FindAll(item => item.Complete).ToArray();
            }
            foreach (Pending request in ready)
            {
                bool resolved = TryResolve(request);
                bool expired = DateTime.UtcNow >= request.Expires;
                if (!resolved && !expired) continue;
                if (!resolved) LogUnresolved(request);
                lock (gate) pending.Remove(request);
            }
        }

        private unsafe bool TryResolve(Pending request)
        {
            try
            {
                GameBuildingManagerAPI manager = GameBuildingManagerAPI.Instance;
                if (manager == null) return false;
                if (request.SpawnCount > 1) return false;
                int id = 0;
                if (request.SpawnId > 0 && !request.Before.Contains(request.SpawnId) &&
                    manager.IsValidId(request.SpawnId))
                    id = request.SpawnId;
                else if (request.SpawnCount == 0)
                {
                    var ids = new List<int>();
                    manager.ExecuteQuery(ids, GameBuildingManagerAPI.BuildingPredicates.IsAlive, null, null);
                    foreach (int current in ids)
                    {
                        if (request.Before.Contains(current) ||
                            !manager.TryGetBuildingById(current, out GameBuilding* candidate) ||
                            candidate == null || candidate->r_BuildingType != eStructs.STRUCT_RUINS ||
                            candidate->r_OccupyTileGridSize != request.Scale ||
                            Math.Abs(candidate->r_TilePositionXBegin - request.X) > request.Scale ||
                            Math.Abs(candidate->r_TilePositionYBegin - request.Y) > request.Scale)
                            continue;
                        if (id != 0) return false;
                        id = current;
                    }
                }
                if (id == 0 || !manager.TryGetBuildingById(id, out GameBuilding* building) ||
                    building == null || building->r_GlobalId == 0 ||
                    building->r_GlobalId > int.MaxValue ||
                    building->r_BuildingType != eStructs.STRUCT_RUINS ||
                    building->r_OccupyTileGridSize != request.Scale) return false;
                identities.Add((int)building->r_GlobalId, request.Index);
                log.LogInfo("Byzantine ruin placed: " + BuildingPreviewCatalog.Entries[request.Index].Key +
                    " building=" + id + "/" + building->r_GlobalId +
                    " footprint=" + request.Scale + "x" + request.Scale +
                    " capture=" + (request.SpawnId == id ? "spawn" : "registry delta"));
                return true;
            }
            catch (Exception ex)
            {
                log.LogError("Byzantine ruin identity capture failed: " + ex);
                return true;
            }
        }

        private unsafe void LogUnresolved(Pending request)
        {
            var details = new List<string>();
            GameBuildingManagerAPI manager = GameBuildingManagerAPI.Instance;
            if (manager != null)
            {
                var ids = new List<int>();
                manager.ExecuteQuery(ids, GameBuildingManagerAPI.BuildingPredicates.IsAlive, null, null);
                foreach (int id in ids)
                {
                    if (request.Before.Contains(id) ||
                        !manager.TryGetBuildingById(id, out GameBuilding* building) || building == null)
                        continue;
                    details.Add(id + ":" + building->r_BuildingType + "/" +
                        building->r_OccupyTileGridSize + "@" + building->r_TilePositionXBegin + "," +
                        building->r_TilePositionYBegin + "/global=" + building->r_GlobalId);
                    if (details.Count == 8) break;
                }
            }
            log.LogWarning("Byzantine ruin click had no identifiable new building: " +
                BuildingPreviewCatalog.Entries[request.Index].Key + " at " + request.X + "," + request.Y +
                " scale=" + request.Scale + " spawnCount=" + request.SpawnCount +
                " spawnId=" + request.SpawnId + " registryDelta=[" + string.Join(";", details) + "]");
        }

        private void Prune()
        {
            DateTime now = DateTime.UtcNow;
            pending.RemoveAll(item => !item.Complete && item.Expires < now);
        }

        internal void ClearPending() { lock (gate) pending.Clear(); }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            subscription.Dispose();
            ClearPending();
        }
    }
}
