using BepInEx;
using BepInEx.Bootstrap;
using BepInEx.Configuration;
using BepInEx.Logging;
using SHCDESE.API.LowLevel;
using System;
using System.Reflection;

namespace ByzantineStats
{
    /// <summary>
    /// A deliberately separate first-test slice. It changes only exact tagged Vanguards and
    /// never writes the shared Skirmisher damage table, health default, or movement default.
    /// The unit plugin's identity reader is internal, so every field and method is checked at
    /// startup; failure leaves this plugin inert. This is not the finite-javelin implementation.
    /// </summary>
    [BepInPlugin(Guid, Name, Version)]
    [BepInDependency("000shcdese")]
    [BepInDependency("ByzantineUnits")]
    public sealed class VanguardBalancePlugin : BaseUnityPlugin
    {
        public const string Guid = "ByzantineVanguardBalance";
        public const string Name = "Byzantine Vanguard balance";
        public const string Version = "0.1.0.1";
        private const string SaveKey = "ByzantineVanguardBalance.ExactStats";
        private static readonly BindingFlags AnyInstance = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
        private static readonly BindingFlags AnyStatic = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
        private static ManualLogSource retainedLog;
        private static ExactUnitStatsRuntime runtime;
        private static ReflectionIdentity identity;
        private static bool started;
        private static ConfigEntry<bool> balanceEnabled;

        private void Awake()
        {
            retainedLog = Logger;
            balanceEnabled = Config.Bind("General", "Enabled", true,
                "First-playtest exact Vanguard HP, movement, melee, arrow and bolt balance. Singleplayer only; requires ByzantineUnits exact placement. Takes effect on game restart.");
            CrusaderLibrary.Instance.LibraryLoaded += _ => Start();
            retainedLog.LogInfo($"{Name} {Version}: waiting for CrusaderDE library; enabled={balanceEnabled.Value}.");
        }

        private static void Start()
        {
            if (started || balanceEnabled == null || !balanceEnabled.Value) return;
            started = true;
            try
            {
                identity = ReflectionIdentity.Bind();
                runtime = new ExactUnitStatsRuntime(retainedLog, identity.Resolve,
                    () => identity.IsReady, SaveKey,
                    hp: true, speed: true, melee: true, arrowsAndBolts: true);
                runtime.Install();
                retainedLog.LogInfo("Vanguard first-test balance installed for exact ByzantineUnits tags only. " +
                    "Finite ammunition, Depot, and cavalry-target bonuses are separate unfinished routes.");
            }
            catch (Exception ex)
            {
                runtime?.Dispose();
                runtime = null;
                identity = null;
                retainedLog.LogError("Vanguard balance disabled: exact identity ABI or stat hook unavailable. " + ex);
            }
        }

        private sealed class ReflectionIdentity
        {
            private readonly object placement;
            private readonly MethodInfo readTag;
            private readonly PropertyInfo ready, key;

            private ReflectionIdentity(object placement, MethodInfo readTag,
                PropertyInfo ready, PropertyInfo key)
            {
                this.placement = placement; this.readTag = readTag;
                this.ready = ready; this.key = key;
            }

            internal static ReflectionIdentity Bind()
            {
                if (!Chainloader.PluginInfos.TryGetValue("ByzantineUnits", out PluginInfo plugin) ||
                    plugin?.Instance == null)
                    throw new InvalidOperationException("ByzantineUnits plugin is not loaded.");
                Type pluginType = plugin.Instance.GetType();
                FieldInfo field = pluginType.GetField("placement", AnyStatic);
                object placement = field?.GetValue(null);
                if (placement == null)
                    throw new MissingFieldException(pluginType.FullName, "live placement");
                Type placementType = placement.GetType();
                MethodInfo readTag = placementType.GetMethod("TryReadTag", AnyInstance);
                ParameterInfo[] parameters = readTag?.GetParameters();
                if (readTag?.ReturnType != typeof(bool) || parameters?.Length != 5 ||
                    parameters[0].ParameterType != typeof(int) ||
                    parameters[1].ParameterType != typeof(int).MakeByRefType() ||
                    !parameters[2].ParameterType.IsByRef ||
                    parameters[3].ParameterType != typeof(int).MakeByRefType() ||
                    parameters[4].ParameterType != typeof(int).MakeByRefType())
                    throw new MissingMethodException(placementType.FullName,
                        "TryReadTag(int, out int, out UnitVariant, out int, out int)");
                Type variantType = parameters[2].ParameterType.GetElementType();
                PropertyInfo key = variantType?.GetProperty("Key", AnyInstance);
                PropertyInfo ready = placementType.GetProperty("IsReady", AnyInstance);
                if (key?.PropertyType != typeof(string) || ready?.PropertyType != typeof(bool))
                    throw new MissingMemberException("UnitVariant.Key or UnitPlacement.IsReady has changed.");
                return new ReflectionIdentity(placement, readTag, ready, key);
            }

            internal bool IsReady
            {
                get
                {
                    try { return (bool)ready.GetValue(placement); }
                    catch { return false; }
                }
            }

            internal string Resolve(int unitSlot)
            {
                if (unitSlot <= 0 || !IsReady) return null;
                try
                {
                    object[] arguments = { unitSlot, 0, null, 0, 0 };
                    if (!(bool)readTag.Invoke(placement, arguments) || arguments[1] is not int global ||
                        global <= 0 || arguments[2] == null) return null;
                    return string.Equals((string)key.GetValue(arguments[2]),
                        "byzantine:vanguard", StringComparison.Ordinal)
                        ? "byzantine:vanguard" : null;
                }
                catch { return null; } // ABI or tag loss must retain native combat.
            }
        }
    }
}
