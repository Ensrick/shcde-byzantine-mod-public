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

        internal void Sweep(float now)
        {
            if (now < next || run.EngineLock == null) return;
            next = now + 0.5f;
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
                    if (records < 200)
                    {
                        records++;
                        run.Ev.Json("type", "s3-wildlife-removed", "tick", SelfTestDriver.Ticks, "unit", id, "global", (long)global, "chimp", chimp,
                            "x", x, "y", y, "deleted", ok, "route", "GameUnitManagerAPI.DeleteUnitSafe under the engine lock");
                    }
                }
            }
        }

        internal string Summary => $"wildlife guard removed {removed} hostile wild animal(s){(refused > 0 ? $", {refused} delete(s) refused" : "")}";
    }
}
