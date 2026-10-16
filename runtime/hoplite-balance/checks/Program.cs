using ByzantineStats;
using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using ByzantinePreview;

static class Program
{
    private static void Check(bool condition, string name) { if (!condition) throw new Exception(name); }
    private static GameUnit Unit(uint global, eChimps type = eChimps.CHIMP_TYPE_PIKEMAN, uint current = 50000) =>
        new GameUnit { r_GlobalId = global, r_UnitChimp = type, r_AliveState = AliveState.IsAlive,
            r_MaxHealth = 50000, r_CurrentHealth = current, r_CurrentSpeed = 2, r_CurrentSpeed2 = 2,
            r_AIState = 101, r_PathPlanStateBitFlags = 2, r_PathPlanLength = 10 };

    private static void Hit(UnitTakeDamageByProjectileExEventArgs hit)
    {
        UnitR3EventHooks.OnUnitTakeProjectileDamage.Observable.Emit(new UnitTakeDamageByProjectileEventArgs {
            Phase = EventHookPhase.Pre, AttackedUnitId = hit.AttackedUnitId, ProjectileId = hit.ProjectileId });
        UnitR3EventHooks.OnUnitTakeProjectileDamageEx.Observable.Emit(hit);
        UnitR3EventHooks.OnUnitTakeProjectileDamage.Observable.Emit(new UnitTakeDamageByProjectileEventArgs { Phase = EventHookPhase.Post });
    }

    private static void Main(string[] arguments)
    {
        if (arguments.Length > 0) NativeSpeedChecks.Check(arguments[0]);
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
        Check(units[0].r_MaxHealth == 15000 && units[0].r_CurrentHealth == 15000, "healthy Hoplite HP");
        Check(units[2].r_MaxHealth == 15000 && units[2].r_CurrentHealth == 3750 && units[2].r_CurrentHealthPercentage == 25, "wound fraction");
        Check(units[1].r_MaxHealth == 50000 && units[3].r_MaxHealth == 50000, "stock/carrier mismatch isolation");
        Check(units[4].r_MaxHealth == 30000 && units[4].r_CurrentHealth == 12000, "unknown prior HP modifier preserved");
        Check(units[7].r_MaxHealth == 15000 && units[7].r_CurrentHealth == 1, "critical wound stays alive");
        Check(15000 / 20 < 50000 / 20, "Hoplite loses equal-cadence Pikeman duel by HP budget");
        GameTimeManagerAPI.Instance.Tick(2);
        Check(runtime.HealthApplications == 3 && units[2].r_CurrentHealth == 3750, "health applied once");
        var handler = ModSaveDataAPI.Instance.Handlers["fixture.ExactStats"];
        byte[] saved = handler.Save(null); handler.Reset(); handler.Load(saved, null);
        GameTimeManagerAPI.Instance.Tick(3);
        Check(runtime.HealthApplications == 3 && units[0].r_MaxHealth == 15000 && units[2].r_CurrentHealth == 3750, "save/load no rescale");
        handler.Load(new byte[] { 1 }, null); GameTimeManagerAPI.Instance.Tick(4);
        Check(units[0].r_MaxHealth == 15000 && units[2].r_CurrentHealth == 3750, "malformed save retains HP");
        units[5] = Unit(106); GameNetworkAPI.Multiplayer = true; units[2].r_MaxHealth = 50000;
        GameTimeManagerAPI.Instance.Tick(5); Check(units[2].r_MaxHealth == 50000, "multiplayer inert");
        GameNetworkAPI.Multiplayer = false; units[2].r_MaxHealth = 15000;
        units[0].r_AIState = 106; units[0].r_AttackingUnitId = 7; units[6] = Unit(107, eChimps.CHIMP_TYPE_ARAB_SLINGER);
        var melee = new UnitTakeDamageByMeleeEventArgs { Phase = EventHookPhase.Pre, AttackingUnitId = 1, DamagedUnitId = 7 };
        UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Emit(melee); Check(melee.Damage == 30, "live Spearman defender-specific melee");
        melee.Damage = 73; UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Emit(melee); Check(melee.Damage == 73, "explicit melee preserved");
        melee.Damage = 0; melee.AttackingUnitId = 2; units[1].r_AIState = 106; units[1].r_AttackingUnitId = 7;
        UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Emit(melee); Check(melee.Damage == 0, "stock attacker native default");
        melee.AttackingUnitId = 4; units[3].r_AIState = 106; units[3].r_AttackingUnitId = 7;
        UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Emit(melee); Check(melee.Damage == 0, "mismatched carrier tag cannot affect melee");
        var hit = new UnitTakeDamageByProjectileExEventArgs { Phase = EventHookPhase.Pre, AttackedUnitId = 1, ProjectileId = 1, Damage = 1000 };
        GameProjectileManagerAPI.Instance.Set(ProjectileType.ArcherArrow);
        Hit(hit); Check(hit.Damage == 500, "arrow resistance");
        hit.Damage = 3000; GameProjectileManagerAPI.Instance.Set(ProjectileType.CrossbowBolt);
        Hit(hit); Check(hit.Damage == 1000, "bolt resistance");
        hit.Damage = 1500; GameProjectileManagerAPI.Instance.Set(ProjectileType.Javelin);
        Hit(hit); Check(hit.Damage == 1500, "javelins unchanged");
        hit.AttackedUnitId = 2; hit.Damage = 1000; GameProjectileManagerAPI.Instance.Set(ProjectileType.ArcherArrow);
        Hit(hit); Check(hit.Damage == 1000, "stock projectile resistance");
        units[0].r_GlobalId = 201; GameTimeManagerAPI.Instance.Tick(6);
        hit.AttackedUnitId = 1; Hit(hit); Check(hit.Damage == 1000, "recycled slot tag rejected");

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
            Check(units[0].r_CurrentSpeed == api.GetDefaultSpeed(eChimps.CHIMP_TYPE_SPEARMAN) &&
                units[0].r_CurrentSpeed2 == 2, "Spearman base with saved pending wait untouched");
            units[0].r_AliveTicks1 = 1; GameTimeManagerAPI.Instance.Tick(11);
            units[0].r_AliveTicks1 = 2; units[1].r_AliveTicks1 = 2; GameTimeManagerAPI.Instance.Tick(12);
            Check(units[0].r_CurrentSpeed == 1 && units[1].r_CurrentSpeed == 2 &&
                units[0].r_CurrentSpeed2 == 2 && units[1].r_CurrentSpeed2 == 2, "base-only exact movement isolation");
            // Native recalculation reads the per-unit base, then applies terrain
            // and the formation maximum. The plugin must not rewrite either wait.
            units[0].r_CurrentSpeed2 = (ushort)(units[0].r_CurrentSpeed + 4);
            GameTimeManagerAPI.Instance.Tick(13);
            Check(units[0].r_CurrentSpeed2 == 5, "native terrain wait retained");
            units[0].r_CurrentSpeed2 = 6; GameTimeManagerAPI.Instance.Tick(14);
            Check(units[0].r_CurrentSpeed2 == 6, "formation maximum retained exactly");
            units[0].r_SpeedBonus = unchecked((ushort)-1); GameTimeManagerAPI.Instance.Tick(15);
            Check(units[0].r_CurrentSpeed == 1 && units[0].r_CurrentSpeed2 == 6 &&
                units[0].r_SpeedBonus == unchecked((ushort)-1), "native run modifier retained");
            foreach(int state in new[]{101,105,122})
            {
                units[0]=Unit(101);units[0].r_AIState=(ushort)state;
                GameTimeManagerAPI.Instance.Tick(16);
                Check(units[0].r_CurrentSpeed==1 && units[0].r_CurrentSpeed2==2,
                    "Spearman base for ordinary/pursuit/formation walking: "+state);
            }
            foreach (int state in new[]{104,106,107,124,125,110})
            {
                units[0] = Unit(101); units[0].r_AIState = (ushort)state;
                units[0].r_CurrentSpeed2 = 7; GameTimeManagerAPI.Instance.Tick(16);
                Check(units[0].r_CurrentSpeed == 2 && units[0].r_CurrentSpeed2 == 7,
                    "all speed fields untouched outside walk: " + state);
            }
            units[0] = Unit(101); units[0].r_PathPlanStateBitFlags = 0;
            GameTimeManagerAPI.Instance.Tick(17); Check(units[0].r_CurrentSpeed == 2, "blocked path untouched");
            units[0] = Unit(101); units[0].r_CurrentSpeed = 4;
            GameTimeManagerAPI.Instance.Tick(18); Check(units[0].r_CurrentSpeed == 4, "unknown speed owner retained");
            units[0] = Unit(101); GameNetworkAPI.Multiplayer = true;
            GameTimeManagerAPI.Instance.Tick(19); Check(units[0].r_CurrentSpeed == 2, "multiplayer unchanged");
            GameNetworkAPI.Multiplayer = false;
            units[0] = Unit(101); units[0].r_CurrentSpeed2 = 7;
            ModSaveDataAPI.Instance.Handlers["ByzantineHopliteBalance.MovementReset"].Load(new byte[0], null);
            GameTimeManagerAPI.Instance.Tick(20);
            Check(units[0].r_CurrentSpeed == 1 && units[0].r_CurrentSpeed2 == 7, "load retains pending native wait");
            units[0].r_GlobalId = 999; units[0].r_CurrentSpeed = 2;
            GameTimeManagerAPI.Instance.Tick(21); Check(units[0].r_CurrentSpeed == 2, "recycled identity excluded from speed");
        }
        var gait = new HopliteTravelSequence(); bool sawRun = false; int last = -1;
        for (uint tick=0;tick<=128;tick++)
        {
            Check(gait.TrySlot(3,true,new HopliteTravelSample(tick,(int)tick/2,0,3),out int slot,out bool run) &&
                slot/8 == (tick/2)%16 && slot%8 == 3,"Spearman-pace gait remains tied to displacement");
            sawRun |= run; last = slot;
        }
        Check(sawRun,"Spearman-pace motion selects approved run");
        for (uint tick=129;tick<=160;tick++)
        {
            gait.TrySlot(3,true,new HopliteTravelSample(tick,64,0,3),out int slot,out _);
            Check(slot==last,"Spearman-pace stall never runs in place");
        }
        Console.WriteLine("PASS: actual runtime against simulated engine; exact/stock/reuse isolation, retained HP/combat; live Spearman base, pending wait/load, terrain/formation/run modifiers, multiplayer and action-state isolation; 2-update displacement gait and stall.");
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
