using System;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using MonoMod.RuntimeDetour;
using Pfim;
using UnityEngine;

namespace ByzantineSelfTest
{
    // PRIVATE and inert. Exact original bytes only; there is no loader-token map.
    // A failure precedes EVERY Hook constructor. This does not hash a loaded image.
    internal sealed class DdsLoadedBodyRefusal : InvalidOperationException
    {
        internal readonly string Reason;
        internal DdsLoadedBodyRefusal(string owner, int token, string mismatch)
            : base("DDS loaded-body preflight refused.")
        {
            // All production owner/mismatch values are fixed table/code constants.
            // No exception text, paths, inner exceptions or arbitrary serialization.
            string boundedOwner = (owner ?? "unknown");
            if (boundedOwner.Length > 72) boundedOwner = boundedOwner.Substring(0, 72);
            string boundedClass = mismatch ?? "unknown";
            if (boundedClass.Length > 32) boundedClass = boundedClass.Substring(0, 32);
            Reason = "body-refused:" + boundedOwner + ":" + token.ToString("x8") + ":" + boundedClass;
        }
    }

    internal static class DdsFactoryLoadedBodies
    {
        internal sealed class Local
        {
            internal readonly Type Type;
            internal readonly bool Pinned;
            internal Local(Type type, bool pinned) { Type = type; Pinned = pinned; }
        }
        internal sealed class Clause
        {
            internal readonly int Flags, TryOffset, TryLength, HandlerOffset, HandlerLength, FilterOffset, CatchToken;
            internal readonly Type CatchType;
            internal Clause(int flags, int start, int length, int handler, int handlerLength, int filter, int token, Type type)
            { Flags = flags; TryOffset = start; TryLength = length; HandlerOffset = handler; HandlerLength = handlerLength; FilterOffset = filter; CatchToken = token; CatchType = type; }
        }
        internal sealed class Spec
        {
            internal readonly string Assembly, Mvid, Owner, Signature, IlHash, LocalSignatureHash;
            internal readonly Type Result;
            internal readonly Type[] Arguments;
            internal readonly int Convention;
            internal readonly int Token, Attributes, Implementation, Size, Maximum, LocalToken;
            internal readonly bool InitLocals;
            internal readonly Clause[] Clauses;
            internal Spec(string assembly, string mvid, string owner, int token, string signature, int attributes,
                int implementation, int size, string ilHash, int maximum, bool initLocals, int localToken, Clause[] clauses,
                int convention, string localSignatureHash, Type result, Type[] arguments)
            { Assembly = assembly; Mvid = mvid; Owner = owner; Token = token; Signature = signature; Attributes = attributes;
              Implementation = implementation; Size = size; IlHash = ilHash; Maximum = maximum; InitLocals = initLocals;
              LocalToken = localToken; Clauses = clauses; Convention = convention;
              LocalSignatureHash = localSignatureHash; Result = result; Arguments = arguments; }
        }

        // Generated only from pinned original PE bodies plus the existing snapshots.
        // CoreModule only: exact BepInEx 5.4.23.5 Application..cctor insertion and Cecil 0.10.4 write.
        // Canonical Raw token 06001153 / IL 97d85a5848ebcfeddcf305e53682396f7d2c6c2ca0d2ca1d66b275867b1d415e;
        // canonical Apply token 0600115a / IL aa8ac533f8bcdfa3e1411e148e5a5a8923dc3c383a0aa242c94d7356b442933a.
        // Only these two runtime expectations differ. All signature/header/local/EH predicates remain exact.
        // No token fallback, raw-byte normalization, or loaded whole-image hash claim.
        private static readonly Spec[] Bodies = {
            new Spec("ByzantineUnits, Version=0.1.74.0, Culture=neutral, PublicKeyToken=null", "a4a3d07f-d625-4070-92e2-9c414c223332", "ByzantineTroopDds.DdsTexture", 0x6000031, "UnityEngine.Texture2D ByzantineTroopDds.DdsTexture::Upload(System.Byte[],System.Int32,System.Int32,System.String)", 150, 0, 451, "00fc11cc4d5ec60d9c09020b65bd272ddbf5f417874dbe82acbde63dd55aac35", 3, true, 0x11000019, new Clause[] { new Clause(0, 169, 31, 200, 13, -1, 16777253, typeof(Exception)), new Clause(2, 169, 46, 215, 12, -1, 0, null), new Clause(0, 19, 387, 406, 32, -1, 16777253, typeof(Exception)), new Clause(2, 19, 419, 438, 10, -1, 0, null) }, 1, "448f8048aa08bcc44a64fcc49e31c8e35d1dd0424358331c5ab25387c055b5fb", typeof(Texture2D), new Type[] { typeof(byte[]), typeof(int), typeof(int), typeof(string) }),
            new Spec("ByzantinePreview, Version=0.1.15.0, Culture=neutral, PublicKeyToken=null", "88586319-879d-41d1-b113-39dbc535a516", "ByzantineTroopDds.DdsTexture", 0x6000013, "UnityEngine.Texture2D ByzantineTroopDds.DdsTexture::Upload(System.Byte[],System.Int32,System.Int32,System.String)", 150, 0, 451, "926d9bcc5a5607929c830db84ef66782c678542fd9c367917defc9197177e4a7", 3, true, 0x11000008, new Clause[] { new Clause(0, 169, 31, 200, 13, -1, 16777241, typeof(Exception)), new Clause(2, 169, 46, 215, 12, -1, 0, null), new Clause(0, 19, 387, 406, 32, -1, 16777241, typeof(Exception)), new Clause(2, 19, 419, 438, 10, -1, 0, null) }, 1, "cf8bef8b7d951ffb64ec30672d56742a15022ba2c253ffa5c39b7522ce0b4ed0", typeof(Texture2D), new Type[] { typeof(byte[]), typeof(int), typeof(int), typeof(string) }),
            new Spec("SHCDESE, Version=2.14.3.0, Culture=neutral, PublicKeyToken=null", "aab7af1d-dabf-4f55-a7a6-dd67c8f06853", "SHCDESE.Extensions.TextureExtensions", 0x6000503, "UnityEngine.Texture2D SHCDESE.Extensions.TextureExtensions::LoadDds(System.Byte[])", 150, 0, 393, "5c6dd6a9fed67aa71540c230b9cd0943df6fa843adbfcbdfc0ca59f1f3414744", 5, true, 0x1100012a, new Clause[] { new Clause(2, 302, 17, 319, 8, -1, 0, null), new Clause(2, 14, 326, 340, 10, -1, 0, null), new Clause(0, 2, 348, 350, 40, -1, 16777295, typeof(Exception)) }, 1, "9b5876d7b56960586d81669aaf37e773e3986953658ab87bfc4c3134a340d5c4", typeof(Texture2D), new Type[] { typeof(byte[]) }),
            new Spec("Pfim, Version=0.11.4.0, Culture=neutral, PublicKeyToken=c0ebc20d008ae134", "679109de-736b-4814-9549-a25804720658", "Pfim.Dds", 0x6000029, "Pfim.Dds Pfim.Dds::Create(System.Byte[],Pfim.PfimConfig)", 150, 0, 13, "f617b1781bea710748df720017c95013381bf26e32f14fef98cb977d0d978b36", 8, false, 0x0, new Clause[] {  }, 1, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", typeof(Dds), new Type[] { typeof(byte[]), typeof(PfimConfig) }),
            new Spec("UnityEngine.CoreModule, Version=0.0.0.0, Culture=neutral, PublicKeyToken=null", "806021f9-55ec-43bb-97cd-1adca41e00da", "UnityEngine.Texture2D", 0x6001154, "System.Void UnityEngine.Texture2D::LoadRawTextureData(System.IntPtr,System.Int32)", 134, 0, 89, "73c1797ec81687b1ea11448f0015334182e2b600d388c74a741f38c39606eeb4", 3, true, 0x11000048, new Clause[] {  }, 33, "4ceee7c0ba3b8b16f0244c553530eaadd058522fc453a1195c565994d59698c1", typeof(void), new Type[] { typeof(IntPtr), typeof(int) }),
            new Spec("UnityEngine.CoreModule, Version=0.0.0.0, Culture=neutral, PublicKeyToken=null", "806021f9-55ec-43bb-97cd-1adca41e00da", "UnityEngine.Texture2D", 0x600115b, "System.Void UnityEngine.Texture2D::Apply(System.Boolean,System.Boolean)", 134, 0, 32, "cfefac3b7564204db8d12ee4e7a6270e30e5d64b48d75a11067a68b3bbf42167", 3, true, 0x11000004, new Clause[] {  }, 33, "7f76ae895ecf5e311b9dfe58734f6f4f3f180d3910b7d4c9b386402548d91452", typeof(void), new Type[] { typeof(bool), typeof(bool) }),
            new Spec("MonoMod.RuntimeDetour, Version=22.1.29.1, Culture=neutral, PublicKeyToken=null", "4e2760c7-517c-4ea7-9c63-3d67e84b319f", "MonoMod.RuntimeDetour.Hook", 0x6000087, "System.Void MonoMod.RuntimeDetour.Hook::.ctor(System.Reflection.MethodBase,System.Delegate,MonoMod.RuntimeDetour.HookConfig)", 6278, 0, 22, "87b0ca4ec5e67133f73632626d791c9bd9a48b91d09fe058b5a6a66482b2d9d6", 8, false, 0x0, new Clause[] {  }, 33, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", typeof(void), new Type[] { typeof(MethodBase), typeof(Delegate), typeof(HookConfig) }),
            new Spec("MonoMod.RuntimeDetour, Version=22.1.29.1, Culture=neutral, PublicKeyToken=null", "4e2760c7-517c-4ea7-9c63-3d67e84b319f", "MonoMod.RuntimeDetour.Hook", 0x600007d, "System.Void MonoMod.RuntimeDetour.Hook::.ctor(System.Reflection.MethodBase,System.Reflection.MethodInfo,System.Object,MonoMod.RuntimeDetour.HookConfig&)", 6278, 0, 1188, "0455a3fd488fccadbf20b91597e96971441f9a4e550e5db309cc0ad380a55d89", 7, true, 0x11000024, new Clause[] { new Clause(2, 603, 136, 739, 12, -1, 0, null), new Clause(2, 889, 167, 1056, 12, -1, 0, null) }, 33, "72af47e74361605bbe7eb1cff22dded100a0cc2d1388704f15e6dc1f9b4733f0", typeof(void), new Type[] { typeof(MethodBase), typeof(MethodInfo), typeof(object), typeof(HookConfig).MakeByRefType() }),
            new Spec("MonoMod.RuntimeDetour, Version=22.1.29.1, Culture=neutral, PublicKeyToken=null", "4e2760c7-517c-4ea7-9c63-3d67e84b319f", "MonoMod.RuntimeDetour.Hook", 0x600009b, "System.Void MonoMod.RuntimeDetour.Hook::Apply()", 486, 0, 96, "c7cb7dde5f12bac684d7baa6eace46a27e5cffdca4e8aba286ef11322ed5985e", 5, true, 0x0, new Clause[] {  }, 33, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", typeof(void), new Type[] {  }),
            new Spec("MonoMod.RuntimeDetour, Version=22.1.29.1, Culture=neutral, PublicKeyToken=null", "4e2760c7-517c-4ea7-9c63-3d67e84b319f", "MonoMod.RuntimeDetour.Hook", 0x600007a, "System.Boolean MonoMod.RuntimeDetour.Hook::get_IsValid()", 2534, 0, 12, "d3310d55c9df1925617b8306a7424ca3f2d4ec509f0fd327f16bc2c627d2227b", 8, false, 0x0, new Clause[] {  }, 33, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", typeof(bool), new Type[] {  }),
            new Spec("MonoMod.RuntimeDetour, Version=22.1.29.1, Culture=neutral, PublicKeyToken=null", "4e2760c7-517c-4ea7-9c63-3d67e84b319f", "MonoMod.RuntimeDetour.Hook", 0x600007b, "System.Boolean MonoMod.RuntimeDetour.Hook::get_IsApplied()", 2534, 0, 12, "52cb2e4ede01fc5a15b3b14ab23d24e6b02b3b274713d938f9507b6724365815", 8, false, 0x0, new Clause[] {  }, 33, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", typeof(bool), new Type[] {  }),
        };

        internal static void RequireAll(MethodInfo[] targets)
        {
            if (targets == null || targets.Length != 6) throw new InvalidOperationException("DDS loaded-body target count differs.");
            for (int i = 0; i < targets.Length; i++) Require(targets[i], i);
            Module module = typeof(Hook).Module;
            for (int i = 6; i < Bodies.Length; i++)
            {
                MethodBase method;
                try { method = module.ResolveMethod(Bodies[i].Token); }
                catch (Exception) { throw Refusal(Bodies[i], "method-resolution-unavailable"); }
                Require(method, i);
            }
            FieldInfo manual = typeof(HookConfig).GetField("ManualApply", BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly);
            if (manual == null || manual.Module != module || manual.DeclaringType != typeof(HookConfig) ||
                manual.MetadataToken != 0x04000038 || manual.FieldType != typeof(bool) || manual.IsInitOnly || manual.IsLiteral)
                throw new DdsLoadedBodyRefusal("MonoMod.RuntimeDetour.HookConfig", 0x04000038, "manual-apply-field");
        }

        private static void Require(MethodBase method, int index)
        {
            if (method == null) throw Refusal(Bodies[index], "method-unavailable");
            try { Require(method, Bodies[index], Locals(index, method.Module)); }
            catch (DdsLoadedBodyRefusal) { throw; }
            catch (Exception) { throw Refusal(Bodies[index], "metadata-api-unavailable"); }
        }

        // The fixture host links this actual comparer; it may provide a fixture's
        // expected body and change one expectation. Production uses ONLY Bodies[11].
        internal static void Require(MethodBase method, Spec expected, Local[] locals)
        {
            if (expected == null || locals == null) throw new ArgumentNullException("expected body");
            if (method == null || method.DeclaringType == null || method.Module != method.DeclaringType.Module ||
                method.Module != method.Module.Assembly.ManifestModule || method.Module.Assembly.FullName != expected.Assembly ||
                method.Module.ModuleVersionId != new Guid(expected.Mvid) || method.DeclaringType.FullName != expected.Owner ||
                method.MetadataToken != expected.Token || method.IsGenericMethod || method.ContainsGenericParameters ||
                (int)method.Attributes != expected.Attributes || (int)method.GetMethodImplementationFlags() != expected.Implementation ||
                (int)method.CallingConvention != expected.Convention ||
                Signature(method) != expected.Signature)
                throw Refusal(expected, "identity-or-signature");
            RequireSignature(method, expected);
            MethodBody body = method.GetMethodBody();
            if (body == null) throw Refusal(expected, "body-unavailable");
            byte[] il = body.GetILAsByteArray();
            if (il == null || il.Length != expected.Size || Hash(il) != expected.IlHash ||
                body.MaxStackSize != expected.Maximum || body.InitLocals != expected.InitLocals ||
                body.LocalSignatureMetadataToken != expected.LocalToken)
                throw Refusal(expected, "raw-il-or-header");
            byte[] localSignature = expected.LocalToken == 0 ? new byte[0] : method.Module.ResolveSignature(expected.LocalToken);
            if (localSignature == null || Hash(localSignature) != expected.LocalSignatureHash)
                throw Refusal(expected, "raw-local-signature");
            if (body.LocalVariables.Count != locals.Length) throw Refusal(expected, "local-count");
            for (int i = 0; i < locals.Length; i++)
            {
                LocalVariableInfo actual = body.LocalVariables[i];
                if (actual.LocalIndex != i || actual.LocalType != locals[i].Type || actual.IsPinned != locals[i].Pinned)
                    throw Refusal(expected, "local-type-or-pinned");
            }
            if (body.ExceptionHandlingClauses.Count != expected.Clauses.Length)
                throw Refusal(expected, "eh-count");
            for (int i = 0; i < expected.Clauses.Length; i++)
            {
                ExceptionHandlingClause actual = body.ExceptionHandlingClauses[i]; Clause clause = expected.Clauses[i];
                if ((int)actual.Flags != clause.Flags || actual.TryOffset != clause.TryOffset || actual.TryLength != clause.TryLength ||
                    actual.HandlerOffset != clause.HandlerOffset || actual.HandlerLength != clause.HandlerLength ||
                    (clause.Flags == 1 && actual.FilterOffset != clause.FilterOffset) ||
                    (clause.Flags == 0 && (actual.CatchType != clause.CatchType || method.Module.ResolveType(clause.CatchToken) != clause.CatchType)))
                    throw Refusal(expected, "eh-clause");
            }
        }

        private static DdsLoadedBodyRefusal Refusal(Spec spec, string mismatch)
        { return new DdsLoadedBodyRefusal(spec.Owner, spec.Token, mismatch); }

        private static void RequireSignature(MethodBase method, Spec expected)
        {
            // Runtime contract: exact decoded types, counts, order and empty custom modifiers.
            // Original MethodDef blobs remain frozen static provenance; Mono does not
            // support Module.ResolveSignature for MethodDef (0x06) tokens.
            ParameterInfo[] parameters = method.GetParameters();
            MethodInfo info = method as MethodInfo;
            if ((info == null ? typeof(void) : info.ReturnType) != expected.Result || parameters.Length != expected.Arguments.Length)
                throw Refusal(expected, "signature-type-identity");
            if (info != null && (info.ReturnParameter.GetRequiredCustomModifiers().Length != 0 || info.ReturnParameter.GetOptionalCustomModifiers().Length != 0))
                throw Refusal(expected, "return-modifiers");
            for (int i = 0; i < parameters.Length; i++)
                if (parameters[i].ParameterType != expected.Arguments[i] || parameters[i].GetRequiredCustomModifiers().Length != 0 || parameters[i].GetOptionalCustomModifiers().Length != 0)
                    throw Refusal(expected, "parameter-type-or-modifiers");
        }

        private static string Signature(MethodBase method)
        {
            ParameterInfo[] parameters = method.GetParameters(); string[] arguments = new string[parameters.Length];
            for (int i = 0; i < parameters.Length; i++) arguments[i] = parameters[i].ParameterType.FullName;
            MethodInfo info = method as MethodInfo;
            return (info == null ? "System.Void" : info.ReturnType.FullName) + " " + method.DeclaringType.FullName +
                "::" + method.Name + "(" + string.Join(",", arguments) + ")";
        }

        private static string Hash(byte[] il)
        {
            using (SHA256 hash = SHA256.Create())
                return BitConverter.ToString(hash.ComputeHash(il)).Replace("-", "").ToLowerInvariant();
        }

        // Only the owner's two private local types need token resolution. External
        // local types use explicit typeof, so an alternate assembly/name cannot pass.
        private static Type OwnerLocal(Module module, int token, string name)
        {
            Type type = module.ResolveType(token);
            if (type.Module != module || type.MetadataToken != token || type.FullName != name)
                throw new DdsLoadedBodyRefusal(name, token, "owner-local-identity");
            return type;
        }
        private static Local[] Locals(int index, Module module)
        {
            switch (index)
            {
                case 0: return new Local[] { new Local(typeof(Texture2D), false), new Local(OwnerLocal(module, 0x2000018, "ByzantineTroopDds.ArtOperation"), false), new Local(OwnerLocal(module, 0x200000c, "ByzantineTroopDds.DdsInfo"), false), new Local(typeof(TextureFormat), false), new Local(OwnerLocal(module, 0x2000018, "ByzantineTroopDds.ArtOperation"), false), new Local(typeof(Exception), false), new Local(typeof(Texture2D), false), new Local(typeof(Exception), false) };
                case 1: return new Local[] { new Local(typeof(Texture2D), false), new Local(OwnerLocal(module, 0x2000012, "ByzantineTroopDds.ArtOperation"), false), new Local(OwnerLocal(module, 0x2000006, "ByzantineTroopDds.DdsInfo"), false), new Local(typeof(TextureFormat), false), new Local(OwnerLocal(module, 0x2000012, "ByzantineTroopDds.ArtOperation"), false), new Local(typeof(Exception), false), new Local(typeof(Texture2D), false), new Local(typeof(Exception), false) };
                case 2: return new Local[] { new Local(typeof(Texture2D), false), new Local(typeof(Dds), false), new Local(typeof(TextureFormat), false), new Local(typeof(int), false), new Local(typeof(int), false), new Local(typeof(int), false), new Local(typeof(int), false), new Local(typeof(bool), false), new Local(typeof(int), false), new Local(typeof(GCHandle), false), new Local(typeof(Texture2D), false), new Local(typeof(int), false) };
                case 3: return new Local[] {  };
                case 4: return new Local[] { new Local(typeof(bool), false), new Local(typeof(bool), false), new Local(typeof(bool), false) };
                case 5: return new Local[] { new Local(typeof(bool), false) };
                case 6: return new Local[] {  };
                case 7: return new Local[] { new Local(typeof(Type), false), new Local(typeof(ParameterInfo[]), false), new Local(typeof(ParameterInfo[]), false), new Local(typeof(Type[]), false), new Local(typeof(Type), false), new Local(typeof(MethodInfo), false), new Local(typeof(MonoMod.Utils.DynamicMethodDefinition), false), new Local(typeof(Mono.Cecil.Cil.ILProcessor), false), new Local(typeof(int), false), new Local(typeof(int), false), new Local(typeof(int), false), new Local(typeof(Type), false), new Local(typeof(Type), false), new Local(typeof(MethodInfo), false), new Local(typeof(MonoMod.Utils.DynamicMethodDefinition), false), new Local(typeof(int), false), new Local(typeof(ParameterInfo[]), false), new Local(typeof(Type[]), false), new Local(typeof(int), false), new Local(typeof(int), false), new Local(typeof(DetourConfig), false) };
                case 8: return new Local[] {  };
                case 9: return new Local[] {  };
                case 10: return new Local[] {  };
                default: throw new InvalidOperationException("DDS unsupported loaded-body specification.");
            }
        }
    }
}
