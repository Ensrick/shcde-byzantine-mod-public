// runtime/selftest/src/S3WildlifeGuard.cs
//
// PURPOSE: 0.1.54, S3 cargo world only (-S3RetainedCargo, the skirmish on The Killing Plains): remove the map's
// hostile wild animals (no owner: lions, crocodiles, and any bear/wolf/boar/burning-animal type) so they cannot kill
// the fixture Armourer (rig run-20261204-090856: a stock lion killed it on its walk to the stockpile). Swept at most
// every 0.5 s from the skirmish start to the end of the cargo stages, through the SE's GameUnitManagerAPI.DeleteUnitSafe
// under the engine lock; every removal is recorded (s3-wildlife-removed, at most 200 records) and counted.
//
// IMPORTANT FOR AI AGENTS: no other unit is touched (owner 0 and a hostile animal chimp only); not used outside the
// cargo world.
//
using System;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineSelfTest
{
    internal sealed unsafe class S3WildlifeGuard
    {
        private readonly SelfTestRun run;
        private float next;
        private int removed, refused, records;
        internal int Removed => removed;

        internal S3WildlifeGuard(SelfTestRun owner) { run = owner; }

        private bool censused;

        /// <summary>0.1.57 (lead): hostile wild animals on the map, and within <paramref name="radius"/> tiles of (x, y).</summary>
        internal (int Total, int Near) Census(int x, int y, int radius)
        {
            int total = 0, near = 0;
            lock (run.EngineLock)
            {
                var api = GameUnitManagerAPI.Instance;
                if (api == null) return (0, 0);
                int span = api.GetUnitArray().Length;
                for (int id = 1; id <= span; id++)
                {
                    if (!api.TryGetUnitById(id, out GameUnit* u) || u == null || u->r_AliveState != AliveState.IsAlive) continue;
                    if (!S3EconomicContract.IsHostileWildAnimal(u->r_UnitChimp.ToString(), u->r_ControllableForPlayerId)) continue;
                    total++;
                    if (x >= 0 && Math.Max(Math.Abs(u->r_CurrentTilePositionX - x), Math.Abs(u->r_CurrentTilePositionY - y)) <= radius) near++;
                }
            }
            return (total, near);
        }

        /// <summary>The human Keep's centre tile, or (-1, -1).</summary>
        internal (int X, int Y) KeepCentre()
        {
            lock (run.EngineLock)
            {
                if (GamePlayerManagerAPI.Instance.TryGetPlayerResourcesById(1, out GamePlayerResources* p) && p != null &&
                    GameBuildingManagerAPI.Instance.TryGetBuildingById((int)p->r_KeepId, out GameBuilding* keep) && keep != null)
                    return (keep->r_TilePositionXBegin + 3, keep->r_TilePositionYBegin + 3);
            }
            return (-1, -1);
        }

        internal void Sweep(float now)
        {
            if (now < next || run.EngineLock == null) return;
            next = now + 0.5f;
            if (!censused)
            {
                var (kx, ky) = KeepCentre();
                var before = Census(kx, ky, S3EconomicContract.WildlifeRadiusTiles);
                run.Ev.Json("type", "s3-wildlife-census", "when", "before the first sweep", "total", before.Total, "nearKeep", before.Near,
                    "radius", S3EconomicContract.WildlifeRadiusTiles, "keepX", kx, "keepY", ky);
            }
            lock (run.EngineLock)
            {
                var api = GameUnitManagerAPI.Instance;
                if (api == null) return;
                int span = api.GetUnitArray().Length;
                for (int id = 1; id <= span; id++)
                {
                    if (!api.TryGetUnitById(id, out GameUnit* u) || u == null || u->r_AliveState != AliveState.IsAlive) continue;
                    string chimp = u->r_UnitChimp.ToString();
                    if (!S3EconomicContract.IsHostileWildAnimal(chimp, u->r_ControllableForPlayerId)) continue;
                    uint global = u->r_GlobalId; int x = u->r_CurrentTilePositionX, y = u->r_CurrentTilePositionY;
                    bool ok;
                    try { ok = api.DeleteUnitSafe(id); } catch (Exception) { ok = false; }
                    if (ok) removed++; else refused++;
                    if (records < 200 && (ok || refused <= 5))
                    {
                        records++;
                        run.Ev.Json("type", "s3-wildlife-removed", "tick", SelfTestDriver.Ticks, "unit", id, "global", (long)global, "chimp", chimp,
                            "x", x, "y", y, "deleted", ok, "route", "GameUnitManagerAPI.DeleteUnitSafe under the engine lock");
                    }
                }
            }
        }

        internal string Summary => $"wildlife guard removed {removed} hostile wild animal(s){(refused > 0 ? $", {refused} delete(s) refused" : "")}";

        internal void AfterFirstSweep()
        {
            if (censused) return;
            censused = true;
            var (kx, ky) = KeepCentre();
            var after = Census(kx, ky, S3EconomicContract.WildlifeRadiusTiles);
            run.Ev.Json("type", "s3-wildlife-census", "when", "after the first sweep", "total", after.Total, "nearKeep", after.Near,
                "radius", S3EconomicContract.WildlifeRadiusTiles, "removed", removed);
        }
    }
}
