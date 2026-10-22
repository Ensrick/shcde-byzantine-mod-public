// SOURCE ONLY: unbuilt and unrun. Link the actual candidate comparer into the future host.
// Supplied methods are inspected as metadata only; none is invoked or used to construct a Hook.
using System;
using System.Reflection;
using System.Security.Cryptography;
using ByzantineSelfTest;
using UnityEngine;
using Spec = ByzantineSelfTest.DdsFactoryLoadedBodies.Spec;
using Local = ByzantineSelfTest.DdsFactoryLoadedBodies.Local;

internal static class UnitySerializedBodyCases
{
    internal const int CaseCount = 24;
    private const string CoreIdentity = "UnityEngine.CoreModule, Version=0.0.0.0, Culture=neutral, PublicKeyToken=null";
    private const string CoreMvid = "806021f9-55ec-43bb-97cd-1adca41e00da";
    private const string Owner = "UnityEngine.Texture2D";
    private static readonly string[] Names = { "LoadRawTextureData", "Apply" };
    private static readonly int[] CanonicalTokens = { 0x06001153, 0x0600115a };
    private static readonly int[] RewrittenTokens = { 0x06001154, 0x0600115b };
    private static readonly string[] CanonicalHashes = {
        "97d85a5848ebcfeddcf305e53682396f7d2c6c2ca0d2ca1d66b275867b1d415e",
        "aa8ac533f8bcdfa3e1411e148e5a5a8923dc3c383a0aa242c94d7356b442933a"
    };
    private static readonly string[] RewrittenHashes = {
        "73c1797ec81687b1ea11448f0015334182e2b600d388c74a741f38c39606eeb4",
        "cfefac3b7564204db8d12ee4e7a6270e30e5d64b48d75a11067a68b3bbf42167"
    };

    // The host pins both frozen PE inputs before loading. Order is Raw(IntPtr,int), Apply(bool,bool).
    // typeof(Texture2D) and the linked production helper must bind to the rewritten CoreModule.
    internal static int Run(MethodInfo[] rewritten, MethodInfo[] canonical)
    {
        ValidateInputs(rewritten, canonical);
        FieldInfo field = typeof(DdsFactoryLoadedBodies).GetField("Bodies", BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.DeclaredOnly);
        Check(field != null && field.FieldType == typeof(Spec[]), "production-table");
        Spec[] bodies = (Spec[])field.GetValue(null); // Fixture-only inspection; never mutate the production table.
        Check(bodies != null && bodies.Length == 11, "production-table-count");
        int passed = 0;
        for (int i = 0; i < 2; i++)
        {
            Spec expected = bodies[4 + i];
            Check(expected != null && expected.Assembly == CoreIdentity && expected.Mvid == CoreMvid &&
                expected.Owner == Owner && expected.Token == RewrittenTokens[i] && expected.IlHash == RewrittenHashes[i], "production-selected-row");
            string label = i == 0 ? "raw" : "apply";
            Local[] locals = Locals(i);
            passed += Accept(label + "-rewritten-production", rewritten[i], expected, locals);
            passed += Refuse(label + "-canonical-original", canonical[i], expected, locals, "identity-or-signature");
            passed += Refuse(label + "-canonical-token-on-rewritten", rewritten[i], Copy(expected, token: CanonicalTokens[i]), locals, "identity-or-signature");
            passed += Refuse(label + "-canonical-hash-on-rewritten", rewritten[i], Copy(expected, ilHash: CanonicalHashes[i]), locals, "raw-il-or-header");
            passed += Refuse(label + "-local-token", rewritten[i], Copy(expected, localToken: expected.LocalToken + 1), locals, "raw-il-or-header");
            passed += Refuse(label + "-local-blob", rewritten[i], Copy(expected, localHash: new string('0', 64)), locals, "raw-local-signature");
            Local[] wrongLocals = Locals(i); wrongLocals[0] = new Local(typeof(int), false);
            passed += Refuse(label + "-local-type", rewritten[i], expected, wrongLocals, "local-type-or-pinned");
            passed += Refuse(label + "-header-max-stack", rewritten[i], Copy(expected, maximum: expected.Maximum + 1), locals, "raw-il-or-header");
            passed += Refuse(label + "-attributes", rewritten[i], Copy(expected, attributes: expected.Attributes ^ (int)MethodAttributes.Static), locals, "identity-or-signature");
            passed += Refuse(label + "-declared-owner", rewritten[i], Copy(expected, owner: "UnityEngine.Texture"), locals, "identity-or-signature");
            passed += Refuse(label + "-module-mvid", rewritten[i], Copy(expected, mvid: Guid.Empty.ToString()), locals, "identity-or-signature");
            Type[] wrongArguments = (Type[])expected.Arguments.Clone(); wrongArguments[0] = typeof(string);
            passed += Refuse(label + "-reflection-argument-type", rewritten[i], Copy(expected, arguments: wrongArguments), locals, "parameter-type-or-modifiers");
        }
        Check(passed == CaseCount, "case-count");
        Console.WriteLine("DDS_UNITY_SERIALIZED_SUMMARY cases=" + CaseCount + " passed=" + passed + " target_calls=0 hook_constructors=0 boundary=two-frozen-metadata-bodies");
        return passed;
    }

    private static void ValidateInputs(MethodInfo[] rewritten, MethodInfo[] canonical)
    {
        Check(rewritten != null && canonical != null && rewritten.Length == 2 && canonical.Length == 2, "input-count");
        Check(rewritten[0] != null && canonical[0] != null, "input-method");
        Module current = rewritten[0].Module, original = canonical[0].Module;
        Check(current == typeof(Texture2D).Module && current != original, "host-rewritten-binding");
        foreach (Module module in new[] { current, original })
            Check(module == module.Assembly.ManifestModule && module.Assembly.FullName == CoreIdentity &&
                module.ModuleVersionId == new Guid(CoreMvid), "input-module");
        for (int i = 0; i < 2; i++)
        {
            ValidateMethod(rewritten[i], current, i, RewrittenTokens[i], RewrittenHashes[i]);
            ValidateMethod(canonical[i], original, i, CanonicalTokens[i], CanonicalHashes[i]);
            Check(rewritten[i].DeclaringType == typeof(Texture2D) && canonical[i].DeclaringType != typeof(Texture2D), "input-type-identity");
        }
    }

    private static void ValidateMethod(MethodInfo method, Module module, int index, int token, string hash)
    {
        Check(method != null && method.Module == module && method.DeclaringType != null && method.DeclaringType.Module == module &&
            method.DeclaringType.FullName == Owner && method.Name == Names[index] && method.MetadataToken == token &&
            method.ReturnType.FullName == "System.Void" && !method.IsStatic && !method.IsGenericMethod && !method.ContainsGenericParameters, "input-label");
        ParameterInfo[] parameters = method.GetParameters();
        Type[] arguments = index == 0 ? new[] { typeof(IntPtr), typeof(int) } : new[] { typeof(bool), typeof(bool) };
        Check(parameters.Length == arguments.Length, "input-arguments");
        for (int i = 0; i < arguments.Length; i++) Check(parameters[i].ParameterType.FullName == arguments[i].FullName, "input-argument-label");
        MethodBody body = method.GetMethodBody();
        Check(body != null, "input-body");
        byte[] il = body.GetILAsByteArray();
        Check(il != null && il.Length == (index == 0 ? 89 : 32) && Hash(il) == hash, "input-frozen-il");
    }

    private static Local[] Locals(int index)
    {
        return index == 0 ? new[] { new Local(typeof(bool), false), new Local(typeof(bool), false), new Local(typeof(bool), false) }
            : new[] { new Local(typeof(bool), false) };
    }

    private static int Accept(string label, MethodInfo method, Spec expected, Local[] locals)
    {
        DdsFactoryLoadedBodies.Require(method, expected, locals);
        Console.WriteLine("DDS_UNITY_SERIALIZED_CASE " + label + " PASS");
        return 1;
    }

    private static int Refuse(string label, MethodInfo method, Spec expected, Local[] locals, string mismatch)
    {
        try { DdsFactoryLoadedBodies.Require(method, expected, locals); }
        catch (DdsLoadedBodyRefusal refusal)
        {
            Check(refusal.Reason == "body-refused:" + expected.Owner + ":" + expected.Token.ToString("x8") + ":" + mismatch, label + "-reason");
            Console.WriteLine("DDS_UNITY_SERIALIZED_CASE " + label + " PASS");
            return 1;
        }
        throw new InvalidOperationException("Unity serialized-body refusal absent: " + label);
    }

    // Same constructor-copy idiom as the existing SignatureCases fixture. Only a named expectation changes.
    private static Spec Copy(Spec s, int? token = null, string ilHash = null, int? localToken = null, string localHash = null,
        int? maximum = null, int? attributes = null, string owner = null, string mvid = null, Type[] arguments = null)
    {
        return new Spec(s.Assembly, mvid ?? s.Mvid, owner ?? s.Owner, token ?? s.Token, s.Signature, attributes ?? s.Attributes,
            s.Implementation, s.Size, ilHash ?? s.IlHash, maximum ?? s.Maximum, s.InitLocals, localToken ?? s.LocalToken, s.Clauses,
            s.Convention, localHash ?? s.LocalSignatureHash, s.Result, arguments ?? s.Arguments);
    }

    private static void Check(bool value, string label)
    { if (!value) throw new InvalidOperationException("Unity serialized-body fixture assertion failed: " + label); }
    private static string Hash(byte[] data)
    { using (SHA256 sha = SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(data)).Replace("-", "").ToLowerInvariant(); }
}
