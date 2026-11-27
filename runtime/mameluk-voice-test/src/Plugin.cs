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
    [BepInPlugin("MamelukVoiceTest","Mameluk voice test","0.1.0.1")]
    [BepInDependency("000shcdese","2.14.3")]
    public sealed class Plugin:BaseUnityPlugin
    {
        internal static Runtime Current;
        private static ManualLogSource log;
        private static string directory;
        private static bool started;
        private void Awake()
        {
            log=Logger; directory=Path.GetDirectoryName(Info.Location);
            if(!Config.Bind("General","Enabled",true,"Editor-only exact Mameluk voice identity, Horse Archer placeholder art/stats.").Value) return;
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
    public sealed class Driver:MonoBehaviour { private void Update()=>Plugin.Current?.Update(); }
}
