using BepInEx.Logging;
using RedBird.Abstractions.Hooks;
using RedBird.Abstractions.Hooks.Transaction;
using RedBird.Backends.NativeX64;
using RedBird.Core.Memory;
using RedBird.X64.Hooks.Transaction;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;

namespace ByzantineStats
{
    // Roster-owned companion to its unchanged delay writer. This changes only
    // the input used by the native Skirmisher's own run/walk selection.
    internal sealed unsafe class VanguardMovementRuntime : IDisposable
    {
        internal const int UpdateRva = 0x178350, UpdateBytes = 0x2236;
        private const string BodySha256 = "444e03d05172fee00bceb2d5a6e857604b09aece689eaa69e5dbef33c4a32e33";
        private static readonly byte[] Entry = { 0x48, 0x89, 0x5c, 0x24, 0x18, 0x55, 0x56, 0x57,
            0x41, 0x54, 0x41, 0x55, 0x41, 0x56, 0x41, 0x57, 0x48, 0x83, 0xec, 0x50, 0x4c, 0x63, 0x05, 0x59 };
        private readonly object gate;
        private readonly ManualLogSource log;
        private readonly string evidenceIdentity;
        private readonly VanguardMovementController controller;
        private readonly VanguardNativeUpdate callback;
        private readonly DetourHandle<VanguardNativeUpdate> update = new DetourHandle<VanguardNativeUpdate>();
        private ScanRegion region;
        private HookTransaction hooks;
        private VanguardNativeUpdate original;
        private IDetour<VanguardNativeUpdate> ownedHook;
        private IntPtr moduleBase;
        private bool ready, disposed;

        internal VanguardMovementRuntime(ManualLogSource log, Func<int, string> resolveExact,
            Func<bool> canMutate)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            if (canMutate == null) throw new ArgumentNullException(nameof(canMutate));
            Assembly owner = typeof(VanguardMovementRuntime).Assembly;
            using (var sha = SHA256.Create())
            using (var stream = File.OpenRead(owner.Location))
                evidenceIdentity = " plugin=ByzantineRosterBalance ver=" + owner.GetName().Version +
                    " sha256=" + BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
            gate = typeof(global::EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)
                ?.GetValue(null) ?? throw new MissingFieldException("EngineInterface.threadLock");
            controller = new VanguardMovementController(gate, new NativeAccess(), resolveExact,
                () => ready && canMutate(), Note);
            callback = OnUpdate;
        }

        // The owner retains this managed object before calling Install, so a
        // failed native release cannot discard its callback/trampoline roots.
        internal void Install(IntPtr module, ReadOnlySpan<byte> image, string nativePath)
        {
            lock (gate)
            {
                if (disposed || hooks != null) throw new InvalidOperationException("Vanguard movement was already installed or disposed.");
                if (module == IntPtr.Zero || image.Length < UpdateRva + UpdateBytes)
                    throw new InvalidOperationException("Vanguard movement native image is unavailable.");
                // StartBalance already pinned this full native disk file. Check
                // this exact function on disk, not the live interior: SE owns
                // six range hooks within it, which must remain undisturbed.
                RequireDiskBody(nativePath);
                VanguardMovementController.RequireLayout();
                if (Marshal.ReadIntPtr(IntPtr.Add(module, 0x321CB0 + 82 * IntPtr.Size)) != IntPtr.Add(module, UpdateRva))
                    throw new InvalidOperationException("Skirmisher update table entry changed.");
                byte[] live = new byte[Entry.Length];
                Marshal.Copy(IntPtr.Add(module, UpdateRva), live, 0, live.Length);
                for (int i = 0; i < Entry.Length; i++)
                    if (live[i] != Entry[i]) throw new InvalidOperationException("Skirmisher entry already patched or changed.");
                moduleBase = module;
                region = ScanRegion.FromModule(module, "CrusaderDE.dll (Vanguard movement)");
                hooks = new HookTransaction(region, null, new HookTransactionOptions {
                    FailureMode = TransactionFailureMode.RollbackAndThrow,
                    Backend = new NativeDetourBackend(new NativeDetourOptions { SuspendThreadsDuringPatch = false }),
                    InstallOnCommit = false, OwnsHooks = true });
                hooks.AddDetour(update, HookTarget.FromRva(UpdateRva), callback);
                // Publish/cache Original before an enabled entry can call us.
                if (!hooks.Commit().IsCompleteSuccess)
                    throw new InvalidOperationException("Vanguard movement hook preparation failed.");
                ownedHook = update.Require();
                original = update.Original;
                if (original == null) throw new InvalidOperationException("Vanguard movement original delegate is unavailable.");
                ownedHook.Enable();
                if (!ownedHook.IsInstalled) throw new InvalidOperationException("Vanguard movement hook did not enable.");
                ready = true;
                Note("kind=registry phase=install writer=VanguardMovementRuntime" +
                    " key=byzantine:vanguard hook=SkirmisherUpdate:0x178350 states=2,101,123 paths=2,4" +
                    " fields=byte:0x408 composition=RosterDelayThenNativeWalkSelection" +
                    " rule=currentBaseDelay>=liveCrossbowmanDelay samples=4units*30calls" +
                    " restore=same-slot-pointer-global-owner-carrier-alive-finally" +
                    " faster_edits=native shared_defaults=unchanged");
            }
        }

        private long OnUpdate() => controller.Update(original);

        private void Note(string message) => log.LogInfo("BZSTAT schema=1 " + message + evidenceIdentity +
            " tick=unknown utc=" + DateTime.UtcNow.ToString("O"));

        public void Dispose()
        {
            lock (gate)
            {
                if (disposed) return;
                controller.Dispose(); // rejects an in-flight callback before clearing readiness
                ready = false;
                if (ownedHook != null)
                {
                    // Disable is harmless for a prepared, never-enabled hook.
                    // It can also return still-installed on a SafeUnhook mismatch.
                    // Verify both state and original entry before any buffer release.
                    // A prior pass can have disposed the hook successfully but
                    // failed later while releasing its region. Do not Disable a
                    // disposed object on retry; still verify the live entry.
                    if (ownedHook.State != HookState.Disposed) ownedHook.Disable();
                    if (ownedHook.IsInstalled || !EntryRestored())
                        throw new InvalidOperationException("Vanguard native entry removal unverified; callback and native owners retained.");
                }
                // With InstallOnCommit=false, failed unpublished preparation has
                // never enabled an entry. Otherwise the explicit check above proved
                // removal. Transaction.Dispose alone does not prove either fact.
                hooks?.Dispose();
                if (ownedHook != null && ownedHook.State != HookState.Disposed)
                    throw new InvalidOperationException("Vanguard hook disposal incomplete; native owners retained.");
                region?.Dispose();
                disposed = true;
            }
        }

        private bool EntryRestored()
        {
            byte[] live = new byte[Entry.Length];
            Marshal.Copy(IntPtr.Add(moduleBase, UpdateRva), live, 0, live.Length);
            for (int i = 0; i < Entry.Length; i++) if (live[i] != Entry[i]) return false;
            return true;
        }

        private static void RequireDiskBody(string path)
        {
            using (var stream = File.OpenRead(path))
            using (var reader = new BinaryReader(stream))
            {
                if (reader.ReadUInt16() != 0x5A4D) throw new InvalidDataException("Native DOS header changed.");
                stream.Position = 0x3C;
                int pe = reader.ReadInt32();
                if (pe < 0 || pe > stream.Length - 24) throw new InvalidDataException("Native PE header is invalid.");
                stream.Position = pe;
                if (reader.ReadUInt32() != 0x4550) throw new InvalidDataException("Native PE signature changed.");
                stream.Position = pe + 6;
                int sections = reader.ReadUInt16();
                stream.Position = pe + 20;
                int optionalSize = reader.ReadUInt16();
                if (sections < 1 || sections > 64) throw new InvalidDataException("Native section count is invalid.");
                long table = pe + 24L + optionalSize;
                for (int i = 0; i < sections; i++)
                {
                    stream.Position = table + i * 40 + 12;
                    uint rva = reader.ReadUInt32(), bytes = reader.ReadUInt32(), offset = reader.ReadUInt32();
                    if (rva > UpdateRva || (long)UpdateRva + UpdateBytes > (long)rva + bytes) continue;
                    stream.Position = (long)offset + UpdateRva - rva;
                    byte[] body = reader.ReadBytes(UpdateBytes);
                    using (var sha = SHA256.Create())
                        if (body.Length == UpdateBytes && BitConverter.ToString(sha.ComputeHash(body)).Replace("-", "").ToLowerInvariant() == BodySha256)
                            return;
                    throw new InvalidDataException("Native Skirmisher body changed.");
                }
                throw new InvalidDataException("Native Skirmisher body is not file backed.");
            }
        }

        private sealed class NativeAccess : VanguardMovementAccess
        {
            internal override int CurrentSlot() => GameUnitManagerAPI.Instance.GetCurrentContextUnitId();
            internal override bool Multiplayer() => GameNetworkAPI.IsMultiplayerGame();
            internal override int CrossbowmanDelay() => GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_XBOWMAN);
            internal override bool TryGetUnit(int slot, out GameUnit* unit) => GameUnitManagerAPI.Instance.TryGetUnitById(slot, out unit);
        }
    }
}
