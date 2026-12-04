using ByzantineSdkDiagnostics;
using CrusaderDE;
using SHCDESE.EventAPI;
using SHCDESE.ManagedHooks;
using System;
using System.Reflection;

namespace ByzantineSdk;

/// <summary>
/// The managed detours the fork added to the Script Extender's ManagedHookManager, ported 1:1
/// (EngineInterface_Hooks.cs, MainViewModel_Hooks.cs, FatControler_Hooks.cs and the registration
/// lines in ManagedHookManager.Apply). They chain with the Script Extender's own detours on the
/// same methods through MonoMod, exactly as other plugins' detours already do.
/// </summary>
internal static class ManagedHooks
{
    private static ManagedDetour<StartMapperDelegate>? startMapper;
    // APIShared's shared mapper-start owner (MapperStartEvents, APIShared #204) when the installed
    // APIShared provides it; otherwise the SDK keeps its own StartMapperItem detour. Bound by
    // reflection so older APIShared builds and an absent APIShared stay supported.
    private static IDisposable? sharedMapperStart;
    private static Action<bool>? sharedMapperStartEnable;
    private static ManagedDetour<PlaceMapperDelegate>? placeMapper;
    private static ManagedDetour<SetUpInBuildingDelegate>? setUpInBuilding;
    private static ManagedDetour<GuiUpdateDelegate>? guiUpdate;

    internal delegate int StartMapperDelegate(int mapper);
    internal delegate void PlaceMapperDelegate(int mapper, int x, int y, int size, int player, bool inGame, bool constructingOnly, int mouseState);
    internal delegate void SetUpInBuildingDelegate(MainViewModel instance, int overridePanel, int overrideType);
    internal delegate void GuiUpdateDelegate(FatControler instance);

    internal static void Install()
    {
        try
        {
            bool shared = TryRegisterSharedMapperStart();
            if (!shared) startMapper = new ManagedDetour<StartMapperDelegate>(Method(typeof(EngineInterface), nameof(EngineInterface.StartMapperItem), BindingFlags.Public | BindingFlags.Static), (StartMapperDelegate)StartMapperHook);
            placeMapper = new ManagedDetour<PlaceMapperDelegate>(Method(typeof(EngineInterface), nameof(EngineInterface.PlaceMapperItem), BindingFlags.Public | BindingFlags.Static), (PlaceMapperDelegate)PlaceMapperHook);
            GameMapperAPI.SetAvailable((shared || startMapper!.Hook.IsApplied) && placeMapper.Hook.IsApplied);
            if (shared) sharedMapperStartEnable!(true);
            LogHelper.Information(shared ? "Mapper start: observing APIShared's shared StartMapperItem hook (no SDK detour)."
                : "Mapper start: SDK StartMapperItem detour (APIShared MapperStartEvents unavailable).");
        }
        catch (Exception ex) { GameMapperAPI.SetAvailable(false); LogHelper.Error(ex, "Mapper lifecycle hooks unavailable"); }
        try
        {
            setUpInBuilding = new ManagedDetour<SetUpInBuildingDelegate>(Method(typeof(MainViewModel), nameof(MainViewModel.setUpInbuilding), BindingFlags.Public | BindingFlags.Instance), (SetUpInBuildingDelegate)SetUpInBuildingHook);
            guiUpdate = new ManagedDetour<GuiUpdateDelegate>(Method(typeof(FatControler), nameof(FatControler.NoesisGUIUpdateChecksInGame), BindingFlags.Public | BindingFlags.Instance), (GuiUpdateDelegate)GuiUpdateHook);
            GameBuildingUIAPI.SetAvailable(setUpInBuilding.Hook.IsApplied && guiUpdate.Hook.IsApplied);
        }
        catch (Exception ex) { GameBuildingUIAPI.SetAvailable(false); LogHelper.Error(ex, "Building UI lifecycle hooks unavailable"); }
        LogHelper.Information($"Managed hooks: mapper lifecycle {(GameMapperAPI.IsAvailable ? "ready" : "UNAVAILABLE")}, building UI lifecycle {(GameBuildingUIAPI.IsAvailable ? "ready" : "UNAVAILABLE")}.");
    }

    internal static void Uninstall()
    {
        MapperTrace.Emit(0, "sdk-uninstall", 87);
        GameMapperAPI.SetAvailable(false);
        GameBuildingUIAPI.SetAvailable(false);
        try { sharedMapperStartEnable?.Invoke(false); } catch (Exception ex) { LogHelper.Error(ex, "Mapper start observer disable failed"); }
        setUpInBuilding?.Hook?.Undo(); guiUpdate?.Hook?.Undo(); startMapper?.Hook?.Undo(); placeMapper?.Hook?.Undo();
    }

    private static MethodInfo Method(Type type, string name, BindingFlags flags) =>
        type.GetMethod(name, flags) ?? throw new MissingMethodException(type.FullName, name);

    private static int StartMapperHook(int mapper)
    {
        MapperTrace.Emit(0, "hook-enter", mapper);
        int result = startMapper!.Trampoline(mapper);
        MapperStarted(mapper, result);
        return result;
    }

    // MapperStartEvents order: starting, camera Pre, the original once, camera Post, completed.
    // completed is skipped when the original throws, as the SDK detour skipped OnStarted.
    private static void MapperStarting(int mapper) => MapperTrace.Emit(0, "hook-enter", mapper);

    private static void MapperStarted(int mapper, int result)
    {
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
    }

    private static bool TryRegisterSharedMapperStart()
    {
        try
        {
            Assembly? api = null;
            foreach (Assembly loaded in AppDomain.CurrentDomain.GetAssemblies())
                if (loaded.GetName().Name == "APIShared") { api = loaded; break; }
            Type? events = api?.GetType("APIShared.Presentation.MapperStartEvents", false);
            MethodInfo? register = events?.GetMethod("TryRegister", BindingFlags.Public | BindingFlags.Static, null,
                new[] { typeof(string), typeof(string), typeof(Action<int>), typeof(Action<int, int>), typeof(bool),
                    api?.GetType("APIShared.Presentation.PresentationRegistration", false)?.MakeByRefType() ?? typeof(object).MakeByRefType(),
                    typeof(string).MakeByRefType(), typeof(int) }, null);
            if (register == null) return false;
            var args = new object?[] { SdkPlugin.Guid, "legacy-mapper-start", (Action<int>)MapperStarting,
                (Action<int, int>)MapperStarted, false, null, null, 0 };
            if (!(register.Invoke(null, args) is bool ok) || !ok || args[5] == null)
            {
                LogHelper.Information("APIShared MapperStartEvents refused the SDK observer: " + (args[6] as string ?? "no reason"));
                return false;
            }
            object registration = args[5]!;
            MethodInfo? setEnabled = registration.GetType().GetMethod("SetEnabled", BindingFlags.Public | BindingFlags.Instance, null,
                new[] { typeof(bool) }, null);
            if (setEnabled == null) return false;
            sharedMapperStart = registration as IDisposable;
            sharedMapperStartEnable = enabled => setEnabled.Invoke(registration, new object[] { enabled });
            return true;
        }
        catch (Exception ex) { LogHelper.Error(ex, "APIShared MapperStartEvents binding failed; using the SDK detour"); return false; }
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

    private static void SetUpInBuildingHook(MainViewModel instance, int overridePanel, int overrideType)
    {
        setUpInBuilding!.Trampoline(instance, overridePanel, overrideType);
        GameBuildingUIAPI.Refresh(instance);
    }

    private static void GuiUpdateHook(FatControler instance)
    {
        guiUpdate!.Trampoline(instance);
        GameBuildingUIAPI.Refresh();
    }
}
