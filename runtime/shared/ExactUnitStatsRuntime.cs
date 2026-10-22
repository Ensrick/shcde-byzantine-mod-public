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
    /// Approved 2026-10-02 HP baseline and combat matrices. Carrier tables are never edited.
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
        internal readonly eChimps DefenceRow;
        internal readonly int DefencePercent, LegacyHp;
        internal readonly int? IncomingMaceman;

        private StatProfile(string key, eChimps carrier, int nativeHp, int hp,
            int nativeArrow, int arrow, int nativeBolt, int bolt,
            int nativeLight, int light, int nativeHeavy, int heavy,
            int nativeSpeed, int speed, eChimps? meleeSource = null,
            bool useLiveProjectileRows = true,
            IReadOnlyDictionary<eChimps, (int Numerator, int Denominator)> meleeOverrides = null,
            eChimps? defenceRow = null, int defencePercent = 100, int? incomingMaceman = null,
            int legacyHp = 0)
        {
            Key = key; Carrier = carrier; NativeHp = nativeHp; Hp = hp;
            NativeArrow = nativeArrow; Arrow = arrow; NativeBolt = nativeBolt; Bolt = bolt;
            NativeLight = nativeLight; Light = light; NativeHeavy = nativeHeavy; Heavy = heavy;
            NativeSpeed = nativeSpeed; Speed = speed;
            MeleeSource = meleeSource;
            UseLiveProjectileRows = useLiveProjectileRows;
            MeleeOverrides = meleeOverrides;
            DefenceRow = defenceRow ?? carrier; DefencePercent = defencePercent;
            IncomingMaceman = incomingMaceman; LegacyHp = legacyHp == 0 ? hp : legacyHp;
        }

        private static readonly Dictionary<string, StatProfile> Profiles = new[]
        {
            new StatProfile("byzantine:hoplite", eChimps.CHIMP_TYPE_PIKEMAN,
                50000, 15000, 1000, 500, 3000, 1000, 20, 20, 20, 20, 2, 2,
                eChimps.CHIMP_TYPE_SPEARMAN, defenceRow: eChimps.CHIMP_TYPE_MACEMAN, incomingMaceman: 45, legacyHp: 20000),
            new StatProfile("byzantine:sentinel", eChimps.CHIMP_TYPE_ARCHER,
                10000, 17000, 2000, 1000, 15000, 3000, 10, 16, 10, 14, 1, 2,
                legacyHp: 18000),
            new StatProfile("byzantine:vanguard", eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER,
                15000, 18000, 2500, 400, 12000, 1200, 100, 90, 50, 45, 1, 2,
                eChimps.CHIMP_TYPE_SWORDSMAN, defenceRow: eChimps.CHIMP_TYPE_PIKEMAN,
                defencePercent: 40, incomingMaceman: 28, legacyHp: 19200),
            new StatProfile("byzantine:border_rider", eChimps.CHIMP_TYPE_ARAB_HORSEMAN,
                10000, 14000, 1250, 700, 8000, 4500, 100, 85, 50, 40, 1, 1,
                eChimps.CHIMP_TYPE_SWORDSMAN, legacyHp: 12000),
            new StatProfile("byzantine:cataphract", eChimps.CHIMP_TYPE_KNIGHT,
                20000, 18000, 150, 250, 2500, 2250, 80, 70, 50, 44, 1, 1,
                meleeOverrides: new Dictionary<eChimps, (int, int)>
                {
                    [eChimps.CHIMP_TYPE_SWORDSMAN] = (75, 50),
                    [eChimps.CHIMP_TYPE_KNIGHT] = (56, 50),
                }, legacyHp: 16000),
            new StatProfile("byzantine:varangian:danish_axe", eChimps.CHIMP_TYPE_SWORDSMAN,
                25000, 30000, 150, 750, 2200, 6000, 100, 175, 50, 110, 4, 2,
                defencePercent: 190, legacyHp: 32000),
            new StatProfile("byzantine:varangian:sword_shield", eChimps.CHIMP_TYPE_SWORDSMAN,
                25000, 30000, 150, 500, 2200, 5000, 100, 135, 50, 85, 4, 2,
                defencePercent: 160, legacyHp: 32000),
            new StatProfile("byzantine:varangian:one_hand_axe", eChimps.CHIMP_TYPE_SWORDSMAN,
                25000, 30000, 150, 550, 2200, 5000, 100, 140, 50, 90, 4, 2,
                defencePercent: 165, legacyHp: 32000),
            new StatProfile("byzantine:icon_bearer", eChimps.CHIMP_TYPE_BEDOUIN_HEALER,
                14000, 25000, 6000, 450, 6000, 2500, 100, 90, 50, 45, 1, 2,
                eChimps.CHIMP_TYPE_SWORDSMAN, defenceRow: eChimps.CHIMP_TYPE_SWORDSMAN),
            new StatProfile("byzantine:fire_siphoner", eChimps.CHIMP_TYPE_ARAB_GRENADIER,
                7000, 16000, 1250, 400, 8000, 1400, 15, 15, 15, 15, 2, 2,
                defenceRow: eChimps.CHIMP_TYPE_PIKEMAN, defencePercent: 38),
        }.ToDictionary(p => p.Key, StringComparer.Ordinal);

        // One calculation for the movement writer and its read-only presentation contract.
        internal int MovementDelay(int liveCarrierDelay) =>
            Math.Max(0, Math.Min(6, liveCarrierDelay + Speed - NativeSpeed));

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
            type == eChimps.CHIMP_TYPE_SWORDSMAN || type == eChimps.CHIMP_TYPE_KNIGHT;
    }

    internal static class ExactMeleePolicy
    {
        internal static int Scale(int damage, int numerator, int denominator) =>
            (int)Math.Max(1, Math.Min(int.MaxValue,
                ((long)damage * numerator + denominator / 2) / denominator));

        // The caller reads one live row: donor attacker against the exact defender's
        // reference armour. Carrier substitution and each matrix factor occur once.
        internal static bool TrySelect(int preDamage, int nativeRow, int referenceRow,
            eChimps attackerType, eChimps victimType, StatProfile attacker,
            StatProfile victim, out int damage)
        {
            damage = nativeRow;
            if (preDamage != 0 || nativeRow <= 0 || referenceRow <= 0 ||
                (attacker == null && victim == null)) return false;
            damage = referenceRow;
            if (attacker != null)
            {
                // A Byzantine sharing Sword/Knight carrier is not a native heavy target.
                bool heavy = victim == null && StatProfile.IsHeavy(victimType);
                int num = heavy ? attacker.Heavy : attacker.Light;
                int den = heavy ? attacker.NativeHeavy : attacker.NativeLight;
                if (victim == null && attacker.MeleeOverrides != null &&
                    attacker.MeleeOverrides.TryGetValue(victimType, out var special))
                { num = special.Numerator; den = special.Denominator; }
                damage = Scale(damage, num, den);
            }
            if (victim != null)
            {
                if (attacker == null && attackerType == eChimps.CHIMP_TYPE_MACEMAN &&
                    victim.IncomingMaceman.HasValue)
                    damage = Scale(damage, victim.IncomingMaceman.Value, 75);
                else damage = Scale(damage, victim.DefencePercent, 100);
            }
            return damage != nativeRow;
        }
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
        private const int Version = 2;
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
        private UnitTakeDamageByProjectileEventArgs projectileFrame;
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
                if (arrowsAndBolts)
                {
                    subscriptions.Add(UnitR3EventHooks.OnUnitTakeProjectileDamage.Observable.Subscribe(args =>
                    { projectileFrame = args.Phase == EventHookPhase.Pre ? args : null; }));
                    subscriptions.Add(UnitR3EventHooks.OnUnitTakeProjectileDamageEx.Observable.Subscribe(OnProjectile));
                }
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
            if (StatProfile.TryGet(key, out profile) && profile.Carrier == unit->r_UnitChimp) return true;
            profile = null;
            return false;
        }

        // Does not create a record, apply stats, initialize a native route or expose a pointer.
        internal bool TryReadVanguardMovementIntent(int slot, int expectedGlobal,
            out int desiredDelay, out int crossbowDelay)
        {
            desiredDelay = crossbowDelay = -1;
            if (slot <= 0 || expectedGlobal <= 0 || !hp || !speed) return false;
            try
            {
                lock (engineLock)
                {
                    if (!Enabled || !GameUnitManagerAPI.Instance.TryGetUnitById(slot, out GameUnit* unit) ||
                        unit == null || unit->r_GlobalId != (uint)expectedGlobal ||
                        unit->r_ControllableForPlayerId < 1 || unit->r_ControllableForPlayerId > 8 ||
                        !TryProfile(slot, unit, out StatProfile profile) || profile.Key != "byzantine:vanguard" ||
                        profile.Carrier != eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER ||
                        !records.TryGetValue((uint)expectedGlobal, out Record record) ||
                        record.Key != profile.Key || record.MaxAfter != unit->r_MaxHealth || record.ProfileHp != profile.Hp)
                        return false;
                    ushort owner = unit->r_ControllableForPlayerId;
                    int carrierDelay = GameUnitManagerAPI.Instance.GetDefaultSpeed(profile.Carrier);
                    int reference = GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_XBOWMAN);
                    if (carrierDelay < 0 || carrierDelay > 6 || reference < 0 || reference > 6) return false;
                    int desired = profile.MovementDelay(carrierDelay);
                    // Defaults/identity providers are external calls. Reacquire after them.
                    if (!Enabled || !GameUnitManagerAPI.Instance.TryGetUnitById(slot, out GameUnit* again) ||
                        again != unit || again->r_GlobalId != (uint)expectedGlobal ||
                        again->r_ControllableForPlayerId != owner || again->r_AliveState != AliveState.IsAlive ||
                        again->r_UnitChimp != profile.Carrier || again->r_MaxHealth != record.MaxAfter ||
                        !TryProfile(slot, again, out StatProfile current) || !ReferenceEquals(current, profile) ||
                        !Enabled || again->r_GlobalId != (uint)expectedGlobal ||
                        again->r_AliveState != AliveState.IsAlive || again->r_ControllableForPlayerId != owner ||
                        again->r_UnitChimp != profile.Carrier || again->r_MaxHealth != record.MaxAfter ||
                        !records.TryGetValue((uint)expectedGlobal, out Record held) || !ReferenceEquals(held, record)) return false;
                    desiredDelay = desired; crossbowDelay = reference; return true;
                }
            }
            catch { return false; }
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
                            record = new Record(unit.r_GlobalId, profile.Key, newMax, nativeMax, profile.Hp);
                            records.Add(unit.r_GlobalId, record);
                            HealthApplications++;
                            log.LogInfo($"Exact {profile.Key} HP: unit={index + 1}, global={unit.r_GlobalId}, " +
                                $"max={nativeMax}->{newMax}, current={newCurrent}.");
                        }
                        if (record.Key != profile.Key || record.MaxAfter != unit.r_MaxHealth) continue;
                        if (hp && record.ProfileHp != profile.Hp)
                        {
                            uint revisedMax = (uint)Math.Max(1, Math.Min(int.MaxValue,
                                (long)record.NativeMaxBefore * profile.Hp / profile.NativeHp));
                            uint revisedCurrent = (uint)Math.Min(revisedMax,
                                (ulong)unit.r_CurrentHealth * revisedMax / unit.r_MaxHealth);
                            if (unit.r_CurrentHealth > 0 && revisedCurrent == 0) revisedCurrent = 1;
                            unit.r_MaxHealth = revisedMax; unit.r_CurrentHealth = revisedCurrent;
                            unit.r_CurrentHealthPercentage = (ushort)Math.Min(100UL,
                                (ulong)revisedCurrent * 100 / revisedMax);
                            unit.r_HealthBarBlocks = (uint)(unit.r_CurrentHealthPercentage / 10);
                            record.MaxAfter = revisedMax; record.ProfileHp = profile.Hp;
                            HealthApplications++;
                            log.LogInfo($"Migrated {profile.Key} HP once: global={unit.r_GlobalId}, max={revisedMax}, wounds preserved.");
                        }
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
            int target = profile.MovementDelay(liveBase);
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
                    if (!api.TryGetUnitById(args.AttackingUnitId, out GameUnit* attacker) || attacker == null ||
                        attacker->r_AliveState != AliveState.IsAlive || attacker->r_GlobalId == 0 ||
                        attacker->r_AIState != 106 || attacker->r_AttackingUnitId != args.DamagedUnitId ||
                        !api.TryGetUnitById(args.DamagedUnitId, out GameUnit* victim) || victim == null ||
                        victim->r_AliveState != AliveState.IsAlive) return;
                    TryProfile(args.AttackingUnitId, attacker, out StatProfile profile);
                    TryProfile(args.DamagedUnitId, victim, out StatProfile defence);
                    if (profile == null && defence == null) return;
                    int liveRow = api.GetMeleeDamageFromTo(attacker->r_UnitChimp, victim->r_UnitChimp);
                    eChimps donor = profile?.MeleeSource ?? attacker->r_UnitChimp;
                    eChimps armour = defence?.DefenceRow ?? victim->r_UnitChimp;
                    int reference = api.GetMeleeDamageFromTo(donor, armour);
                    if (!ExactMeleePolicy.TrySelect(args.Damage, liveRow, reference,
                        attacker->r_UnitChimp, victim->r_UnitChimp, profile, defence, out int selected)) return;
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
                projectileFrame == null) return;
            try
            {
                lock (engineLock)
                {
                    int victimId = projectileFrame.AttackedUnitId, projectileId = projectileFrame.ProjectileId;
                    if (victimId <= 0 || projectileId <= 0 ||
                        !GameUnitManagerAPI.Instance.TryGetUnitById(victimId, out GameUnit* victim) ||
                        !TryProfile(victimId, victim, out StatProfile profile) ||
                        !GameProjectileManagerAPI.Instance.TryGetProjectileById(projectileId,
                            out GameProjectile* projectile) || projectile == null) return;
                    if (projectile->r_ProjectileType == ProjectileType.ArcherArrow ||
                        projectile->r_ProjectileType == ProjectileType.UnkMissile24)
                    {
                        int carrierRow = profile.UseLiveProjectileRows
                            ? GameUnitManagerAPI.Instance.GetRangedArrowDamageTo(profile.Carrier)
                            : profile.NativeArrow;
                        if (carrierRow <= 0) return;
                        args.Damage = ProjectileDamageRatio.Scale(args.Damage, profile.Arrow, carrierRow);
                        ArrowResistanceHits++;
                    }
                    else if (projectile->r_ProjectileType == ProjectileType.CrossbowBolt ||
                        projectile->r_ProjectileType == ProjectileType.Brazier2)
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
                    writer.Write(record.NativeMaxBefore);
                    writer.Write(record.ProfileHp);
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
                    if (reader.ReadInt32() != Magic)
                        throw new InvalidDataException("Unsupported Byzantine balance payload.");
                    int version = reader.ReadInt32();
                    if (version != 1 && version != Version)
                        throw new InvalidDataException("Unsupported Byzantine balance version.");
                    int count = reader.ReadInt32();
                    if (count < 0 || count > MaxRecords) throw new InvalidDataException("Invalid balance record count.");
                    for (int i = 0; i < count; i++)
                    {
                        uint global = reader.ReadUInt32();
                        string key = reader.ReadString();
                        uint max = reader.ReadUInt32();
                        if (global == 0 || key.Length > 64 || !StatProfile.TryGet(key, out StatProfile profile) ||
                            max == 0 || loaded.ContainsKey(global))
                            throw new InvalidDataException("Invalid or duplicate Byzantine balance record.");
                        uint before = version == 1
                            ? (uint)Math.Max(1, Math.Min(int.MaxValue, (long)max * profile.NativeHp / profile.LegacyHp))
                            : reader.ReadUInt32();
                        int profileHp = version == 1 ? profile.LegacyHp : reader.ReadInt32();
                        if (before == 0 || before > int.MaxValue || profileHp <= 0)
                            throw new InvalidDataException("Invalid health baseline.");
                        loaded.Add(global, new Record(global, key, max, before, profileHp));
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
            internal readonly uint Global, NativeMaxBefore;
            internal uint MaxAfter;
            internal int ProfileHp;
            internal readonly string Key;
            internal bool SpeedActive;
            internal int SpeedDelta;
            internal ushort AppliedSpeed;
            internal uint LastMarker;

            internal Record(uint global, string key, uint max, uint nativeMaxBefore, int profileHp)
            {
                Global = global; Key = key; MaxAfter = max;
                NativeMaxBefore = nativeMaxBefore; ProfileHp = profileHp;
            }
        }
    }
}
