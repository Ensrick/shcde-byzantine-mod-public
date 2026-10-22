// Simulated engine boundary. Tests run the actual shared runtime/identity/scheduler
// sources against controlled records; they do not claim to run native game code.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

public static class EngineInterface
{
    private static readonly object threadLock = new object();
    public static object FixtureLock => threadLock;
}
namespace BepInEx.Logging
{
    public sealed class ManualLogSource
    {
        public readonly List<string> Entries = new List<string>();
        public void LogInfo(object message) => Entries.Add(message.ToString());
        public void LogError(object message) => Entries.Add(message.ToString());
    }
}
namespace R3
{
    public sealed class Observable<T>
    {
        private event Action<T> listeners;
        public IDisposable Subscribe(Action<T> action) { listeners += action; return new Release(() => listeners -= action); }
        public void Emit(T value) => listeners?.Invoke(value);
        private sealed class Release : IDisposable
        {
            private Action action;
            public Release(Action action) { this.action = action; }
            public void Dispose() { action?.Invoke(); action = null; }
        }
    }
}
namespace SHCDESE.Interop.Enums
{
    public enum eChimps { CHIMP_TYPE_PIKEMAN, CHIMP_TYPE_SPEARMAN, CHIMP_TYPE_ARCHER,
        CHIMP_TYPE_BEDOUIN_SKIRMISHER, CHIMP_TYPE_ARAB_HORSEMAN, CHIMP_TYPE_KNIGHT,
        CHIMP_TYPE_SWORDSMAN, CHIMP_TYPE_BEDOUIN_HEALER, CHIMP_TYPE_ARAB_GRENADIER,
        CHIMP_TYPE_ARAB_SWORDSMAN, CHIMP_TYPE_BEDOUIN_HEAVY_CAMEL, CHIMP_TYPE_BEDOUIN_CAMEL_LANCER,
        CHIMP_TYPE_MACEMAN, CHIMP_TYPE_ARAB_SLINGER, CHIMP_TYPE_TREBUCHET, CHIMP_TYPE_XBOWMAN,
        CHIMP_TYPE_ARAB_ASSASIN, CHIMP_TYPE_ARAB_BOW, CHIMP_TYPE_ARAB_SLAVE,
        CHIMP_TYPE_BEDOUIN_AMBUSHER, CHIMP_TYPE_BEDOUIN_DEMOLISHER, CHIMP_TYPE_BEDOUIN_EUNUCH,
        CHIMP_TYPE_BEDOUIN_SAPPER, CHIMP_TYPE_MONK, CHIMP_TYPE_TUNNELER }
    public enum AliveState { Dead, IsAlive }
    public enum ProjectileType { None, ArcherArrow, CrossbowBolt, Slinger, Javelin, BedouinLance, UnkMissile24, Brazier2 }
}
namespace SHCDESE.Interop
{
    public struct GameUnit
    {
        public uint r_GlobalId, r_MaxHealth, r_CurrentHealth, r_HealthBarBlocks, r_AliveTicks1;
        public ushort r_CurrentHealthPercentage, r_AIState, r_AttackingUnitId,
            r_CurrentSpeed, r_CurrentSpeed2, r_SpeedBonus, r_ControllableForPlayerId;
        public uint r_CurrentPathPlanIndex, r_PathPlanLength, r_PathPlanStateBitFlags;
        public AliveState r_AliveState;
        public eChimps r_UnitChimp;
    }
    public struct GameProjectile
    { public ProjectileType r_ProjectileType; public uint r_GlobalId, r_PlayerSourceId; public int r_SourceUnitId; }
}
namespace SHCDESE.EventAPI
{
    public enum EventHookPhase { Pre, Post }
    public static class UnitR3EventHooks
    {
        public static readonly Hook<Units.UnitTakeDamageByMeleeEventArgs> OnUnitTakeMeleeDamage = new Hook<Units.UnitTakeDamageByMeleeEventArgs>();
        public static readonly Hook<Units.UnitTakeDamageByProjectileExEventArgs> OnUnitTakeProjectileDamageEx = new Hook<Units.UnitTakeDamageByProjectileExEventArgs>();
        public static readonly Hook<Units.UnitTakeDamageByProjectileEventArgs> OnUnitTakeProjectileDamage = new Hook<Units.UnitTakeDamageByProjectileEventArgs>();
        public sealed class Hook<T> { public readonly R3.Observable<T> Observable = new R3.Observable<T>(); }
    }
    public static class ProjectileR3EventHooks
    {
        public static readonly UnitR3EventHooks.Hook<Projectiles.ProjectileSpawnEventArgs> OnProjectileSpawn = new UnitR3EventHooks.Hook<Projectiles.ProjectileSpawnEventArgs>();
        public static readonly UnitR3EventHooks.Hook<Projectiles.ProjectileDeleteEventArgs> OnProjectileDelete = new UnitR3EventHooks.Hook<Projectiles.ProjectileDeleteEventArgs>();
    }
    public static class MapLoaderR3EventHooks
    {
        public sealed class Args { public EventHookPhase Phase; }
        public static readonly UnitR3EventHooks.Hook<Args> OnUnloadMap = new UnitR3EventHooks.Hook<Args>();
        public static readonly UnitR3EventHooks.Hook<Args> OnLoadMap = new UnitR3EventHooks.Hook<Args>();
        public static readonly UnitR3EventHooks.Hook<Args> OnLoadSave = new UnitR3EventHooks.Hook<Args>();
        public static readonly UnitR3EventHooks.Hook<Args> OnStartMap = new UnitR3EventHooks.Hook<Args>();
    }
}
namespace SHCDESE.EventAPI.Projectiles
{
    public sealed class ProjectileSpawnEventArgs
    { public EventAPI.EventHookPhase Phase; public long ReturnValue; public int SourceUnitId; public ProjectileType ProjectileType; }
    public sealed class ProjectileDeleteEventArgs
    { public EventAPI.EventHookPhase Phase; public int ProjectileId; }
}
namespace SHCDESE.EventAPI.Units
{
    public sealed class UnitTakeDamageByMeleeEventArgs
    { public EventAPI.EventHookPhase Phase; public int AttackingUnitId, DamagedUnitId, Damage; }
    public sealed class UnitTakeDamageByProjectileExEventArgs
    { public EventAPI.EventHookPhase Phase; public int AttackedUnitId, AttackingUnitId, ProjectileId, Damage; }
    public sealed class UnitTakeDamageByProjectileEventArgs
    { public EventAPI.EventHookPhase Phase; public int AttackedUnitId, ProjectileId; }
}
namespace SHCDESE.API
{
    public static class GameNetworkAPI
    { public static bool Multiplayer; public static bool IsMultiplayerGame() => Multiplayer; }
    public sealed class GameTimeManagerAPI
    {
        public static readonly GameTimeManagerAPI Instance = new GameTimeManagerAPI();
        public event Action<int> OnTick;
        public void Tick(int tick) => OnTick?.Invoke(tick);
    }
    public sealed unsafe class GameUnitManagerAPI
    {
        public static readonly GameUnitManagerAPI Instance = new GameUnitManagerAPI();
        private readonly GameUnit* memory = (GameUnit*)Marshal.AllocHGlobal(sizeof(GameUnit) * 16);
        public Span<GameUnit> GetUnitsAsSpan() => new Span<GameUnit>(memory, 16);
        public bool IsValidId(int id) => id > 0 && id <= 16;
        public bool TryGetUnitById(int id, out GameUnit* unit)
        { int selected = id + FixturePointerOffset; unit = IsValidId(selected) ? memory + selected - 1 : null; return unit != null; }
        public uint GetDefaultHealth(eChimps type) => type switch {
            eChimps.CHIMP_TYPE_PIKEMAN => 50000U, eChimps.CHIMP_TYPE_SWORDSMAN => 25000U,
            eChimps.CHIMP_TYPE_KNIGHT => 20000U, eChimps.CHIMP_TYPE_MACEMAN => 15000U, eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER => 15000U,
            eChimps.CHIMP_TYPE_BEDOUIN_HEALER => 14000U, eChimps.CHIMP_TYPE_ARAB_GRENADIER => 7000U, _ => 10000U };
        // PRIVATE CONTROLLED SDK BOUNDARY ONLY: configure real query inputs/reentrant changes.
        public readonly Dictionary<eChimps, int> FixtureDefaultSpeeds = new();
        public Action<eChimps> FixtureBeforeDefaultSpeed;
        public int FixturePointerOffset;
        public int GetDefaultSpeed(eChimps type)
        {
            FixtureBeforeDefaultSpeed?.Invoke(type);
            return FixtureDefaultSpeeds.TryGetValue(type, out int value) ? value : type switch {
                eChimps.CHIMP_TYPE_SWORDSMAN => 4, eChimps.CHIMP_TYPE_PIKEMAN => 2,
                eChimps.CHIMP_TYPE_ARAB_GRENADIER => 2, _ => 1 };
        }
        public readonly Dictionary<(eChimps Attacker, eChimps Defender), int> MeleeRows = new();
        public int GetMeleeDamageFromTo(eChimps attacker, eChimps defender) =>
            MeleeRows.TryGetValue((attacker, defender), out int value) ? value :
            defender == eChimps.CHIMP_TYPE_ARAB_SLINGER ? (attacker == eChimps.CHIMP_TYPE_SPEARMAN ? 30 : 40) : 20;
        public int ArrowRow = 1000, BoltRow = 3000;
        public int GetRangedArrowDamageTo(eChimps type) => ArrowRow;
        public int GetRangedBoltDamageTo(eChimps type) => BoltRow;
        public int GetRangedJavelinDamageTo(eChimps type) => 3000;
    }
    public sealed unsafe class GameProjectileManagerAPI
    {
        public static readonly GameProjectileManagerAPI Instance = new GameProjectileManagerAPI();
        private readonly GameProjectile* memory = (GameProjectile*)Marshal.AllocHGlobal(sizeof(GameProjectile) * 6000);
        public bool IsValidId(int id) => id > 0 && id < 6000;
        public bool TryGetProjectileById(int id, out GameProjectile* projectile)
        { projectile = IsValidId(id) ? memory + id : null; return projectile != null; }
        public void Set(ProjectileType type) { memory[1].r_ProjectileType = type; }
        public void Set(int slot, GameProjectile projectile) { memory[slot] = projectile; }
    }
    public sealed class ModSaveDataAPI
    {
        public static readonly ModSaveDataAPI Instance = new ModSaveDataAPI();
        public readonly Dictionary<string, (Func<object, byte[]> Save, Action<byte[], object> Load, Action Reset)> Handlers =
            new Dictionary<string, (Func<object, byte[]>, Action<byte[], object>, Action)>();
        public bool RegisterModDataHandler(string key, Func<object, byte[]> save, Action<byte[], object> load, Action reset)
        { if (Handlers.ContainsKey(key)) return false; Handlers.Add(key, (save, load, reset)); return true; }
        public bool UnregisterModDataHandler(string key) => Handlers.Remove(key);
    }
}
