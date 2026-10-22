using System;
using System.IO;
using ByzantineSelfTest;

internal static class Program
{
    private const ulong Module = 0x180000000;
    private const uint ImageSize = 0x7000000;
    private const ulong Receiver = Module + 0x4000000;
    private static int Main()
    {
        var cases = new (string Name, Action Body)[] {
            ("Storage.ModuleReceiverAndSevenFields", ValidReceiver),
            ("Storage.HeapReceiverRefused", () => Check(!Rva(0x240000000))),
            ("Storage.ReceiverBelowModuleRefused", () => Check(!Rva(Module - 1))),
            ("Storage.NullReceiverOrModuleRefused", Nulls),
            ("Storage.ImageAndReceiverOverflowRefused", Overflow),
            ("Storage.ExactReceiverExtentBoundary", ExactBoundary),
            ("Storage.PartialReceiverExtentRefused", () => Check(!Rva(Module + ImageSize - S3PlacementStoragePolicy.ReceiverExtent + 1))),
            ("PE.VirtualDataExceedsRawData", VirtualData),
            ("PE.BadDosRefused", () => Bad(b => b[0] = 0)),
            ("PE.WrongMachineRefused", () => Bad(b => Put16(b, 0x84, 0x14c))),
            ("PE.WrongOptionalHeaderRefused", () => Bad(b => Put16(b, 0x98, 0x10b))),
            ("PE.OutOfBoundsSectionTableRefused", () => Bad(b => Put16(b, 0x86, 64))),
            ("PE.SectionExceedingImageRefused", () => Bad(b => Put32(b, 0x188 + 8, ImageSize))),
            ("PE.OverlappingSectionIsUnknown", Ambiguous),
            ("PE.PartialOverlapIsUnknown", PartialOverlap),
            ("Mapping.CommittedReadableImage", Readable),
            ("Mapping.DifferentAllocationAndPrivateRefused", DifferentAllocation),
            ("Mapping.GuardNoAccessAndUncommittedRefused", Permissions),
            ("Mapping.CrossRegionAndOverflowRefused", Partial)
        };
        int failed = 0;
        foreach (var item in cases)
        {
            try { item.Body(); Console.WriteLine("PASS " + item.Name); }
            catch (Exception ex) { failed++; Console.WriteLine("FAIL " + item.Name + " :: " + ex.GetType().Name + ": " + ex.Message); }
        }
        Console.WriteLine("PlacementStorageChecks: " + (cases.Length - failed) + " PASS, " + failed + " FAIL");
        Console.WriteLine("NO_POINTER_READS_OR_OS_CALLS=true");
        return cases.Length == 19 && failed == 0 ? 0 : 1;
    }

    private static void Check(bool value) { if (!value) throw new InvalidOperationException("Descriptor policy mismatch."); }
    private static bool Rva(ulong receiver) => S3PlacementStoragePolicy.ReceiverRva(Module, ImageSize, receiver, out _);
    private static void ValidReceiver()
    {
        Check(S3PlacementStoragePolicy.ReceiverRva(Module, ImageSize, Receiver, out ulong rva) && rva == 0x4000000);
        Check(S3PlacementStoragePolicy.Offsets.Length == 7);
        foreach (uint offset in S3PlacementStoragePolicy.Offsets) Check(S3PlacementStoragePolicy.Contains(Module, ImageSize, Receiver + offset, 4));
    }
    private static void Nulls()
    { Check(!Rva(0)); Check(!S3PlacementStoragePolicy.ReceiverRva(0, ImageSize, Receiver, out _)); }
    private static void Overflow()
    { Check(!S3PlacementStoragePolicy.ReceiverRva(ulong.MaxValue - 1, ImageSize, ulong.MaxValue, out _)); Check(!Rva(ulong.MaxValue - 1)); }
    private static void ExactBoundary() => Check(Rva(Module + ImageSize - S3PlacementStoragePolicy.ReceiverExtent));

    private static byte[] Header()
    {
        var b = new byte[512]; Put16(b, 0, 0x5a4d); Put32(b, 0x3c, 0x80); Put32(b, 0x80, 0x4550);
        Put16(b, 0x84, 0x8664); Put16(b, 0x86, 1); Put16(b, 0x94, 0xf0); Put16(b, 0x98, 0x20b); Put32(b, 0x98 + 56, ImageSize);
        System.Text.Encoding.ASCII.GetBytes(".data").CopyTo(b, 0x188);
        Put32(b, 0x188 + 8, 0x3000000); Put32(b, 0x188 + 12, 0x4000000); Put32(b, 0x188 + 16, 512); Put32(b, 0x188 + 36, 0xc0000040);
        return b;
    }
    private static void VirtualData()
    {
        var layout = S3PlacementStoragePolicy.Parse(Header(), 4096);
        var section = layout.Find(0x4000000, S3PlacementStoragePolicy.ReceiverExtent);
        Check(section.HasValue && section.Value.Name == ".data" && section.Value.RawSize == 512 && section.Value.VirtualSize > section.Value.RawSize);
    }
    private static void Bad(Action<byte[]> mutate)
    {
        byte[] b = Header(); mutate(b);
        try { S3PlacementStoragePolicy.Parse(b, 4096); }
        catch (InvalidDataException) { return; }
        throw new InvalidOperationException("Malformed PE was accepted.");
    }
    private static void Ambiguous()
    {
        byte[] b = Header(); Put16(b, 0x86, 2); Array.Copy(b, 0x188, b, 0x1b0, 40);
        Check(!S3PlacementStoragePolicy.Parse(b, 4096).Find(0x4000000, 4).HasValue);
    }
    private static void PartialOverlap()
    {
        byte[] b = Header(); Put16(b, 0x86, 2); Array.Copy(b, 0x188, b, 0x1b0, 40);
        Put32(b, 0x1b0 + 12, 0x4000002); Put32(b, 0x1b0 + 8, 2);
        var layout = S3PlacementStoragePolicy.Parse(b, 4096);
        Check(!layout.Find(0x4000000, 4).HasValue);
        Check(!layout.Find(0x4000000, S3PlacementStoragePolicy.ReceiverExtent).HasValue);
    }
    private static bool Mapping(ulong allocation = Module, uint state = 0x1000, uint protect = 4, uint type = 0x1000000,
        ulong address = Receiver, ulong region = Receiver, ulong length = 4096)
        => S3PlacementStoragePolicy.ModuleReadable(Module, address, 4, region, length, allocation, state, protect, type);
    private static void Readable()
    { foreach (uint permission in new uint[] { 2, 4, 8, 0x20, 0x40, 0x80 }) Check(Mapping(protect: permission)); }
    private static void DifferentAllocation() { Check(!Mapping(allocation: Module + 4096)); Check(!Mapping(type: 0x20000)); }
    private static void Permissions() { Check(!Mapping(protect: 0x104)); Check(!Mapping(protect: 1)); Check(!Mapping(protect: 0x10)); Check(!Mapping(state: 0x2000)); }
    private static void Partial() { Check(!Mapping(address: Receiver + 4093)); Check(!Mapping(address: ulong.MaxValue - 1, region: ulong.MaxValue - 4095, length: 4096)); }
    private static void Put16(byte[] b, int at, ushort value) => BitConverter.GetBytes(value).CopyTo(b, at);
    private static void Put32(byte[] b, int at, uint value) => BitConverter.GetBytes(value).CopyTo(b, at);
}
