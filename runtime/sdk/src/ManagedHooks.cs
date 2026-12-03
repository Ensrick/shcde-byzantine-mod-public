using APIShared.Presentation;
using ByzantineSdkDiagnostics;
using CrusaderDE;
using SHCDESE.EventAPI;
using SHCDESE.ManagedHooks;
using System;
using System.Reflection;

namespace ByzantineSdk;

/// <summary>
/// Owns the SDK mapper detours and subscribes the legacy building UI callbacks to
/// APIShared's process-lifetime presentation hooks.
/// </summary>
internal static class ManagedHooks
{
    private static ManagedDetour<StartMapperDelegate>? startMapper;
    private static ManagedDetour<PlaceMapperDelegate>? placeMapper;
    private static PresentationRegistration? buildingSetup;
    private static PresentationRegistration? buildingGuiChecks;

    internal delegate int StartMapperDelegate(int mapper);
    internal delegate void PlaceMapperDelegate(int mapper, int x, int y, int size, int player, bool inGame, bool constructingOnly, int mouseState);

    internal static void Install()
    {
        try
        {
            startMapper = new ManagedDetour<StartMapperDelegate>(Method(typeof(EngineInterface), nameof(EngineInterface.StartMapperItem), BindingFlags.Public | BindingFlags.Static), (StartMapperDelegate)StartMapperHook);
            placeMapper = new ManagedDetour<PlaceMapperDelegate>(Method(typeof(EngineInterface), nameof(EngineInterface.PlaceMapperItem), BindingFlags.Public | BindingFlags.Static), (PlaceMapperDelegate)PlaceMapperHook);
            GameMapperAPI.SetAvailable(startMapper.Hook.IsApplied && placeMapper.Hook.IsApplied);
        }
        catch (Exception ex) { GameMapperAPI.SetAvailable(false); LogHelper.Error(ex, "Mapper lifecycle hooks unavailable"); }
        try
        {
            // Both subscriptions remain dormant unless their installation succeeds and a panel is registered.
            if (!PresentationEvents.TryRegisterToggleable(PresentationOperation.BuildingPanelSetup, SdkPlugin.Guid,
                "legacy-building-ui-setup", null, BuildingSetupPost, false, out var setup, out string reason) ||
                !PresentationEvents.TryRegisterToggleable(PresentationOperation.GuiChecks, SdkPlugin.Guid,
                "legacy-building-ui-refresh", null, BuildingGuiChecksPost, false, out var gui, out reason))
                throw new InvalidOperationException(reason);

            buildingSetup = setup;
            buildingGuiChecks = gui;
            GameBuildingUIAPI.SetAvailable(true);
        }
        catch (Exception ex) { GameBuildingUIAPI.SetAvailable(false); LogHelper.Error(ex, "Building UI lifecycle hooks unavailable"); }
        LogHelper.Information($"Managed hooks: mapper lifecycle {(GameMapperAPI.IsAvailable ? "ready" : "UNAVAILABLE")}, building UI lifecycle {(GameBuildingUIAPI.IsAvailable ? "ready" : "UNAVAILABLE")}.");
    }

    internal static void Uninstall()
    {
        MapperTrace.Emit(0, "sdk-uninstall", 87);
        GameMapperAPI.SetAvailable(false);
        GameBuildingUIAPI.SetAvailable(false);
        SetBuildingUiDemand(false);
        startMapper?.Hook?.Undo(); placeMapper?.Hook?.Undo();
    }

    private static MethodInfo Method(Type type, string name, BindingFlags flags) =>
        type.GetMethod(name, flags) ?? throw new MissingMethodException(type.FullName, name);

    private static int StartMapperHook(int mapper)
    {
        MapperTrace.Emit(0, "hook-enter", mapper);
        int result = startMapper!.Trampoline(mapper);
        MapperTrace.Emit(result, "native-result", mapper);
        try
        {
            SeCompat.Raise(GameMapperAPI.OnStarted, new MapperStartedEventArgs(mapper, result));
            MapperTrace.Emit(0, "event-raised", mapper);
        }
        catch (Exception ex)
        {
            MapperTrace.Emit(0, "event-error", mapper);
            LogHelper.Error(ex, "Mapper start observer failed");
        }
        return result;
    }

    private static void PlaceMapperHook(int mapper, int x, int y, int size, int player, bool inGame, bool constructingOnly, int mouseState)
    {
        MapperTrace.Placement(0, "placement-enter", mapper, constructingOnly, mouseState);
        var args = new MapperPlacementEventArgs(EventHookPhase.Pre, mapper, x, y, size, player, inGame, constructingOnly, mouseState);
        try
        {
            SeCompat.Raise(GameMapperAPI.OnPlacement, args);
            MapperTrace.Placement(0, "placement-pre-raised", mapper, constructingOnly, mouseState);
        }
        catch (Exception ex) { LogHelper.Error(ex, "Mapper placement observer failed"); }
        try
        {
            if (MapperTrace.PlacementGate(args.SkipOriginal ? 1 : 0, "placement-skiporiginal", mapper, constructingOnly, mouseState) == 0)
                placeMapper!.Trampoline(mapper, x, y, size, player, inGame, constructingOnly, mouseState);
        }
        finally
        {
            try
            {
                SeCompat.Raise(GameMapperAPI.OnPlacement, new MapperPlacementEventArgs(EventHookPhase.Post, mapper, x, y, size, player, inGame, constructingOnly, mouseState) { SkipOriginal = args.SkipOriginal });
                MapperTrace.Placement(0, "placement-post-raised", mapper, constructingOnly, mouseState);
            }
            catch (Exception ex) { LogHelper.Error(ex, "Mapper placement completion observer failed"); }
        }
    }

    // Registration and disposal run on the Unity UI thread. The broker snapshots these
    // flags before dispatch, so a registration made during Post joins the next call.
    internal static void SetBuildingUiDemand(bool enabled)
    {
        buildingSetup?.SetEnabled(enabled);
        buildingGuiChecks?.SetEnabled(enabled);
    }

    private static void BuildingSetupPost(PresentationPostEventArgs args)
    {
        if (args.OriginalCompleted && GameBuildingUIAPI.IsAvailable)
            GameBuildingUIAPI.Refresh(args.ViewModel);
    }

    private static void BuildingGuiChecksPost(PresentationPostEventArgs args)
    {
        if (args.OriginalCompleted && GameBuildingUIAPI.IsAvailable)
            GameBuildingUIAPI.Refresh();
    }
}
