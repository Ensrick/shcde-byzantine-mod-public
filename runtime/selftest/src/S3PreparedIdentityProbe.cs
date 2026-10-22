using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using BepInEx.Bootstrap;
using SHCDESE.API.LowLevel;

namespace ByzantineSelfTest
{
    // Concrete identity-only admission. A run token alone is deliberately insufficient.
    // This pins a committed runner input/cohort and unchanged code, not a live world or receiver.
    internal sealed class S3PreparedIdentityAuthority
    {
        private const string NativeSha = "fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2";
        private readonly SelfTestRun run;
        private readonly Dictionary<string, string> cohort;
        private readonly string nativePath, harnessPath;
        private readonly IntPtr module;
        internal readonly ulong Target;
        internal readonly byte[] Expected, Before;

        private S3PreparedIdentityAuthority(SelfTestRun run, Dictionary<string, string> cohort, IntPtr module,
            string nativePath, string harnessPath, byte[] expected)
        {
            this.run = run; this.cohort = cohort; this.module = module;
            this.nativePath = nativePath; this.harnessPath = harnessPath;
            Target = checked(unchecked((ulong)module.ToInt64()) + S3PlacementHelperPreparedOwner.EntryRva);
            Expected = expected;
            Before = S3PreparedIdentityProbe.ReadExecutable(Target, S3PreparedIdentityPolicy.TargetWindow);
            if (!S3PreparedIdentityPolicy.TargetWindowUnchanged(Expected, Before, Before, 1) || !IsCurrent())
                throw new InvalidOperationException("Prepare-only cohort/module/code preimage is unqualified.");
        }

        internal static S3PreparedIdentityAuthority Open(SelfTestRun run)
        {
            if (run == null || run.EngineLock == null || !Monitor.IsEntered(run.EngineLock) ||
                run.Decision.Mode != GuardMode.Active || !run.Decision.S3PreparedProbe ||
                run.Decision.Scenario != "S0" || run.Decision.GraphicsStartup)
                throw new InvalidOperationException("Exact batch S0 prepare-only boundary required.");
            string input = Path.Combine(run.Decision.RunDir, "s3-prepare-cohort.txt");
            var info = new FileInfo(input);
            if (!info.Exists || info.Length < 1 || info.Length > 512 * 640 || (info.Attributes & FileAttributes.ReparsePoint) != 0)
                throw new InvalidOperationException("Committed cohort run input is missing or outside its bound.");
            byte[] bytes = File.ReadAllBytes(input);
            if (!S3PreparedIdentityPolicy.CohortDigestMatches(bytes, run.Decision.S3PrepareCohortSha))
                throw new InvalidOperationException("Runner-bound cohort digest differs.");
            var cohort = S3PreparedIdentityPolicy.ParseCohort(new System.Text.UTF8Encoding(false, true).GetString(bytes),
                S3PreparedIdentityPolicy.ExpectedCohortFiles);
            string native = Path.Combine(run.GameRoot, "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll");
            if (Evidence.Sha256File(native) != NativeSha) throw new InvalidOperationException("Native image is outside the audited contract.");
            string harness = Path.GetFullPath(Path.Combine(run.GameRoot, "BepInEx", "plugins", "ByzantineSelfTest", "ByzantineSelfTest.dll"));
            if (!string.Equals(Path.GetFullPath(typeof(SelfTestRun).Assembly.Location), harness, StringComparison.OrdinalIgnoreCase) ||
                Evidence.Sha256File(harness) != run.Ev.Sha256)
                throw new InvalidOperationException("Loaded temporary harness differs from runner-qualified bytes.");
            IntPtr module = IntPtr.Zero;
            CrusaderLibrary.OnLibraryLoadedDelegate capture = c => module = c.ModuleHandle;
            try { CrusaderLibrary.Instance.LibraryLoaded += capture; }
            finally { CrusaderLibrary.Instance.LibraryLoaded -= capture; }
            if (module == IntPtr.Zero) throw new InvalidOperationException("LibraryLoaded module is unavailable.");
            return new S3PreparedIdentityAuthority(run, cohort, module, native, harness,
                ReadFileWindow(native, S3PlacementHelperPreparedOwner.EntryRva, S3PreparedIdentityPolicy.TargetWindow));
        }

        internal bool Owns(SelfTestRun candidate) => ReferenceEquals(run, candidate);
        internal IntPtr Module => module; // Read-only module identity for the descriptor-only storage probe.

        internal bool IsCurrent()
        {
            if (!Monitor.IsEntered(run.EngineLock) || !run.Decision.S3PreparedProbe ||
                Evidence.Sha256File(nativePath) != NativeSha || Evidence.Sha256File(harnessPath) != run.Ev.Sha256) return false;
            IntPtr current = IntPtr.Zero;
            CrusaderLibrary.OnLibraryLoadedDelegate capture = c => current = c.ModuleHandle;
            try { CrusaderLibrary.Instance.LibraryLoaded += capture; }
            finally { CrusaderLibrary.Instance.LibraryLoaded -= capture; }
            if (current != module) return false;
            bool moduleFound = false;
            using (var process = Process.GetCurrentProcess())
                foreach (ProcessModule loaded in process.Modules)
                    if (loaded.BaseAddress == module)
                    {
                        moduleFound = string.Equals(Path.GetFullPath(loaded.FileName), Path.GetFullPath(nativePath), StringComparison.OrdinalIgnoreCase) &&
                            loaded.ModuleMemorySize > S3PlacementHelperPreparedOwner.EntryRva + S3PreparedIdentityPolicy.TargetWindow;
                        break;
                    }
            if (!moduleFound) return false;
            string root = Path.GetFullPath(run.GameRoot).TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar;
            string plugins = Path.Combine(root, "BepInEx", "plugins");
            var observed = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (string file in Directory.EnumerateFiles(plugins, "*.dll", SearchOption.AllDirectories))
            {
                if (observed.Count > S3PreparedIdentityPolicy.ExpectedCohortFiles) return false;
                string full = Path.GetFullPath(file);
                if (string.Equals(full, harnessPath, StringComparison.OrdinalIgnoreCase)) continue;
                if (!full.StartsWith(root, StringComparison.OrdinalIgnoreCase) ||
                    (File.GetAttributes(full) & FileAttributes.ReparsePoint) != 0) return false;
                string relative = full.Substring(root.Length).Replace('\\', '/');
                if (!cohort.TryGetValue(relative, out string expected) || Evidence.Sha256File(full) != expected || !observed.Add(relative)) return false;
            }
            if (observed.Count != cohort.Count) return false;
            foreach (var plugin in Chainloader.PluginInfos.Values)
            {
                if (ReferenceEquals(plugin.Instance, null) || string.IsNullOrEmpty(plugin.Location)) return false;
                string full = Path.GetFullPath(plugin.Location);
                if (string.Equals(full, harnessPath, StringComparison.OrdinalIgnoreCase)) continue;
                if (!full.StartsWith(root, StringComparison.OrdinalIgnoreCase) ||
                    !cohort.ContainsKey(full.Substring(root.Length).Replace('\\', '/'))) return false;
            }
            return S3PreparedIdentityPolicy.TargetWindowUnchanged(Expected, Before,
                S3PreparedIdentityProbe.ReadExecutable(Target, S3PreparedIdentityPolicy.TargetWindow), 1);
        }

        // Read only the pinned PE's bounded section table and target code; never map or invoke it.
        private static byte[] ReadFileWindow(string path, int rva, int length)
        {
            using (var stream = File.OpenRead(path))
            using (var reader = new BinaryReader(stream))
            {
                if (stream.Length < 64 || reader.ReadUInt16() != 0x5a4d) throw new InvalidDataException("PE DOS header differs.");
                stream.Position = 0x3c; int pe = reader.ReadInt32();
                if (pe < 64 || pe > stream.Length - 24) throw new InvalidDataException("PE header offset differs.");
                stream.Position = pe;
                if (reader.ReadUInt32() != 0x4550 || reader.ReadUInt16() != 0x8664) throw new InvalidDataException("PE x64 header differs.");
                int sections = reader.ReadUInt16(); stream.Position = pe + 20;
                int optional = reader.ReadUInt16();
                if (sections < 1 || sections > 64 || optional < 112 || optional > 1024 || pe + 24L + optional + sections * 40L > stream.Length)
                    throw new InvalidDataException("PE section bound differs.");
                stream.Position = pe + 24;
                if (reader.ReadUInt16() != 0x20b) throw new InvalidDataException("PE32+ required.");
                for (int i = 0; i < sections; i++)
                {
                    stream.Position = pe + 24L + optional + i * 40L + 8;
                    uint virtualSize = reader.ReadUInt32(), address = reader.ReadUInt32(), rawSize = reader.ReadUInt32(), raw = reader.ReadUInt32();
                    if ((ulong)rva < address || (ulong)rva + (uint)length > (ulong)address + Math.Min(virtualSize, rawSize)) continue;
                    long offset = checked((long)raw + rva - address);
                    if (offset < 0 || offset > stream.Length - length) throw new InvalidDataException("PE raw window differs.");
                    stream.Position = offset; byte[] bytes = reader.ReadBytes(length);
                    if (bytes.Length != length) throw new EndOfStreamException();
                    return bytes;
                }
                throw new InvalidDataException("Target RVA lacks a file-backed code window.");
            }
        }
    }

    internal static class S3PreparedIdentityProbe
    {
        internal const string CheckName = "S3 helper prepared identity only (no calls or Enable)";

        internal static void Run(SelfTestRun run)
        {
            if (run.EngineLock == null) { run.Ev.Fail(CheckName, "EngineLock is unavailable"); return; }
            lock (run.EngineLock)
            {
                try
                {
                    var authority = S3PreparedIdentityAuthority.Open(run);
                    var owner = S3PlacementHelperPreparedOwner.PrepareIdentityOnly(run, authority);
                    owner.QualifyIdentityOnlyDelegateFactory();
                    int displaced = owner.PreparedDisplacedByteCount;
                    if (!S3PreparedIdentityPolicy.PointersConsistent(ToUInt(owner.PreparedCallbackPointer), ToUInt(owner.PreparedCallbackEntry),
                        ToUInt(owner.PreparedOriginalEntry), ToUInt(owner.PreparedTrampoline), owner.PreparedTrampolineSize, displaced, owner.PreparedChainDepth))
                        throw new InvalidOperationException("Prepared public pointer/size/chain values differ.");
                    byte[] after = ReadExecutable(authority.Target, S3PreparedIdentityPolicy.TargetWindow);
                    byte[] trampoline = ReadExecutable(ToUInt(owner.PreparedTrampoline), owner.PreparedTrampolineSize);
                    RequireExecutableMapping(ToUInt(owner.PreparedCallbackEntry), 1); // Mapping only, no callback code read.
                    if (!S3PreparedIdentityPolicy.TargetWindowUnchanged(authority.Expected, authority.Before, after, displaced) ||
                        !authority.IsCurrent() || !owner.IdentityNoCallsOrReads || !owner.OriginalFactoryDelegateIdentityQualified)
                        throw new InvalidOperationException("Prepared state/preimage/no-call qualification changed.");
                    owner.RequireIdentityStillPrepared();
                    run.Ev.Json("type", "s3-prepared-identity", "scope", "prepared-only-no-native-calls", "target", authority.Target.ToString("x"),
                        "trampoline", ToUInt(owner.PreparedTrampoline).ToString("x"), "trampoline_size", owner.PreparedTrampolineSize,
                        "displaced", displaced, "chain_depth", owner.PreparedChainDepth, "scheme", owner.PreparedScheme.ToString(),
                        "pointer_slot", ToUInt(owner.PreparedPointerSlot).ToString("x"), "target_before", Hex(authority.Before),
                        "target_after", Hex(after), "trampoline_bytes", Hex(trampoline), "factory_delegate_identity", true, "reverse_pointer_native_identity_claimed", false,
                        "capture_armed", false, "scalar_reads", 0, "Original_calls", 0, "Enable_attempts", 0,
                        "roots_retained_until_process_exit", true);
                    run.Ev.Pass(CheckName, "Actual Mono prepared factory-delegate identity and executable mappings; target unchanged. No reverse-pointer, native forwarding or relocation-semantics claim.");
                    bool described = false;
                    try { S3PlacementStorageProbe.Record(run, authority, owner); described = true; }
                    catch (Exception storageError) { run.Ev.Fail(S3PlacementStorageProbe.CheckName, storageError.GetType().Name + ": " + storageError.Message); }
                    if (run.Decision.S3StorageSnapshot && !described)
                        run.Ev.Fail(S3StorageScalarProbe.CheckName, "Descriptor phase did not complete; snapshot not attempted.");
                    if (S3StorageSnapshotOperation.AfterDescriptors(run.Decision.S3StorageSnapshot, described))
                        try { S3StorageScalarProbe.Record(run, authority, owner); }
                        catch (Exception snapshotError) { run.Ev.Fail(S3StorageScalarProbe.CheckName, snapshotError.GetType().Name + ": " + snapshotError.Message); }
                }
                catch (Exception ex) { run.Ev.Fail(CheckName, ex.GetType().Name + ": " + ex.Message); }
            }
        }

        private static ulong ToUInt(IntPtr value) => unchecked((ulong)value.ToInt64());
        private static string Hex(byte[] bytes) => BitConverter.ToString(bytes).Replace("-", "").ToLowerInvariant();

        [StructLayout(LayoutKind.Sequential)]
        private struct MemoryInfo
        {
            internal IntPtr BaseAddress, AllocationBase;
            internal uint AllocationProtect;
            internal UIntPtr RegionSize;
            internal uint State, Protect, Type;
        }
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern UIntPtr VirtualQuery(IntPtr address, out MemoryInfo info, UIntPtr length);

        internal static byte[] ReadExecutable(ulong address, int length)
        {
            RequireExecutableMapping(address, length);
            var bytes = new byte[length]; Marshal.Copy(new IntPtr(unchecked((long)address)), bytes, 0, length); return bytes;
        }

        private static void RequireExecutableMapping(ulong address, int length)
        {
            if (IntPtr.Size != 8 || Environment.OSVersion.Platform != PlatformID.Win32NT ||
                length < 1 || length > S3PreparedIdentityPolicy.MaximumCodeBytes)
                throw new InvalidOperationException("Bounded Windows x64 code mapping is required.");
            int size = Marshal.SizeOf(typeof(MemoryInfo)); MemoryInfo info;
            if (size != 48 || VirtualQuery(new IntPtr(unchecked((long)address)), out info, (UIntPtr)(uint)size).ToUInt64() != (ulong)size ||
                !S3PreparedIdentityPolicy.ExecutableRange(address, length, ToUInt(info.BaseAddress), info.RegionSize.ToUInt64(), info.State, info.Protect, info.Type))
                throw new InvalidOperationException("Code range is not within one committed executable mapping.");
        }
    }
}
