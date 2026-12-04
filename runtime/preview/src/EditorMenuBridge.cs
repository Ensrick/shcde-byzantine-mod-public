using BepInEx.Logging;
using CrusaderDE;
using System;
using System.Reflection;

namespace ByzantinePreview
{
    /// <summary>
    /// Connect exact Preview-owned editor placement to ByzantineUnits' single troop strip.
    /// Reflection keeps the preview usable when the optional Units plugin is absent. The
    /// destination may load after Preview, so registration is retried on the Unity update.
    /// </summary>
    internal sealed class EditorMenuBridge
    {
        private const string Owner = PreviewPlugin.Guid;
        private const string ApiName = "ByzantineUnits.ByzantineEditorMenuApi";
        private static readonly FieldInfo viewModelField =
            typeof(MainViewModel).GetField("instance", BindingFlags.Static | BindingFlags.NonPublic);
        private readonly ManualLogSource log;
        private readonly HoplitePlacement hoplites;
        private readonly BorderRiderPlacement borderRiders;
        private readonly PreviewUnit hopliteUnit;
        private readonly PreviewUnit borderUnit;
        private readonly string unitsDirectory;
        private readonly bool broadCheerEnabled;
        private PropertyInfo activeProperty;
        private PropertyInfo availableProperty;
        private bool loggedFailure;

        internal EditorMenuBridge(ManualLogSource log, HoplitePlacement hoplites,
            BorderRiderPlacement borderRiders, string unitsDirectory, bool broadCheerEnabled)
        {
            this.log = log;
            this.hoplites = hoplites;
            this.borderRiders = borderRiders;
            this.unitsDirectory = unitsDirectory;
            this.broadCheerEnabled = broadCheerEnabled;
            hopliteUnit = Array.Find(PreviewCatalog.Units, u => u.Name == "Hoplite");
            borderUnit = Array.Find(PreviewCatalog.Units, u => u.Name == "BorderRider");
        }

        internal bool Registered { get; private set; }

        internal bool IsAvailable
        {
            get
            {
                if (!Registered) return false;
                if (availableProperty == null) return IsActive; // Older companion plugins.
                try { return (bool)availableProperty.GetValue(null, null); }
                catch { return false; }
            }
        }

        internal bool IsActive
        {
            get
            {
                if (!Registered || activeProperty == null) return false;
                try { return (bool)activeProperty.GetValue(null, null); }
                catch { return false; }
            }
        }

        internal void TryRegister()
        {
            if (Registered) return;
            Assembly units = Array.Find(AppDomain.CurrentDomain.GetAssemblies(),
                a => string.Equals(a.GetName().Name, "ByzantineUnits", StringComparison.Ordinal));
            if (units == null) return;
            try
            {
                Type api = units.GetType(ApiName, throwOnError: false);
                Type[] signature = { typeof(string), typeof(string), typeof(Func<bool>),
                    typeof(Func<bool>), typeof(string) };
                MethodInfo external = api?.GetMethod("RegisterExternal", signature);
                MethodInfo auxiliary = api?.GetMethod("RegisterAuxiliary", signature);
                PropertyInfo active = api?.GetProperty("IsActive", BindingFlags.Public | BindingFlags.Static);
                PropertyInfo available = api?.GetProperty("IsAvailable", BindingFlags.Public | BindingFlags.Static);
                if (external == null || auxiliary == null || active == null)
                    throw new MissingMethodException(ApiName, "RegisterExternal/RegisterAuxiliary/IsActive");

                bool hoplite = Register(external, "byzantine:hoplite", HopliteReady, ArmHoplite,
                    System.IO.Path.Combine(unitsDirectory, "Hoplite", "button.png"));
                bool border = Register(external, "byzantine:border_rider", BorderReady, ArmBorder,
                    System.IO.Path.Combine(unitsDirectory, "BorderRider", "button.png"));
                bool cheer = Register(auxiliary, "byzantine:hoplite:cheer", HopliteReady, Cheer, null);
                if (!hoplite || !border || !cheer)
                    throw new InvalidOperationException("Another owner already registered a Byzantine editor action.");
                activeProperty = active;
                availableProperty = available;
                Registered = true;
                log.LogInfo("Hoplite, Border Rider, and Hoplite Cheer connected to the unified Byzantine editor menu.");
            }
            catch (Exception ex)
            {
                if (!loggedFailure)
                {
                    loggedFailure = true;
                    log.LogWarning("Unified Byzantine editor menu unavailable; the Preview button remains as fallback. " + ex);
                }
            }
        }

        private static bool Register(MethodInfo method, string key, Func<bool> ready,
            Func<bool> action, string iconPath)
        {
            return (bool)method.Invoke(null, new object[] { key, Owner, ready, action, iconPath });
        }

        private bool HopliteReady() => hoplites != null && hopliteUnit != null && SpriteSwap.Covers(hopliteUnit);

        private bool BorderReady() => borderRiders != null && borderUnit != null && SpriteSwap.Covers(borderUnit);

        /// <summary>0.1.18.8: map-editor mode is open (the same test the arm handlers use).</summary>
        internal static bool EditorOpen => InEditor();

        private static bool InEditor()
        {
            MainViewModel vm = viewModelField?.GetValue(null) as MainViewModel;
            return vm != null && vm.IsMapEditorMode && vm.Show_HUD_Main && vm.MEMode == 1 &&
                EditorDirector.instance != null;
        }

        private bool ArmHoplite()
        {
            if (!HopliteReady() || !InEditor()) return false;
            try
            {
                SpriteSwap.CancelHopliteCelebratePreview();
                hoplites.Arm(() => EditorDirector.instance.placeBuildingInteraction(
                    global::Enums.eMappers.MAPPER_PEOPLE_PIKEMEN));
                return hoplites.IsArmed;
            }
            catch (Exception ex)
            {
                log.LogWarning("Hoplite editor action could not arm: " + ex.Message);
                return false;
            }
        }

        private bool ArmBorder()
        {
            if (!BorderReady() || !InEditor()) return false;
            try
            {
                SpriteSwap.CancelHopliteCelebratePreview();
                borderRiders.Arm(() => EditorDirector.instance.placeBuildingInteraction(
                    global::Enums.eMappers.MAPPER_PEOPLE_ARAB_HORSEMAN));
                return borderRiders.IsArmed;
            }
            catch (Exception ex)
            {
                log.LogWarning("Border Rider editor action could not arm: " + ex.Message);
                return false;
            }
        }

        private bool Cheer()
        {
            if (!HopliteReady() || !InEditor() || !IsActive) return false;
            SpriteSwap.PreviewHopliteCelebrate();
            if (!broadCheerEnabled) return true;
            // The native menu's auxiliary action must start the same stock/Byzantine
            // audition as the small developer button. Keep the optional Units bridge
            // reflective so Preview still works by itself.
            try
            {
                Assembly units = Array.Find(AppDomain.CurrentDomain.GetAssemblies(),
                    a => string.Equals(a.GetName().Name, "ByzantineUnits", StringComparison.Ordinal));
                units?.GetType("ByzantineUnits.ByzantineCheerApi", throwOnError: false)?
                    .GetMethod("Start", BindingFlags.Public | BindingFlags.Static)?.Invoke(null, null);
            }
            catch (Exception ex)
            {
                log.LogWarning("Native-menu Cheer started the Hoplite/Pikeman preview, but the " +
                    "optional stock/Byzantine audition did not start: " + ex.Message);
            }
            return true;
        }
    }
}
