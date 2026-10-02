using BepInEx;
using BepInEx.Logging;
using PolyHook2.Managed;
using SHCDESE.Interop;
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Threading;

namespace ByzantineCombatAudio
{
    internal sealed unsafe class MeleeHurtRoute : IDisposable
    {
        internal const int SoundRva = 0x196D30;
        internal const int SoundLength = 0x24D;
        internal const string SoundHash = "c1995ae6b23909a308413dea4967fd82d76d032d9e9bfa2825aed13d1bf64df2";
        internal const string GameHash = "fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2";
        private const int UnitArrayOffset = 0x65C;
        private const int UnitSize = 0x490;
        private static readonly List<MeleeHurtRoute> FailedReleaseRoots = new List<MeleeHurtRoute>();

        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void TargetHitSoundDelegate(IntPtr manager, int targetIndex);

        private readonly ManualLogSource log;
        private readonly int percent;
        private readonly HurtSoundChance chance = new HurtSoundChance();
        private X64ManagedFunctionDetour<TargetHitSoundDelegate> hook;
        private TargetHitSoundDelegate callback;
        private int enabled, disposed;

        internal MeleeHurtRoute(ManualLogSource log, int percent)
        {
            if (percent < 0 || percent > 100) throw new ArgumentOutOfRangeException(nameof(percent));
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.percent = percent;
        }

        internal void Install(IntPtr module, ReadOnlySpan<byte> image)
        {
            if (hook != null || Volatile.Read(ref disposed) != 0)
                throw new InvalidOperationException("Melee hurt route already installed or disposed.");
            if (Marshal.SizeOf(typeof(GameUnit)) != UnitSize ||
                Marshal.OffsetOf(typeof(GameUnitManager), nameof(GameUnitManager.GameUnitArray)).ToInt32() != UnitArrayOffset ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_UnitChimp)).ToInt32() != 0x8A ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_CurrentHealthPercentage)).ToInt32() != 0x2D0)
                throw new InvalidOperationException("Unit layout differs from the audited melee audio layout.");
            string path = Path.Combine(Paths.GameRootPath,
                "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll");
            using (var sha = SHA256.Create())
            using (var stream = File.OpenRead(path))
                if (Hex(sha.ComputeHash(stream)) != GameHash)
                    throw new InvalidOperationException("Game DLL differs from the audited audio build.");
            if (module == IntPtr.Zero || image.Length < SoundRva + SoundLength)
                throw new InvalidOperationException("Native audio image unavailable.");
            byte[] expected = image.Slice(SoundRva, SoundLength).ToArray();
            using (var sha = SHA256.Create())
                if (Hex(sha.ComputeHash(expected)) != SoundHash)
                    throw new InvalidOperationException("Melee sound function fingerprint differs.");
            byte[] live = new byte[32];
            Marshal.Copy(IntPtr.Add(module, SoundRva), live, 0, live.Length);
            for (int i = 0; i < live.Length; i++)
                if (live[i] != expected[i])
                    throw new InvalidOperationException("Melee sound entry already patched by another mod.");
            try
            {
                callback = OnTargetHitSound;
                hook = new X64ManagedFunctionDetour<TargetHitSoundDelegate>(
                    unchecked((ulong)module.ToInt64()) + SoundRva, callback, true);
                if (!hook.IsHooked() || hook.Trampoline == null)
                    throw new InvalidOperationException("Melee sound hook did not activate.");
                Volatile.Write(ref enabled, 1);
                log.LogInfo("Melee hurt filter active: " + percent +
                    "% vocal playback across units. Death/damage route and wood/weapon impacts unchanged.");
            }
            catch { Dispose(); throw; }
        }

        private void OnTargetHitSound(IntPtr manager, int targetIndex)
        {
            TargetHitSoundDelegate original = hook?.Trampoline;
            if (original == null) return;
            bool suppress = false;
            try
            {
                if (Volatile.Read(ref enabled) != 0 && manager != IntPtr.Zero &&
                    targetIndex > 0 && targetIndex < GameUnitManager.NativeUnitSlotCount)
                {
                    byte* unit = (byte*)manager.ToPointer() + UnitArrayOffset + targetIndex * UnitSize;
                    suppress = HurtSoundPolicy.IsVocal(*(short*)(unit + 0x8A), *(short*)(unit + 0x2D0),
                        *(unit + 0x328), *(short*)(unit + 0x3B0)) && !chance.Keep(percent);
                }
            }
            catch (Exception ex)
            {
                if (Interlocked.Exchange(ref enabled, 0) != 0)
                    log.LogWarning("Melee hurt filter disabled after callback fault; forwarding native audio: " + ex.Message);
            }
            // No writes to unit state and no interception of the separate fatal path.
            if (!suppress) original(manager, targetIndex);
        }

        private static string Hex(byte[] bytes) => BitConverter.ToString(bytes).Replace("-", "").ToLowerInvariant();

        public void Dispose()
        {
            if (Interlocked.Exchange(ref disposed, 1) != 0) return;
            Volatile.Write(ref enabled, 0);
            bool released = hook == null;
            try { hook?.Dispose(); released = true; }
            catch (Exception ex) { log.LogWarning("Melee sound hook release failed: " + ex.Message); }
            if (released) { hook = null; callback = null; }
            else lock (FailedReleaseRoots) FailedReleaseRoots.Add(this);
        }
    }
}
