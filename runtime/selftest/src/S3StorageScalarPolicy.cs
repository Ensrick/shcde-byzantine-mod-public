using System;

namespace ByzantineSelfTest
{
    internal static class S3StorageScalarPolicy
    {
        internal const ulong ReceiverRva = 0x405edb0;
        internal const uint ImageSize = 0x8903000;
        internal readonly struct Mapping
        {
            internal readonly ulong Base, Size, AllocationBase;
            internal readonly uint State, Protect, Type;
            internal Mapping(ulong start, ulong size, ulong allocation, uint state, uint protect, uint type)
            { Base = start; Size = size; AllocationBase = allocation; State = state; Protect = protect; Type = type; }
        }
        internal sealed class Plan
        {
            internal readonly ulong Receiver;
            internal readonly ulong[] Addresses;
            internal Plan(ulong receiver, ulong[] addresses) { Receiver = receiver; Addresses = addresses; }
        }

        // Descriptor qualification only. The native adapter owns the module reference and fresh identity checks.
        internal static Plan Validate(ulong module, uint mappedImageSize, ulong published, ulong cached,
            S3PlacementStoragePolicy.Layout layout, Mapping[] mappings)
        {
            if (module == 0 || layout == null || layout.SizeOfImage != ImageSize || mappedImageSize != ImageSize ||
                module > ulong.MaxValue - ReceiverRva || mappings == null || mappings.Length != 7)
                throw new InvalidOperationException("module-image-or-seven-descriptors");
            ulong receiver = module + ReceiverRva;
            if (published != receiver || cached != receiver ||
                !S3PlacementStoragePolicy.ReceiverRva(module, ImageSize, receiver, out ulong rva) || rva != ReceiverRva)
                throw new InvalidOperationException("exact-static-cached-published-receiver");
            var section = layout.Find(ReceiverRva, S3PlacementStoragePolicy.ReceiverExtent);
            if (!section.HasValue || section.Value.Name != ".data" || (section.Value.Characteristics & 0xe0000000) != 0xc0000000)
                throw new InvalidOperationException("whole-static-extent-in-nonexecuting-readable-data");
            var addresses = new ulong[7];
            for (int i = 0; i < addresses.Length; i++)
            {
                uint offset = S3PlacementStoragePolicy.Offsets[i];
                if (receiver > ulong.MaxValue - offset) throw new InvalidOperationException("field-address-overflow");
                ulong address = receiver + offset;
                if ((address & 3) != 0 || !S3PlacementStoragePolicy.Contains(module, ImageSize, address, 4))
                    throw new InvalidOperationException("aligned-complete-field-inside-image");
                var fieldSection = layout.Find(ReceiverRva + offset, 4);
                var map = mappings[i];
                if (!fieldSection.HasValue || fieldSection.Value.Rva != section.Value.Rva ||
                    !S3PlacementStoragePolicy.ModuleReadable(module, address, 4, map.Base, map.Size, map.AllocationBase, map.State, map.Protect, map.Type))
                    throw new InvalidOperationException("field-section-or-readable-image-mapping");
                addresses[i] = address;
            }
            return new Plan(receiver, addresses); // No plan exists until every field has been checked.
        }
    }
}
