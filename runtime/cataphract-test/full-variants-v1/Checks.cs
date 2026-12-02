using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using ByzantineCataphractVariants;

internal static class Checks
{
    private static int checks;
    private static void Yes(bool result,string what){checks++;if(!result)throw new Exception(what);}
    private static string Key(Appearance a)=>$"{a.Coat}/{a.Weapon}/{a.Armor}/{a.Finish}/{a.Shield}";
    private static void Refuse(Action action,string what)
    { bool refused=false;try{action();}catch(InvalidDataException){refused=true;}Yes(refused,what); }
    private static byte[] Signed(byte[] body)
    { using(var sha=SHA256.Create())return body.Concat(sha.ComputeHash(body)).ToArray(); }
    private static void Main(string[] args)
    {
        if(args.Length==1&&args[0]=="--verify-stream-units"){VerifyStreamChecks.Run();return;}
        if(args.Length>0)
        {if(args.Length!=4||args[2]!="--out")throw new ArgumentException("Expected native check mode DIRECTORY --out DIRECTORY");if(args[0]=="--layers")LayerChecks.RunNative(args[1],args[3]);else if(args[0]=="--gallery")LayerChecks.RunGallery(args[1],args[3]);else if(args[0]=="--pilot")PilotChecks.Run(args[1],args[3]);else if(args[0]=="--verify-full"){using(var assets=new NativeAssets(args[1])){string result=assets.VerifyComplete();Directory.CreateDirectory(args[3]);File.WriteAllText(Path.Combine(args[3],"result.txt"),result);Console.WriteLine(result);}}else throw new ArgumentException("Unknown native check mode");return;}
        var finishPositions=new System.Collections.Generic.HashSet<string>();
        for(int seed=0;seed<256;seed++)
        {
            var s=new AppearanceState(new Random(seed));
            var a=Enumerable.Range(1,3864).Select(id=>s.Assign(id,1)).ToArray(); // 46*84; both independent bag periods close.
            for(int i=0;i<a.Length;i+=2)
            {
                Yes(a[i].Weapon!=a[i+1].Weapon,"Both weapons per fresh pair");
                Yes(a[i].Armor!=a[i+1].Armor,"Both armor styles per fresh pair");
            }
            for(int i=0;i<a.Length;i+=6)Yes(a.Skip(i).Take(6).Select(v=>v.Coat).Distinct().Count()==6,"All six horse coats before refill");
            for(int i=0;i<a.Length;i+=7)Yes(a.Skip(i).Take(7).Count(v=>v.Finish==Finish.FireGilded)==1,"Exactly one gilded per fresh seven");
            for(int i=0;i<a.Length;i+=12)Yes(a.Skip(i).Take(12).Select(v=>v.Pair).Distinct().Count()==12,"All coat/weapon pairs per twelve");
            for(int i=0;i<a.Length;i+=23)Yes(a.Skip(i).Take(23).Select(v=>v.Shield).Distinct().Count()==23,"All 23 designs before refill");
            for(int i=0;i<a.Length;i+=84)
            {
                var block=a.Skip(i).Take(84).ToArray();
                Yes(block.Count(v=>v.Finish==Finish.FireGilded)==12,"Twelve gold per84");
                for(int pair=0;pair<12;pair++)
                {
                    Yes(block.Count(v=>v.Pair==pair&&v.Finish==Finish.FireGilded)==1,"One gold for each horse/weapon pair");
                    Yes(block.Count(v=>v.Pair==pair&&v.Finish==Finish.Steel)==6,"Six steel for each horse/weapon pair");
                }
                finishPositions.Add(string.Join(",",block.Select((v,n)=>new{v,n}).Where(x=>x.v.Finish==Finish.FireGilded).Select(x=>x.n%7)));
            }
            // Resume every remaining pool exactly, including all coincident boundaries.
            var start=new AppearanceState(new Random(seed));
            int prefix=1+seed%170;for(int i=1;i<=prefix;i++)start.Assign(i,1);
            byte[] saved=start.Save();var loaded=new AppearanceState(new Random(seed+999));loaded.Load(saved);
            Yes(saved.SequenceEqual(loaded.Save()),"Canonical save roundtrip");
            // Compare through the earliest bag boundary; future random refill need
            // not duplicate another process's RNG, but saved pending draws must.
            int mainPending=prefix%84==0?0:84-prefix%84, stylePending=prefix%2==0?0:2-prefix%2, shieldPending=prefix%23==0?0:23-prefix%23;
            for(int i=1;i<=Math.Max(mainPending,Math.Max(stylePending,shieldPending));i++)
            {
                var left=start.Assign(prefix+i,1);var right=loaded.Assign(prefix+i,1);
                if(i<=mainPending)Yes(left.Coat==right.Coat&&left.Weapon==right.Weapon&&left.Finish==right.Finish,"Entire pending joint cycle resumes exactly");
                if(i<=stylePending)Yes(left.Armor==right.Armor,"Pending style resumes exactly");
                if(i<=shieldPending)Yes(left.Shield==right.Shield,"Entire pending shield bag resumes exactly");
            }
            var original=loaded.Assign(1,8);Yes(Key(original)==Key(start.Assign(1,1)),"Ownership change/duplicate never redraws");
        }
        Yes(finishPositions.Count>100,"Fresh weighted finish bags are not a repeated fixed gold phase");
        var x=new AppearanceState(new Random(1701));x.Assign(1,1);byte[] before=x.Save();
        Yes(Key(x.Assign(1,2))==Key(x.Assign(1,1))&&before.SequenceEqual(x.Save()),"Duplicate does not consume any axis");
        var y=new AppearanceState(new Random(1701));y.Assign(1,1);
        x.ImportFirstTest(999,Weapon.Lance);Yes(Key(x.Assign(2,1))==Key(y.Assign(2,1)),"Legacy migration consumes no new recruit");
        Yes(x.TryGet(999,out var old)&&Key(old)=="Black/Lance/Scale/Steel/10","Accepted first-test visible appearance preserved");
        x.ImportFirstTest(998,Weapon.Native);Yes(x.TryGet(998,out old)&&old.Weapon==Weapon.Native,"Old unknown weapon remains native fallback");
        Yes(x.Remove(999)&&!x.TryGet(999,out _),"Deletion clears exact appearance");
        Yes(x.Assign(999,1).Weapon!=Weapon.Native,"Recycled global after actual removal draws a new appearance");
        before=x.Save();
        for(int i=0;i<before.Length;i++)
        { byte[] bad=(byte[])before.Clone();bad[i]^=128;Refuse(()=>x.Load(bad),"Checksum refuses single-byte corruption");Yes(before.SequenceEqual(x.Save()),"Failed load leaves existing state exact"); }
        Refuse(()=>x.Load(before.Take(before.Length-1).ToArray()),"Truncation rejected");
        // Re-signed malformed data must still fail semantic validation.
        var body=before.Take(before.Length-32).ToArray();body[16]=99;Refuse(()=>x.Load(Signed(body)),"Invalid enum refused even with a correct checksum");
        body=before.Take(before.Length-32).ToArray();body[0]^=1;Refuse(()=>x.Load(Signed(body)),"Unknown magic refused");
        body=before.Take(before.Length-32).Concat(new byte[]{0}).ToArray();Refuse(()=>x.Load(Signed(body)),"Trailing bytes refused");
        var empty=new AppearanceState();empty.Load(new AppearanceState().Save());Yes(empty.Count==0,"Empty roundtrip");
        x.Clear();Yes(x.Count==0,"Session unload clears identities and remaining bags");
        // Interleaved players keep separate aligned pools; no visibility/input/native boundary is mocked here.
        var multi=new AppearanceState(new Random(901));
        var rows=Enumerable.Range(0,84).Select(i=>Enumerable.Range(1,8).Select(p=>multi.Assign(i*8+p,p)).ToArray()).ToArray();
        for(int p=0;p<8;p++)for(int i=0;i<84;i+=7)Yes(rows.Skip(i).Take(7).Count(row=>row[p].Finish==Finish.FireGilded)==1,"Per-player finish bag");
        Console.WriteLine($"PASS {checks} production-state assertions; 256 seeds, 989184 draws, 23 shields/six coats/two weapons/two styles/6:1 finishes; save/corruption/migration/player checks. Integration/graphics/save-hook execution not measured.");
        LayerChecks.Run();
    }
}
