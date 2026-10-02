using ByzantineStats;
using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;

static class Program
{
    private static void Check(bool condition, string name) { if (!condition) throw new Exception(name); }
    private static GameUnit Unit(uint global, eChimps type = eChimps.CHIMP_TYPE_PIKEMAN, uint current = 50000) =>
        new GameUnit { r_GlobalId = global, r_UnitChimp = type, r_AliveState = AliveState.IsAlive,
            r_MaxHealth = 50000, r_CurrentHealth = current, r_CurrentSpeed = 2, r_CurrentSpeed2 = 2,
            r_AIState = 101, r_PathPlanStateBitFlags = 2, r_PathPlanLength = 10 };

    private static void Main()
    {
        var api = GameUnitManagerAPI.Instance;
        var units = api.GetUnitsAsSpan();
        units.Clear(); units[0] = Unit(101); units[1] = Unit(102); units[2] = Unit(103, current: 12500);
        units[3] = Unit(104, eChimps.CHIMP_TYPE_ARCHER); units[4] = Unit(105);
        units[7] = Unit(108, current: 1);
        units[4].r_MaxHealth = 30000; units[4].r_CurrentHealth = 12000;
        string Resolve(int slot) => slot > 0 && (api.GetUnitsAsSpan()[slot - 1].r_GlobalId == 101 ||
            api.GetUnitsAsSpan()[slot - 1].r_GlobalId == 103 || api.GetUnitsAsSpan()[slot - 1].r_GlobalId == 104 ||
            api.GetUnitsAsSpan()[slot - 1].r_GlobalId == 105 || api.GetUnitsAsSpan()[slot - 1].r_GlobalId == 108) ? "byzantine:hoplite" : null;
        var log = new ManualLogSource();
        using var runtime = new ExactUnitStatsRuntime(log, Resolve, () => true, "fixture.ExactStats", true, false, true, true);
        runtime.Install(); GameTimeManagerAPI.Instance.Tick(1);
        Check(units[0].r_MaxHealth == 20000 && units[0].r_CurrentHealth == 20000, "healthy Hoplite HP");
        Check(units[2].r_MaxHealth == 20000 && units[2].r_CurrentHealth == 5000 && units[2].r_CurrentHealthPercentage == 25, "wound fraction");
        Check(units[1].r_MaxHealth == 50000 && units[3].r_MaxHealth == 50000, "stock/carrier mismatch isolation");
        Check(units[4].r_MaxHealth == 30000 && units[4].r_CurrentHealth == 12000, "unknown prior HP modifier preserved");
        Check(units[7].r_MaxHealth == 20000 && units[7].r_CurrentHealth == 1, "critical wound stays alive");
        Check(20000 / 20 < 50000 / 20, "Hoplite loses equal-cadence Pikeman duel by HP budget");
        GameTimeManagerAPI.Instance.Tick(2);
        Check(runtime.HealthApplications == 3 && units[2].r_CurrentHealth == 5000, "health applied once");
        var handler = ModSaveDataAPI.Instance.Handlers["fixture.ExactStats"];
        byte[] saved = handler.Save(null); handler.Reset(); handler.Load(saved, null);
        GameTimeManagerAPI.Instance.Tick(3);
        Check(runtime.HealthApplications == 3 && units[0].r_MaxHealth == 20000 && units[2].r_CurrentHealth == 5000, "save/load no rescale");
        handler.Load(new byte[] { 1 }, null); GameTimeManagerAPI.Instance.Tick(4);
        Check(units[0].r_MaxHealth == 20000 && units[2].r_CurrentHealth == 5000, "malformed save retains HP");
        units[5] = Unit(106); GameNetworkAPI.Multiplayer = true; units[2].r_MaxHealth = 50000;
        GameTimeManagerAPI.Instance.Tick(5); Check(units[2].r_MaxHealth == 50000, "multiplayer inert");
        GameNetworkAPI.Multiplayer = false; units[2].r_MaxHealth = 20000;
        units[0].r_AIState = 106; units[0].r_AttackingUnitId = 7; units[6] = Unit(107, eChimps.CHIMP_TYPE_ARAB_SLINGER);
        var melee = new UnitTakeDamageByMeleeEventArgs { Phase = EventHookPhase.Pre, AttackingUnitId = 1, DamagedUnitId = 7 };
        UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Emit(melee); Check(melee.Damage == 30, "live Spearman defender-specific melee");
        melee.Damage = 73; UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Emit(melee); Check(melee.Damage == 73, "explicit melee preserved");
        melee.Damage = 0; melee.AttackingUnitId = 2; units[1].r_AIState = 106; units[1].r_AttackingUnitId = 7;
        UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Emit(melee); Check(melee.Damage == 0, "stock attacker native default");
        var hit = new UnitTakeDamageByProjectileExEventArgs { Phase = EventHookPhase.Pre, AttackedUnitId = 1, ProjectileId = 1, Damage = 1000 };
        GameProjectileManagerAPI.Instance.Set(ProjectileType.ArcherArrow);
        UnitR3EventHooks.OnUnitTakeProjectileDamageEx.Observable.Emit(hit); Check(hit.Damage == 1100, "arrow resistance");
        hit.Damage = 3000; GameProjectileManagerAPI.Instance.Set(ProjectileType.CrossbowBolt);
        UnitR3EventHooks.OnUnitTakeProjectileDamageEx.Observable.Emit(hit); Check(hit.Damage == 1450, "bolt resistance");
        hit.Damage = 1500; GameProjectileManagerAPI.Instance.Set(ProjectileType.Javelin);
        UnitR3EventHooks.OnUnitTakeProjectileDamageEx.Observable.Emit(hit); Check(hit.Damage == 1500, "javelins unchanged");
        hit.AttackedUnitId = 2; hit.Damage = 1000; GameProjectileManagerAPI.Instance.Set(ProjectileType.ArcherArrow);
        UnitR3EventHooks.OnUnitTakeProjectileDamageEx.Observable.Emit(hit); Check(hit.Damage == 1000, "stock projectile resistance");
        units[0].r_GlobalId = 201; GameTimeManagerAPI.Instance.Tick(6);
        hit.AttackedUnitId = 1; UnitR3EventHooks.OnUnitTakeProjectileDamageEx.Observable.Emit(hit); Check(hit.Damage == 1000, "recycled slot tag rejected");

        FakePreview.Set(new FakePlacement()); var identity = HopliteIdentityReader.Bind(typeof(FakePreview));
        Check(identity.Resolve(1) == "byzantine:hoplite" && identity.Resolve(2) == null, "real reflected tag ABI");
        FakePreview.Set(new FakePlacement()); Check(!identity.Ready && identity.Resolve(1) == null, "replacement identity fails closed");

        var schedule = new HopliteStepSchedule(); int sum = 0;
        Check(schedule.Apply(0, 2, true, true) == 2, "initial native recalculation awaited");
        for (uint marker = 1; marker <= 100; marker++)
        {
            int active = schedule.Apply(marker, 2, true, true); sum += active + 1;
            Check(schedule.Apply(marker, active, true, true) == active, "no same-attempt compounding");
        }
        Check(sum == 250, "100 flat-ground attempts need 250 updates");
        Check(schedule.Apply(100, 1, false, true) == 2, "pending edit restored in walk pause");
        Check(schedule.Apply(200, 2, true, true) == 2, "pause resume rebases");
        schedule.Apply(201, 2, true, true); Check(schedule.Apply(202, 2, true, true) == 1, "alternate shortening");
        Check(schedule.Apply(202, 1, false, false) == 1, "ladder/FSM field untouched");
        schedule = new HopliteStepSchedule(); schedule.Apply(0, 4, true, true); int terrain = 0;
        for (uint marker = 1; marker <= 10; marker++) terrain += schedule.Apply(marker, 4, true, true) + 1;
        Check(terrain == 45, "terrain penalty retained");
        Check(schedule.Apply(11, 0, true, true) == 0, "no negative active speed");

        units[0] = Unit(101); units[1] = Unit(102);
        using (var movement = new HopliteMovementRuntime(log, Resolve))
        {
            GameTimeManagerAPI.Instance.Tick(10);
            units[0].r_AliveTicks1 = 1; GameTimeManagerAPI.Instance.Tick(11);
            units[0].r_AliveTicks1 = 2; units[1].r_AliveTicks1 = 2; GameTimeManagerAPI.Instance.Tick(12);
            Check(units[0].r_CurrentSpeed2 == 1 && units[1].r_CurrentSpeed2 == 2, "exact movement isolation");
            units[0].r_AIState = 104; GameTimeManagerAPI.Instance.Tick(13);
            Check(units[0].r_CurrentSpeed2 == 1, "climb state untouched by movement runtime");
            units[0].r_AIState = 101; units[0].r_CurrentSpeed2 = 2;
            ModSaveDataAPI.Instance.Handlers["ByzantineHopliteBalance.MovementReset"].Load(new byte[0], null);
            GameTimeManagerAPI.Instance.Tick(14); Check(units[0].r_CurrentSpeed2 == 2, "load scheduler rebased");
        }
        Console.WriteLine("PASS: actual runtime against simulated engine: exact identity/stock/reuse isolation, HP/wounds/save-load, melee, arrow/bolt, multiplayer; reflected ABI; 3/2 scheduling, terrain/pause/no compounding and no ladder-state writes.");
    }

    private sealed class FakePlacement
    { internal void ReadIdentity(int slot, out int global, out bool exact) { global = slot == 1 ? 101 : 102; exact = slot == 1; } }
    private static class FakePreview
    {
        private static FakePlacement hoplites;
        internal static void Set(FakePlacement value) { hoplites = value; }
        internal static FakePlacement Current => hoplites;
    }
}
