using BepInEx.Logging;
using RedBird.Abstractions.Hooks;
using RedBird.Abstractions.Hooks.Transaction;
using RedBird.Backends.NativeX64;
using RedBird.Core.Memory;
using RedBird.X64.Assembly;
using RedBird.X64.Hooks;
using RedBird.X64.Hooks.Context;
using RedBird.X64.Hooks.Transaction;
using SHCDESE.API;
using SHCDESE.Interop;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using UnityEngine;

namespace ByzantineCombatAudio
{
    /// <summary>Filters only native nonfatal projectile pain; damage and death branches remain native.</summary>
    internal sealed unsafe class RangedHurtRoute : IDisposable
    {
        internal const int FunctionRva = 0x192750, SiteRva = 0x19376C, UnitManagerRva = 0x67E8400;
        internal const string FunctionHash = "45a21b72ab8ac042a187a618040bf13b24badc488eb9aeec503ec2ccc55dee57";
        internal const string SiteHash = "d0ba288e8c4959aaec2b0b0b3f1f63867e2cb592ef989da0f456ec03ed523cdd";
        private readonly ManualLogSource log;
        private readonly int percent;
        private readonly HurtSoundChance chance = new HurtSoundChance();
        private readonly HookHandle<X64InlineHook> handle = new HookHandle<X64InlineHook>();
        private ContextHookDelegate callback;
        private ScanRegion region;
        private HookTransaction transaction;
        private ulong manager;
        private int checkedCues, keptCues, suppressedCues;
        private bool failed, disposed;
        private static readonly List<RangedHurtRoute> FailedReleaseRoots = new List<RangedHurtRoute>();
        internal RangedHurtRoute(ManualLogSource log, int percent)
        { this.log = log; if (percent < 0 || percent > 100) throw new ArgumentOutOfRangeException(nameof(percent)); this.percent = percent; }

        internal void Install(IntPtr module, ReadOnlySpan<byte> image)
        {
            if (Application.isBatchMode || percent == 100) return;
            string file = Path.Combine(BepInEx.Paths.GameRootPath, "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll");
            using (var sha = SHA256.Create()) using (var stream = File.OpenRead(file))
                if (Hex(sha.ComputeHash(stream)) != MeleeHurtRoute.GameHash) throw new InvalidOperationException("Unsupported native ranged audio build.");
            if (module == IntPtr.Zero || image.Length < SiteRva + 39) throw new InvalidOperationException("Ranged audio image unavailable.");
            using (var sha = SHA256.Create())
                if (Hex(sha.ComputeHash(image.Slice(FunctionRva, 256).ToArray())) != FunctionHash ||
                    Hex(sha.ComputeHash(image.Slice(SiteRva, 39).ToArray())) != SiteHash)
                    throw new InvalidOperationException("Ranged pain function/site fingerprint differs.");
            byte[] live = new byte[39]; Marshal.Copy(IntPtr.Add(module, SiteRva), live, 0, live.Length);
            if (!live.SequenceEqual(image.Slice(SiteRva, 39).ToArray())) throw new InvalidOperationException("Ranged pain site is already patched.");
            if (Marshal.SizeOf(typeof(GameUnit)) != 0x490 ||
                Marshal.OffsetOf(typeof(GameUnitManager), nameof(GameUnitManager.GameUnitArray)).ToInt32() != 0x65C ||
                Marshal.OffsetOf(typeof(GameUnit), nameof(GameUnit.r_CurrentHealth)).ToInt32() != 0x3C4)
                throw new InvalidOperationException("Ranged pain unit layout differs.");
            manager = unchecked((ulong)module.ToInt64()) + UnitManagerRva;
            callback = OnPain;
            region = ScanRegion.FromModule(module, "CrusaderDE.dll (ranged pain audio)");
            transaction = new HookTransaction(region, null, new HookTransactionOptions {
                FailureMode = TransactionFailureMode.RollbackAndThrow,
                Backend = new NativeDetourBackend(new NativeDetourOptions { SuspendThreadsDuringPatch = false }), OwnsHooks = true });
            try
            {
                transaction.AddContextHook(handle, HookTarget.FromRva(SiteRva), callback, new ContextHookOptions {
                    Registers = X64SmartCPUContextRegs.Volatile | X64SmartCPUContextRegs.RBP | X64SmartCPUContextRegs.RSI,
                    ErrorMode = CallbackErrorMode.LogAndContinue });
                var result = transaction.Commit();
                if (!result.IsCompleteSuccess || !handle.IsInstalled || handle.ResolvedAddress != unchecked((ulong)module.ToInt64()) + SiteRva)
                    throw new InvalidOperationException("Ranged pain hook did not install: " + result);
                log.LogInfo("Ranged nonfatal hurt filter active: " + percent + "% vocal playback; arrows, bolts, sling stones and other projectiles. Damage, death and shield/wood impacts retained.");
            }
            catch { Dispose(); throw; }
        }

        private void OnPain(NativePointer<X64SmartCPUContext> context)
        {
            try
            {
                var r = context.Pointer;
                if (failed || disposed || r == null || GameNetworkAPI.IsMultiplayerGame() || (r->RBP & 255) != 0 ||
                    r->R9 != manager || r->RSI % 0x490 != 0) return;
                ulong id = r->RSI / 0x490;
                if (id < GameUnitManager.FirstLiveUnitId || id > GameUnitManager.LastLiveUnitId ||
                    !GameUnitManagerAPI.Instance.TryGetUnitById((int)id, out GameUnit* unit) ||
                    (ulong)unit != manager + r->RSI + 0x65C || unit->r_GlobalId == 0 ||
                    !RangedHurtPolicy.IsVocal((short)unit->r_UnitChimp, unit->r_CurrentHealth,
                        *((byte*)unit + 0x328), *(short*)((byte*)unit + 0x3B0))) return;
                bool keep = chance.Keep(percent);
                checkedCues++;
                if (keep) keptCues++;
                else
                {
                    suppressedCues++;
                    // Native BPL already means "skip this nonfatal contact cue" here.
                    // Only its low byte changes; the function restores RBP on return.
                    r->RBP = (r->RBP & ~255UL) | 1UL;
                }
                if (checkedCues <= 8 || checkedCues % 256 == 0)
                    log.LogInfo("Ranged hurt decisions: checked=" + checkedCues + "; kept=" + keptCues +
                        "; suppressed=" + suppressedCues + "; rate=" + percent + "%; victim=" + id + "; health=" + unit->r_CurrentHealth);
            }
            catch (Exception ex)
            { failed = true; log.LogWarning("Ranged pain filter disabled; native audio retained: " + ex.Message); }
        }
        private static string Hex(byte[] raw) => BitConverter.ToString(raw).Replace("-", "").ToLowerInvariant();
        public void Dispose()
        {
            if (disposed) return; disposed = true;
            try { transaction?.Dispose(); region?.Dispose(); }
            catch (Exception ex)
            {
                log.LogWarning("Ranged audio hook detach failed; disabled callback kept alive: " + ex.Message);
                lock (FailedReleaseRoots) FailedReleaseRoots.Add(this);
            }
        }
    }
}
