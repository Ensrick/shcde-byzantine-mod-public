using BepInEx.Logging;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;

namespace ByzantineStats
{
    /// <summary>
    /// First-playtest values, relative to the local vanilla snapshot in
    /// runtime/BYZANTINE_BALANCE_CANDIDATE.md. The carrier tables are never edited.
    /// A separate copy of this source is compiled into each owning unit plugin; callers may
    /// resolve only their own saved exact-global-ID tags.
    /// </summary>
    internal sealed class StatProfile
    {
        internal readonly string Key;
        internal readonly eChimps Carrier;
        internal readonly int NativeHp, Hp;
        internal readonly int NativeArrow, Arrow, NativeBolt, Bolt;
        internal readonly int NativeLight, Light, NativeHeavy, Heavy;
        internal readonly int NativeSpeed, Speed;
        internal readonly eChimps? MeleeSource;
        internal readonly bool UseLiveProjectileRows;
        internal readonly IReadOnlyDictionary<eChimps, (int Numerator, int Denominator)> MeleeOverrides;

        private StatProfile(string key, eChimps carrier, int nativeHp, int hp,
            int nativeArrow, int arrow, int nativeBolt, int bolt,
            int nativeLight, int light, int nativeHeavy, int heavy,
            int nativeSpeed, int speed, eChimps? meleeSource = null,
            bool useLiveProjectileRows = true,
            IReadOnlyDictionary<eChimps, (int Numerator, int Denominator)> meleeOverrides = null)
        {
            Key = key; Carrier = carrier; NativeHp = nativeHp; Hp = hp;
            NativeArrow = nativeArrow; Arrow = arrow; NativeBolt = nativeBolt; Bolt = bolt;
            NativeLight = nativeLight; Light = light; NativeHeavy = nativeHeavy; Heavy = heavy;
            NativeSpeed = nativeSpeed; Speed = speed;
            MeleeSource = meleeSource;
            UseLiveProjectileRows = useLiveProjectileRows;
            MeleeOverrides = meleeOverrides;
        }

        private static readonly Dictionary<string, StatProfile> Profiles = new[]
        {
            new StatProfile("byzantine:hoplite", eChimps.CHIMP_TYPE_PIKEMAN,
                50000, 20000, 1000, 1100, 3000, 1450, 20, 20, 20, 20, 2, 2,
                eChimps.CHIMP_TYPE_SPEARMAN, useLiveProjectileRows: true),
            new StatProfile("byzantine:sentinel", eChimps.CHIMP_TYPE_ARCHER,
                10000, 18000, 2000, 1500, 15000, 4500, 10, 22, 10, 15, 1, 2),
            new StatProfile("byzantine:vanguard", eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER,
                15000, 19200, 2500, 350, 12000, 8500, 100, 90, 50, 45, 1, 2,
                eChimps.CHIMP_TYPE_ARAB_SWORDSMAN,
                meleeOverrides: new Dictionary<eChimps, (int, int)>
                {
                    [eChimps.CHIMP_TYPE_ARAB_SWORDSMAN] = (100, 100),
                }),
            new StatProfile("byzantine:border_rider", eChimps.CHIMP_TYPE_ARAB_HORSEMAN,
                10000, 12000, 1250, 750, 8000, 7000, 20, 45, 20, 25, 1, 1,
                meleeOverrides: new Dictionary<eChimps, (int, int)>
                {
                    [eChimps.CHIMP_TYPE_MACEMAN] = (95, 20),
                    [eChimps.CHIMP_TYPE_BEDOUIN_CAMEL_LANCER] = (90, 20),
                    [eChimps.CHIMP_TYPE_BEDOUIN_HEAVY_CAMEL] = (100, 20),
                }),
            new StatProfile("byzantine:cataphract", eChimps.CHIMP_TYPE_KNIGHT,
                20000, 16000, 150, 150, 2500, 2500, 80, 64, 50, 40, 1, 1,
                meleeOverrides: new Dictionary<eChimps, (int, int)>
                {
                    [eChimps.CHIMP_TYPE_SWORDSMAN] = (85, 50),
                    [eChimps.CHIMP_TYPE_ARAB_SWORDSMAN] = (85, 80),
                    [eChimps.CHIMP_TYPE_KNIGHT] = (60, 50),
                }),
            new StatProfile("byzantine:varangian:danish_axe", eChimps.CHIMP_TYPE_SWORDSMAN,
                25000, 32000, 150, 420, 2200, 3150, 100, 175, 50, 110, 4, 2),
            new StatProfile("byzantine:varangian:sword_shield", eChimps.CHIMP_TYPE_SWORDSMAN,
                25000, 32000, 150, 320, 2200, 2700, 100, 130, 50, 70, 4, 2),
            new StatProfile("byzantine:varangian:one_hand_axe", eChimps.CHIMP_TYPE_SWORDSMAN,
                25000, 32000, 150, 360, 2200, 2850, 100, 125, 50, 80, 4, 2),
        }.ToDictionary(p => p.Key, StringComparer.Ordinal);

        internal static bool TryGet(string key, out StatProfile profile)
        {
            profile = null;
            return key != null && Profiles.TryGetValue(key, out profile);
        }

        internal static bool MayBeCarrier(eChimps type) =>
            type == eChimps.CHIMP_TYPE_PIKEMAN || type == eChimps.CHIMP_TYPE_ARCHER ||
            type == eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER || type == eChimps.CHIMP_TYPE_ARAB_HORSEMAN ||
            type == eChimps.CHIMP_TYPE_KNIGHT || type == eChimps.CHIMP_TYPE_SWORDSMAN ||
            type == eChimps.CHIMP_TYPE_BEDOUIN_HEALER || type == eChimps.CHIMP_TYPE_ARAB_GRENADIER;

        internal static bool IsHeavy(eChimps type) =>
            type == eChimps.CHIMP_TYPE_SWORDSMAN || type == eChimps.CHIMP_TYPE_KNIGHT ||
            type == eChimps.CHIMP_TYPE_ARAB_SWORDSMAN || type == eChimps.CHIMP_TYPE_PIKEMAN ||
            type == eChimps.CHIMP_TYPE_BEDOUIN_HEAVY_CAMEL;
    }

    /// <summary>
    /// Exact-global-ID HP, integer movement tier and default-hit scaling. This is singleplayer
    /// only, and never mutates any shared eChimps default, damage matrix or recruitment table.
    /// The owning plugin supplies a resolver which returns a profile key only after verifying its
    /// saved tag against the live global ID and carrier. All resolver calls occur under the engine
    /// lock, including the damage hooks.
    /// </summary>
    internal sealed unsafe class ExactUnitStatsRuntime : IDisposable
    {
        private const int Magic = 0x425A5354; // BZST
        private const int Version = 1;
        private const int MaxRecords = 100000;
        private readonly ManualLogSource log;
        private readonly Func<int, string> resolveExact;
        private readonly Func<bool> canMutate;
        private readonly string saveKey;
        private readonly object engineLock;
        private readonly Dictionary<uint, Record> records = new Dictionary<uint, Record>();
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly bool hp, speed, melee, arrowsAndBolts;
        private bool installed, disposed, warnedTick, warnedMelee, warnedProjectile;
        internal long HealthApplications { get; private set; }
        internal long MovementAdjustments { get; private set; }
        internal long DefaultMeleeAdjustments { get; private set; }
        internal long ArrowResistanceHits { get; private set; }
        internal long BoltResistanceHits { get; private set; }

        internal ExactUnitStatsRuntime(ManualLogSource log, Func<int, string> resolveExact,
            Func<bool> canMutate, string saveKey, bool hp, bool speed, bool melee,
            bool arrowsAndBolts)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.resolveExact = resolveExact ?? throw new ArgumentNullException(nameof(resolveExact));
            this.canMutate = canMutate ?? throw new ArgumentNullException(nameof(canMutate));
            this.saveKey = saveKey ?? throw new ArgumentNullException(nameof(saveKey));
            if (speed && !hp)
                throw new ArgumentException("Movement currently requires the HP identity record; enable HP or leave movement disabled.");
            this.hp = hp; this.speed = speed; this.melee = melee; this.arrowsAndBolts = arrowsAndBolts;
            engineLock = typeof(global::EngineInterface).GetField("threadLock",
                BindingFlags.Static | BindingFlags.NonPublic)?.GetValue(null)
                ?? throw new MissingFieldException("EngineInterface.threadLock");
        }

        internal void Install()
        {
            if (disposed) throw new ObjectDisposedException(nameof(ExactUnitStatsRuntime));
            if (installed) throw new InvalidOperationException("Stats runtime already installed.");
            if (!ModSaveDataAPI.Instance.RegisterModDataHandler(saveKey, _ => Save(),
                (bytes, _) => Load(bytes), () => { lock (engineLock) records.Clear(); }))
                throw new InvalidOperationException("Stats save key is already registered: " + saveKey);
            installed = true;
            try
            {
                GameTimeManagerAPI.Instance.OnTick += OnTick;
                if (melee) subscriptions.Add(UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Subscribe(OnMelee));
                if (arrowsAndBolts) subscriptions.Add(UnitR3EventHooks.OnUnitTakeProjectileDamageEx.Observable.Subscribe(OnProjectile));
            }
            catch { Dispose(); throw; }
            log.LogInfo($"Exact Byzantine stats armed: HP={hp}, movement={speed}, default melee={melee}, " +
                $"arrow/bolt resistance={arrowsAndBolts}; one saved global-ID record per unit, singleplayer only.");
        }

        private bool Enabled
        {
            get
            {
                if (!installed || disposed) return false;
                try { return canMutate() && !GameNetworkAPI.IsMultiplayerGame(); }
                catch { return false; }
            }
        }

        private bool TryProfile(int id, GameUnit* unit, out StatProfile profile)
        {
            profile = null;
            if (unit == null || unit->r_GlobalId == 0 || unit->r_AliveState != AliveState.IsAlive ||
                !StatProfile.MayBeCarrier(unit->r_UnitChimp)) return false;
            string key = resolveExact(id);
            return StatProfile.TryGet(key, out profile) && profile.Carrier == unit->r_UnitChimp;
        }

        private void OnTick(int tick)
        {
            if (!Enabled || (!hp && !speed)) return;
            try
            {
                lock (engineLock)
                {
                    Span<GameUnit> units = GameUnitManagerAPI.Instance.GetUnitsAsSpan();
                    HashSet<uint> seen = (tick & 255) == 0 ? new HashSet<uint>() : null;
                    for (int index = 0; index < units.Length; index++)
                    {
                        ref GameUnit unit = ref units[index];
                        if (unit.r_AliveState != AliveState.IsAlive || unit.r_GlobalId == 0 ||
                            !StatProfile.MayBeCarrier(unit.r_UnitChimp)) continue;
                        if (!GameUnitManagerAPI.Instance.TryGetUnitById(index + 1, out GameUnit* ptr) ||
                            !TryProfile(index + 1, ptr, out StatProfile profile)) continue;
                        seen?.Add(unit.r_GlobalId);
                        if (!records.TryGetValue(unit.r_GlobalId, out Record record))
                        {
                            if (!hp) continue;
                            // A missing balance record on a previously modified save must never
                            // scale health a second time. Only an unmodified live carrier maximum
                            // can enter this one-time transition.
                            uint nativeMax = GameUnitManagerAPI.Instance.GetDefaultHealth(profile.Carrier);
                            if (nativeMax == 0 || unit.r_MaxHealth != nativeMax) continue;
                            uint newMax = (uint)Math.Max(1, Math.Min(int.MaxValue,
                                (long)unit.r_MaxHealth * profile.Hp / profile.NativeHp));
                            uint newCurrent = (uint)Math.Min((ulong)newMax,
                                (ulong)unit.r_CurrentHealth * newMax / unit.r_MaxHealth);
                            // Rescaling a living 1-HP unit must not manufacture a lethal hit.
                            if (unit.r_CurrentHealth > 0 && newCurrent == 0) newCurrent = 1;
                            unit.r_MaxHealth = newMax;
                            unit.r_CurrentHealth = newCurrent;
                            unit.r_CurrentHealthPercentage = (ushort)Math.Min(100UL,
                                (ulong)newCurrent * 100 / newMax);
                            unit.r_HealthBarBlocks = (uint)(unit.r_CurrentHealthPercentage / 10);
                            record = new Record(unit.r_GlobalId, profile.Key, newMax);
                            records.Add(unit.r_GlobalId, record);
                            HealthApplications++;
                            log.LogInfo($"Exact {profile.Key} HP: unit={index + 1}, global={unit.r_GlobalId}, " +
                                $"max={nativeMax}->{newMax}, current={newCurrent}.");
                        }
                        if (record.Key != profile.Key || record.MaxAfter != unit.r_MaxHealth) continue;
                        if (speed) ApplySpeed(ref unit, profile, record);
                    }
                    if (seen != null)
                        foreach (uint global in records.Keys.Where(id => !seen.Contains(id)).ToArray())
                            records.Remove(global);
                }
            }
            catch (Exception ex)
            {
                if (warnedTick) return;
                warnedTick = true;
                log.LogError("Exact Byzantine HP/movement tick failed; no carrier defaults changed: " + ex);
            }
        }

        private static bool IsMoving(ref GameUnit unit)
        {
            if (unit.r_PathPlanStateBitFlags != 2 && unit.r_PathPlanStateBitFlags != 4) return false;
            int state = unit.r_AIState;
            return state == 2 || state == 101 || state == 105 || state == 123 || state == 124 || state == 125;
        }

        private void ApplySpeed(ref GameUnit unit, StatProfile profile, Record record)
        {
            int liveBase = GameUnitManagerAPI.Instance.GetDefaultSpeed(profile.Carrier);
            int target = Math.Max(0, Math.Min(6, liveBase + profile.Speed - profile.NativeSpeed));
            if (target == liveBase) return;
            if (!IsMoving(ref unit))
            {
                if (record.SpeedActive && unit.r_CurrentSpeed == record.AppliedSpeed)
                {
                    unit.r_CurrentSpeed = (ushort)liveBase;
                    unit.r_CurrentSpeed2 = (ushort)Math.Max(0, (int)unit.r_CurrentSpeed2 - record.SpeedDelta);
                }
                record.SpeedActive = false;
                record.SpeedDelta = 0;
                record.AppliedSpeed = 0;
                return;
            }
            uint marker = unit.r_AliveTicks1;
            if (record.SpeedActive && record.LastMarker == marker) return;
            // The native path FSM recalculates active speed. Subtract the current base and add
            // the live carrier base before applying this exact unit's integer-tier difference;
            // this avoids compounding the offset on each movement step or after a save load.
            int nativeActive = Math.Max(0, (int)unit.r_CurrentSpeed2 - (int)unit.r_CurrentSpeed + liveBase);
            int active = Math.Max(0, Math.Min(32767, nativeActive + target - liveBase));
            record.SpeedDelta = active - nativeActive;
            unit.r_CurrentSpeed = (ushort)Math.Max(0, Math.Min(32767, liveBase + record.SpeedDelta));
            unit.r_CurrentSpeed2 = (ushort)active;
            record.AppliedSpeed = unit.r_CurrentSpeed;
            record.LastMarker = marker;
            record.SpeedActive = true;
            MovementAdjustments++;
        }

        private void OnMelee(UnitTakeDamageByMeleeEventArgs args)
        {
            if (!Enabled || args.Phase != EventHookPhase.Pre || args.AttackingUnitId <= 0 ||
                args.DamagedUnitId <= 0 || args.Damage != 0) return;
            try
            {
                lock (engineLock)
                {
                    var api = GameUnitManagerAPI.Instance;
                    if (!api.TryGetUnitById(args.AttackingUnitId, out GameUnit* attacker) ||
                        !TryProfile(args.AttackingUnitId, attacker, out StatProfile profile) ||
                        attacker->r_AIState != 106 || attacker->r_AttackingUnitId != args.DamagedUnitId ||
                        !api.TryGetUnitById(args.DamagedUnitId, out GameUnit* victim) || victim == null ||
                        victim->r_AliveState != AliveState.IsAlive) return;
                    int liveRow = api.GetMeleeDamageFromTo(attacker->r_UnitChimp, victim->r_UnitChimp);
                    int? sourceRow = profile.MeleeSource.HasValue
                        ? api.GetMeleeDamageFromTo(profile.MeleeSource.Value, victim->r_UnitChimp)
                        : (int?)null;
                    bool heavy = StatProfile.IsHeavy(victim->r_UnitChimp);
                    int numerator = heavy ? profile.Heavy : profile.Light;
                    int denominator = heavy ? profile.NativeHeavy : profile.NativeLight;
                    if (profile.MeleeOverrides != null &&
                        profile.MeleeOverrides.TryGetValue(victim->r_UnitChimp, out var special))
                    {
                        numerator = special.Numerator;
                        denominator = special.Denominator;
                    }
                    if (!DefaultMeleeRow.TrySelect(args.Damage, liveRow, sourceRow,
                        numerator, denominator, out int selected)) return;
                    args.Damage = selected;
                    DefaultMeleeAdjustments++;
                }
            }
            catch (Exception ex)
            {
                if (warnedMelee) return;
                warnedMelee = true;
                log.LogError("Exact Byzantine default melee scaling failed; native damage kept: " + ex);
            }
        }

        private void OnProjectile(UnitTakeDamageByProjectileExEventArgs args)
        {
            if (!Enabled || args.Phase != EventHookPhase.Pre || args.Damage <= 0 ||
                args.AttackedUnitId <= 0 || args.ProjectileId < 0) return;
            try
            {
                lock (engineLock)
                {
                    if (!GameUnitManagerAPI.Instance.TryGetUnitById(args.AttackedUnitId, out GameUnit* victim) ||
                        !TryProfile(args.AttackedUnitId, victim, out StatProfile profile) ||
                        !GameProjectileManagerAPI.Instance.TryGetProjectileById(args.ProjectileId,
                            out GameProjectile* projectile) || projectile == null) return;
                    if (projectile->r_ProjectileType == ProjectileType.ArcherArrow)
                    {
                        int carrierRow = profile.UseLiveProjectileRows
                            ? GameUnitManagerAPI.Instance.GetRangedArrowDamageTo(profile.Carrier)
                            : profile.NativeArrow;
                        if (carrierRow <= 0) return;
                        args.Damage = ProjectileDamageRatio.Scale(args.Damage, profile.Arrow, carrierRow);
                        ArrowResistanceHits++;
                    }
                    else if (projectile->r_ProjectileType == ProjectileType.CrossbowBolt)
                    {
                        int carrierRow = profile.UseLiveProjectileRows
                            ? GameUnitManagerAPI.Instance.GetRangedBoltDamageTo(profile.Carrier)
                            : profile.NativeBolt;
                        if (carrierRow <= 0) return;
                        args.Damage = ProjectileDamageRatio.Scale(args.Damage, profile.Bolt, carrierRow);
                        BoltResistanceHits++;
                    }
                }
            }
            catch (Exception ex)
            {
                if (warnedProjectile) return;
                warnedProjectile = true;
                log.LogError("Exact Byzantine projectile resistance failed; native damage kept: " + ex);
            }
        }

        private byte[] Save()
        {
            lock (engineLock)
            using (var stream = new MemoryStream())
            using (var writer = new BinaryWriter(stream))
            {
                writer.Write(Magic); writer.Write(Version); writer.Write(records.Count);
                foreach (Record record in records.Values.OrderBy(r => r.Global))
                {
                    writer.Write(record.Global);
                    writer.Write(record.Key);
                    writer.Write(record.MaxAfter);
                }
                return stream.ToArray();
            }
        }

        private void Load(byte[] bytes)
        {
            var loaded = new Dictionary<uint, Record>();
            try
            {
                using (var stream = new MemoryStream(bytes, false))
                using (var reader = new BinaryReader(stream))
                {
                    if (reader.ReadInt32() != Magic || reader.ReadInt32() != Version)
                        throw new InvalidDataException("Unsupported Byzantine balance payload.");
                    int count = reader.ReadInt32();
                    if (count < 0 || count > MaxRecords) throw new InvalidDataException("Invalid balance record count.");
                    for (int i = 0; i < count; i++)
                    {
                        uint global = reader.ReadUInt32();
                        string key = reader.ReadString();
                        uint max = reader.ReadUInt32();
                        if (global == 0 || key.Length > 64 || !StatProfile.TryGet(key, out _) ||
                            max == 0 || loaded.ContainsKey(global))
                            throw new InvalidDataException("Invalid or duplicate Byzantine balance record.");
                        loaded.Add(global, new Record(global, key, max));
                    }
                    if (stream.Position != stream.Length) throw new InvalidDataException("Trailing balance data.");
                }
            }
            catch (Exception ex)
            {
                lock (engineLock) records.Clear();
                log.LogError("Byzantine balance records rejected; existing live HP is preserved and will not be blindly rescaled: " + ex);
                return;
            }
            lock (engineLock)
            {
                records.Clear();
                foreach (var item in loaded) records.Add(item.Key, item.Value);
            }
            log.LogInfo($"Loaded {loaded.Count} exact Byzantine balance records without reapplying HP.");
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            if (installed)
            {
                GameTimeManagerAPI.Instance.OnTick -= OnTick;
                for (int i = subscriptions.Count - 1; i >= 0; i--) subscriptions[i].Dispose();
                subscriptions.Clear();
                ModSaveDataAPI.Instance.UnregisterModDataHandler(saveKey);
                installed = false;
            }
            lock (engineLock) records.Clear();
        }

        private sealed class Record
        {
            internal readonly uint Global, MaxAfter;
            internal readonly string Key;
            internal bool SpeedActive;
            internal int SpeedDelta;
            internal ushort AppliedSpeed;
            internal uint LastMarker;

            internal Record(uint global, string key, uint max)
            {
                Global = global; Key = key; MaxAfter = max;
            }
        }
    }
}
