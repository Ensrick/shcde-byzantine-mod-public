using System;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;

namespace ByzantineGoodsIntegration
{
    // The existing Armorer is a separate, held source tree. The exact shipped
    // assembly and these signatures/fields are verified before any private hook.
    // A changed dependency requires a new audit; no guessed member fallback.
    internal sealed class ArmorerContract
    {
        // Audited Armorer builds: 0.2.4.1 (installed 2026-10-08), 0.2.5 (FWP-D1-02, built from
        // 1d70ac2a) and 0.2.6 (shared-storage dual path, built from 15a1e8d9: the Frame fields,
        // MediumBatch fields and MediumEconomy methods below are unchanged). The 0.2.6
        // save-reader build keeps the same hook signatures, fields, and method bodies.
        internal const string ArmorerHash = "6da4346cb295eedb21dfd110616fae298e253e59c1748942a91afe3ec8e2156f";
        internal const string ArmorerHash025 = "be1de02329243e16b4508ecce2c065f1d29db85193b1b49e9f43122b8774fd67";
        internal const string ArmorerHash026 = "1248ea94953adfcc3ce404bb63b6f6a90ddd838f1da647d13d585e73b489e58e";
        internal const string ArmorerHash026Reader = "2dd2c25b0708279a6b65449a40e3baaec1420942ca4149634f8e6d641f7c84e2";
        internal static readonly string[] ArmorerHashes =
            { ArmorerHash, ArmorerHash025, ArmorerHash026, ArmorerHash026Reader };
        internal const string ManagedHash = "bc8b6a395f01d48557db413600c8dd8d1fdfd3abdf97bfbbb68a3c56b04fd789";
        internal const BindingFlags Members = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
        internal readonly Type Economy;
        internal readonly FieldInfo Current, Batch, Completed, Picked, Phase, Yield, Carried, Workshop, Owner;
        internal ArmorerContract(Assembly assembly, Type addEvent, params string[] expectedHashes)
        {
            RequireHash(assembly.Location, expectedHashes.Length == 0 ? ArmorerHashes : expectedHashes);
            Economy = assembly.GetType("ByzantineArmorerUI.MediumEconomy", true);
            var frame = Economy.GetNestedType("Frame", BindingFlags.NonPublic) ?? throw new MissingMemberException("MediumEconomy.Frame");
            Current = Field(Economy, "current", frame, true);
            if (!Current.IsDefined(typeof(ThreadStaticAttribute), false)) throw new InvalidDataException("Medium worker frame is no longer thread-local.");
            Batch = Field(frame, "Batch", assembly.GetType("ByzantineArmorerUI.MediumBatch", true));
            Completed = Field(frame, "Completed", typeof(bool)); Picked = Field(frame, "Picked", typeof(bool));
            Phase = Field(Batch.FieldType, "Phase", assembly.GetType("ByzantineArmorerUI.BatchPhase", true));
            Yield = Field(Batch.FieldType, "Yield", typeof(int)); Carried = Field(Batch.FieldType, "Carried", typeof(int));
            Workshop = Field(Batch.FieldType, "Workshop", assembly.GetType("ByzantineArmorerUI.ArmorerIdentity", true));
            Owner = Field(Workshop.FieldType, "Owner", typeof(byte));
            Method("UpdateWorker", typeof(void)); Method("OnAdd", typeof(void), addEvent);
            Method("IsTradeAvailable", typeof(bool), typeof(int).MakeByRefType(), typeof(string).MakeByRefType());
            Method("Trade", typeof(bool), typeof(bool), typeof(int), typeof(string).MakeByRefType());
            Method("ConsumeReserved", typeof(bool), typeof(int), typeof(string), typeof(uint));
        }
        internal MethodInfo Method(string name, Type result, params Type[] arguments)
        {
            var method = Economy.GetMethod(name, Members, null, arguments, null);
            if (method == null || method.IsStatic || method.ReturnType != result) throw new MissingMethodException(Economy.FullName, name);
            return method;
        }
        internal static FieldInfo Field(Type type, string name, Type value, bool isStatic = false)
        {
            var field = type.GetField(name, Members);
            if (field == null || field.FieldType != value || field.IsStatic != isStatic) throw new MissingFieldException(type.FullName, name);
            return field;
        }
        internal static void RequireHash(string file, params string[] expected)
        {
            using (var sha = SHA256.Create())
            using (var stream = File.OpenRead(file))
                if (Array.IndexOf(expected, BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant()) < 0)
                    throw new InvalidDataException("Goods integration contract changed: " + Path.GetFileName(file));
        }
        internal int BatchOwner(object batch) => (byte)Owner.GetValue(Workshop.GetValue(batch));
        internal int BatchPhase(object batch) => Convert.ToInt32(Phase.GetValue(batch));
    }
}
