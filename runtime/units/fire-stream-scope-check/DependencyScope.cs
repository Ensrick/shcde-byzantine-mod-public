using Mono.Cecil;

// Release validation only. No production route, hook or assembly is changed.
internal sealed record DependencyIdentity(string Name, string Version, string Culture,
    string PublicKeyToken, string PublicKey, int Attributes, int HashAlgorithm, string Hash)
{
    private static string Hex(byte[] bytes) => Convert.ToHexString(bytes ?? Array.Empty<byte>());
    internal static DependencyIdentity Read(AssemblyNameReference name) => new(name.Name,
        name.Version.ToString(), name.Culture ?? "", Hex(name.PublicKeyToken), Hex(name.PublicKey),
        (int)name.Attributes, (int)name.HashAlgorithm, Hex(name.Hash));
}

internal sealed record DependencyScopeResult(string Mode, string RuntimeSha256,
    DependencyIdentity RuntimeIdentity, DependencyIdentity BaselineReference,
    DependencyIdentity CandidateReference, int UnchangedOtherReferences);

internal static class DependencyScope
{
    internal const string Se2140Hash = "EF943914B24CF1EEC313FF427E9F34F7CBE8711D1437BC106AB853E4638DEA9B";
    internal const string Se2141Hash = "B170F163E69F7E8F64BDA5874D282F4EB5AE5D9D1852E985ED6BEF194C80D780";
    internal const string Units57Hash = "887916911C05929675F862448EAD6A949C80DBCEB742CB777193DE4FA6A9E8EC";
    private const string SeName = "SHCDESE";
    private const string V0 = "2.14.0.0", V1 = "2.14.1.0";

    private static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException("Dependency scope: " + message);
    }

    private static bool PlainSe(DependencyIdentity value) => value.Name == SeName &&
        value.Culture == "" && value.PublicKeyToken == "" && value.PublicKey == "" && value.Attributes == 0;

    internal static DependencyScopeResult Validate(DependencyIdentity[] before, DependencyIdentity[] after,
        DependencyIdentity runtime, string runtimeSha256, string baselineSha256, string baselineVersion)
    {
        Require(PlainSe(runtime), "runtime SE name/culture/public-key identity differs from the pinned unsigned assembly");
        Require((runtime.Version == V0 && runtimeSha256 == Se2140Hash) ||
                (runtime.Version == V1 && runtimeSha256 == Se2141Hash), "unknown runtime SE version/hash");
        Require(before.GroupBy(x => x.Name, StringComparer.Ordinal).All(g => g.Count() == 1) &&
                after.GroupBy(x => x.Name, StringComparer.Ordinal).All(g => g.Count() == 1), "duplicate assembly reference name");
        var oldSe = before.Where(x => x.Name == SeName).ToArray();
        var newSe = after.Where(x => x.Name == SeName).ToArray();
        Require(oldSe.Length == 1 && newSe.Length == 1, "exactly one SE reference required in each assembly");
        Require(PlainSe(oldSe[0]) && PlainSe(newSe[0]), "SE reference name/culture/public-key identity changed");
        Require((oldSe[0].Version == V0 || oldSe[0].Version == V1) && newSe[0].Version == runtime.Version,
                "reference SE version is unknown or does not match the physically verified runtime");
        var oldOther = before.Where(x => x.Name != SeName).OrderBy(x => x.Name, StringComparer.Ordinal).ToArray();
        var newOther = after.Where(x => x.Name != SeName).OrderBy(x => x.Name, StringComparer.Ordinal).ToArray();
        Require(oldOther.SequenceEqual(newOther), "unrelated assembly reference added, removed or changed");
        string mode;
        if (oldSe[0] == newSe[0]) mode = "exact references";
        else
        {
            Require(baselineSha256 == Units57Hash && baselineVersion == "0.1.57.0", "SE transition requires the exact installed 0.1.57 baseline");
            Require(runtime.Version == V1 && oldSe[0].Version == V0 && newSe[0].Version == V1 &&
                    oldSe[0] with { Version = V1 } == newSe[0], "only verified SE 2.14.0 to 2.14.1 version transition is allowed");
            mode = "verified SE 2.14.0 to 2.14.1 reference transition";
        }
        return new(mode, runtimeSha256, runtime, oldSe[0], newSe[0], oldOther.Length);
    }

    // Exercise the actual validator using the loaded baseline's reference metadata.
    // These are metadata mutation cases, not gameplay or ABI-linkability claims.
    internal static string[] SelfCheck(DependencyIdentity[] actualBefore, DependencyIdentity actualRuntime)
    {
        var cases = new List<string>();
        var oldSe = actualBefore.Single(x => x.Name == SeName);
        var before = actualBefore.Select(x => x.Name == SeName ? x with { Version = V0 } : x).ToArray();
        DependencyIdentity[] Candidate(DependencyIdentity se) => before.Select(x => x.Name == SeName ? se : x).ToArray();
        var se0 = oldSe with { Version = V0 }; var se1 = oldSe with { Version = V1 };
        var runtime0 = actualRuntime with { Version = V0 }; var runtime1 = actualRuntime with { Version = V1 };
        void Pass(string name, DependencyIdentity[] b, DependencyIdentity[] a, DependencyIdentity runtime, string hash,
            string baselineHash = Units57Hash, string baselineVersion = "0.1.57.0")
        {
            Validate(b, a, runtime, hash, baselineHash, baselineVersion); cases.Add("PASS " + name);
        }
        void Reject(string name, DependencyIdentity[] b, DependencyIdentity[] a, DependencyIdentity runtime, string hash,
            string baselineHash = Units57Hash, string baselineVersion = "0.1.57.0")
        {
            bool rejected = false;
            try { Validate(b, a, runtime, hash, baselineHash, baselineVersion); }
            catch (InvalidOperationException) { rejected = true; }
            Require(rejected, "self-check accepted forbidden change: " + name); cases.Add("REJECT " + name);
        }
        Pass("exact 2.14.0 references", before, Candidate(se0), runtime0, Se2140Hash);
        Pass("exact 2.14.1 references", Candidate(se1), Candidate(se1), runtime1, Se2141Hash);
        Pass("verified 2.14.0 to 2.14.1 reference", before, Candidate(se1), runtime1, Se2141Hash);
        Reject("unknown runtime hash", before, Candidate(se1), runtime1, new string('0', 64));
        Reject("runtime version/hash mismatch", before, Candidate(se0), runtime0, Se2141Hash);
        Reject("unknown runtime version", before, Candidate(se1), runtime1 with { Version = "2.14.2.0" }, Se2141Hash);
        Reject("runtime name changed", before, Candidate(se1), runtime1 with { Name = "other" }, Se2141Hash);
        Reject("runtime culture changed", before, Candidate(se1), runtime1 with { Culture = "el-GR" }, Se2141Hash);
        Reject("runtime token changed", before, Candidate(se1), runtime1 with { PublicKeyToken = "0011223344556677" }, Se2141Hash);
        Reject("runtime public key changed", before, Candidate(se1), runtime1 with { PublicKey = "01" }, Se2141Hash);
        Reject("runtime flags changed", before, Candidate(se1), runtime1 with { Attributes = 1 }, Se2141Hash);
        Reject("candidate unknown SE version", before, Candidate(se1 with { Version = "2.14.2.0" }), runtime1, Se2141Hash);
        Reject("baseline unknown SE version", Candidate(se0 with { Version = "2.12.0.0" }), Candidate(se1), runtime1, Se2141Hash);
        Reject("SE downgrade", Candidate(se1), Candidate(se0), runtime0, Se2140Hash);
        Reject("candidate/runtime version mismatch", before, Candidate(se0), runtime1, Se2141Hash);
        Reject("transition wrong baseline hash", before, Candidate(se1), runtime1, Se2141Hash, new string('0', 64));
        Reject("transition wrong baseline version", before, Candidate(se1), runtime1, Se2141Hash, Units57Hash, "0.1.56.0");
        Reject("reference culture changed", before, Candidate(se1 with { Culture = "el-GR" }), runtime1, Se2141Hash);
        Reject("reference token changed", before, Candidate(se1 with { PublicKeyToken = "0011223344556677" }), runtime1, Se2141Hash);
        Reject("reference flags changed", before, Candidate(se1 with { Attributes = 1 }), runtime1, Se2141Hash);
        Reject("reference hash metadata changed", before, Candidate(se1 with { Hash = "01" }), runtime1, Se2141Hash);
        Reject("missing SE reference", before, before.Where(x => x.Name != SeName).ToArray(), runtime0, Se2140Hash);
        Reject("duplicate SE reference", before, Candidate(se0).Append(se0).ToArray(), runtime0, Se2140Hash);
        var other = before.First(x => x.Name != SeName);
        Reject("unrelated dependency version changed", before, Candidate(se1).Select(x => x == other ? x with { Version = "9.9.9.9" } : x).ToArray(), runtime1, Se2141Hash);
        Reject("unrelated dependency removed", before, Candidate(se1).Where(x => x != other).ToArray(), runtime1, Se2141Hash);
        Reject("unrelated dependency added", before, Candidate(se1).Append(other with { Name = "unexpected" }).ToArray(), runtime1, Se2141Hash);
        return cases.ToArray();
    }
}
