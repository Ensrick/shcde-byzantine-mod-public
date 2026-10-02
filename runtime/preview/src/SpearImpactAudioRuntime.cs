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
using System.IO;
using System.Reflection;
using UnityEngine;

namespace ByzantinePreview
{
    /// <summary>
    /// Adds a short, nonfatal wooden-spear impact on the carrier's actual melee contact beat.
    /// The extender's Pre melee event runs on the simulation thread, so it only queues a request;
    /// AudioClip creation and playback happen in Tick on Unity's main thread. Nothing changes
    /// native damage, target-pain/death effects, unit types, or the shared SFX table.
    /// </summary>
    internal sealed unsafe class SpearImpactAudioRuntime : IDisposable
    {
        private const int MaxPending = 96;
        private const int MaxPerFrame = 8;
        private const float Volume = 0.38f;
        private readonly ManualLogSource log;
        private readonly BorderRiderPlacement borderRiders;
        private readonly object engineLock;
        private readonly Queue<Hit> pending = new Queue<Hit>();
        private readonly object pendingLock = new object();
        private readonly Dictionary<int, Phase> lastBeat = new Dictionary<int, Phase>();
        private readonly SpearHitShuffle variants = new SpearHitShuffle(Environment.TickCount);
        private readonly object beatLock = new object();
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private readonly (int Rate, short[] Samples)[] samples;
        private AudioClip[] clips;
        private bool installed, disposed, silent, warned, clipsFailed;

        internal SpearImpactAudioRuntime(ManualLogSource log, BorderRiderPlacement borderRiders, string datPath)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.borderRiders = borderRiders;
            engineLock = typeof(global::EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)
                ?.GetValue(null) ?? throw new MissingFieldException("EngineInterface.threadLock");
            samples = ReadPack(datPath);
            silent = Application.isBatchMode;
        }

        internal void Install()
        {
            if (disposed) throw new ObjectDisposedException(nameof(SpearImpactAudioRuntime));
            if (installed) return;
            subscriptions.Add(UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Subscribe(OnMelee));
            subscriptions.Add(MapLoaderR3EventHooks.OnUnloadMap.Observable.Subscribe(_ => ClearPending()));
            installed = true;
            log.LogInfo("Wooden spear impacts armed for Spearmen, Pikemen/Hoplites, Camel Lancers and exact Border Riders; native pain and death audio unchanged.");
        }

        private void OnMelee(UnitTakeDamageByMeleeEventArgs args)
        {
            if (!installed || disposed || silent || args.Phase != EventHookPhase.Pre ||
                GameNetworkAPI.IsMultiplayerGame()) return;
            try
            {
                lock (engineLock)
                {
                    if (!GameUnitManagerAPI.Instance.TryGetUnitById(args.AttackingUnitId, out GameUnit* unit) ||
                        unit == null || unit->r_GlobalId == 0 || unit->r_AliveState != AliveState.IsAlive ||
                        unit->r_AIState != 106 || unit->r_AttackingUnitId != args.DamagedUnitId ||
                        *(int*)((byte*)unit + 0x4C) == 0) return;
                    int counter = checked((int)unit->r_AnimationTimer);
                    if (!IsSpearBeat(unit->r_UnitChimp, args.AttackingUnitId, counter)) return;
                    // This clock advances each engine update. One attack may touch more than one
                    // defender, but receives just one thud on a contact frame.
                    var phase = new Phase(unit->r_GlobalId, *(int*)((byte*)unit + 0x3C), counter);
                    lock (beatLock)
                    {
                        if (lastBeat.TryGetValue(args.AttackingUnitId, out Phase previous) &&
                            previous.Equals(phase)) return;
                        if (lastBeat.Count > 100000) lastBeat.Clear();
                        lastBeat[args.AttackingUnitId] = phase;
                    }
                    lock (pendingLock)
                    {
                        if (pending.Count >= MaxPending) return;
                        int variant = variants.Next(unit->r_GlobalId, samples.Length);
                        pending.Enqueue(new Hit(args.AttackingUnitId, unit->r_GlobalId, variant));
                    }
                }
            }
            catch (Exception ex)
            {
                if (warned) return;
                warned = true;
                log.LogWarning("Spear impact observer failed; stock combat audio remains: " + ex.Message);
            }
        }

        private bool IsSpearBeat(eChimps type, int unitId, int counter)
        {
            switch (type)
            {
                case eChimps.CHIMP_TYPE_SPEARMAN: return counter == 6;
                case eChimps.CHIMP_TYPE_PIKEMAN: return counter == 3; // Includes exact Hoplites.
                case eChimps.CHIMP_TYPE_BEDOUIN_CAMEL_LANCER: return counter == 13 || counter == 29;
                case eChimps.CHIMP_TYPE_ARAB_HORSEMAN:
                    if (counter != 7 && counter != 16 || borderRiders == null) return false;
                    borderRiders.ReadIdentity(unitId, out _, out bool exact);
                    return exact; // Ordinary Horse Archers keep their own melee sound.
                default: return false;
            }
        }

        /// <summary>Called from PreviewDriver on the Unity main thread.</summary>
        internal void Tick()
        {
            if (!installed || disposed || silent) return;
            if (clips == null && !clipsFailed) BuildClips();
            if (clips == null) return;
            for (int n = 0; n < MaxPerFrame; n++)
            {
                Hit hit;
                lock (pendingLock)
                {
                    if (pending.Count == 0) break;
                    hit = pending.Dequeue();
                }
                try
                {
                    if (Camera.main == null || GameMap.instance == null || MyAudioManager.Instance == null) continue;
                    bool live;
                    lock (engineLock)
                        live = GameUnitManagerAPI.Instance.TryGetUnitById(hit.UnitId, out GameUnit* unit) &&
                            unit != null && unit->r_GlobalId == hit.Global;
                    if (!live || !GameUnitManagerAPI.Instance.IsRendered(hit.UnitId)) continue;
                    var world = GameUnitManagerAPI.Instance.GetCurrentUnityPosition(hit.UnitId);
                    var view = Camera.main.WorldToViewportPoint(new Vector3(world.X, world.Y, world.Z));
                    if (view.z <= 0f) continue;
                    float pan = Mathf.Clamp((view.x - 0.5f) * 2f, -1f, 1f);
                    MyAudioManager.Instance.playSFX(clips[hit.Variant], Volume, pan);
                }
                catch (Exception ex)
                {
                    if (warned) continue;
                    warned = true;
                    log.LogWarning("Spear impact playback failed; stock combat audio remains: " + ex.Message);
                }
            }
        }

        private void BuildClips()
        {
            var built = new AudioClip[samples.Length];
            try
            {
                for (int index = 0; index < samples.Length; index++)
                {
                    var source = samples[index];
                    var data = new float[source.Samples.Length];
                    for (int frame = 0; frame < data.Length; frame++) data[frame] = source.Samples[frame] / 32768f;
                    built[index] = AudioClip.Create("Byzantine spear impact " + (index + 1), data.Length,
                        1, source.Rate, false);
                    if (!built[index].SetData(data, 0)) throw new InvalidDataException("Could not load spear impact sample " + index);
                }
                clips = built;
            }
            catch (Exception ex)
            {
                foreach (AudioClip clip in built) if (clip != null) UnityEngine.Object.Destroy(clip);
                log.LogError("Spear impact DAT could not become Unity clips; stock combat audio remains: " + ex);
                clipsFailed = true;
            }
        }

        private static (int Rate, short[] Samples)[] ReadPack(string path)
        {
            using (var reader = new BinaryReader(File.OpenRead(path)))
            {
                if (System.Text.Encoding.ASCII.GetString(reader.ReadBytes(8)) != "SPRSFX01")
                    throw new InvalidDataException("Invalid SpearImpacts.dat header.");
                int clipCount = reader.ReadInt32();
                if (clipCount < 2 || clipCount > 64) throw new InvalidDataException("Invalid spear bank size.");
                var result = new (int Rate, short[] Samples)[clipCount];
                for (int i = 0; i < result.Length; i++)
                {
                    int rate = reader.ReadInt32(), count = reader.ReadInt32(), bytes = reader.ReadInt32();
                    if (rate != 48000 || count < 2400 || count > 30000 || bytes != count * 2)
                        throw new InvalidDataException("Invalid spear impact clip dimensions at " + i);
                    byte[] pcm = reader.ReadBytes(bytes);
                    if (pcm.Length != bytes) throw new EndOfStreamException("Truncated spear impact clip " + i);
                    var decoded = new short[count];
                    Buffer.BlockCopy(pcm, 0, decoded, 0, bytes);
                    result[i] = (rate, decoded);
                }
                if (reader.BaseStream.Position != reader.BaseStream.Length)
                    throw new InvalidDataException("Trailing bytes in SpearImpacts.dat.");
                return result;
            }
        }

        private void ClearPending()
        {
            lock (pendingLock) { pending.Clear(); variants.Clear(); }
            lock (beatLock) lastBeat.Clear();
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            foreach (IDisposable subscription in subscriptions) subscription.Dispose();
            subscriptions.Clear();
            ClearPending();
            if (clips != null)
                foreach (AudioClip clip in clips) if (clip != null) UnityEngine.Object.Destroy(clip);
            clips = null;
        }

        private readonly struct Hit
        {
            internal readonly int UnitId, Variant;
            internal readonly uint Global;
            internal Hit(int unitId, uint global, int variant) { UnitId = unitId; Global = global; Variant = variant; }
        }
        private readonly struct Phase : IEquatable<Phase>
        {
            private readonly uint global;
            private readonly int clock, counter;
            internal Phase(uint global, int clock, int counter) { this.global = global; this.clock = clock; this.counter = counter; }
            public bool Equals(Phase other) => global == other.global && clock == other.clock && counter == other.counter;
        }
    }
}
