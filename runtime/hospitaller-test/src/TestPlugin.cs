using BepInEx;
using BepInEx.Logging;
using BepInEx.Configuration;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using System;
using System.IO;
using UnityEngine;

namespace HospitallerTest
{
    [BepInPlugin("HospitallerTest", "Hospitaller editor test", "0.1.4")]
    [BepInDependency("000shcdese", "2.12.0")]
    [BepInDependency("ByzantineUnits", BepInDependency.DependencyFlags.SoftDependency)]
    [BepInDependency("ByzantinePreview", BepInDependency.DependencyFlags.SoftDependency)]
    [BepInDependency("ByzantineRosterBalance", BepInDependency.DependencyFlags.SoftDependency)]
    public sealed class TestPlugin : BaseUnityPlugin
    {
        private static ManualLogSource log;
        private static string directory;
        private static TestRuntime runtime;
        private static bool started;
        private static ConfigEntry<Outfit> outfit;
        private void Awake()
        {
            log=Logger; directory=Path.GetDirectoryName(Info.Location);
            outfit=Config.Bind("Appearance", "Outfit", Outfit.Hospitaller,
                "Military-order appearance only. Options > Player. Templar requires its complete art bank; missing art retains Hospitaller. Stats, voices and animations do not change.");
            if (!Config.Bind("General", "Enabled", true, "Separate singleplayer editor test; next game start.").Value) return;
            CrusaderLibrary.Instance.LibraryLoaded += _ => Start();
        }
        private static void Start()
        {
            if (started) return; started=true;
            try
            {
                string native=Path.Combine(Paths.GameRootPath,"Stronghold Crusader Definitive Edition_Data","Plugins","x86_64","CrusaderDE.dll");
                if (Atlas.Sha(native)!="fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2")
                    throw new InvalidOperationException("Unsupported native game build; test stays off.");
                var art=new Atlas(Path.Combine(directory,"art","atlas.json"));
                runtime=new TestRuntime(log, art, directory, outfit);
                runtime.Install();
                var driver=new GameObject("Hospitaller test driver") { hideFlags=HideFlags.HideAndDontSave };
                UnityEngine.Object.DontDestroyOnLoad(driver); driver.AddComponent<TestDriver>();
                log.LogInfo("Hospitaller test ready: 14 frozen eight-facing gameplay actions, standalone Place Hospitaller button below Cheer, no animation dropdown, exact IDs, 2x HP and melee damage. Stock Swordsmen unchanged.");
            }
            catch (Exception ex)
            {
                runtime?.Dispose(); runtime=null;
                log.LogError("Hospitaller test not started; native units unchanged: "+ex);
            }
        }
        internal static void UpdateTest() => runtime?.Update();
        internal static void RefreshTest() => runtime?.Refresh();
    }
    public sealed class TestDriver : MonoBehaviour
    {
        private void Update() => TestPlugin.UpdateTest();
        private void LateUpdate() => TestPlugin.RefreshTest();
    }
}
