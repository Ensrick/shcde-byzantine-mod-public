using System;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using ByzantineStartupHash;
using SHCDESE.API;
using SHCDESE.API.Components.Timer;

namespace ByzantineTroopDds
{
    internal interface IArtTimeMetadata
    {
        bool Validate(out string reason);
        Lazy<GameTimeManagerAPI> ReadLazy();
        int ReadAttempt(GameTimeManagerAPI existing);
    }

    /// <summary>Reads only an already constructed, contract-guarded SE manager.
    /// Never establishes subscriber completion or creates the manager.</summary>
    internal static class ArtTimeCapability
    {
        public const string Capability = "existing-constructed-time-provider;initialization-attempt-observed";
        public const bool SubscriberCompletionVerified = false;
        private static readonly IArtTimeMetadata runtime = new RuntimeArtTimeMetadata();

        public static bool TryBind(out Func<int> captureTick, out string reason)
        { return TryBindCore(runtime, out captureTick, out reason); }

        internal static bool TryBindCore(IArtTimeMetadata source, out Func<int> captureTick, out string reason)
        {
            captureTick = null;
            reason = "time-contract-unknown";
            try
            {
                if (source == null || !source.Validate(out reason)) return false;
                Lazy<GameTimeManagerAPI> lazy = source.ReadLazy();
                if (lazy == null) { reason = "time-lazy-missing"; return false; }
                // This order is the noncreating contract, including a factory in
                // progress or one which faulted. Never use the Instance getter.
                if (!lazy.IsValueCreated) { reason = "time-provider-not-created"; return false; }
                GameTimeManagerAPI existing = lazy.Value;
                if (existing == null || existing.GetType() != typeof(GameTimeManagerAPI))
                { reason = "time-provider-type"; return false; }
                if (source.ReadAttempt(existing) != 1)
                { reason = "time-initialization-attempt-unobserved"; return false; }
                // These exact guarded getters read managed frame-provider fields.
                // A later read failure is handled by the caller as unknown; no
                // fallback getter, constructor, event or native read is used.
                captureTick = () => existing.CaptureTimeStamp().CapturedGameTick;
                reason = Capability;
                return true;
            }
            catch (Exception error)
            {
                reason = "time-capability-error:" + error.GetType().Name;
                captureTick = null;
                return false;
            }
        }
    }

    internal sealed class RuntimeArtTimeMetadata : IArtTimeMetadata
    {
        internal const string SeSHA256 = "577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175";
        internal const string CoreSHA256 = "066a409f9228c9478d506d769978f0065fa42f9ccc97bfa266ee4451f4cbafad";
        internal const string SeMvid = "2f5f471f-826c-4734-8649-2b38a19691f5";
        internal const string CoreMvid = "34c8028f-8a39-4634-9d8f-0d77e409a1ae";
        private readonly object gate = new object();
        private FieldInfo lazyField, attemptField;
        private bool validated;
        private const BindingFlags Declared = BindingFlags.Public | BindingFlags.NonPublic |
                                              BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly;

        public bool Validate(out string reason)
        {
            lock (gate)
            {
                if (validated) { reason = "time-contract-verified"; return true; }
                reason = "time-contract-unknown";
                Type type = typeof(GameTimeManagerAPI);
                Assembly se = type.Assembly;
                if (!AssemblyContract(se, "SHCDESE, Version=2.14.2.0, Culture=neutral, PublicKeyToken=null", SeMvid, SeSHA256))
                { reason = "time-se-identity"; return false; }
                if (!ValidateCore()) { reason = "time-corelib-contract"; return false; }
                if (type.FullName != "SHCDESE.API.GameTimeManagerAPI" || (int)type.Attributes != 1048833 || type.IsGenericType)
                { reason = "time-type-contract"; return false; }
                FieldInfo lazy = type.GetField("_lazy", BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.DeclaredOnly);
                FieldInfo attempt = type.GetField("_initialized", BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.DeclaredOnly);
                if (!FieldContract(lazy, type, typeof(Lazy<GameTimeManagerAPI>), FieldAttributes.Private | FieldAttributes.Static | FieldAttributes.InitOnly) ||
                    !FieldContract(attempt, type, typeof(int), FieldAttributes.Private) ||
                    lazy.MetadataToken != 67120335 || attempt.MetadataToken != 67120347)
                { reason = "time-field-contract"; return false; }
                Type factory = type.GetNestedType("<>c", BindingFlags.NonPublic);
                if (factory == null || !ContractBody(InstanceConstructor(type), 100666570, 6273,
                        "System.Void SHCDESE.API.GameTimeManagerAPI::.ctor()",
                        "bdeac9ebda7f83f6e4950956f47ddc8a18aa786eca75614ab28406999712daeb") ||
                    !ContractBody(type.TypeInitializer, 100666595, 6289, "System.Void SHCDESE.API.GameTimeManagerAPI::.cctor()", "7331ff7caef69fb8df524caf31bf8dc0ad538e5f59e18aa42dd8bd8a9526e6b3") ||
                    !ContractBody(type.GetMethod("get_Instance", Declared), 100666569, 2198, "SHCDESE.API.GameTimeManagerAPI SHCDESE.API.GameTimeManagerAPI::get_Instance()", "11457062993c276b5f686d6ac1423410467766b82684c797d21f66c3cd535a80") ||
                    !ContractBody(factory.GetMethod("<.cctor>b__41_0", Declared), 100668941, 131, "SHCDESE.API.GameTimeManagerAPI SHCDESE.API.GameTimeManagerAPI/<>c::<.cctor>b__41_0()", "7245363f967514ac933959ce05b03873bfa8f5a9b508420ce80ba07b7d8e35dd") ||
                    !ContractBody(type.GetMethod("InitializeSubscribers", Declared), 100666571, 147, "System.Void SHCDESE.API.GameTimeManagerAPI::InitializeSubscribers()", "e947bfd0d08255ecc18d1cb8e6909a4421c658cd7354af4112201352af461ba6") ||
                    !ContractBody(type.GetMethod("CaptureTimeStamp", Declared), 100666588, 134, "SHCDESE.API.Components.Timer.GameTimeStamp SHCDESE.API.GameTimeManagerAPI::CaptureTimeStamp()", "b04346f77fefc3efc22096000d0e7b068ef067dd56f2927e162dfafb68a6fded") ||
                    !ContractBody(typeof(StrongholdFrameProvider).GetMethod("GetCurrentGameTime", Declared), 100666991, 134, "System.Int64 SHCDESE.API.Components.Timer.StrongholdFrameProvider::GetCurrentGameTime()", "9f6292770e89a539abe9ef88c8b8b18105d71ff3ffd729bf21ec0cb4db9be092") ||
                    !ContractBody(typeof(StrongholdFrameProvider).GetMethod("get_CurrentGameTick", Declared), 100666987, 2182, "System.Int32 SHCDESE.API.Components.Timer.StrongholdFrameProvider::get_CurrentGameTick()", "230ae3bb623c27796ad9e0ca66a1fbfadb63f00bd227d652dd88bc5078b4a7d6") ||
                    !ContractBody(InstanceConstructor(typeof(StrongholdFrameProvider)), 100666994, 6278, "System.Void SHCDESE.API.Components.Timer.StrongholdFrameProvider::.ctor()", "1257ce2e376e5e4a2bb6ebd58d3c28829bb519c865551a4ea43cbf2bfaa674e3"))
                { reason = "time-method-contract"; return false; }
                lazyField = lazy; attemptField = attempt;
                validated = true;
                reason = "time-contract-verified";
                return true;
            }
        }

        public Lazy<GameTimeManagerAPI> ReadLazy()
        {
            if (!validated) throw new InvalidOperationException("Time metadata has not been validated.");
            // This may initialize only the guarded Func/Lazy wrapper, never Value.
            return (Lazy<GameTimeManagerAPI>)lazyField.GetValue(null);
        }

        public int ReadAttempt(GameTimeManagerAPI existing)
        {
            if (!validated) throw new InvalidOperationException("Time metadata has not been validated.");
            object value = attemptField.GetValue(existing);
            if (!(value is int)) throw new InvalidDataException("Time attempt is not Int32.");
            return (int)value;
        }

        internal static bool FieldContract(FieldInfo field, Type owner, Type value, FieldAttributes flags)
        { return field != null && field.DeclaringType == owner && field.FieldType == value && field.Attributes == flags; }

        internal static ConstructorInfo InstanceConstructor(Type type)
        {
            // Mono considers both .ctor and .cctor when Static and Instance are
            // combined. The static initializer has its own separate body guard.
            return type.GetConstructor(Declared & ~BindingFlags.Static, null, Type.EmptyTypes, null);
        }

        internal static bool AssemblyContract(Assembly assembly, string fullName, string mvid, string hash)
        {
            return assembly != null && !assembly.IsDynamic && assembly.GetName().FullName == fullName &&
                   assembly.ManifestModule.ModuleVersionId.ToString("D") == mvid &&
                   !string.IsNullOrEmpty(assembly.Location) && FileHash(assembly.Location) == hash;
        }

        internal static bool ValidateCore()
        {
            Type lazy = typeof(Lazy<>);
            if (!AssemblyContract(lazy.Assembly, "mscorlib, Version=4.0.0.0, Culture=neutral, PublicKeyToken=b77a5c561934e089", CoreMvid, CoreSHA256)) return false;
            MethodBase constructor = null;
            foreach (ConstructorInfo candidate in lazy.GetConstructors(Declared))
            {
                ParameterInfo[] parameters = candidate.GetParameters();
                if (parameters.Length == 1 && parameters[0].ParameterType.IsGenericType &&
                    parameters[0].ParameterType.GetGenericTypeDefinition() == typeof(Func<>)) constructor = candidate;
            }
            return ContractBody(constructor, 100666536, 6278, "System.Void System.Lazy`1::.ctor(System.Func`1<T>)", "7de1e68b82139e8eadca0e78f30b7a45f499184949401afc654580b3475ab23f") &&
                   ContractBody(lazy.GetMethod("get_IsValueCreated", Declared), 100666554, 2182, "System.Boolean System.Lazy`1::get_IsValueCreated()", "e794cc038c9e888b4981197e3e16746f503a7a7d11be63ba4e027182945c0b7c") &&
                   ContractBody(lazy.GetMethod("get_Value", Declared), 100666555, 2182, "T System.Lazy`1::get_Value()", "b054e05e5c00fd718ad99338ee3693e343a5084e8361a5acba96576f66395a6c") &&
                   ContractBody(lazy.GetMethod("ViaFactory", Declared), 100666543, 129, "System.Void System.Lazy`1::ViaFactory(System.Threading.LazyThreadSafetyMode)", "001fcde4b49d34ece8e5354215d158311528eff167510dfc859acf84ae609bba") &&
                   ContractBody(lazy.GetMethod("ExecutionAndPublication", Declared), 100666544, 129, "System.Void System.Lazy`1::ExecutionAndPublication(System.LazyHelper,System.Boolean)", "b0703ff06c968dbc0c39174b16fe592ea2e1edec5af743c7e2823e2204db3020");
        }

        internal static string TypeName(Type type)
        {
            if (type.IsGenericParameter) return type.Name;
            if (!type.IsGenericType) return type.FullName.Replace('+', '/');
            string name = type.GetGenericTypeDefinition().FullName.Replace('+', '/');
            Type[] arguments = type.GetGenericArguments();
            string[] names = new string[arguments.Length];
            for (int i = 0; i < names.Length; i++) names[i] = TypeName(arguments[i]);
            return name + "<" + string.Join(",", names) + ">";
        }

        internal static string Signature(MethodBase method)
        {
            if (method == null) return "missing";
            string owner = method.DeclaringType.FullName.Replace('+', '/');
            MethodInfo info = method as MethodInfo;
            string result = info == null ? "System.Void" : TypeName(info.ReturnType);
            ParameterInfo[] parameters = method.GetParameters();
            string[] arguments = new string[parameters.Length];
            for (int i = 0; i < arguments.Length; i++) arguments[i] = TypeName(parameters[i].ParameterType);
            return result + " " + owner + "::" + method.Name + "(" + string.Join(",", arguments) + ")";
        }

        internal static bool ContractBody(MethodBase method, int token, int flags, string signature, string hash)
        {
            return method != null && method.MetadataToken == token && (int)method.Attributes == flags &&
                   Signature(method) == signature && Body(method, hash);
        }

        internal static bool Body(MethodBase method, string expected)
        {
            if (method == null || method.GetMethodBody() == null) return false;
            return Hash(method.GetMethodBody().GetILAsByteArray()) == expected;
        }

        private static string FileHash(string path)
        {
            using (SHA256 hash = FastHash.Create())
            using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
                return BitConverter.ToString(hash.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
        }

        private static string Hash(byte[] bytes)
        {
            using (SHA256 hash = FastHash.Create())
                return BitConverter.ToString(hash.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
        }
    }
}
