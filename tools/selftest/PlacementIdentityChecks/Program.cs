using ByzantineSelfTest;
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;

// Calls the four actual prepared source files. No SDK/API stand-in, native invocation,
// hook, method extraction or mirrored policy implementation exists in this fixture.
internal static class Program
{
    private const string RunId = "S3FixtureRun";
    private const string RunDirectory = @"C:\OwnedS3FixtureRun";
    private const string CohortSha = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
    private const string DesktopSuffix = "0123456789abcdef0123456789abcdef";
    private static string actualManifest;
    private static byte[] actualManifestBytes;
    private static string expectedManifestSha;

    private static int Main(string[] args)
    {
        if (args.Length == 1 && string.Equals(args[0], "--factory-identity-only", StringComparison.Ordinal))
            return DelegateFactoryIdentityChecks.Run();
        if (args.Length != 2)
        {
            Console.Error.WriteLine("Pinned s3_prepare_cohort.txt path and its exact lowercase SHA256 are required.");
            return 2;
        }
        try
        {
            actualManifestBytes = File.ReadAllBytes(args[0]);
            actualManifest = new UTF8Encoding(false, true).GetString(actualManifestBytes);
            expectedManifestSha = args[1];
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("Pinned manifest read failed: " + ex.GetType().Name);
            return 2;
        }

        var cases = new (string Name, Action Body)[] {
            ("Prepare.BatchS0Admitted", PrepareAccepted),
            ("Prepare.DefaultScenarioS0Admitted", PrepareDefaultScenario),
            ("Guard.NormalActivationUnchanged", NormalGuard),
            ("Guard.InactiveDoesNotReadInputs", InactiveGuard),
            ("Prepare.MissingHashRefused", () => Refused(Decide(hash: null))),
            ("Prepare.MalformedHashRefused", MalformedHash),
            ("Prepare.OrphanHashRefused", OrphanHash),
            ("Prepare.MismatchedRunRefused", () => Refused(Decide(prepareRun: "OtherRun"))),
            ("Prepare.StrictRunNewlineRefused", () => Refused(Decide(run: RunId + "\n", prepareRun: RunId + "\n"))),
            ("Prepare.BatchS1Refused", () => Refused(Decide(scenario: "S1"))),
            ("Prepare.BatchS2Refused", () => Refused(Decide(scenario: "S2"))),
            ("Prepare.BatchS3Refused", () => Refused(Decide(scenario: "S3"))),
            ("Prepare.BatchS4Refused", () => Refused(Decide(scenario: "S4"))),
            ("Prepare.NonBatchRefused", () => Refused(Decide(batch: false))),
            ("Prepare.GraphicsRefusedVerifiedDesktop", () => Refused(Decide(batch: false, graphics: true))),
            ("Prepare.AuthorizationReadExceptionRefused", AuthorizationReadFailure),
            ("Prepare.BaseGuardCannotBeBypassed", BaseGuard),
            ("Rejector.NonzeroReadIsReadless", RejectorReadless),
            ("Rejector.ZeroReceiverAndNullScopeRemainReadless", RejectorZero),
            ("Rejector.ThrowingScopeNeverInvoked", RejectorThrowingScope),
            ("Rejector.AttemptsSaturateOne", RejectorSaturates),
            ("Rejector.NeverReadFalse", () => Check(!S3RejectingPlacementScalars.NeverRead(), "NeverRead must refuse.")),
            ("Forwarder.FalseLifetimeCannotBegin", ForwarderFalseLifetime),
            ("Forwarder.InactiveForwardsExactlyOnceUnchanged", ForwarderInactive),
            ("Forwarder.BeginWithoutMonitorRefused", ForwarderUnlocked),
            ("Forwarder.OriginalExceptionPreservedOnce", ForwarderException),
            ("Binder.MissingApiRefuses", () => Throws<TypeLoadException>(() => S3PlacementScalarBindings.Bind(Assembly.GetExecutingAssembly()))),
            ("Binder.NullAssemblyRefuses", () => Throws<ArgumentNullException>(() => S3PlacementScalarBindings.Bind(null))),
            ("Cohort.ActualPinned108RowsAccepted", ActualCohort),
            ("Cohort.BoundsCountAndDigestRefused", CohortBounds),
            ("Cohort.MalformedHashAndDelimiterRefused", CohortFormat),
            ("Cohort.NormalizedDuplicatePathsRefused", CohortDuplicate),
            ("Cohort.TraversalAndHarnessRefused", CohortPaths),
            ("Range.ValidExecutableMappings", RangeValid),
            ("Range.NonExecutableAndPartialRefused", RangePermissions),
            ("Range.OverflowAndLengthRefused", RangeBounds),
            ("Pointers.ExactSingleChainAdmitted", () => Check(Pointers(), "Exact single chain must qualify.")),
            ("Pointers.IdentityChainAndBoundsRefused", PointerFailures),
            ("Window.ExactFullPreimageUnchanged", WindowValid),
            ("Window.ChangedOrInvalidPreimageRefused", WindowFailures)
        };
        var failures = new List<string>();
        foreach (var test in cases)
        {
            try { test.Body(); Console.WriteLine("PASS " + test.Name); }
            catch (Exception ex)
            {
                failures.Add(test.Name);
                Console.WriteLine("FAIL " + test.Name + " :: " + ex.GetType().Name + ": " + ex.Message);
            }
        }
        Console.WriteLine("PlacementIdentityChecks: " + (cases.Length - failures.Count) + " PASS, " + failures.Count + " FAIL");
        Console.WriteLine("FAILED_NAMES=" + string.Join(",", failures));
        int ordinaryExit = cases.Length == 40 && failures.Count == 0 ? 0 : 1;
        int factoryExit = DelegateFactoryIdentityChecks.Run();
        return ordinaryExit | factoryExit;
    }

    private static void Check(bool condition, string message)
    { if (!condition) throw new InvalidOperationException(message); }

    private static void Throws<T>(Action action) where T : Exception
    {
        try { action(); }
        catch (T) { return; }
        throw new InvalidOperationException("Expected " + typeof(T).Name + ".");
    }

    private static GuardDecision Decide(string scenario = "S0", bool batch = true, bool graphics = false,
        string prepareRun = RunId, string hash = CohortSha, string run = RunId,
        Func<string, string> environment = null, Func<string, bool> directory = null)
    {
        var args = new List<string> { "fixture.exe" };
        if (batch) args.Add("-batchmode");
        if (graphics) args.Add(SelfTestGuard.FlagGraphicsStartup);
        args.AddRange(new[] { SelfTestGuard.FlagSelfTest, RunDirectory, SelfTestGuard.FlagRun, run });
        if (scenario != null) args.AddRange(new[] { SelfTestGuard.FlagScenario, scenario });
        string desktop = "ByzSelfTest-" + run + "-" + DesktopSuffix;
        var env = new Dictionary<string, string>(StringComparer.Ordinal) {
            [SelfTestGuard.EnvRun] = run, [SelfTestGuard.EnvDesktop] = desktop
        };
        if (prepareRun != null) env[SelfTestGuard.EnvS3PrepareRun] = prepareRun;
        if (hash != null) env[SelfTestGuard.EnvS3PrepareCohortSha] = hash;
        return SelfTestGuard.Decide(args.ToArray(), batch,
            environment ?? (key => env.TryGetValue(key, out string value) ? value : null),
            directory ?? (path => path == RunDirectory), () => desktop);
    }

    private static void Refused(GuardDecision decision) =>
        Check(decision.Mode == GuardMode.RefuseAndQuit && !decision.S3PrepareOnly, "Unauthorized activation must refuse.");

    private static void PrepareAccepted()
    {
        GuardDecision value = Decide();
        Check(value.Mode == GuardMode.Active && value.S3PrepareOnly && value.S3PrepareCohortSha == CohortSha &&
            value.RunId == RunId && value.Scenario == "S0" && !value.GraphicsStartup && !value.ScenarioDefaulted,
            "Exact token/hash must authorize only requested batch S0 prepare.");
    }

    private static void PrepareDefaultScenario()
    {
        GuardDecision value = Decide(scenario: null);
        Check(value.Mode == GuardMode.Active && value.S3PrepareOnly && value.Scenario == "S0" && value.ScenarioDefaulted,
            "Default S0 must retain its ordinary guard semantics.");
    }

    private static void NormalGuard()
    {
        foreach (string scenario in new[] { "S0", "S1", "S2", "S3", "S4" })
        {
            GuardDecision value = Decide(scenario: scenario, prepareRun: null, hash: null);
            Check(value.Mode == GuardMode.Active && value.Scenario == scenario && !value.S3PrepareOnly,
                "No prepare opt-in must retain normal " + scenario + " activation.");
        }
    }

    private static void InactiveGuard()
    {
        GuardDecision value = SelfTestGuard.Decide(Array.Empty<string>(), false,
            _ => throw new InvalidOperationException("Inactive environment read."),
            _ => throw new InvalidOperationException("Inactive file-system read."));
        Check(value.Mode == GuardMode.Inactive, "No harness flag must remain fully inactive.");
    }

    private static void MalformedHash()
    {
        foreach (string value in new[] { "", CohortSha.Substring(1), CohortSha.ToUpperInvariant(),
            new string('g', 64), CohortSha + "\n", " " + CohortSha }) Refused(Decide(hash: value));
    }

    private static void OrphanHash()
    {
        Refused(Decide(prepareRun: null));
        Refused(Decide(prepareRun: ""));
    }

    private static void AuthorizationReadFailure() => Refused(Decide(environment: key => {
        if (key == SelfTestGuard.EnvS3PrepareRun || key == SelfTestGuard.EnvS3PrepareCohortSha)
            throw new InvalidOperationException("Owned authorization read failure.");
        return key == SelfTestGuard.EnvRun ? RunId : null;
    }));

    private static void BaseGuard()
    {
        Refused(Decide(directory: _ => false));
        Refused(Decide(environment: key => key == SelfTestGuard.EnvRun ? "OtherRun" :
            key == SelfTestGuard.EnvS3PrepareRun ? RunId : key == SelfTestGuard.EnvS3PrepareCohortSha ? CohortSha : null));
    }

    private static void RejectorReadless()
    {
        var rejector = new S3RejectingPlacementScalars();
        IS3PlacementScalarSource source = rejector;
        int scopeCalls = 0;
        bool ok = source.TryRead(0x1234, () => { scopeCalls++; return true; }, out var value, out string problem);
        Check(!ok && !value.HasValue && problem == "prepare-only-read-refused" && scopeCalls == 0 && rejector.Attempts == 1,
            "Rejector must not enter supplied read scope or produce scalars.");
    }

    private static void RejectorZero()
    {
        var rejector = new S3RejectingPlacementScalars();
        Check(!rejector.TryRead(0, null, out var value, out string problem) && !value.HasValue &&
            problem == "prepare-only-read-refused" && rejector.Attempts == 1, "Zero/null input must stay readless.");
    }

    private static void RejectorThrowingScope()
    {
        var rejector = new S3RejectingPlacementScalars();
        int calls = 0;
        Check(!rejector.TryRead(0x1234, () => { calls++; throw new InvalidOperationException("Must not run."); },
            out var value, out _) && !value.HasValue && calls == 0, "Throwing scope must never execute.");
    }

    private static void RejectorSaturates()
    {
        var rejector = new S3RejectingPlacementScalars();
        Check(rejector.Attempts == 0, "Attempts must start at zero.");
        int calls = 0;
        for (int i = 0; i < 1000; i++)
            Check(!rejector.TryRead(0x1234, () => { calls++; return true; }, out var value, out _) && !value.HasValue,
                "Repeated rejection must not yield a value.");
        Check(rejector.Attempts == 1 && calls == 0, "Attempts must saturate at one without invoking scope.");
    }

    private static void ForwarderFalseLifetime()
    {
        var rejector = new S3RejectingPlacementScalars();
        var gate = new object();
        int originalCalls = 0;
        var forwarder = new S3PlacementHelperForwarder((r, id, p, m, a) => { originalCalls++; return 2; }, rejector, gate, () => false);
        Throws<InvalidOperationException>(() => { lock (gate) forwarder.Begin(new IntPtr(0x1234), 1, 2, 3); });
        Check(forwarder.Generation == 0 && forwarder.Samples == 0 && rejector.Attempts == 0 && originalCalls == 0,
            "False lifetime must reject before publishing capture.");
        Check(forwarder.Forward(new IntPtr(0x1234), 5, 1, 2, 3) == 2 && originalCalls == 1 && rejector.Attempts == 0,
            "Rejected Begin must leave subsequent forwarding inactive and readless.");
    }

    private static void ForwarderInactive()
    {
        var rejector = new S3RejectingPlacementScalars();
        int calls = 0;
        (IntPtr Receiver, int Tile, int Player, int Mapper, int Argument5) received = default;
        var forwarder = new S3PlacementHelperForwarder((r, id, p, m, a) => {
            calls++; received = (r, id, p, m, a); return 2;
        }, rejector, new object(), () => false);
        var receiver = new IntPtr(0x12345678);
        int result = forwarder.Forward(receiver, -4509, 8, -17, int.MinValue);
        Check(result == 2 && calls == 1 && received == (receiver, -4509, 8, -17, int.MinValue) &&
            rejector.Attempts == 0 && forwarder.Calls == 0 && forwarder.Samples == 0 &&
            !forwarder.FirstNonzero.HasValue && forwarder.OriginalExceptions == 0,
            "Inactive managed original must run once with raw arguments/result unchanged and no scalar attempt.");
    }

    private static void ForwarderUnlocked()
    {
        var rejector = new S3RejectingPlacementScalars();
        var forwarder = new S3PlacementHelperForwarder((r, id, p, m, a) => 2, rejector, new object(), () => true);
        Throws<InvalidOperationException>(() => forwarder.Begin(new IntPtr(0x1234), 1, 2, 3));
        Check(forwarder.Generation == 0 && rejector.Attempts == 0, "Unlocked Begin must never activate capture.");
    }

    private static void ForwarderException()
    {
        var rejector = new S3RejectingPlacementScalars();
        var failure = new InvalidOperationException("Original managed delegate failure.");
        int calls = 0;
        var forwarder = new S3PlacementHelperForwarder((r, id, p, m, a) => { calls++; throw failure; },
            rejector, new object(), () => false);
        Exception seen = null;
        try { forwarder.Forward(new IntPtr(0x1234), 5, 1, 2, 3); } catch (Exception ex) { seen = ex; }
        Check(ReferenceEquals(seen, failure) && calls == 1 && forwarder.OriginalExceptions == 1 && rejector.Attempts == 0,
            "Inactive forwarding must preserve original exception identity and exactly one invocation.");
    }

    private static string Row(string path = "BepInEx/plugins/Owned/One.dll", string hash = CohortSha) => hash + "  " + path;

    private static void ActualCohort()
    {
        Check(S3PreparedIdentityPolicy.CohortDigestMatches(actualManifestBytes, expectedManifestSha),
            "Actual manifest bytes must match the independently pinned digest argument.");
        Dictionary<string, string> parsed = S3PreparedIdentityPolicy.ParseCohort(actualManifest, S3PreparedIdentityPolicy.ExpectedCohortFiles);
        Check(parsed.Count == 110 && parsed.Count == S3PreparedIdentityPolicy.ExpectedCohortFiles,
            "Actual pinned manifest must contain the complete 110-row cohort (regenerated 2026-11-27).");
    }

    private static void CohortBounds()
    {
        Check(!S3PreparedIdentityPolicy.CohortDigestMatches(null, expectedManifestSha) &&
            !S3PreparedIdentityPolicy.CohortDigestMatches(Array.Empty<byte>(), expectedManifestSha) &&
            !S3PreparedIdentityPolicy.CohortDigestMatches(new byte[512 * 640 + 1], expectedManifestSha) &&
            !S3PreparedIdentityPolicy.CohortDigestMatches(actualManifestBytes, null) &&
            !S3PreparedIdentityPolicy.CohortDigestMatches(actualManifestBytes, "short") &&
            !S3PreparedIdentityPolicy.CohortDigestMatches(actualManifestBytes, new string('G', 64)),
            "Invalid byte/digest bounds and malformed expected hash must refuse.");
        string changedHash = (expectedManifestSha[0] == '0' ? "1" : "0") + expectedManifestSha.Substring(1);
        byte[] changedBytes = (byte[])actualManifestBytes.Clone();
        changedBytes[changedBytes.Length - 1] ^= 1;
        Check(!S3PreparedIdentityPolicy.CohortDigestMatches(actualManifestBytes, changedHash) &&
            !S3PreparedIdentityPolicy.CohortDigestMatches(changedBytes, expectedManifestSha),
            "Well-formed digest mismatch and changed raw bytes must refuse through actual policy.");
        Throws<FormatException>(() => S3PreparedIdentityPolicy.ParseCohort(null, 1));
        Throws<FormatException>(() => S3PreparedIdentityPolicy.ParseCohort("", 1));
        Throws<FormatException>(() => S3PreparedIdentityPolicy.ParseCohort(new string('x', 512 * 640 + 1), 1));
        Throws<FormatException>(() => S3PreparedIdentityPolicy.ParseCohort(Row(), 0));
        Throws<FormatException>(() => S3PreparedIdentityPolicy.ParseCohort(Row(), 513));
        Throws<FormatException>(() => S3PreparedIdentityPolicy.ParseCohort(Row(), 2));
    }

    private static void CohortFormat()
    {
        foreach (string text in new[] { Row(hash: CohortSha.ToUpperInvariant()), Row(hash: new string('g', 64)),
            CohortSha + " " + "BepInEx/plugins/Owned/One.dll", "short", Row(new string('x', 641)) })
            Throws<FormatException>(() => S3PreparedIdentityPolicy.ParseCohort(text, 1));
    }

    private static void CohortDuplicate() => Throws<FormatException>(() => S3PreparedIdentityPolicy.ParseCohort(
        Row() + "\n" + Row(@"bepinex\PLUGINS\owned\ONE.DLL"), 2));

    private static void CohortPaths()
    {
        foreach (string path in new[] { "BepInEx/plugins/../One.dll", "BepInEx/plugins/./One.dll",
            "BepInEx/plugins//One.dll", "BepInEx/plugins/C:/One.dll", "BepInEx/plugins/One\0.dll",
            "Other/One.dll", "BepInEx/plugins/Owned/One.txt", "BepInEx/plugins/ByzantineSelfTest/Self.dll" })
            Throws<FormatException>(() => S3PreparedIdentityPolicy.ParseCohort(Row(path), 1));
    }

    private static bool Range(ulong address = 0x1100, int length = 64, ulong regionBase = 0x1000,
        ulong regionLength = 0x1000, uint state = 0x1000, uint protection = 0x20, uint type = 0x20000) =>
        S3PreparedIdentityPolicy.ExecutableRange(address, length, regionBase, regionLength, state, protection, type);

    private static void RangeValid()
    {
        foreach (uint protection in new uint[] { 0x10, 0x20, 0x40, 0x80 })
            foreach (uint type in new uint[] { 0x20000, 0x1000000 })
                Check(Range(protection: protection, type: type), "Committed executable mapping must qualify.");
        Check(Range(address: 0x1000, regionLength: 64), "Exact region endpoint must qualify.");
    }

    private static void RangePermissions() => Check(!Range(state: 0x2000) && !Range(protection: 0x04) &&
        !Range(protection: 0x120) && !Range(type: 0x40000) && !Range(address: 0x1000, regionLength: 63) &&
        !Range(regionBase: 0x1200), "Uncommitted, guarded, non-executable or incomplete ranges must refuse.");

    private static void RangeBounds() => Check(!Range(address: 0) && !Range(length: 0) && !Range(length: 4097) &&
        !Range(regionBase: 0) && !Range(regionLength: 0) && !Range(address: ulong.MaxValue) &&
        !Range(regionBase: 0x00007ffffffffff0, regionLength: 0x1000), "Zero, overflow and excessive-length ranges must refuse.");

    private static bool Pointers(ulong callback = 0x1000, ulong hook = 0x1000, ulong original = 0x2000,
        ulong trampoline = 0x2000, int size = 128, int displaced = 14, int chain = 1) =>
        S3PreparedIdentityPolicy.PointersConsistent(callback, hook, original, trampoline, size, displaced, chain);

    private static void PointerFailures() => Check(!Pointers(callback: 0) && !Pointers(hook: 0x1001) &&
        !Pointers(original: 0) && !Pointers(trampoline: 0x2001) && !Pointers(callback: 0x2000, hook: 0x2000) &&
        !Pointers(chain: 0) && !Pointers(chain: 2) && !Pointers(size: 0) && !Pointers(size: 4097) &&
        !Pointers(displaced: 0) && !Pointers(displaced: 65) &&
        !Pointers(original: 0x00007ffffffffff0, trampoline: 0x00007ffffffffff0),
        "Pointer identity, bounded displacement and exact single-chain contract must hold.");

    private static byte[] Window()
    {
        var bytes = new byte[S3PreparedIdentityPolicy.TargetWindow];
        for (int i = 0; i < bytes.Length; i++) bytes[i] = (byte)(i + 20);
        return bytes;
    }

    private static void WindowValid()
    {
        byte[] expected = Window();
        Check(S3PreparedIdentityPolicy.TargetWindowUnchanged(expected, (byte[])expected.Clone(), (byte[])expected.Clone(), 14),
            "Independent matching64-byte preimages must qualify.");
    }

    private static void WindowFailures()
    {
        byte[] expected = Window(), before = Window(), after = Window();
        before[0] ^= 1;
        Check(!S3PreparedIdentityPolicy.TargetWindowUnchanged(expected, before, after, 14), "Changed preimage must refuse.");
        before = Window(); after[63] ^= 1;
        Check(!S3PreparedIdentityPolicy.TargetWindowUnchanged(expected, before, after, 14), "Change beyond displaced bytes must still refuse.");
        Check(!S3PreparedIdentityPolicy.TargetWindowUnchanged(null, before, after, 14) &&
            !S3PreparedIdentityPolicy.TargetWindowUnchanged(expected, new byte[63], expected, 14) &&
            !S3PreparedIdentityPolicy.TargetWindowUnchanged(expected, expected, new byte[65], 14) &&
            !S3PreparedIdentityPolicy.TargetWindowUnchanged(expected, expected, expected, 0) &&
            !S3PreparedIdentityPolicy.TargetWindowUnchanged(expected, expected, expected, 65), "Invalid shapes/displacement must refuse.");
    }
}
