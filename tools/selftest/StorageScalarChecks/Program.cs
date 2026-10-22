using System;
using System.Collections.Generic;
using ByzantineSelfTest;

internal static class Program
{
    private const string Run = "ScalarProbe1", Dir = @"C:\OwnedScalarProbe", Sha = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
    private const ulong Module = 0x180000000;
    private const ulong Receiver = Module + S3StorageScalarPolicy.ReceiverRva;
    private static readonly int[] Values = { int.MinValue, -1, 0, 1, 2, 80, int.MaxValue };

    private static int Main()
    {
        var cases = new (string Name, Action Body)[] {
            ("Guard.InactiveNeverReadsEnvironment", Inactive),
            ("Guard.OrdinaryS0HasNoSnapshot", () => Check(Mode(snapshot: null, cohort: null).Mode == GuardMode.Active && !Mode(snapshot: null, cohort: null).S3PreparedProbe)),
            ("Guard.PrepareOnlyRemainsDistinctReadlessChoice", PrepareOnly),
            ("Guard.ExplicitStrictS0SnapshotAccepted", () => Check(Mode().Mode == GuardMode.Active && Mode().S3StorageSnapshot && !Mode().S3PrepareOnly)),
            ("Guard.BothTokensRefused", () => Refused(Mode(prepare: Run))),
            ("Guard.MissingCohortRefused", () => Refused(Mode(cohort: null))),
            ("Guard.MalformedCohortRefused", () => Refused(Mode(cohort: "A" + Sha.Substring(1)))),
            ("Guard.MismatchedSnapshotRunRefused", () => Refused(Mode(snapshot: "OtherRun"))),
            ("Guard.WhitespaceSnapshotRunRefused", () => Refused(Mode(snapshot: Run + "\n"))),
            ("Guard.S1SnapshotRefused", () => Refused(Mode(scenario: "S1"))),
            ("Guard.S2SnapshotRefused", () => Refused(Mode(scenario: "S2"))),
            ("Guard.S3SnapshotRefused", () => Refused(Mode(scenario: "S3"))),
            ("Guard.S4SnapshotRefused", () => Refused(Mode(scenario: "S4"))),
            ("Guard.NonBatchSnapshotRefused", () => Refused(Mode(batch: false))),
            ("Guard.VerifiedGraphicsSnapshotRefused", () => Refused(Mode(batch: false, graphics: true))),
            ("Guard.AuthorizationReadExceptionRefused", () => Refused(Mode(throwToken: true))),
            ("Guard.OrphanCohortRefused", () => Refused(Mode(snapshot: null))),
            ("Phase.NoOptInNoDescriptors", () => Check(!S3StorageSnapshotOperation.AfterDescriptors(false, false))),
            ("Phase.NoOptInWithDescriptors", () => Check(!S3StorageSnapshotOperation.AfterDescriptors(false, true))),
            ("Phase.FailedDescriptorsBlockSnapshot", () => Check(!S3StorageSnapshotOperation.AfterDescriptors(true, false))),
            ("Phase.ExplicitOptInAfterDescriptors", () => Check(S3StorageSnapshotOperation.AfterDescriptors(true, true))),
            ("Attempt.FirstOnly", FirstOnly),
            ("Attempt.FailureDoesNotPermitRetry", FailureNoRetry),
            ("Lease.NoAuthorityNoAcquire", NoAuthority),
            ("Lease.AcquisitionFalseDoesNotRelease", AcquireFalse),
            ("Lease.AcquisitionExceptionDoesNotRelease", AcquireThrow),
            ("Lease.MismatchedModuleReleasedWithoutRead", WrongModule),
            ("Lease.ValidationExceptionReleasedWithoutRead", ValidationThrow),
            ("Lease.LastDescriptorRejectedBeforeAnyRead", LastDescriptor),
            ("Lease.SevenReadsOnceInOrder", Successful),
            ("Lease.RawSignedValuesPreserved", SignedValues),
            ("Lease.ReadExceptionStopsAndReleases", ReadThrow),
            ("Lease.PostDriftDiscardsCells", PostDrift),
            ("Lease.PostExceptionReleases", PostThrow),
            ("Lease.ReleaseFalseDiscardsCells", ReleaseFalse),
            ("Lease.ReleaseExceptionDiscardsCells", ReleaseThrow),
            ("Lease.PrimaryFailureNotMaskedByReleaseFailure", PrimaryAndRelease),
            ("Policy.ZeroModuleRefused", () => BadPolicy(module: 0)),
            ("Policy.ImageSizeMismatchRefused", () => BadPolicy(image: S3StorageScalarPolicy.ImageSize - 1)),
            ("Policy.PublishedReceiverMismatchRefused", () => BadPolicy(published: Receiver + 4)),
            ("Policy.CachedReceiverMismatchRefused", () => BadPolicy(cached: Receiver + 4)),
            ("Policy.ModuleAddressOverflowRefused", () => BadPolicy(module: ulong.MaxValue - 1)),
            ("Policy.UnalignedAddressesRefused", Unaligned),
            ("Policy.WrongSectionRefused", () => BadPolicy(layout: Layout(".text"))),
            ("Policy.ExecutableDataRefused", () => BadPolicy(layout: Layout(flags: 0xe0000040))),
            ("Policy.LastMappingGuardRefused", () => BadMap(protect: 0x104)),
            ("Policy.LastMappingPartialRefused", PartialMap),
            ("Policy.PrivateMappingRefused", () => BadMap(type: 0x20000)),
            ("Policy.WrongAllocationBaseRefused", () => BadMap(allocation: Module + 4096)),
            ("Policy.PartialSectionOverlapRefused", Overlap),
            ("Policy.IncompleteDescriptorSetRefused", () => BadPolicy(maps: new S3StorageScalarPolicy.Mapping[6])),
            ("Policy.ExactBoundedAddresses", Addresses),
            ("Lease.ReleasesOnlyReturnedReference", ReturnedHandle),
            ("Lease.ZeroAcquiredHandleFailsBeforeValidation", ZeroHandle)
        };
        int failed = 0;
        foreach (var test in cases)
        {
            try { test.Body(); Console.WriteLine("PASS " + test.Name); }
            catch (Exception ex) { failed++; Console.WriteLine("FAIL " + test.Name + " :: " + ex.GetType().Name + ": " + ex.Message); }
        }
        Console.WriteLine("StorageScalarChecks: " + (cases.Length - failed) + " PASS, " + failed + " FAIL");
        Console.WriteLine("BOUNDARY_DOUBLES_ONLY_NO_OS_OR_NATIVE_READS=true");
        return cases.Length == 54 && failed == 0 ? 0 : 1;
    }

    private static void Check(bool value) { if (!value) throw new InvalidOperationException("Actual-source policy/ordering mismatch."); }
    private static void Refused(GuardDecision d) => Check(d.Mode == GuardMode.RefuseAndQuit);
    private static GuardDecision Mode(string snapshot = Run, string prepare = null, string cohort = Sha,
        string scenario = "S0", bool batch = true, bool graphics = false, bool throwToken = false)
    {
        var args = new List<string> { "game.exe", "-byz-selftest", Dir, "-byz-run", Run, "-byz-scenario", scenario };
        if (graphics) args.Add("-byz-graphics-startup");
        string desktop = "ByzSelfTest-" + Run + "-0123456789abcdef0123456789abcdef";
        return SelfTestGuard.Decide(args.ToArray(), batch, name =>
        {
            if (name == SelfTestGuard.EnvS3StorageSnapshotRun && throwToken) throw new InvalidOperationException("token-read");
            if (name == SelfTestGuard.EnvRun) return Run;
            if (name == SelfTestGuard.EnvS3StorageSnapshotRun) return snapshot;
            if (name == SelfTestGuard.EnvS3PrepareRun) return prepare;
            if (name == SelfTestGuard.EnvS3PrepareCohortSha) return cohort;
            if (name == SelfTestGuard.EnvDesktop) return desktop;
            return null;
        }, path => path == Dir, () => desktop);
    }
    private static void Inactive()
    {
        int calls = 0; var d = SelfTestGuard.Decide(new[] { "game.exe" }, true, _ => { calls++; throw new Exception(); }, _ => true);
        Check(d.Mode == GuardMode.Inactive && calls == 0);
    }
    private static void PrepareOnly()
    { var d = Mode(snapshot: null, prepare: Run); Check(d.Mode == GuardMode.Active && d.S3PrepareOnly && d.S3PreparedProbe && !d.S3StorageSnapshot); }
    private static void FirstOnly() { int attempted = 0; Check(S3StorageSnapshotOperation.TryClaim(ref attempted) && !S3StorageSnapshotOperation.TryClaim(ref attempted)); }
    private static void FailureNoRetry() { int attempted = 0; Check(S3StorageSnapshotOperation.TryClaim(ref attempted)); Check(!S3StorageSnapshotOperation.TryClaim(ref attempted) && attempted == 1); }

    private sealed class Boundary : IS3StorageSnapshotBoundary
    {
        internal bool Authorized = true, Acquires = true, ThrowAcquire, ThrowValidate, Post = true, ThrowPost, Releases = true, ThrowRelease;
        internal int FailRead = -1, AcquireCalls, ValidateCalls, ReadCalls, ReleaseCalls;
        internal uint Flags;
        internal ulong Returned = Module, ReleasedHandle;
        internal S3StorageScalarPolicy.Mapping[] Maps = Mappings();
        internal readonly List<ulong> ReadAddresses = new List<ulong>();
        public bool IsAuthorized => Authorized;
        public bool Acquire(uint flags, out ulong module)
        { AcquireCalls++; Flags = flags; module = Returned; if (ThrowAcquire) throw new InvalidOperationException("acquire-failure"); return Acquires; }
        public S3StorageScalarPolicy.Plan ValidateAll(ulong heldModule)
        { ValidateCalls++; if (ThrowValidate) throw new InvalidOperationException("validation-failure"); return S3StorageScalarPolicy.Validate(heldModule, S3StorageScalarPolicy.ImageSize, Receiver, Receiver, Layout(), Maps); }
        public int ReadInt32(ulong address)
        {
            Check(AcquireCalls == 1 && ValidateCalls == 1 && ReleaseCalls == 0);
            int index = ReadCalls++; ReadAddresses.Add(address);
            if (index == FailRead) throw new InvalidOperationException("read-failure");
            return Values[index];
        }
        public bool ValidateAfter(ulong heldModule) { if (ThrowPost) throw new InvalidOperationException("post-failure"); return Post; }
        public bool Release(ulong heldModule)
        { ReleaseCalls++; ReleasedHandle = heldModule; if (ThrowRelease) throw new InvalidOperationException("release-failure"); return Releases; }
    }
    private static S3StorageSnapshotResult RunBoundary(Boundary b) => S3StorageSnapshotOperation.Run(b);
    private static void NoAuthority() { var b = new Boundary { Authorized = false }; var x = RunBoundary(b); Check(!x.Passed && b.AcquireCalls == 0 && b.ReadCalls == 0 && b.ReleaseCalls == 0); }
    private static void AcquireFalse() { var b = new Boundary { Acquires = false }; var x = RunBoundary(b); Check(!x.Passed && b.ValidateCalls == 0 && b.ReleaseCalls == 0); }
    private static void AcquireThrow() { var b = new Boundary { ThrowAcquire = true }; var x = RunBoundary(b); Check(!x.Passed && b.ValidateCalls == 0 && b.ReleaseCalls == 0); }
    private static void WrongModule() { var b = new Boundary { Returned = Module + 4096 }; var x = RunBoundary(b); Check(!x.Passed && b.ReadCalls == 0 && b.ReleaseCalls == 1); }
    private static void ValidationThrow() { var b = new Boundary { ThrowValidate = true }; var x = RunBoundary(b); Check(!x.Passed && b.ReadCalls == 0 && b.ReleaseCalls == 1); }
    private static void LastDescriptor() { var b = new Boundary(); b.Maps[6] = Map(protect: 0x104); var x = RunBoundary(b); Check(!x.Passed && b.ReadCalls == 0 && b.ReleaseCalls == 1); }
    private static void Successful()
    {
        var b = new Boundary(); var x = RunBoundary(b);
        Check(x.Passed && x.Acquired && x.Released && b.Flags == 4 && x.ReadAttempts == 7 && b.ReadCalls == 7 && b.ReleaseCalls == 1 && x.Receiver == Receiver);
        for (int i = 0; i < 7; i++) Check(b.ReadAddresses[i] == Receiver + S3PlacementStoragePolicy.Offsets[i] && x.ReadAddresses[i] == b.ReadAddresses[i]);
    }
    private static void SignedValues() { var x = RunBoundary(new Boundary()); for (int i = 0; i < 7; i++) Check(x.Cells[i] == Values[i]); }
    private static void ReadThrow() { var b = new Boundary { FailRead = 2 }; var x = RunBoundary(b); Check(!x.Passed && x.Cells == null && x.ReadAttempts == 3 && x.ReadSuccesses == 2 && b.ReadCalls == 3 && b.ReleaseCalls == 1); }
    private static void PostDrift() { var b = new Boundary { Post = false }; var x = RunBoundary(b); Check(!x.Passed && x.ReadSuccesses == 7 && x.Cells == null && b.ReleaseCalls == 1); }
    private static void PostThrow() { var b = new Boundary { ThrowPost = true }; var x = RunBoundary(b); Check(!x.Passed && x.Cells == null && b.ReleaseCalls == 1); }
    private static void ReleaseFalse() { var b = new Boundary { Releases = false }; var x = RunBoundary(b); Check(!x.Passed && x.Cells == null && x.ReleaseError != null && b.ReleaseCalls == 1); }
    private static void ReleaseThrow() { var b = new Boundary { ThrowRelease = true }; var x = RunBoundary(b); Check(!x.Passed && x.Cells == null && x.ReleaseError.Contains("release-failure") && b.ReleaseCalls == 1); }
    private static void PrimaryAndRelease() { var b = new Boundary { FailRead = 0, Releases = false }; var x = RunBoundary(b); Check(x.Error.Contains("read-failure") && x.ReleaseError != null && b.ReadCalls == 1 && b.ReleaseCalls == 1); }
    private static void ReturnedHandle() { var b = new Boundary { Returned = Module + 4096 }; RunBoundary(b); Check(b.ReleasedHandle == b.Returned && b.ReleaseCalls == 1); }
    private static void ZeroHandle() { var b = new Boundary { Returned = 0 }; var x = RunBoundary(b); Check(!x.Passed && b.ValidateCalls == 0 && b.ReadCalls == 0 && b.ReleaseCalls == 1); }

    private static S3PlacementStoragePolicy.Layout Layout(string name = ".data", uint flags = 0xc0000040)
        => new S3PlacementStoragePolicy.Layout(S3StorageScalarPolicy.ImageSize, new[] { new S3PlacementStoragePolicy.Section(name, 0x4000000, 0x3000000, 512, flags) });
    private static S3StorageScalarPolicy.Mapping Map(ulong allocation = Module, uint protect = 4, uint type = 0x1000000)
        => new S3StorageScalarPolicy.Mapping(Receiver, S3PlacementStoragePolicy.ReceiverExtent, allocation, 0x1000, protect, type);
    private static S3StorageScalarPolicy.Mapping[] Mappings()
    { var a = new S3StorageScalarPolicy.Mapping[7]; for (int i = 0; i < a.Length; i++) a[i] = Map(); return a; }
    private static void BadPolicy(ulong module = Module, uint image = S3StorageScalarPolicy.ImageSize, ulong published = Receiver, ulong cached = Receiver,
        S3PlacementStoragePolicy.Layout layout = null, S3StorageScalarPolicy.Mapping[] maps = null)
    {
        try { S3StorageScalarPolicy.Validate(module, image, published, cached, layout ?? Layout(), maps ?? Mappings()); }
        catch (InvalidOperationException) { return; }
        throw new InvalidOperationException("Bad descriptor policy admitted.");
    }
    private static void BadMap(ulong allocation = Module, uint protect = 4, uint type = 0x1000000)
    { var a = Mappings(); a[6] = Map(allocation, protect, type); BadPolicy(maps: a); }
    private static void PartialMap()
    { var a = Mappings(); a[6] = new S3StorageScalarPolicy.Mapping(Receiver + S3PlacementStoragePolicy.Offsets[6], 3, Module, 0x1000, 4, 0x1000000); BadPolicy(maps: a); }
    private static void Unaligned() => BadPolicy(module: Module + 1, published: Receiver + 1, cached: Receiver + 1);
    private static void Overlap()
    {
        var layout = new S3PlacementStoragePolicy.Layout(S3StorageScalarPolicy.ImageSize, new[] {
            new S3PlacementStoragePolicy.Section(".data", 0x4000000, 0x3000000, 512, 0xc0000040),
            new S3PlacementStoragePolicy.Section(".other", (uint)(S3StorageScalarPolicy.ReceiverRva + S3PlacementStoragePolicy.Offsets[6] + 2), 2, 2, 0xc0000040) });
        BadPolicy(layout: layout);
    }
    private static void Addresses()
    {
        var plan = S3StorageScalarPolicy.Validate(Module, S3StorageScalarPolicy.ImageSize, Receiver, Receiver, Layout(), Mappings());
        Check(plan.Receiver == Receiver && plan.Addresses.Length == 7);
        for (int i = 0; i < 7; i++) Check(plan.Addresses[i] == Receiver + S3PlacementStoragePolicy.Offsets[i] && (plan.Addresses[i] & 3) == 0);
    }
}
