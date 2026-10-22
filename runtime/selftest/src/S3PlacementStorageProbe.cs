using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;
using SHCDESE.API;
using SHCDESE.GameGlobals;

namespace ByzantineSelfTest
{
    // S0 descriptor-only observation, not scalar read admission or a live-world capability.
    internal static class S3PlacementStorageProbe
    {
        private const string SeSha = "5cb1c33be5463086505a17f5c48aaa357d733cfff7240e101c821f0e3c668498";
        private const string NativeSha = "fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2";
        private const ulong ExpectedReceiverRva = 0x405edb0; // Exact FBCB file LEA at RVA122d9, corrected7086c752 report.
        private const uint ExpectedImageSize = 0x8903000;
        internal const string CheckName = "S3 tile-manager storage descriptors (zero scalar reads)";

        internal static void Record(SelfTestRun run, S3PreparedIdentityAuthority authority, S3PlacementHelperPreparedOwner owner)
        {
            run.Ev.Expect(CheckName);
            if (IntPtr.Size != 8 || Environment.OSVersion.Platform != PlatformID.Win32NT ||
                run.EngineLock == null || !Monitor.IsEntered(run.EngineLock) || !run.Decision.S3PreparedProbe ||
                run.Decision.Scenario != "S0" || !authority.Owns(run) || !authority.IsCurrent() || !owner.IdentityNoCallsOrReads)
                throw new InvalidOperationException("Descriptor-only prepared S0 boundary differs.");
            string sePath = Path.GetFullPath(Path.Combine(run.GameRoot, "BepInEx", "plugins", "000shcdese", "SHCDESE.dll"));
            if (!string.Equals(Path.GetFullPath(typeof(GameTileManagerAPI).Assembly.Location), sePath, StringComparison.OrdinalIgnoreCase) ||
                Evidence.Sha256File(sePath) != SeSha || typeof(GameTileManagerAPI).Module.ModuleVersionId.ToString("N") != "aab7af1ddabf4f55a7a6dd67c8f06853")
                throw new InvalidOperationException("Source-qualified cached accessor assembly differs.");
            string native = Path.GetFullPath(Path.Combine(run.GameRoot, "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll"));
            if (Evidence.Sha256File(native) != NativeSha) throw new InvalidOperationException("Qualified PE differs.");
            byte[] header;
            long fileLength;
            using (var stream = File.OpenRead(native))
            {
                fileLength = stream.Length;
                header = new byte[(int)Math.Min(fileLength, S3PlacementStoragePolicy.MaximumHeaderBytes)];
                int done = 0, read;
                while (done < header.Length && (read = stream.Read(header, done, header.Length - done)) != 0) done += read;
                if (done != header.Length) throw new EndOfStreamException("PE header truncated.");
            }
            var layout = S3PlacementStoragePolicy.Parse(header, fileLength);
            ulong module = ToUInt(authority.Module);
            bool moduleFound = false;
            int mappedImageSize = 0;
            using (var process = Process.GetCurrentProcess())
                foreach (ProcessModule entry in process.Modules)
                    if (entry.BaseAddress == authority.Module)
                    {
                        moduleFound = string.Equals(Path.GetFullPath(entry.FileName), native, StringComparison.OrdinalIgnoreCase);
                        mappedImageSize = entry.ModuleMemorySize; break;
                    }
            if (!moduleFound || mappedImageSize <= 0 || (uint)mappedImageSize != layout.SizeOfImage)
                throw new InvalidOperationException("Loaded module identity/image extent differs.");

            // Qualified ctor caches the managed published field and computes pointers; no native function/scalar read.
            var api = GameTileManagerAPI.Instance;
            ulong published = GameGlobalsManager.Instance.GameTileManagerVA;
            ulong receiver = ToUInt(api.GetTileManager()); // Exact saved5cb body is cached field -> IntPtr.
            bool inImage = S3PlacementStoragePolicy.ReceiverRva(module, layout.SizeOfImage, receiver, out ulong receiverRva);
            var objectSection = inImage ? layout.Find(receiverRva, S3PlacementStoragePolicy.ReceiverExtent) : null;
            bool allFieldsModuleReadable = inImage;
            int infoSize = Marshal.SizeOf(typeof(MemoryInfo));
            if (infoSize != 48) throw new InvalidOperationException("Windows x64 memory descriptor layout differs.");
            for (int i = 0; i < S3PlacementStoragePolicy.Offsets.Length; i++)
            {
                uint offset = S3PlacementStoragePolicy.Offsets[i];
                bool addressValid = receiver != 0 && receiver <= ulong.MaxValue - offset;
                ulong address = addressValid ? receiver + offset : 0;
                MemoryInfo info = default;
                ulong queryBytes = addressValid ? VirtualQuery(new IntPtr(unchecked((long)address)), out info, (UIntPtr)(uint)infoSize).ToUInt64() : 0;
                bool queryComplete = queryBytes == (ulong)infoSize;
                bool moduleReadable = queryComplete && inImage && S3PlacementStoragePolicy.ModuleReadable(module, address, 4,
                    ToUInt(info.BaseAddress), info.RegionSize.ToUInt64(), ToUInt(info.AllocationBase), info.State, info.Protect, info.Type);
                allFieldsModuleReadable &= moduleReadable;
                var section = inImage ? layout.Find(receiverRva + offset, 4) : null;
                run.Ev.Json("type", "s3-placement-storage-field", "index", i, "offset", offset.ToString("x"), "address", address.ToString("x"),
                    "address_valid", addressValid, "query_bytes", queryBytes, "query_error", !addressValid || queryComplete ? 0 : Marshal.GetLastWin32Error(),
                    "region_base", ToUInt(info.BaseAddress).ToString("x"), "allocation_base", ToUInt(info.AllocationBase).ToString("x"),
                    "region_size", info.RegionSize.ToUInt64(), "state", info.State, "protect", info.Protect, "mapping_type", info.Type,
                    "section", section?.Name, "section_rva", section?.Rva, "section_virtual_size", section?.VirtualSize,
                    "section_raw_size", section?.RawSize, "section_characteristics", section?.Characteristics,
                    "module_owned_readable_mapping_observed", moduleReadable, "scalar_read", false);
            }
            bool sameReceiver = GameGlobalsManager.Instance.GameTileManagerVA == published && ToUInt(api.GetTileManager()) == receiver;
            if (!authority.IsCurrent() || !owner.IdentityNoCallsOrReads || Evidence.Sha256File(native) != NativeSha)
                throw new InvalidOperationException("Cohort/prepared identity drifted while describing storage.");
            run.Ev.Json("type", "s3-placement-storage-summary", "module_base", module.ToString("x"), "pe_image_size", layout.SizeOfImage,
                "mapped_image_size", mappedImageSize, "expected_image_size", ExpectedImageSize, "expected_receiver_rva", ExpectedReceiverRva.ToString("x"),
                "cached_equals_expected_static_address", module <= ulong.MaxValue - ExpectedReceiverRva && receiver == module + ExpectedReceiverRva, "cached_receiver", receiver.ToString("x"), "published_receiver", published.ToString("x"),
                "cached_published_nonzero_equal", receiver != 0 && receiver == published, "receiver_stable_at_end", sameReceiver,
                "whole_receiver_extent_inside_image", inImage, "receiver_rva", inImage ? receiverRva.ToString("x") : null,
                "whole_receiver_section", objectSection?.Name, "whole_receiver_section_characteristics", objectSection?.Characteristics,
                "all_seven_fields_module_readable_mapping_observed", allFieldsModuleReadable,
                "field_descriptor_count", 7, "dispatch_thread", Environment.CurrentManagedThreadId, "engine_lock_held", Monitor.IsEntered(run.EngineLock), "scalar_reads", 0, "Original_calls", 0, "Enable_attempts", 0,
                "storage_lifetime_qualified", false, "world_lifetime_qualified", false,
                "scope", "bounded address/PE/OS-descriptor observations only; no lifetime, allocation ownership or read admission inferred");
            run.Ev.Pass(CheckName, "Recorded seven field mapping descriptors and PE/module relation only; zero scalar reads. Heap/unmapped/unknown descriptors are observations, not read admission.");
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
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern UIntPtr VirtualQuery(IntPtr address, out MemoryInfo info, UIntPtr length);
    }
}
