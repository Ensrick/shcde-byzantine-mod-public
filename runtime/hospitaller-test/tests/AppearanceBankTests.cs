#if NETFRAMEWORK
// 0.1.4.1: actual AppearanceBank and deferred Atlas over real temporary outfit banks, real background threads, and the
// game's own BepInEx ConfigFile/ManualLogSource. Unity objects/decoder are the declared doubles in UnityDoubles.cs and
// the Options page is the declared double below (Noesis is not loaded offline). No game, GPU, UI or timing claim.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Threading;
using BepInEx.Configuration;
using BepInEx.Logging;
using HospitallerTest;
using UnityEngine;

namespace HospitallerTest
{
    // Declared double for the native Options page selector (src/AppearanceOptions.cs needs the game's Noesis UI).
    internal sealed class AppearanceOptions : IDisposable
    {
        internal static int Disposals;
        internal AppearanceOptions(ConfigEntry<Outfit> choice,AppearanceBank bank,ManualLogSource log) { }
        internal void Update() { }
        public void Dispose() => Disposals++;
    }
}

static class AppearanceBankTests
{
    static readonly string[] Looks={ "hospitaller","black","templar" };
    sealed class Rig : IDisposable
    {
        internal readonly AtlasTextureTests.Fixture Root;
        internal readonly ConfigEntry<Outfit> Choice;
        internal readonly List<string> Lines=new List<string>();
        internal readonly Atlas Original;
        internal readonly AppearanceBank Bank;
        // A look name starting with '!' gets a wrong image SHA-256 in its manifest.
        internal Rig(Outfit outfit,params string[] looks)
        {
            Root=new AtlasTextureTests.Fixture();
            string art=Path.Combine(Root.DirectoryPath,"art");
            AtlasTextureTests.Fixture.Bank(art);
            foreach(string look in looks)
                AtlasTextureTests.Fixture.Bank(Path.Combine(art,"looks",look.TrimStart('!')),imageSha:look.StartsWith("!") ? new string('0',64) : null);
            var config=new ConfigFile(Path.Combine(Root.DirectoryPath,"HospitallerTest.cfg"),false);
            Choice=config.Bind("Appearance","Outfit",outfit,"Appearance-only choice");
            var log=new ManualLogSource("AppearanceBankTests");
            log.LogEvent+=(sender,e)=>Lines.Add(e.Level+": "+e.Data);
            Original=AtlasTextureTests.Open(Path.Combine(art,"atlas.json"),Lines);
            Bank=new AppearanceBank(Original,Choice,Root.DirectoryPath,log);
        }
        internal Atlas Look(string field) => AtlasTextureTests.Field<Atlas>(Bank,field);
        internal List<Atlas> Retired => AtlasTextureTests.Field<List<Atlas>>(Bank,"retired");
        // One Unity frame: TestPlugin.UpdateTest pumps the original, then TestRuntime.Update pumps the outfit banks.
        internal void Frame() { Original.Pump(); Bank.Pump(); Thread.Sleep(1); }
        internal Texture2D Drawn(Outfit? outfit,Color colour)
        {
            if(outfit.HasValue) Choice.Value=outfit.Value;
            var renderer=new SpriteRenderer(); Bank.Draw(renderer,"ready",0,3,0,colour);
            return renderer.sprite.Texture;
        }
        public void Dispose() { Bank.Dispose(); Original.Dispose(); Root.Dispose(); }
    }
    static readonly Color Red=new Color(.8f,.1f,.1f), NativeBlack=new Color(.435f,.435f,.435f);

    internal static void Run(Action<bool,string> check)
    {
        Console.WriteLine("APPEARANCE boundary: actual AppearanceBank/Atlas, real files/threads and BepInEx config/log; Unity and Options UI are declared doubles.");
        int violations=MainThread.Violations;

        AtlasTextureTests.Reset();
        using(var rig=new Rig(Outfit.Hospitaller,"hospitaller","hospitaller-black","templar"))
        {
            check(!UnityEngine.Object.Created.Any() && ImageConversion.Calls.Count==0,"outfit banks read only their manifests at startup");
            check(rig.Bank.TemplarReady && rig.Bank.Effective==Outfit.Hospitaller,"compatible Templar bank selectable; Hospitaller requested");
            check(rig.Lines.Any(l=>l.Contains("Military-order appearance: requested=Hospitaller, effective=Hospitaller, unified Hospitaller=True, Templar=True")),"0.1.4 startup line unchanged");
            rig.Original.Begin();
            rig.Bank.Pump();
            check(Looks.All(n=>!rig.Look(n).Started),"outfit banks wait for the original bank");
            var order=new List<string>(); int most=0; bool early=false;
            var clock=Stopwatch.StartNew();
            while(!(rig.Original.Complete && Looks.All(n=>rig.Look(n).Complete)) && clock.ElapsedMilliseconds<30000)
            {
                rig.Frame();
                foreach(string n in Looks) if(rig.Look(n).Started && !order.Contains(n)) order.Add(n);
                most=Math.Max(most,Looks.Count(n=>rig.Look(n).Started && !rig.Look(n).Complete));
                early|=!rig.Original.Complete && Looks.Any(n=>rig.Look(n).Started);
            }
            check(rig.Original.Complete && Looks.All(n=>rig.Look(n).Complete && rig.Look(n).Failure==null) && rig.Retired.Count==0,"original and every outfit bank complete");
            check(!early,"no outfit bank starts before the original is complete");
            check(order.SequenceEqual(new[]{ "hospitaller","black","templar" }),"selected outfit loads first, then the others");
            check(most==1,"one outfit bank loads at a time");
            check(rig.Lines.Count(l=>l.Contains("Hospitaller art ready "))==1 &&
                new[]{ "hospitaller","hospitaller-black","templar" }.All(n=>rig.Lines.Count(l=>l.Contains("Hospitaller outfit art ("+n+") ready "))==1),
                "each outfit bank logs under its own label; the original's ready line stays unique");
            check(ReferenceEquals(rig.Drawn(null,Red),AtlasTextureTests.Page(rig.Look("hospitaller"))),"team colour draws the unified Hospitaller bank");
            check(ReferenceEquals(rig.Drawn(null,NativeBlack),AtlasTextureTests.Page(rig.Look("black"))),"remapped native black draws the black Hospitaller bank");
            check(ReferenceEquals(rig.Drawn(Outfit.Templar,Red),AtlasTextureTests.Page(rig.Look("templar"))) &&
                ReferenceEquals(rig.Drawn(null,NativeBlack),AtlasTextureTests.Page(rig.Look("templar"))),"Templar choice draws the Templar bank for every colour");
            check(!rig.Lines.Any(l=>l.StartsWith("Warning")),"no warnings for complete banks");
        }
        AtlasTextureTests.Cleaned(check,"appearance bank Dispose");
        check(AppearanceOptions.Disposals>=1,"Options selector disposed with the bank");
        Console.WriteLine("APPEARANCE scheduling/selection checks completed");

        AtlasTextureTests.Reset();
        using(var rig=new Rig(Outfit.Templar,"hospitaller","hospitaller-black","templar"))
        {
            rig.Original.Begin();
            check(ReferenceEquals(rig.Drawn(null,Red),AtlasTextureTests.Page(rig.Look("templar"))),"a draw before loading finishes realizes its own outfit page");
            check(rig.Look("templar").Started && !rig.Look("hospitaller").Started && !rig.Look("black").Started,"only the drawn outfit bank starts early");
        }
        AtlasTextureTests.Cleaned(check,"early first use Dispose");

        AtlasTextureTests.Reset();
        using(var rig=new Rig(Outfit.Templar,"hospitaller","hospitaller-black","!templar"))
        {
            rig.Original.Begin();
            Atlas templar=rig.Look("templar");
            Texture2D drawn=rig.Drawn(null,Red);
            check(ReferenceEquals(drawn,AtlasTextureTests.Page(rig.Look("hospitaller"))),"a failed Templar page draws Hospitaller in the same call");
            check(!rig.Bank.TemplarReady && rig.Bank.Effective==Outfit.Hospitaller && rig.Retired.Count==1 && ReferenceEquals(rig.Retired[0],templar),"failed Templar bank retired");
            check(rig.Choice.Value==Outfit.Templar,"saved preference is not rewritten");
            check(rig.Lines.Count(l=>l.StartsWith("Warning: Outfit bank unavailable: Hospitaller outfit art (templar): Atlas hash mismatch: image.png"))==1,"retirement logged once with its cause");
            check(AtlasTextureTests.Page(templar)==null,"the refused Templar file never becomes a texture");
        }
        AtlasTextureTests.Cleaned(check,"retired first-use bank destroyed with the bank");

        AtlasTextureTests.Reset();
        using(var rig=new Rig(Outfit.Hospitaller,"hospitaller","!hospitaller-black","templar"))
        {
            rig.Original.Begin();
            Atlas hospitaller=rig.Look("hospitaller"),black=rig.Look("black");
            var clock=Stopwatch.StartNew();
            while(!(rig.Look("black")==null && rig.Look("templar").Complete) && clock.ElapsedMilliseconds<30000) rig.Frame();
            check(rig.Look("hospitaller")==null && rig.Look("black")==null && rig.Retired.Contains(hospitaller) && rig.Retired.Contains(black),"a failed black page retires the unified pair together");
            check(rig.Look("templar").Complete,"the Templar bank still loads afterwards");
            check(ReferenceEquals(rig.Drawn(null,Red),AtlasTextureTests.Page(rig.Original)) && ReferenceEquals(rig.Drawn(null,NativeBlack),AtlasTextureTests.Page(rig.Original)),
                "Hospitaller draws the original art for every colour after the pair is retired");
            check(rig.Lines.Count(l=>l.StartsWith("Warning: Outfit bank unavailable: Hospitaller outfit art (hospitaller-black): Atlas hash mismatch: image.png"))==1,"pair retirement logged once with its cause");
        }
        AtlasTextureTests.Cleaned(check,"retired pumped banks destroyed with the bank");

        AtlasTextureTests.Reset();
        using(var rig=new Rig(Outfit.Templar,"hospitaller"))
        {
            check(!rig.Bank.TemplarReady && rig.Bank.Effective==Outfit.Hospitaller && rig.Look("hospitaller")==null && rig.Look("black")==null && rig.Look("templar")==null,
                "missing outfit art retains the original (an incomplete pair is not used)");
            check(AtlasTextureTests.Settle(rig.Original),"original completes");
            rig.Bank.Pump();
            check(ReferenceEquals(rig.Drawn(null,Red),AtlasTextureTests.Page(rig.Original)),"missing outfit art draws the original");
            check(!rig.Lines.Any(l=>l.StartsWith("Warning")),"missing outfit art is not a warning");
        }
        AtlasTextureTests.Cleaned(check,"original-only Dispose");
        check(MainThread.Violations==violations,"every Unity call stayed on the calling thread");
        AtlasTextureTests.Reset(); Console.WriteLine("APPEARANCE failure/fallback checks completed");
    }
}
#endif
