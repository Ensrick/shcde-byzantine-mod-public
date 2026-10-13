// Same public-input replay against the preserved old helper and new candidate.
using System;
using System.Reflection;
using BepInEx;
using BepInEx.Bootstrap;
using BepInEx.Logging;
using ByzantineTroopDds;
[assembly:AssemblyInformationalVersion("delayed-registry-source-control")]
internal sealed class DelayedPlugin:BaseUnityPlugin {}
internal static class DelayedRegistryChecks
{
    public static int Main()
    {
        var plugin=new DelayedPlugin();
        plugin.Info=new PluginInfo{Metadata=new BepInPlugin{GUID="delayed.guid",Name="delayed friendly"},Location=typeof(DdsTexture).Assembly.Location};
        Chainloader.PluginInfos.Add(plugin.Info.Metadata.GUID,plugin.Info);
        Logger.Sources.Add(new ManualLogSource(plugin.Info.Metadata.Name));
        SHCDESE.API.LowLevel.CrusaderLibrary.Instance.Loaded=true;
        ArtTimeCapability.Ready();
        bool early=ArtEvidence.Bootstrap(false);
        plugin.Info.Instance=plugin;
        bool recovered=ArtEvidence.Bootstrap(true);
        Console.WriteLine("DELAYED_REGISTRY early="+early+" recovered="+recovered+" expected_recovered=True");
        return !early&&recovered ? 0 : 17;
    }
}
