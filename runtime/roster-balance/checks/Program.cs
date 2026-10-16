using ByzantineStats;
using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Projectiles;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

static unsafe class Program
{
    private static int checks;
    private static void Check(bool condition, string message)
    { checks++; if (!condition) throw new Exception(message); }
    private static readonly string[] Keys = { "hoplite", "sentinel", "vanguard", "border_rider", "cataphract",
        "varangian:sword_shield", "varangian:one_hand_axe", "varangian:danish_axe", "icon_bearer", "fire_siphoner" };
    private static StatProfile Profile(string key)
    { Check(StatProfile.TryGet("byzantine:" + key, out var p), "profile missing: " + key); return p; }
    private static GameUnit Unit(uint global, eChimps carrier, uint max, uint current) => new GameUnit {
        r_GlobalId = global, r_UnitChimp = carrier, r_AliveState = AliveState.IsAlive,
        r_MaxHealth = max, r_CurrentHealth = current, r_AIState = 101,
        r_PathPlanStateBitFlags = 2, r_PathPlanLength = 10,
        r_CurrentSpeed = (ushort)GameUnitManagerAPI.Instance.GetDefaultSpeed(carrier),
        r_CurrentSpeed2 = (ushort)GameUnitManagerAPI.Instance.GetDefaultSpeed(carrier) };
    private static int ResolveDamage(eChimps at, eChimps vt, StatProfile a = null, StatProfile v = null, int explicitDamage = 0)
    {
        var api = GameUnitManagerAPI.Instance;
        int original = api.GetMeleeDamageFromTo(at, vt);
        int reference = api.GetMeleeDamageFromTo(a?.MeleeSource ?? at, v?.DefenceRow ?? vt);
        return ExactMeleePolicy.TrySelect(explicitDamage, original, reference, at, vt, a, v, out int result)
            ? result : explicitDamage == 0 ? original : explicitDamage;
    }
    private static byte[] LegacySave(params (uint Global, string Key, uint Max)[] rows)
    {
        using var stream = new MemoryStream(); using var writer = new BinaryWriter(stream);
        writer.Write(0x425A5354); writer.Write(1); writer.Write(rows.Length);
        foreach (var r in rows) { writer.Write(r.Global); writer.Write(r.Key); writer.Write(r.Max); }
        return stream.ToArray();
    }
    private static byte[] PreviousHopliteSave(uint global, string key, uint previousHp = 12500)
    {
        using var stream = new MemoryStream(); using var writer = new BinaryWriter(stream);
        writer.Write(0x425A5354); writer.Write(2); writer.Write(1);
        writer.Write(global); writer.Write(key); writer.Write(previousHp); writer.Write((uint)50000); writer.Write((int)previousHp);
        return stream.ToArray();
    }
    private static int Hit(int victim, int projectile, int amount, bool badExIds = false)
    {
        UnitR3EventHooks.OnUnitTakeProjectileDamage.Observable.Emit(new UnitTakeDamageByProjectileEventArgs {
            Phase = EventHookPhase.Pre, AttackedUnitId = victim, ProjectileId = projectile });
        var hit = new UnitTakeDamageByProjectileExEventArgs { Phase = EventHookPhase.Pre, Damage = amount,
            AttackedUnitId = badExIds ? 999 : victim, ProjectileId = badExIds ? 999 : projectile };
        UnitR3EventHooks.OnUnitTakeProjectileDamageEx.Observable.Emit(hit);
        UnitR3EventHooks.OnUnitTakeProjectileDamage.Observable.Emit(new UnitTakeDamageByProjectileEventArgs { Phase = EventHookPhase.Post });
        return hit.Damage;
    }
    private static void Spawn(int slot, uint global, int source, ProjectileType type)
    {
        GameProjectileManagerAPI.Instance.Set(slot, new GameProjectile { r_GlobalId = global,
            r_SourceUnitId = source, r_ProjectileType = type, r_PlayerSourceId = 1 });
        ProjectileR3EventHooks.OnProjectileSpawn.Observable.Emit(new ProjectileSpawnEventArgs {
            Phase = EventHookPhase.Post, ReturnValue = slot, SourceUnitId = source, ProjectileType = type });
    }
    private static void Main(string[] args)
    {
        if (args.Length != 1) throw new ArgumentException("Pass the native melee CSV.");
        string[][] csv = File.ReadLines(args[0]).Where(l => !string.IsNullOrWhiteSpace(l) && !l.TrimStart().StartsWith("#"))
            .Select(l => l.Split(',').Select(c => c.Trim()).ToArray()).ToArray();
        var api = GameUnitManagerAPI.Instance;
        var unknownTypes = new Dictionary<string,eChimps>();
        eChimps Type(string name)
        {
            if (Enum.TryParse(name,out eChimps known)) return known;
            if (!unknownTypes.TryGetValue(name,out var value)) unknownTypes[name]=value=(eChimps)(1000+unknownTypes.Count);
            return value;
        }
        foreach (string[] row in csv.Skip(1))
            for (int c = 1; c < row.Length; c++)
                api.MeleeRows[(Type(csv[0][c]),Type(row[0]))] = int.Parse(row[c]);
        // Approved values, independent of carrier enum/sprite choice.
        int[] hp = { 15000, 15000, 18000, 14000, 18000, 30000, 30000, 30000, 25000, 16000 };
        int[] arrows = { 500, 1000, 400, 700, 250, 500, 550, 750, 450, 400 };
        int[] bolts = { 1000, 3000, 1200, 4500, 2250, 5000, 5000, 6000, 2500, 1400 };
        int[,] incoming = { {20,45,100,80}, {20,75,100,80}, {8,28,40,32}, {20,75,100,80}, {20,25,50,50},
            {32,40,80,80}, {33,41,83,83}, {38,48,95,95}, {20,25,50,50}, {8,29,38,30} };
        int[,] outgoing = { {20,20,20}, {14,12,12}, {90,45,45}, {85,40,40}, {70,75,56},
            {135,85,85}, {140,90,90}, {175,110,110}, {90,45,45}, {15,15,15} };
        eChimps[] attackers = {eChimps.CHIMP_TYPE_SPEARMAN,eChimps.CHIMP_TYPE_MACEMAN,eChimps.CHIMP_TYPE_SWORDSMAN,eChimps.CHIMP_TYPE_KNIGHT};
        eChimps[] targets = {eChimps.CHIMP_TYPE_SPEARMAN,eChimps.CHIMP_TYPE_SWORDSMAN,eChimps.CHIMP_TYPE_KNIGHT};
        for (int i = 0; i < Keys.Length; i++)
        {
            var p = Profile(Keys[i]);
            Check(p.Hp == hp[i] && p.Arrow == arrows[i] && p.Bolt == bolts[i], Keys[i]+" baseline");
            for (int j = 0; j < attackers.Length; j++)
                Check(ResolveDamage(attackers[j], p.Carrier, v:p) == incoming[i,j], Keys[i]+" incoming "+attackers[j]);
            for (int j = 0; j < targets.Length; j++)
                Check(ResolveDamage(p.Carrier, targets[j], a:p) == outgoing[i,j], Keys[i]+" outgoing "+targets[j]);
        }
        var h = Profile("hoplite"); var v = Profile("vanguard"); var cat = Profile("cataphract");
        var varangian = Profile("varangian:sword_shield");
        Check(h.Hp==(int)api.GetDefaultHealth(eChimps.CHIMP_TYPE_MACEMAN), "Hoplite uses native Maceman HP baseline");
        Check(ResolveDamage(v.Carrier, h.Carrier, v, h) == 90, "Vanguard -> Hoplite uses Sword donor and Maceman armour at .9 once");
        Check(ResolveDamage(h.Carrier, v.Carrier, h, v) == 8, "Hoplite -> Vanguard uses Spear donor, Pike armour, .4 once");
        Check(ResolveDamage(cat.Carrier, varangian.Carrier, cat, varangian) == 70,
            "Cataphract does not inherit anti-Sword bonus against a Varangian carrier");
        Check(ResolveDamage(h.Carrier, eChimps.CHIMP_TYPE_ARAB_SLINGER, a:h) == 30, "full donor row preserves Slinger special cell");
        foreach (var row in csv.Skip(1))
            Check(ResolveDamage(h.Carrier,Type(row[0]),a:h)==api.GetMeleeDamageFromTo(eChimps.CHIMP_TYPE_SPEARMAN,Type(row[0])),
                "Hoplite uses complete Spearman donor column: "+row[0]);
        foreach (string attacker in csv[0].Skip(1))
            Check(ResolveDamage(Type(attacker),h.Carrier,v:h)==(Type(attacker)==eChimps.CHIMP_TYPE_MACEMAN ? 45 :
                api.GetMeleeDamageFromTo(Type(attacker),eChimps.CHIMP_TYPE_MACEMAN)),
                "Hoplite takes native Maceman defender row with the approved 45-damage Maceman exception: "+attacker);
        int maceHit=ResolveDamage(eChimps.CHIMP_TYPE_MACEMAN,h.Carrier,v:h);
        int spearHit=ResolveDamage(h.Carrier,eChimps.CHIMP_TYPE_MACEMAN,a:h);
        Check(maceHit==45 && spearHit==20, "Maceman hits Hoplite for 45 while Hoplite hits back for Spearman's 20");
        Check((h.Hp+maceHit-1)/maceHit==334 && (15000+spearHit-1)/spearHit==750,
            "equal-cadence hit budgets give a clear Maceman advantage; no native cadence claim");
        Check(ResolveDamage(h.Carrier, v.Carrier, h, v, 73) == 73, "explicit damage from another mod preserved");
        Check(!ExactMeleePolicy.TrySelect(0, 0, 20, h.Carrier, v.Carrier, h, v, out _), "zero carrier row fails closed");
        foreach (var cell in api.MeleeRows)
            Check(ResolveDamage(cell.Key.Attacker, cell.Key.Defender) == cell.Value, "ordinary matrix cell unchanged");

        var units = api.GetUnitsAsSpan(); units.Clear();
        var tags = new Dictionary<uint,string>();
        for (int i = 0; i < Keys.Length; i++)
        {
            var p = Profile(Keys[i]); uint original = api.GetDefaultHealth(p.Carrier);
            units[i] = Unit((uint)i+101, p.Carrier, original, original/2);
            tags[(uint)i+101] = p.Key;
        }
        units[12] = Unit(999, eChimps.CHIMP_TYPE_XBOWMAN, 15000, 15000);
        string Resolve(int slot) => api.TryGetUnitById(slot, out GameUnit* u) && u != null &&
            tags.TryGetValue(u->r_GlobalId, out string k) ? k : null;
        var log = new ManualLogSource();
        using var runtime = new ExactUnitStatsRuntime(log, Resolve, () => true, "fixture.Roster", true, true, true, true);
        runtime.Install(); GameTimeManagerAPI.Instance.Tick(1);
        for (int i = 0; i < Keys.Length; i++) Check(units[i].r_MaxHealth == hp[i] && units[i].r_CurrentHealth == hp[i]/2, "HP/wounds "+Keys[i]);
        Check(units[12].r_MaxHealth == 15000, "ordinary carrier HP unchanged");
        var saveHandler = ModSaveDataAPI.Instance.Handlers["fixture.Roster"];
        byte[] currentSave = saveHandler.Save(null); saveHandler.Reset(); saveHandler.Load(currentSave,null);
        GameTimeManagerAPI.Instance.Tick(2);
        Check(units[0].r_CurrentHealth == 7500, "new-format save does not rescale twice");
        units[0].r_MaxHealth=12500; units[0].r_CurrentHealth=5000;
        saveHandler.Load(PreviousHopliteSave(101,h.Key),null);
        GameTimeManagerAPI.Instance.Tick(2);
        Check(units[0].r_MaxHealth==15000 && units[0].r_CurrentHealth==6000 &&
            units[0].r_CurrentHealthPercentage==40, "previous 12,500 HP save migrates to Maceman HP while preserving wounds");
        long revisedApplications=runtime.HealthApplications;
        GameTimeManagerAPI.Instance.Tick(2);
        Check(units[0].r_CurrentHealth==6000 && runtime.HealthApplications==revisedApplications, "revised HP applied once");
        currentSave=saveHandler.Save(null); saveHandler.Reset(); saveHandler.Load(currentSave,null);
        GameTimeManagerAPI.Instance.Tick(2);
        Check(units[0].r_MaxHealth==15000 && units[0].r_CurrentHealth==6000 &&
            runtime.HealthApplications==revisedApplications, "revised HP remains stable after save/reload");
        units[0].r_MaxHealth=10000; units[0].r_CurrentHealth=4000;
        saveHandler.Load(PreviousHopliteSave(101,h.Key,10000),null); GameTimeManagerAPI.Instance.Tick(2);
        Check(units[0].r_MaxHealth==15000 && units[0].r_CurrentHealth==6000 &&
            units[0].r_CurrentHealthPercentage==40, "previous 10,000 HP save also preserves wounds at Maceman HP");
        units[0].r_MaxHealth=12500; units[0].r_CurrentHealth=1;
        saveHandler.Load(PreviousHopliteSave(101,h.Key),null); GameTimeManagerAPI.Instance.Tick(2);
        Check(units[0].r_MaxHealth==15000 && units[0].r_CurrentHealth==1, "revising HP keeps a critically wounded troop alive");
        units[0].r_MaxHealth=20000; units[0].r_CurrentHealth=8000;
        units[2].r_MaxHealth=19200; units[2].r_CurrentHealth=9600;
        saveHandler.Load(LegacySave((101,h.Key,20000),(103,v.Key,19200)),null);
        GameTimeManagerAPI.Instance.Tick(3);
        Check(units[0].r_MaxHealth==15000 && units[0].r_CurrentHealth==6000, "legacy Hoplite preserves 40% wound fraction");
        Check(units[2].r_MaxHealth==18000 && units[2].r_CurrentHealth==9000, "legacy Vanguard preserves 50% wound fraction");
        currentSave=saveHandler.Save(null); saveHandler.Reset(); saveHandler.Load(currentSave,null);
        GameTimeManagerAPI.Instance.Tick(4); Check(units[0].r_CurrentHealth==6000, "migrated save stable after reload");
        units[0].r_MaxHealth=17000; units[0].r_CurrentHealth=1000;
        GameTimeManagerAPI.Instance.Tick(5); Check(units[0].r_MaxHealth==17000, "unknown subsequent modifier preserved");
        units[0].r_MaxHealth=15000; units[0].r_CurrentHealth=6000;
        units[1].r_AIState=104; units[1].r_CurrentSpeed2=7;
        GameTimeManagerAPI.Instance.Tick(6); Check(units[1].r_CurrentSpeed2==7, "ladder state not written by movement");
        units[0].r_AIState=106; units[0].r_AttackingUnitId=3;
        var meleeHit=new UnitTakeDamageByMeleeEventArgs {Phase=EventHookPhase.Pre,AttackingUnitId=1,DamagedUnitId=3};
        UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Emit(meleeHit);
        Check(meleeHit.Damage==8, "actual combat event applies combined custom matrix once");
        units[12].r_UnitChimp=eChimps.CHIMP_TYPE_MACEMAN; units[12].r_AIState=106; units[12].r_AttackingUnitId=1;
        meleeHit.AttackingUnitId=13; meleeHit.DamagedUnitId=1; meleeHit.Damage=0;
        UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Emit(meleeHit);
        Check(meleeHit.Damage==45, "actual melee event applies the approved 45-damage Maceman hit against Hoplite");

        api.ArrowRow=1000; api.BoltRow=3000;
        using var shots = new ExactAttackerProjectileRuntime(log,
            (slot,global) => api.TryGetUnitById(slot,out GameUnit* u) && u->r_GlobalId==global ? Resolve(slot) : null,
            () => true, requireVanguardAmmoReceipt:false);
        shots.Install();
        units[12].r_UnitChimp=eChimps.CHIMP_TYPE_XBOWMAN;
        Spawn(1,5001,2,ProjectileType.ArcherArrow);
        Check(Hit(13,1,1500,true)==2813, "Sentinel counter and lower-output fallback; native entry IDs override bad Ex IDs");
        units[12].r_UnitChimp=eChimps.CHIMP_TYPE_BEDOUIN_HEAVY_CAMEL;
        Check(Hit(13,1,250)==600, "Sentinel Heavy Camel counter");
        units[12].r_UnitChimp=eChimps.CHIMP_TYPE_ARAB_HORSEMAN;
        Check(Hit(13,1,1250)==938, "Sentinel has no extra Horse Archer bonus");
        Check(Hit(1,1,1000)==375, "outgoing .75 and incoming Hoplite 500/1000 compose once");
        units[1].r_AliveState=AliveState.Dead;
        Check(Hit(13,1,1250)==938, "in-flight arrow retains dead shooter attribution");
        Spawn(1,6001,13,ProjectileType.ArcherArrow);
        Check(Hit(13,1,1250)==1250, "ordinary replacement projectile cannot inherit Sentinel attribution");
        Spawn(2,5002,4,ProjectileType.ArcherArrow);
        Check(Hit(13,2,1250)==938, "Border Rider 75% bow output");
        Spawn(3,5003,3,ProjectileType.BedouinLance);
        Check(Hit(13,3,3000)==3600, "Vanguard modest all-target javelin bonus");
        Spawn(4,5004,4,ProjectileType.UnkMissile24);
        Check(Hit(1,4,1000)==375, "ground-target bow missile gets output and resistance rules");
        Spawn(5,5005,13,ProjectileType.Brazier2);
        Check(Hit(1,5,3000)==1000, "ground-target crossbow missile gets bolt resistance");
        MapLoaderR3EventHooks.OnLoadSave.Observable.Emit(new MapLoaderR3EventHooks.Args {Phase=EventHookPhase.Pre});
        Check(Hit(13,2,1250)==1250, "unattributed in-flight save projectiles retain native output");
        GameNetworkAPI.Multiplayer=true;
        Check(Hit(1,1,1000)==1000, "multiplayer combat inactive"); GameNetworkAPI.Multiplayer=false;
        Check(api.GetDefaultHealth(eChimps.CHIMP_TYPE_PIKEMAN)==50000 && api.GetDefaultSpeed(eChimps.CHIMP_TYPE_SWORDSMAN)==4,
            "no carrier default setters");
        var identity = new RosterIdentity(typeof(FakePreview), typeof(FakeUnits));
        Check(identity.Resolve(1,101)==h.Key && identity.Resolve(1,102)==null, "reflected Preview global-ID ABI");
        Check(identity.Resolve(3,103)==v.Key && identity.Resolve(6,106)==varangian.Key, "reflected Units key/loadout ABI");
        FakeUnits.Replace(); Check(!identity.Ready && identity.Resolve(3,103)==null, "replaced identity owner fails closed");
        shots.Dispose(); runtime.Dispose();
        // Reproduce the observed SHCDE destruction of its startup Unity component.
        // Invoke the actual plugin, then keep driving native events after its component dies.
        var csvDir=new DirectoryInfo(Path.GetDirectoryName(Path.GetFullPath(args[0])));
        BepInEx.Paths.GameRootPath=csvDir.Parent.Parent.Parent.Parent.FullName;
        BepInEx.Bootstrap.Chainloader.PluginInfos["ByzantinePreview"]=new(){Instance=new FakePreview()};
        BepInEx.Bootstrap.Chainloader.PluginInfos["ByzantineUnits"]=new(){Instance=new FakeUnits()};
        BepInEx.Bootstrap.Chainloader.PluginInfos["ByzantineHopliteBalance"]=new(){Instance=new LegacyHoplite()};
        var plugin=new RosterBalancePlugin(); plugin.SimulateAwake(); SHCDESE.API.LowLevel.CrusaderLibrary.Instance.Load();
        Check(ModSaveDataAPI.Instance.Handlers.ContainsKey("ByzantineHopliteBalance.ExactStats"), "actual plugin installs legacy HP handler");
        plugin.SimulateDestroy();
        Check(ModSaveDataAPI.Instance.Handlers.ContainsKey("ByzantineHopliteBalance.ExactStats"), "startup component destruction keeps HP handler");
        units[0]=Unit(101,h.Carrier,50000,25000);
        GameTimeManagerAPI.Instance.Tick(400);
        Check(units[0].r_MaxHealth==15000 && units[0].r_CurrentHealth==7500, "actual plugin still adjusts HP after startup component destruction");
        units[0].r_AIState=106;units[0].r_AttackingUnitId=3;meleeHit.AttackingUnitId=1;meleeHit.DamagedUnitId=3;meleeHit.Damage=0;
        UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Emit(meleeHit);
        Check(meleeHit.Damage==8, "actual plugin combat hooks survive startup component destruction");
        Check(!plugin.FixtureLog.Entries.Any(l=>l.Contains("balance inactive")), "actual plugin lifecycle has no startup failure");
        Console.WriteLine($"PASS: {checks} roster checks: approved matrices, custom-vs-custom composition, native controls, actual HP/movement/combat/projectile runtimes, legacy wounded-save migration, shot identity/deletion/map/multiplayer isolation and reflected owner ABI.");
    }
    private sealed class PreviewOwner
    {
        private readonly int slot; internal PreviewOwner(int slot) {this.slot=slot;}
        internal void ReadIdentity(int unit,out int global,out bool exact) {global=unit+100;exact=unit==slot;}
    }
    private sealed class FakePreview
    {
        private static readonly PreviewOwner hoplites=new PreviewOwner(1),borderRiders=new PreviewOwner(4);
        internal static object Keep => new[]{hoplites,borderRiders};
    }
    private sealed class Variant
    { public string Key {get;set;} public string Loadout {get;set;} }
    private sealed class UnitsOwner
    {
        internal bool IsReady => true;
        internal bool TryReadTag(int slot,out int global,out Variant variant,out int state,out int facing)
        {
            global=slot+100;state=101;facing=0;
            string[] parts=Keys[slot-1].Split(':'); variant=new Variant {Key="byzantine:"+parts[0],Loadout=parts.Length>1?parts[1]:null};
            return slot>=2 && slot<=10 && slot!=4;
        }
    }
    private sealed class FakeUnits
    { private static UnitsOwner placement=new UnitsOwner(); internal static void Replace()=>placement=new UnitsOwner(); internal static object Keep=>placement; }
    private sealed class LegacyHoplite
    { private static ExactUnitStatsRuntime combat=null; internal static object Keep=>combat; }
}
