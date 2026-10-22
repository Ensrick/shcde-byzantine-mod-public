using System;
using System.Reflection;

namespace ByzantineSelfTest
{
    // Bind only after the caller qualifies the exact already-loaded SDK candidate.
    // This file has no assembly loader, native helper entry, hook or registration code.
    internal interface IS3PlacementScalarSource
    {
        bool TryRead(ulong receiver, Func<bool> scopeIsCurrent, out S3PlacementScalars? value, out string problem);
    }

    // Explicit prepare-only source. No SDK resolution, getter delegate or pointer read exists here.
    internal sealed class S3RejectingPlacementScalars : IS3PlacementScalarSource
    {
        private int attempted;
        internal int Attempts => System.Threading.Volatile.Read(ref attempted);
        internal static bool NeverRead() => false;
        public bool TryRead(ulong receiver, Func<bool> scopeIsCurrent, out S3PlacementScalars? value, out string problem)
        {
            System.Threading.Interlocked.Exchange(ref attempted, 1); // Saturated diagnostic, not an unbounded count.
            value = null; problem = "prepare-only-read-refused"; return false;
        }
    }

    internal sealed class S3PlacementScalarBindings : IS3PlacementScalarSource
    {
        private readonly Func<ulong, int>[] read;
        private S3PlacementScalarBindings(Func<ulong, int>[] read) { this.read = read; }

        internal static S3PlacementScalarBindings Bind(Assembly sdk)
        {
            if (sdk == null) throw new ArgumentNullException(nameof(sdk));
            Type type = sdk.GetType("ByzantineSdk.GamePlacementStateAPI", true, false);
            if (!ReferenceEquals(type.Assembly, sdk) || !ReferenceEquals(type.Module.Assembly, sdk) ||
                !type.IsPublic || !type.IsAbstract || !type.IsSealed || type.IsNested ||
                type.IsGenericType || type.ContainsGenericParameters)
                throw new InvalidOperationException("Placement scalar API must be a closed public static type owned by the qualified assembly.");
            string[] names = { "GetHeightLimit", "GetMinimumTerrainHeight", "GetMinimumEffectiveHeight",
                "GetMaxHeightDelta", "GetAllowsFlag80", "GetMode", "GetAllowsFlag40000000" };
            MethodInfo[] declared = type.GetMethods(BindingFlags.Public | BindingFlags.NonPublic |
                BindingFlags.Static | BindingFlags.Instance | BindingFlags.DeclaredOnly);
            int publicCount = 0;
            foreach (MethodInfo method in declared) if (method.IsPublic) publicCount++;
            if (publicCount != names.Length)
                throw new InvalidOperationException("Placement scalar API public method set differs.");
            var getters = new Func<ulong, int>[names.Length];
            for (int i = 0; i < names.Length; i++)
            {
                MethodInfo method = null;
                foreach (MethodInfo candidate in declared)
                    if (candidate.Name == names[i])
                    {
                        if (method != null) throw new AmbiguousMatchException(names[i]);
                        method = candidate;
                    }
                if (method == null || !ReferenceEquals(method.DeclaringType, type) ||
                    !ReferenceEquals(method.Module, type.Module) || !method.IsPublic || !method.IsStatic ||
                    method.IsAbstract || method.IsSpecialName || method.IsGenericMethod ||
                    method.ContainsGenericParameters || method.ReturnType != typeof(int) ||
                    method.CallingConvention != CallingConventions.Standard)
                    throw new MissingMethodException(type.FullName, names[i]);
                ParameterInfo[] parameters = method.GetParameters();
                if (parameters.Length != 1 || parameters[0].ParameterType != typeof(ulong) ||
                    parameters[0].IsOut || parameters[0].IsOptional || parameters[0].HasDefaultValue)
                    throw new MissingMethodException(type.FullName, names[i]);
                getters[i] = (Func<ulong, int>)Delegate.CreateDelegate(typeof(Func<ulong, int>), method);
            }
            return new S3PlacementScalarBindings(getters);
        }

        bool IS3PlacementScalarSource.TryRead(ulong receiver, Func<bool> scopeIsCurrent,
            out S3PlacementScalars? value, out string problem) => TryRead(receiver, scopeIsCurrent, out value, out problem);

        // The caller supplies the admitted thread/world/receiver/lock/module predicate.
        // Failed/unknown scope causes no added pointer read. Post-read scope drift discards payload.
        // This is a sequential observation, not an atomic snapshot or a memory-validity probe.
        internal bool TryRead(ulong receiver, Func<bool> scopeIsCurrent,
            out S3PlacementScalars? value, out string problem)
        {
            value = null; problem = null;
            if (receiver == 0 || scopeIsCurrent == null) { problem = "receiver-or-scope"; return false; }
            try
            {
                if (!scopeIsCurrent()) { problem = "scope-before"; return false; }
                var sample = new S3PlacementScalars(read[0](receiver), read[1](receiver), read[2](receiver),
                    read[3](receiver), read[4](receiver), read[5](receiver), read[6](receiver));
                if (!scopeIsCurrent()) { problem = "scope-after"; return false; }
                value = sample; return true;
            }
            catch (Exception ex) { problem = ex.GetType().Name; return false; }
        }
    }

    internal readonly struct S3PlacementScalars
    {
        internal readonly int HeightLimit, MinimumTerrainHeight, MinimumEffectiveHeight,
            MaxHeightDelta, AllowsFlag80, Mode, AllowsFlag40000000;
        internal S3PlacementScalars(int heightLimit, int minTerrain, int minEffective,
            int delta, int allows80, int mode, int allows40000000)
        {
            HeightLimit = heightLimit; MinimumTerrainHeight = minTerrain;
            MinimumEffectiveHeight = minEffective; MaxHeightDelta = delta;
            AllowsFlag80 = allows80; Mode = mode; AllowsFlag40000000 = allows40000000;
        }
    }
}
