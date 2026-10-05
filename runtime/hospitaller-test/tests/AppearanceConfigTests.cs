#if NETFRAMEWORK
using System;
using System.IO;
using BepInEx.Configuration;
using HospitallerTest;

static class AppearanceConfigTests
{
    internal static void Run(Action<bool,string> check,string path)
    {
        if(File.Exists(path)) throw new InvalidOperationException("Use a fresh config test path");
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path)));
        var config=new ConfigFile(path,false);
        ConfigEntry<Outfit> value=config.Bind("Appearance","Outfit",Outfit.Hospitaller,"Appearance-only choice");
        check(value.Value==Outfit.Hospitaller,"external config defaults to Hospitaller");
        value.Value=Outfit.Templar; config.Save();
        var reload=new ConfigFile(path,false);
        ConfigEntry<Outfit> saved=reload.Bind("Appearance","Outfit",Outfit.Hospitaller,"Appearance-only choice");
        check(saved.Value==Outfit.Templar,"external Templar preference survives restart");
        saved.Value=Outfit.Hospitaller; reload.Save(); config.Reload();
        check(value.Value==Outfit.Hospitaller,"external Hospitaller preference survives reload");
        check(File.ReadAllText(path).Contains("Outfit = Hospitaller"),"readable enum written to external config");
    }
}
#endif
