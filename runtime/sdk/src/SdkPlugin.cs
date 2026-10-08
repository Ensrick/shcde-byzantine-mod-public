using BepInEx;
using SHCDESE.API.LowLevel;
using System;

namespace ByzantineSdk;

/// <summary>
/// Hosts the native Garrison / recruitment / mapper / building-UI APIs that the Imperial Garrison
/// (StrongholdStaticPreview) and ByzantineNaval use, on the OFFICIAL Script Extender. Until
/// 2026-10-08 these APIs lived only in an uncommitted private fork of the Script Extender; the
/// official 2.14.0 update removed them and disabled Garrison recruitment and naval placement
/// (docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md). Initialization order matches the fork:
/// managed lifecycle hooks at plugin load, then on the Script Extender's library-loaded context
/// the two native candidate hooks, then the recruitment and barracks-variant APIs.
/// Plugins that use these APIs declare a hard [BepInDependency("byzantine.sdk")] so they load after.
/// </summary>
[BepInPlugin(Guid, Name, Version)]
[BepInDependency(ScriptExtenderGuid)]
public sealed class SdkPlugin : BaseUnityPlugin
{
    public const string Guid = "byzantine.sdk";
    public const string Name = "Byzantine SDK";
    public const string Version = "1.0.0";
    public const string ScriptExtenderGuid = "000shcdese";

    private NativeHooks? nativeHooks;

    private void Awake()
    {
        LogHelper.Source = Logger;
        Contracts.Verify();
        ManagedHooks.Install();
        CrusaderLibrary.Instance.LibraryLoaded += OnLibraryLoaded;
    }

    private void OnLibraryLoaded(CrusaderLibraryLoadContext context)
    {
        SeCompat.SetModule(context.ModuleHandle);
        try { nativeHooks = new NativeHooks(context.ModuleHandle); }
        catch (Exception ex) { LogHelper.Error(ex, "Native barracks candidate hooks unavailable; barracks variants stay off"); }
        GameRecruitmentAPI.Initialize(context.ModuleHandle, context.Memory);
        GameBarracksVariantAPI.Initialize(context.ModuleHandle, context.Memory);
        LogHelper.Information($"{Name} {Version} ready on Script Extender {typeof(CrusaderLibrary).Assembly.GetName().Version}: " +
            $"recruitment={(GameRecruitmentAPI.IsAvailable ? "ready" : "UNAVAILABLE")}, barracks variants={(GameBarracksVariantAPI.IsAvailable ? "ready" : "UNAVAILABLE")}, " +
            $"mapper={(GameMapperAPI.IsAvailable ? "ready" : "UNAVAILABLE")}, building UI={(GameBuildingUIAPI.IsAvailable ? "ready" : "UNAVAILABLE")}.");
    }

    private void OnDestroy()
    {
        CrusaderLibrary.Instance.LibraryLoaded -= OnLibraryLoaded;
        ManagedHooks.Uninstall();
        nativeHooks?.Dispose();
    }
}
