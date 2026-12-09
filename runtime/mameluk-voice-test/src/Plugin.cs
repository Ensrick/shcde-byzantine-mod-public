using BepInEx;
using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using System;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;

namespace MamelukVoiceTest
{
    [BepInPlugin("MamelukVoiceTest","Mameluk cavalry","0.2.0")]
    [BepInDependency("000shcdese","2.14.3")]
    [BepInDependency("byzantine.sdk")]
    [BepInDependency("APIShared_Serp","0.73.4")]
    [BepInDependency("ByzantineMountedHybrid")]
    [BepInDependency("ByzantinePreview")]
    public sealed class Plugin:BaseUnityPlugin
    {
        internal static Runtime Current;
        private static ManualLogSource log;
        private static string directory;
        private static bool started;
        private void Awake()
        {
            log=Logger; directory=Path.GetDirectoryName(Info.Location);
            if(!Config.Bind("General","Enabled",true,"Enable Mameluk recruitment, appearance and dialogue in singleplayer.").Value) return;
            Runtime.Price = Config.Bind("Recruitment", "Gold", 240, "Provisional Mameluk gold price at the Arabian mercenary tent.").Value;
            CrusaderLibrary.Instance.LibraryLoaded+=_=>Start();
        }
        private static void Start()
        {
            if(started) return; started=true;
            try
            {
                string native=Path.Combine(Paths.GameRootPath,"Stronghold Crusader Definitive Edition_Data","Plugins","x86_64","CrusaderDE.dll");
                if(Hash(File.ReadAllBytes(native))!="fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2") throw new InvalidOperationException("Unsupported native build");
                Current=new Runtime(log,directory); Current.Install();
                var driver=new GameObject("Mameluk voice driver"){hideFlags=HideFlags.HideAndDontSave};
                UnityEngine.Object.DontDestroyOnLoad(driver); driver.AddComponent<Driver>();
            }
            catch(Exception ex) { Current?.Dispose(); Current=null; log.LogError("[MMVOX] state=faulted startup="+ex); }
        }
        internal static string Hash(byte[] raw)
        { using(var sha=SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(raw)).Replace("-","").ToLowerInvariant(); }
    }
    public sealed class Driver:MonoBehaviour
    {
        private void Update() => Plugin.Current?.Update();
        private void LateUpdate() => Plugin.Current?.PaintUnits();
    }
}
