using BepInEx.Configuration;
using BepInEx.Logging;
using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace HospitallerTest
{
    // 0.1.4.1: the outfit banks use the installed 0.1.3.3/0.1.3.4 deferred loader (Atlas) too. At startup only each
    // bank's manifest is read and checked against the original's timing and framing. Their page files are verified and
    // decoded in the background one bank at a time, after the original bank is complete (the selected outfit first),
    // or earlier for the page a draw needs. A page that fails its check retires that bank (the unified Hospitaller
    // pair together) and the outfit resolves again without it, as a missing or invalid bank did at startup in 0.1.4
    // (Templar falls back to Hospitaller, the unified pair to the original art). Retired banks stop loading at once
    // and are destroyed with this bank.
    internal sealed class AppearanceBank : IDisposable
    {
        private readonly Atlas original;
        private Atlas hospitaller, black, templar;
        private readonly List<Atlas> retired = new List<Atlas>();
        private readonly ConfigEntry<Outfit> choice;
        private readonly ManualLogSource log;
        private bool settled;
        internal readonly AppearanceOptions Options;
        internal bool TemplarReady => templar != null;
        internal Outfit Effective => AppearancePolicy.Resolve(choice.Value, TemplarReady);

        internal AppearanceBank(Atlas original, ConfigEntry<Outfit> choice, string directory, ManualLogSource log)
        {
            this.original=original; this.choice=choice; this.log=log;
            string art=Path.Combine(directory,"art");
            Manifest baseline=Manifest.Parse(File.ReadAllText(Path.Combine(art,"atlas.json")));
            Atlas Load(string look)
            {
                string path=Path.Combine(art,"looks",look,"atlas.json");
                if(!File.Exists(path)) return null;
                try
                {
                    AppearancePolicy.RequireCompatible(baseline,Manifest.Parse(File.ReadAllText(path)));
                    return new Atlas(path,original.Upload,s => log.LogInfo(s),label:"Hospitaller outfit art ("+look+")");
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

        // Unity thread, once per frame after the original bank's Pump. One outfit bank loads at a time, so the
        // per-frame upload budget and the number of background threads are not multiplied.
        internal void Pump()
        {
            if(settled || !original.Complete) return;
            Atlas bank=Effective==Outfit.Templar ? Pending(templar) ?? Pending(hospitaller) ?? Pending(black)
                : Pending(hospitaller) ?? Pending(black) ?? Pending(templar);
            if(bank==null) { settled=true; return; }
            try { bank.Begin(); bank.Pump(); }
            catch(Exception ex) { Retire(bank,ex); return; }
            Exception failure=bank.Failure;
            if(failure!=null) Retire(bank,failure);
        }
        private static Atlas Pending(Atlas bank) => bank!=null && !bank.Complete ? bank : null;

        internal void Draw(SpriteRenderer renderer,string key,int frame,int facing,int chop,Color nativeColour)
        {
            for(;;) // each retirement removes a bank, so this ends with a drawn outfit or the original
            {
                Atlas selected=Effective==Outfit.Templar ? templar :
                    AppearancePolicy.NativeBlack(nativeColour.r,nativeColour.g,nativeColour.b) ? black : hospitaller;
                if(selected==null) { original.Draw(renderer,key,frame,facing,chop); return; }
                try { selected.Draw(renderer,key,frame,facing,chop); return; }
                catch(Exception) when (selected.Failure!=null) { Retire(selected,selected.Failure); }
            }
        }

        // A failed outfit page: stop that bank; the outfit resolves again without it (Templar falls back to
        // Hospitaller, the unified pair to the original art). Objects already on screen stay valid until the next
        // draw replaces them; they are destroyed with this bank. The saved preference is not changed.
        private void Retire(Atlas bank,Exception why)
        {
            if(ReferenceEquals(bank,templar)) templar=null;
            else if(ReferenceEquals(bank,hospitaller) || ReferenceEquals(bank,black))
            {
                foreach(Atlas pair in new[]{ hospitaller,black }) if(pair!=null && !ReferenceEquals(pair,bank)) { pair.Cancel(); retired.Add(pair); }
                hospitaller=black=null;
            }
            else return;
            bank.Cancel(); retired.Add(bank);
            log.LogWarning("Outfit bank unavailable: "+bank.Label+": "+why.Message+"; effective="+Effective+
                ", unified Hospitaller="+(hospitaller!=null)+", Templar="+TemplarReady+".");
        }

        public void Dispose()
        {
            Options.Dispose(); templar?.Dispose(); black?.Dispose(); hospitaller?.Dispose();
            foreach(Atlas bank in retired) bank.Dispose();
            retired.Clear();
        }
    }
}
