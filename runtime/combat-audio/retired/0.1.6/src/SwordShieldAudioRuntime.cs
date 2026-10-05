using BepInEx.Logging;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.MapLoader;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Reflection;
using System.Threading;
using UnityEngine;

namespace ByzantineCombatAudio
{
    /// <summary>Occasional shield contacts on confirmed nonfatal sword or axe damage; native weapon sounds remain in the mix.</summary>
    internal sealed unsafe class SwordShieldAudioRuntime : IDisposable
    {
        private readonly ManualLogSource log;
        private readonly FinalAudioAudit audit;
        private readonly CombatDiagnostics diagnostics;
        private readonly int percent;
        private readonly HurtSoundChance chance = new HurtSoundChance();
        private readonly BowShotShuffle shuffle;
        private readonly (int Rate, short[] Samples)[] samples;
        private readonly object engineLock, queueLock = new object();
        private readonly FieldInfo channels = typeof(MyAudioManager).GetField("sfxSource", BindingFlags.Instance | BindingFlags.NonPublic)
            ?? throw new MissingFieldException("MyAudioManager.sfxSource");
        private readonly ThreadLocal<Contact> contact = new ThreadLocal<Contact>();
        private readonly Queue<Contact> pending = new Queue<Contact>();
        private readonly Dictionary<(uint Attacker, uint Victim), int> beats = new Dictionary<(uint, uint), int>();
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly CombatEquipmentResolver equipment;
        private readonly int[] counts;
        private AudioClip[] clips;
        private int eligible, submitted, kept, suppressed, queueFull, playbackSkipped;
        private bool installed, disposed, failed;

        internal SwordShieldAudioRuntime(ManualLogSource log, string pack, int percent, FinalAudioAudit audit, CombatDiagnostics diagnostics = null)
        {
            this.log = log; this.percent = percent; this.audit = audit; this.diagnostics = diagnostics;
            if (percent < 0 || percent > 100) throw new ArgumentOutOfRangeException(nameof(percent));
            samples = ShieldHitPack.Read(pack); counts = new int[samples.Length]; shuffle = new BowShotShuffle(samples.Length, Environment.TickCount);
            engineLock = typeof(EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)?.GetValue(null)
                ?? throw new MissingFieldException("EngineInterface.threadLock");
            equipment = new CombatEquipmentResolver();
        }

        internal void Install()
        {
            if (Application.isBatchMode || percent == 0) return;
            installed = true;
            subscriptions.Add(UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Subscribe(OnMelee));
            subscriptions.Add(MapLoaderR3EventHooks.OnUnloadMap.Observable.Subscribe(_ => { ReportDecisions("map unload"); Clear(); }));
            log.LogInfo("Sword/shield contacts armed: " + samples.Length + " shuffled clips; " + percent +
                "% of confirmed nonfatal sword/axe hits against equipped shields; native weapon/kill sounds retained. Exact mod loadouts checked.");
        }

        private void OnMelee(UnitTakeDamageByMeleeEventArgs args)
        {
            if (!installed || failed || disposed || GameNetworkAPI.IsMultiplayerGame()) return;
            try
            {
                lock (engineLock)
                {
                    if (args.Phase == EventHookPhase.Pre)
                    {
                        contact.Value = null;
                        if (args.SkipOriginalFunction ||
                            !GameUnitManagerAPI.Instance.TryGetUnitById(args.AttackingUnitId, out GameUnit* attacker) ||
                            !GameUnitManagerAPI.Instance.TryGetUnitById(args.DamagedUnitId, out GameUnit* victim) ||
                            attacker == null || victim == null || attacker->r_GlobalId == 0 || victim->r_GlobalId == 0 ||
                            attacker->r_AliveState != AliveState.IsAlive || victim->r_CurrentHealth == 0 ||
                            attacker->r_AIState != 106 || attacker->r_AttackingUnitId != args.DamagedUnitId) return;
                        var attackGear = equipment.Resolve(args.AttackingUnitId, attacker->r_GlobalId, (int)attacker->r_UnitChimp, attacker->r_DemolisherShieldHealth);
                        var defendGear = equipment.Resolve(args.DamagedUnitId, victim->r_GlobalId, (int)victim->r_UnitChimp, victim->r_DemolisherShieldHealth);
                        if (!attackGear.CanStrikeShield || !defendGear.Shield) return;
                        contact.Value = new Contact { Attacker = args.AttackingUnitId, Victim = args.DamagedUnitId,
                            TraceId = diagnostics?.MeleeIdFor(args.AttackingUnitId, args.DamagedUnitId) ?? 0,
                            AttackerGlobal = attacker->r_GlobalId, VictimGlobal = victim->r_GlobalId,
                            Health = victim->r_CurrentHealth, Clock = *(int*)((byte*)attacker + 0x3C), AttackGear = attackGear, DefendGear = defendGear };
                        return;
                    }
                    if (args.Phase != EventHookPhase.Post) return;
                    Contact c = contact.Value; contact.Value = null;
                    if (c == null || c.Attacker != args.AttackingUnitId || c.Victim != args.DamagedUnitId ||
                        !GameUnitManagerAPI.Instance.TryGetUnitById(c.Attacker, out GameUnit* a) ||
                        !GameUnitManagerAPI.Instance.TryGetUnitById(c.Victim, out GameUnit* v) || a == null || v == null ||
                        !SwordShieldPolicy.Eligible(c.AttackGear, c.DefendGear, c.Health, v->r_CurrentHealth,
                            a->r_GlobalId == c.AttackerGlobal, v->r_GlobalId == c.VictimGlobal)) return;
                    lock (queueLock)
                    {
                        var key = (c.AttackerGlobal, c.VictimGlobal);
                        if (beats.TryGetValue(key, out int prior) && prior == c.Clock) { Trace(c, "duplicate-swing"); return; }
                        if (beats.Count > 100000) beats.Clear();
                        beats[key] = c.Clock; eligible++;
                        if (chance.Keep(percent))
                        {
                            kept++;
                            if (pending.Count < 96) { pending.Enqueue(c); Trace(c, "chance-kept"); }
                            else { queueFull++; Trace(c, "queue-full"); }
                        }
                        else { suppressed++; Trace(c, "chance-suppressed"); }
                        if (eligible <= 8 || eligible % 128 == 0) ReportDecisions("damage");
                    }
                }
            }
            catch (Exception ex) { Disable("observer", ex); }
        }

        internal void Tick()
        {
            if (!installed || failed || disposed || GameNetworkAPI.IsMultiplayerGame()) return;
            try
            {
                if (clips == null) BuildClips();
                for (int i = 0; i < 8; i++)
                {
                    Contact c;
                    lock (queueLock) { if (pending.Count == 0) break; c = pending.Dequeue(); }
                    playbackSkipped++; // Undo only after submitting an actual playback request.
                    if (MyAudioManager.Instance == null || Camera.main == null || GameMap.instance == null ||
                        ConfigSettings.Settings_SFXVolume * MyAudioManager.GetMasterVolume() <= 0) { Trace(c, "unready-or-muted"); continue; }
                    lock (engineLock)
                        if (!GameUnitManagerAPI.Instance.TryGetUnitById(c.Victim, out GameUnit* v) || v == null ||
                            v->r_GlobalId != c.VictimGlobal || v->r_CurrentHealth == 0) { Trace(c, "stale-or-dead-target"); continue; }
                    if (!GameUnitManagerAPI.Instance.IsRendered(c.Victim)) { Trace(c, "not-rendered"); continue; }
                    var world = GameUnitManagerAPI.Instance.GetCurrentUnityPosition(c.Victim);
                    var view = Camera.main.WorldToViewportPoint(new Vector3(world.X, world.Y, world.Z));
                    if (view.z <= 0) { Trace(c, "behind-camera"); continue; }
                    var pool = channels.GetValue(MyAudioManager.Instance) as AudioSource[];
                    if (pool == null || pool.Length != 20) throw new InvalidOperationException("Native channel pool differs.");
                    bool free = false;
                    foreach (var channel in pool) if (channel != null && !channel.isPlaying) { free = true; break; }
                    if (!free) { Trace(c, "channels-full"); continue; }
                    int selected = shuffle.Next();
                    Trace(c, "selected", selected + 1);
                    Action play = () => MyAudioManager.Instance.playSFX(clips[selected], .38f, Mathf.Clamp((view.x - .5f) * 2, -1, 1));
                    if (diagnostics != null) diagnostics.WithShield("shield:melee=" + c.TraceId + ":attacker=" + c.AttackerGlobal +
                        ":victim=" + c.VictimGlobal + ":clock=" + c.Clock, clips[selected], play);
                    else play();
                    playbackSkipped--;
                    counts[selected]++; submitted++;
                    if (submitted <= 8 || submitted % (samples.Length * 4) == 0)
                        log.LogInfo("Sword/shield submitted: " + submitted + "; per-clip=" + string.Join(",", counts) +
                            "; eligible nonfatal hits=" + eligible + "; attacker=" + c.AttackerGlobal + "; defender=" + c.VictimGlobal);
                }
            }
            catch (Exception ex) { Disable("playback", ex); }
        }

        private void BuildClips()
        {
            var built = new AudioClip[samples.Length];
            try
            {
                for (int i = 0; i < samples.Length; i++)
                {
                    var data = new float[samples[i].Samples.Length];
                    for (int j = 0; j < data.Length; j++) data[j] = samples[i].Samples[j] / 32768f;
                    built[i] = AudioClip.Create("Byzantine sword shield hit " + (i + 1), data.Length, 1, samples[i].Rate, false);
                    if (!built[i].SetData(data, 0)) throw new InvalidOperationException("Shield clip load failed.");
                    audit?.VerifyClip(built[i], samples[i].Samples);
                }
                clips = built;
            }
            catch { foreach (var c in built) if (c != null) UnityEngine.Object.Destroy(c); throw; }
        }
        private void Disable(string stage, Exception ex)
        { failed = true; Clear(); log.LogWarning("Sword/shield " + stage + " disabled; native audio retained: " + ex.Message); }
        private void Trace(Contact c, string reason, int variant = 0)
        {
            try { diagnostics?.Sink.Record("shield_decision", "preEvent", c.TraceId, "attackerGlobal", c.AttackerGlobal,
                "victimGlobal", c.VictimGlobal, "clock", c.Clock, "reason", reason, "variant", variant, "percent", percent); }
            catch { /* Diagnostic failure must not change the sound decision. */ }
        }
        private void ReportDecisions(string stage)
        {
            lock (queueLock)
                log.LogInfo("Shield contact decisions (" + stage + "): eligible=" + eligible + "; kept=" + kept +
                    "; suppressed=" + suppressed + "; configured=" + percent + "%; queueFull=" + queueFull +
                    "; playbackSkipped=" + playbackSkipped + "; submitted=" + submitted + "; pending=" + pending.Count);
        }
        private void Clear() { lock (queueLock) { pending.Clear(); beats.Clear(); } }
        public void Dispose()
        {
            disposed = true; foreach (var s in subscriptions) s.Dispose(); subscriptions.Clear(); Clear();
            if (clips != null) foreach (var c in clips) if (c != null) UnityEngine.Object.Destroy(c);
        }
        private sealed class Contact
        {
            internal long TraceId;
            internal int Attacker, Victim, Clock;
            internal uint AttackerGlobal, VictimGlobal, Health;
            internal CombatEquipment AttackGear, DefendGear;
        }
    }
}
