using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using SHCDESE.API;
using SHCDESE.GameGlobals;

namespace ByzantineSelfTest
{
    // A separately authorized S0 raw-cell diagnostic. It is not a world/coherence/placement API.
    internal static class S3StorageScalarProbe
    {
        internal const string CheckName = "S3 leased sequential raw cells (non-authoritative)";
        private static int attempted;

        internal static void Record(SelfTestRun run, S3PreparedIdentityAuthority authority, S3PlacementHelperPreparedOwner owner)
        {
            run.Ev.Expect(CheckName);
            if (!S3StorageSnapshotOperation.TryClaim(ref attempted))
                throw new InvalidOperationException("Only one storage snapshot attempt per owned process is permitted.");
            var boundary = new NativeBoundary(run, authority, owner);
            var result = S3StorageSnapshotOperation.Run(boundary);
            run.Ev.Json("type", "s3-storage-raw-cells", "scope", "seven sequential signedInt32 module cells only; non-authoritative",
                "snapshot_opt_in", run.Decision.S3StorageSnapshot, "prepare_only", run.Decision.S3PrepareOnly,
                "module", result.HeldModule.ToString("x"), "validated_receiver", result.Receiver.ToString("x"),
                "published_receiver", boundary.ObservedPublished.ToString("x"), "cached_receiver", boundary.ObservedCached.ToString("x"),
                "ordered_offsets_hex", "204e724;204e728;204e730;204e738;204e740;204e748;204e74c",
                "ordered_read_addresses_hex", result.ReadAddresses == null ? null : string.Join(";", Array.ConvertAll(result.ReadAddresses, x => x.ToString("x"))),
                "lease_flags", S3StorageSnapshotOperation.FromAddress,
                "lease_acquired", result.Acquired, "acquire_error", boundary.AcquireError,
                "read_attempts", result.ReadAttempts, "read_successes", result.ReadSuccesses,
                "HeightLimit", Cell(result, 0), "MinimumTerrainHeight", Cell(result, 1), "MinimumEffectiveHeight", Cell(result, 2),
                "MaxHeightDelta", Cell(result, 3), "AllowsFlag80", Cell(result, 4), "Mode", Cell(result, 5), "AllowsFlag40000000", Cell(result, 6),
                "release_attempted", result.ReleaseAttempted, "release_succeeded", result.Released, "release_error", boundary.ReleaseError,
                "error", result.Error, "release_failure", result.ReleaseError, "payload_discarded", result.Cells == null,
                "world_validity_claimed", false, "coherent_snapshot_claimed", false, "writer_exclusion_claimed", false,
                "placement_authority_claimed", false, "Original_calls", 0, "Enable_attempts", 0, "helper_calls", 0,
                "sampling_thread", Environment.CurrentManagedThreadId, "engine_lock_held", Monitor.IsEntered(run.EngineLock));
            if (result.Passed) run.Ev.Pass(CheckName, "Seven raw cells read once after complete validation under a balanced module reference; sequential observations only.");
            else run.Ev.Fail(CheckName, "Leased raw-cell probe refused or failed: " + result.Error + "; release=" + result.ReleaseError);
        }

        private static int? Cell(S3StorageSnapshotResult result, int index) => result.Cells == null ? (int?)null : result.Cells[index];

        private sealed class NativeBoundary : IS3StorageSnapshotBoundary
        {
            private const string NativeSha = "fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2";
            private const string SeSha = "5cb1c33be5463086505a17f5c48aaa357d733cfff7240e101c821f0e3c668498";
            private readonly SelfTestRun run;
            private readonly S3PreparedIdentityAuthority authority;
            private readonly S3PlacementHelperPreparedOwner owner;
            private readonly int dispatchThread;
            private readonly string native;
            private GameTileManagerAPI api;
            private ulong held;
            internal ulong ObservedPublished { get; private set; }
            internal ulong ObservedCached { get; private set; }
            internal int AcquireError { get; private set; }
            internal int ReleaseError { get; private set; }
            internal NativeBoundary(SelfTestRun run, S3PreparedIdentityAuthority authority, S3PlacementHelperPreparedOwner owner)
            {
                this.run = run; this.authority = authority; this.owner = owner;
                dispatchThread = Environment.CurrentManagedThreadId;
                native = Path.GetFullPath(Path.Combine(run.GameRoot, "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll"));
            }
            public bool IsAuthorized => IntPtr.Size == 8 && Environment.OSVersion.Platform == PlatformID.Win32NT &&
                run.Decision.Mode == GuardMode.Active && run.Decision.Scenario == "S0" && !run.Decision.GraphicsStartup &&
                run.Decision.S3StorageSnapshot && !run.Decision.S3PrepareOnly && run.EngineLock != null &&
                Monitor.IsEntered(run.EngineLock) && Environment.CurrentManagedThreadId == dispatchThread &&
                authority != null && authority.Module != IntPtr.Zero && authority.Owns(run) && owner != null && owner.IdentityNoCallsOrReads;

            public bool Acquire(uint flags, out ulong module)
            {
                if (flags != 4 || !IsAuthorized || authority.Module == IntPtr.Zero) throw new InvalidOperationException("Exact reference-counted FROM_ADDRESS lease required.");
                bool acquired = GetModuleHandleExW(flags, authority.Module, out IntPtr value);
                AcquireError = acquired ? 0 : Marshal.GetLastWin32Error();
                module = held = ToUInt(value);
                return acquired;
            }

            public S3StorageScalarPolicy.Plan ValidateAll(ulong heldModule)
            {
                RequireCurrent(heldModule);
                var path = new StringBuilder(1024);
                uint chars = GetModuleFileNameW(new IntPtr(unchecked((long)heldModule)), path, path.Capacity);
                if (chars == 0 || chars >= path.Capacity || !string.Equals(Path.GetFullPath(path.ToString()), native, StringComparison.OrdinalIgnoreCase) ||
                    Evidence.Sha256File(native) != NativeSha)
                    throw new InvalidOperationException("Leased module path or exact FBCB identity differs.");
                string se = Path.GetFullPath(Path.Combine(run.GameRoot, "BepInEx", "plugins", "000shcdese", "SHCDESE.dll"));
                if (!string.Equals(Path.GetFullPath(typeof(GameTileManagerAPI).Assembly.Location), se, StringComparison.OrdinalIgnoreCase) ||
                    Evidence.Sha256File(se) != SeSha || typeof(GameTileManagerAPI).Module.ModuleVersionId.ToString("N") != "aab7af1ddabf4f55a7a6dd67c8f06853")
                    throw new InvalidOperationException("Source-qualified public cached accessor differs.");
                uint imageSize = 0;
                using (var process = Process.GetCurrentProcess())
                    foreach (ProcessModule entry in process.Modules)
                        if (ToUInt(entry.BaseAddress) == heldModule && string.Equals(Path.GetFullPath(entry.FileName), native, StringComparison.OrdinalIgnoreCase))
                        { imageSize = checked((uint)entry.ModuleMemorySize); break; }
                var layout = ReadLayout(native);
                api = GameTileManagerAPI.Instance; // Possible qualified managed Lazy/cache initialization; no native field read.
                ulong published = ObservedPublished = GameGlobalsManager.Instance.GameTileManagerVA;
                ulong cached = ObservedCached = ToUInt(api.GetTileManager());
                if (heldModule > ulong.MaxValue - S3StorageScalarPolicy.ReceiverRva)
                    throw new InvalidOperationException("Static receiver address overflows.");
                ulong receiver = heldModule + S3StorageScalarPolicy.ReceiverRva;
                var mappings = new S3StorageScalarPolicy.Mapping[7];
                int size = Marshal.SizeOf(typeof(MemoryInfo));
                if (size != 48) throw new InvalidOperationException("Windows x64 memory descriptor differs.");
                for (int i = 0; i < mappings.Length; i++)
                {
                    ulong address = checked(receiver + S3PlacementStoragePolicy.Offsets[i]);
                    if (VirtualQuery(new IntPtr(unchecked((long)address)), out MemoryInfo info, (UIntPtr)(uint)size).ToUInt64() != (ulong)size)
                        throw new InvalidOperationException("Complete field mapping descriptor unavailable at index " + i);
                    mappings[i] = new S3StorageScalarPolicy.Mapping(ToUInt(info.BaseAddress), info.RegionSize.ToUInt64(), ToUInt(info.AllocationBase), info.State, info.Protect, info.Type);
                }
                RequireCurrent(heldModule);
                return S3StorageScalarPolicy.Validate(heldModule, imageSize, published, cached, layout, mappings);
            }

            public int ReadInt32(ulong address) => Marshal.ReadInt32(new IntPtr(unchecked((long)address)));
            public bool ValidateAfter(ulong heldModule)
            {
                RequireCurrent(heldModule);
                ulong expected = checked(heldModule + S3StorageScalarPolicy.ReceiverRva);
                return Evidence.Sha256File(native) == NativeSha && GameGlobalsManager.Instance.GameTileManagerVA == expected &&
                    api != null && ToUInt(api.GetTileManager()) == expected;
            }
            public bool Release(ulong heldModule)
            {
                bool released = FreeLibrary(new IntPtr(unchecked((long)heldModule)));
                ReleaseError = released ? 0 : Marshal.GetLastWin32Error();
                held = 0;
                return released;
            }
            private void RequireCurrent(ulong module)
            {
                if (!IsAuthorized || held == 0 || module != held || module != ToUInt(authority.Module) || !authority.IsCurrent())
                    throw new InvalidOperationException("Leased module/prepared/cohort/dispatch boundary changed.");
                owner.RequireIdentityStillPrepared();
            }
            private static S3PlacementStoragePolicy.Layout ReadLayout(string file)
            {
                using (var stream = File.OpenRead(file))
                {
                    byte[] header = new byte[(int)Math.Min(stream.Length, S3PlacementStoragePolicy.MaximumHeaderBytes)];
                    int done = 0, read;
                    while (done < header.Length && (read = stream.Read(header, done, header.Length - done)) != 0) done += read;
                    if (done != header.Length) throw new EndOfStreamException("Pinned PE header truncated.");
                    return S3PlacementStoragePolicy.Parse(header, stream.Length);
                }
            }
        }

        private static ulong ToUInt(IntPtr value) => unchecked((ulong)value.ToInt64());
        [StructLayout(LayoutKind.Sequential)]
        private struct MemoryInfo
        {
            internal IntPtr BaseAddress, AllocationBase;
            internal uint AllocationProtect;
            internal UIntPtr RegionSize;
            internal uint State, Protect, Type;
        }
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, ExactSpelling = true, SetLastError = true)]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool GetModuleHandleExW(uint flags, IntPtr address, out IntPtr module);
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, ExactSpelling = true, SetLastError = true)]
        private static extern uint GetModuleFileNameW(IntPtr module, StringBuilder fileName, int size);
        [DllImport("kernel32.dll", SetLastError = true)]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool FreeLibrary(IntPtr module);
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern UIntPtr VirtualQuery(IntPtr address, out MemoryInfo info, UIntPtr length);
    }
}
