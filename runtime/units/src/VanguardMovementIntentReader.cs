using BepInEx.Bootstrap;
using System;
using System.Reflection;

namespace ByzantineUnits
{
    // Optional PUBLIC Roster contract: no project/dependency cycle and no private profile reads.
    internal sealed class VanguardMovementIntentReader : IDisposable
    {
        private delegate bool Read(int slot, int global, out int desiredDelay, out int crossbowDelay);
        private readonly Func<Type> findOwner;
        private readonly Action<string> report;
        private Type attemptedOwner;
        private Read read;
        private bool stopped;
        private int reportedReasons;

        internal VanguardMovementIntentReader(Action<string> report) : this(FindOwner, report) { }
        // Explicit managed metadata boundary for focused fixtures; production uses the registered owner.
        internal VanguardMovementIntentReader(Func<Type> findOwner, Action<string> report)
        { this.findOwner = findOwner ?? throw new ArgumentNullException(nameof(findOwner)); this.report = report; }

        private static Type FindOwner()
        {
            if (!Chainloader.PluginInfos.TryGetValue("ByzantineRosterBalance", out var plugin) ||
                ReferenceEquals(plugin?.Instance, null)) return null;
            Type owner = plugin.Instance.GetType();
            return owner.FullName == "ByzantineStats.RosterBalancePlugin" &&
                owner.Assembly.GetName().Name == "ByzantineRosterBalance" ? owner : null;
        }

        internal bool TryRead(int slot, int global, out int desiredDelay, out int crossbowDelay)
        {
            desiredDelay = crossbowDelay = -1;
            if (stopped || slot <= 0 || global <= 0) return false;
            try
            {
                Type owner = findOwner();
                if (owner == null) { Refused("owner-unavailable"); return false; }
                if (!ReferenceEquals(owner, attemptedOwner))
                {
                    // Never retain a previous owner's capability after a replacement.
                    read = null; attemptedOwner = owner;
                    MethodInfo method = owner.GetMethod("TryGetVanguardMovementIntent",
                        BindingFlags.Public | BindingFlags.Static | BindingFlags.DeclaredOnly, null,
                        new[] { typeof(int), typeof(int), typeof(int).MakeByRefType(), typeof(int).MakeByRefType() }, null);
                    ParameterInfo[] p = method?.GetParameters();
                    if (method == null || method.DeclaringType != owner || method.ReturnType != typeof(bool) ||
                        method.ContainsGenericParameters || method.IsGenericMethod || method.IsAbstract ||
                        p == null || p.Length != 4 || p[0].IsOut || p[1].IsOut || !p[2].IsOut || !p[3].IsOut ||
                        p[2].IsIn || p[3].IsIn)
                    { Refused("public-contract-differs"); return false; }
                    read = (Read)Delegate.CreateDelegate(typeof(Read), method);
                }
                Read current = read;
                if (current == null || !current(slot, global, out int desired, out int reference))
                { Refused("intent-unavailable"); return false; }
                if (stopped || !ReferenceEquals(findOwner(), owner) || !ReferenceEquals(read, current) ||
                    desired < 0 || desired > 6 || reference < 0 || reference > 6)
                { Refused("intent-or-owner-differs"); return false; }
                desiredDelay = desired; crossbowDelay = reference; return true;
            }
            catch { Refused("public-contract-failed"); return false; }
        }
        private void Refused(string reason)
        {
            int bit = reason == "owner-unavailable" ? 1 : reason == "public-contract-differs" ? 2 :
                reason == "intent-or-owner-differs" ? 4 : reason == "public-contract-failed" ? 8 : 16;
            if ((reportedReasons & bit) != 0) return;
            reportedReasons |= bit; // At most five reason records per placement owner.
            try { report?.Invoke("VANGUARD_INTENT unavailable reason=" + reason + "; native mapped gait retained"); }
            catch { }
        }
        public void Dispose() { stopped = true; read = null; attemptedOwner = null; }
    }
}
