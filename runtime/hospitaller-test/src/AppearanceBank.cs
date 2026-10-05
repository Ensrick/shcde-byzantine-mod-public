using BepInEx.Configuration;
using BepInEx.Logging;
using System;
using System.IO;
using UnityEngine;

namespace HospitallerTest
{
    internal sealed class AppearanceBank : IDisposable
    {
        private readonly Atlas original;
        private Atlas hospitaller, black, templar;
        private readonly ConfigEntry<Outfit> choice;
        internal readonly AppearanceOptions Options;
        internal bool TemplarReady => templar != null;
        internal Outfit Effective => AppearancePolicy.Resolve(choice.Value, TemplarReady);

        internal AppearanceBank(Atlas original, ConfigEntry<Outfit> choice, string directory, ManualLogSource log)
        {
            this.original=original; this.choice=choice;
            string art=Path.Combine(directory,"art");
            Manifest baseline=Manifest.Parse(File.ReadAllText(Path.Combine(art,"atlas.json")));
            Atlas Load(string look)
            {
                string path=Path.Combine(art,"looks",look,"atlas.json");
                if(!File.Exists(path)) return null;
                try
                {
                    AppearancePolicy.RequireCompatible(baseline,Manifest.Parse(File.ReadAllText(path)));
                    return new Atlas(path);
                }
                catch(Exception ex) { log.LogWarning("Outfit bank unavailable: "+look+": "+ex.Message); return null; }
            }
            hospitaller=Load("hospitaller"); black=Load("hospitaller-black");
            if(hospitaller==null || black==null)
            { hospitaller?.Dispose(); black?.Dispose(); hospitaller=black=null; }
            templar=Load("templar");
            Options=new AppearanceOptions(choice,this,log);
            log.LogInfo("Military-order appearance: requested="+choice.Value+", effective="+Effective+
                ", unified Hospitaller="+(hospitaller!=null)+", Templar="+TemplarReady+". Missing art retains original.");
        }

        internal void Draw(SpriteRenderer renderer,string key,int frame,int facing,int chop,Color nativeColour)
        {
            Atlas selected=Effective==Outfit.Templar ? templar :
                AppearancePolicy.NativeBlack(nativeColour.r,nativeColour.g,nativeColour.b) ? black : hospitaller;
            (selected ?? original).Draw(renderer,key,frame,facing,chop);
        }
        public void Dispose()
        {
            Options.Dispose(); templar?.Dispose(); black?.Dispose(); hospitaller?.Dispose();
        }
    }
}
