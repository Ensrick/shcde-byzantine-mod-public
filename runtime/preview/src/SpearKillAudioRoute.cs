using BepInEx;
using BepInEx.Logging;
using PolyHook2.Managed;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Threading;

namespace ByzantinePreview
{
    /// <summary>Changes only a positional sound ID inside an exact Hoplite's native melee call.</summary>
    internal sealed unsafe class SpearKillAudioRoute : IDisposable
    {
        internal const int SoundRva = 0x2960, SoundLength = 48;
        internal const string SoundHash = "704036f91d6edd6661276b74215efe831f90a8c822473f4894340d3adeb5cf81";
        private const string GameHash = "fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2";
        private static readonly List<SpearKillAudioRoute> FailedReleaseRoots = new List<SpearKillAudioRoute>();
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void SoundDelegate(IntPtr manager, int tileX, int tileY, int soundId);
        private readonly ManualLogSource log;
        private readonly HoplitePlacement hoplites;
        private readonly ThreadLocal<Stack<Contact>> contexts = new ThreadLocal<Stack<Contact>>(() => new Stack<Contact>());
        private readonly SpearKillMix mix = new SpearKillMix(Environment.TickCount);
        private readonly List<IDisposable> subscriptions = new List<IDisposable>();
        private X64ManagedFunctionDetour<SoundDelegate> hook;
        private SoundDelegate callback;
        private IntPtr soundManager, currentUnit;
        private int enabled, disposed, spearKills, nativeKills;

        internal SpearKillAudioRoute(ManualLogSource log, HoplitePlacement hoplites)
        { this.log = log; this.hoplites = hoplites; }

        internal void Install(IntPtr module, ReadOnlySpan<byte> image)
        {
            if (hoplites == null) return;
            if (Marshal.SizeOf(typeof(GameUnit)) != 0x490 ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_CurrentHealth)).ToInt32() != 0x3C4 ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_CurrentTilePositionX)).ToInt32() != 0xC0 ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_CurrentTilePositionY)).ToInt32() != 0xC2)
                throw new InvalidOperationException("Spear kill audio unit layout differs.");
            using (var sha = SHA256.Create())
            using (var stream = File.OpenRead(Path.Combine(Paths.GameRootPath,
                "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll")))
                if (Hex(sha.ComputeHash(stream)) != GameHash) throw new InvalidOperationException("Spear kill audio game build differs.");
            if (module == IntPtr.Zero || image.Length < 0x64C4490 + 8) throw new InvalidOperationException("Native sound image/globals missing.");
            byte[] expected = image.Slice(SoundRva, SoundLength).ToArray();
            using (var sha = SHA256.Create())
                if (Hex(sha.ComputeHash(expected)) != SoundHash) throw new InvalidOperationException("Native positional sound fingerprint differs.");
            byte[] live = new byte[16]; Marshal.Copy(IntPtr.Add(module, SoundRva), live, 0, live.Length);
            for (int i = 0; i < live.Length; i++)
                if (live[i] != expected[i]) throw new InvalidOperationException("Native positional sound already patched.");
            try
            {
                soundManager = IntPtr.Add(module, 0x64C4490);
                currentUnit = IntPtr.Add(module, 0x9302C4);
                callback = OnSound;
                hook = new X64ManagedFunctionDetour<SoundDelegate>(unchecked((ulong)module.ToInt64()) + SoundRva, callback, true);
                if (!hook.IsHooked() || hook.Trampoline == null) throw new InvalidOperationException("Spear kill audio hook failed.");
                subscriptions.Add(UnitR3EventHooks.OnUnitTakeMeleeDamage.Observable.Subscribe(OnMelee));
                Volatile.Write(ref enabled, 1);
                log.LogInfo("Hoplite kill audio armed: shuffled 2 spear / 1 native Pikeman cues; native death voices and ordinary troops retained.");
            }
            catch { Dispose(); throw; }
        }

        private void OnMelee(UnitTakeDamageByMeleeEventArgs args)
        {
            if (Volatile.Read(ref enabled) == 0) return;
            Stack<Contact> stack = contexts.Value;
            if (args.Phase == EventHookPhase.Post)
            {
                if (stack.Count > 0 && stack.Peek().Attacker == args.AttackingUnitId && stack.Peek().Victim == args.DamagedUnitId) stack.Pop();
                else stack.Clear();
                return;
            }
            if (args.Phase != EventHookPhase.Pre) return;
            if (stack.Count >= 16) stack.Clear();
            var context = new Contact { Attacker = args.AttackingUnitId, Victim = args.DamagedUnitId };
            try
            {
                if (!args.SkipOriginalFunction && !GameNetworkAPI.IsMultiplayerGame())
                {
                    hoplites.ReadIdentity(args.AttackingUnitId, out int global, out bool exact);
                    if (exact && GameUnitManagerAPI.Instance.TryGetUnitById(args.AttackingUnitId, out GameUnit* attacker) &&
                        GameUnitManagerAPI.Instance.TryGetUnitById(args.DamagedUnitId, out GameUnit* victim) &&
                        attacker != null && victim != null && victim->r_GlobalId != 0 && victim->r_CurrentHealth > 0)
                    {
                        context.Global = (uint)global; context.VictimGlobal = victim->r_GlobalId;
                        context.Clock = *(int*)((byte*)attacker + 0x3C);
                    }
                }
            }
            catch (Exception ex) { Disable(ex); }
            stack.Push(context); // Ordinary/nested calls mask an outer Hoplite context too.
        }

        private void OnSound(IntPtr manager, int tileX, int tileY, int soundId)
        {
            SoundDelegate original = hook?.Trampoline;
            if (original == null) return;
            int routed = soundId;
            try
            {
                Stack<Contact> stack = contexts.Value;
                if (Volatile.Read(ref enabled) != 0 && manager == soundManager && stack.Count > 0 &&
                    SpearKillMix.SpearEquivalent(soundId) != soundId)
                {
                    Contact context = stack.Peek();
                    if (context.Global != 0 && !context.Used && Marshal.ReadInt32(currentUnit) == context.Attacker &&
                        GameUnitManagerAPI.Instance.TryGetUnitById(context.Attacker, out GameUnit* attacker) &&
                        GameUnitManagerAPI.Instance.TryGetUnitById(context.Victim, out GameUnit* victim) &&
                        attacker != null && victim != null && attacker->r_GlobalId == context.Global &&
                        attacker->r_AliveState == AliveState.IsAlive && attacker->r_AIState == 106 &&
                        attacker->r_AttackingUnitId == context.Victim &&
                        victim->r_GlobalId == context.VictimGlobal && victim->r_CurrentHealth == 0 &&
                        *(int*)((byte*)attacker + 0x3C) == context.Clock &&
                        SpearKillMix.AcceptsCueTile(soundId, tileX, tileY,
                            victim->r_CurrentTilePositionX, victim->r_CurrentTilePositionY,
                            attacker->r_CurrentTilePositionX, attacker->r_CurrentTilePositionY))
                    {
                        hoplites.ReadIdentity(context.Attacker, out int global, out bool exact);
                        if (exact && (uint)global == context.Global && !GameNetworkAPI.IsMultiplayerGame())
                        {
                            context.Used = true;
                            routed = mix.Next(soundId);
                            if (routed == soundId) nativeKills++; else spearKills++;
                            int total = nativeKills + spearKills;
                            if (total <= 6 || total % 24 == 0)
                                log.LogInfo($"Hoplite kill audio: {soundId}->{routed}; spear={spearKills}, native={nativeKills}.");
                        }
                    }
                }
            }
            catch (Exception ex) { Disable(ex); }
            original(manager, tileX, tileY, routed); // Exactly one original audio call, no damage/state/RNG writes.
        }

        private void Disable(Exception ex)
        {
            if (Interlocked.Exchange(ref enabled, 0) != 0)
                log.LogWarning("Spear kill route disabled; forwarding stock audio: " + ex.Message);
        }
        private static string Hex(byte[] bytes) => BitConverter.ToString(bytes).Replace("-", "").ToLowerInvariant();
        public void Dispose()
        {
            if (Interlocked.Exchange(ref disposed, 1) != 0) return;
            Volatile.Write(ref enabled, 0);
            foreach (IDisposable subscription in subscriptions) subscription.Dispose();
            subscriptions.Clear();
            try { hook?.Dispose(); hook = null; callback = null; }
            catch (Exception ex)
            { log.LogWarning("Spear kill hook release failed: " + ex.Message); lock (FailedReleaseRoots) FailedReleaseRoots.Add(this); }
            // Keep contexts alive if a native forwarding callback remains rooted after detach failure.
        }
        private sealed class Contact
        { internal int Attacker, Victim, Clock; internal uint Global, VictimGlobal; internal bool Used; }
    }
}
