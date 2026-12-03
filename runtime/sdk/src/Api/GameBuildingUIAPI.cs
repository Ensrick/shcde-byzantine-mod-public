// Ported from the Script Extender 2.12 fork's Garrison SDK extension (shcde-script-extender branch
// preserve/garrison-sdk-extension-2.12-fork, a725fe8). Logic is unchanged; only the namespace, the
// logger and three SE-internal touch points moved to SeCompat (runtime/sdk/PORTING.md).
using CrusaderDE;
using Noesis;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Reflection;
using SHCDESE.API;

namespace ByzantineSdk;

/// <summary>Immutable identity captured after the game refreshes its selected building UI.</summary>
public sealed class BuildingUIContext
{
    public MainViewModel ViewModel { get; }
    public HUD_Buildings HUD { get; }
    public int BuildingId { get; }
    public uint GlobalId { get; }
    public int OwnerPlayerId { get; }
    public eStructs NativeType { get; }
    internal BuildingUIContext(MainViewModel vm, int id, uint global, int owner, eStructs type)
    { ViewModel = vm; HUD = vm.HUDBuildingPanel; BuildingId = id; GlobalId = global; OwnerPlayerId = owner; NativeType = type; }
}

/// <summary>Owns custom recruitment panels at the native building-selection and GUI-refresh boundaries.</summary>
/// <remarks>Panels own their controls. Native portrait bindings, commands and scenario flags are never leased or rewritten.</remarks>
public static class GameBuildingUIAPI
{
    public const int CapabilityVersion = 1;
    public static bool IsAvailable { get; private set; }
    internal static void SetAvailable(bool value) => IsAvailable = value;
    private static readonly List<Registration> registrations = new();
    private static Registration? active;
    private static bool refreshing;
    private static readonly FieldInfo? viewModelField = typeof(MainViewModel).GetField("instance", BindingFlags.NonPublic | BindingFlags.Static);
    private static MainViewModel? ExistingViewModel() => viewModelField?.GetValue(null) as MainViewModel;

    /// <summary>Register one uniquely named recruitment panel. Call and dispose on the Unity UI thread.</summary>
    public static IDisposable RegisterRecruitmentPanel(string key, Func<BuildingUIContext, bool> matches,
        Func<BuildingUIContext, FrameworkElement> create, Action<BuildingUIContext, FrameworkElement> refresh)
    {
        if (string.IsNullOrWhiteSpace(key)) throw new ArgumentException("A panel key is required.", nameof(key));
        if (!IsAvailable) throw new InvalidOperationException("The native building UI lifecycle hooks are unavailable.");
        if (matches is null || create is null || refresh is null) throw new ArgumentNullException(nameof(matches));
        if (registrations.Exists(r => r.Key == key)) throw new InvalidOperationException("Building panel already registered: " + key);
        var result = new Registration(key, matches, create, refresh);
        registrations.Add(result);
        if (registrations.Count == 1) ManagedHooks.SetBuildingUiDemand(true);
        // Registration also occurs during BepInEx startup. The game's Instance
        // getter constructs the UI; only native UI lifecycle events may refresh.
        return result;
    }

    // Invoked after native setUpInbuilding and after native NoesisGUIUpdateChecksInGame.
    internal static unsafe void Refresh(MainViewModel? initializedViewModel = null)
    {
        if (refreshing || (registrations.Count == 0 && active == null)) return;
        refreshing = true;
        MainViewModel? vm = initializedViewModel ?? ExistingViewModel();
        try
        {
            BuildingUIContext? context = null;
            if (vm?.HUDBuildingPanel != null && vm.Show_HUD_Building && !vm.IsMapEditorMode &&
                Director.instance?.SimRunning == true && GameData.Instance?.lastGameState != null &&
                GameData.Instance.app_sub_mode == 1)
            {
                lock (GameSimulationAPI.SyncRoot)
                {
                    int id = GameData.Instance.lastGameState.in_structure;
                    if (id > 0 && GameBuildingManagerAPI.Instance.TryGetBuildingById(id, out GameBuilding* building) &&
                        building != null && building->r_AliveState == AliveState.IsAlive && building->r_GlobalId != 0 &&
                        building->r_PlayerIdOwner == GamePlayerManagerAPI.Instance.GetLocalPlayerId())
                        context = new BuildingUIContext(vm, id, building->r_GlobalId, building->r_PlayerIdOwner, building->r_BuildingType);
                }
            }
            Registration? next = null;
            if (context != null)
                foreach (Registration candidate in registrations.ToArray())
                    if (!candidate.Failed && candidate.Matches(context))
                    {
                        if (next != null) throw new InvalidOperationException("Two custom panels claim building " + context.GlobalId);
                        next = candidate;
                    }
            if (active != next || (active != null && !ReferenceEquals(active.HUD, context?.HUD)))
            {
                bool restoreNative = active != null;
                active?.Detach();
                active = null;
                if (restoreNative && vm?.HUDBuildingPanel != null && vm.Show_HUD_Building)
                    vm.setUpInbuilding(0, 0); // current selection; recursion is guarded
            }
            if (next == null || context == null) return;
            try
            {
                next.Attach(context);
                active = next;
                next.Update(context, next.Root!);
                context.HUD.RefBarracksPanel.Visibility = Visibility.Hidden;
                context.HUD.RefMercPostPanel.Visibility = Visibility.Hidden;
                context.HUD.RefBedouinStockadePanel.Visibility = Visibility.Hidden;
                context.HUD.RefHUDBuildingFullClickMask.Visibility = Visibility.Hidden;
                next.Root!.Visibility = Visibility.Visible;
            }
            catch (Exception ex)
            {
                next.Failed = true;
                next.Detach(); active = null;
                context.ViewModel.setUpInbuilding(0, 0);
                LogHelper.Error(ex, "Custom building panel disabled: " + next.Key);
            }
        }
        catch (Exception ex)
        {
            active?.Detach(); active = null;
            if (vm?.HUDBuildingPanel != null && vm.Show_HUD_Building) vm.setUpInbuilding(0, 0);
            LogHelper.Error(ex, "Custom building UI lifecycle failed");
        }
        finally
        {
            refreshing = false;
            // A failed disposal can leave an active panel to clean up on the next notification.
            if (registrations.Count == 0 && active == null) ManagedHooks.SetBuildingUiDemand(false);
        }
    }

    private sealed class Registration : IDisposable
    {
        internal readonly string Key;
        internal readonly Func<BuildingUIContext, bool> Matches;
        internal readonly Func<BuildingUIContext, FrameworkElement> Create;
        internal readonly Action<BuildingUIContext, FrameworkElement> Update;
        internal FrameworkElement? Root;
        internal HUD_Buildings? HUD;
        private Panel? host;
        internal bool Failed;
        internal Registration(string key, Func<BuildingUIContext, bool> matches,
            Func<BuildingUIContext, FrameworkElement> create, Action<BuildingUIContext, FrameworkElement> update)
        { Key = key; Matches = matches; Create = create; Update = update; }
        internal void Attach(BuildingUIContext context)
        {
            if (Root != null) return;
            host = context.HUD.RefBarracksPanel.Parent as Panel ?? throw new InvalidOperationException("Native recruitment panel host is missing.");
            Root = Create(context) ?? throw new InvalidOperationException("Custom panel factory returned null.");
            if (Root.Parent != null) throw new InvalidOperationException("Custom panel is already parented.");
            HUD = context.HUD;
            host.Children.Add(Root);
        }
        internal void Detach()
        {
            if (Root != null) host?.Children.Remove(Root);
            Root = null; HUD = null; host = null;
        }
        public void Dispose()
        {
            registrations.Remove(this);
            try
            {
                if (active == this)
                {
                    Detach(); active = null;
                    MainViewModel? vm = ExistingViewModel();
                    if (vm?.HUDBuildingPanel != null && vm.Show_HUD_Building) vm.setUpInbuilding(0, 0);
                }
                else Detach();
            }
            finally
            {
                if (registrations.Count == 0 && active == null) ManagedHooks.SetBuildingUiDemand(false);
            }
        }
    }
}
