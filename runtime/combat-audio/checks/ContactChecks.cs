using ByzantineCombatAudio;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection.Metadata;
using System.Reflection.Metadata.Ecma335;
using System.Reflection.PortableExecutable;
using System.Security.Cryptography;
using System.Text.Json;

internal static class ContactChecks
{
    private static void Check(bool value,string message) { if (!value) throw new Exception(message); }
    internal static void Run(string bankPath,string manifestPath)
    {
        var wood=new HashSet<short>{39,40,41,58,59,61,77};
        for(short type=1;type<=90;type++)
        {
            Check(RangedHurtPolicy.IsVocal(type,1,0,1)==(!wood.Contains(type)&&type!=55),"ranged native classification " + type);
            Check(!RangedHurtPolicy.IsVocal(type,0,0,1),"fatal ranged damage untouched " + type);
            Check(!RangedHurtPolicy.IsVocal(type,100,1,1),"special projectile reaction untouched " + type);
        }
        Check(!RangedHurtPolicy.IsVocal(60,100,0,0),"uncrewed portable shield");
        Check(!RangedHurtPolicy.IsVocal(60,100,0,-1),"native nonpositive shield crew silent");
        var chance=new HurtSoundChance(new Random(20261004));int kept=0;
        for(int i=0;i<1000000;i++) if(chance.Keep(10)) kept++;
        Check(kept>98500&&kept<101500,"shared 10% RNG rate");
        var swordTypes=new HashSet<int>{27,55,73,74,75,80,82};
        var shieldTypes=new HashSet<int>{26,27,28,75,82};
        for(int a=1;a<=90;a++) for(int d=1;d<=90;d++)
            Check(SwordShieldPolicy.Eligible(SwordShieldPolicy.Stock(a),SwordShieldPolicy.Stock(d),100,90,true,true)==
                (swordTypes.Contains(a)&&shieldTypes.Contains(d)),"stock sword/shield matchup " + a+"/"+d);
        var v=SwordShieldPolicy.Tagged("byzantine:vanguard",null);
        var h=SwordShieldPolicy.Tagged("byzantine:hoplite",null);
        var s=SwordShieldPolicy.Tagged("byzantine:sentinel",null);
        var c=SwordShieldPolicy.Tagged("byzantine:cataphract",null);
        var b=SwordShieldPolicy.Tagged("byzantine:border_rider",null);
        Check(v.Sword&&v.Shield&&!h.CanStrikeShield&&h.Shield&&s.Axe&&!s.Sword&&s.Shield&&!c.CanStrikeShield&&c.Shield&&!b.CanStrikeShield&&!b.Shield,"mod weapon identities");
        foreach(string loadout in new[]{"sword_shield","danish_axe","one_hand_axe"})
        {
            var gear=SwordShieldPolicy.Tagged("byzantine:varangian",loadout);
            Check(gear.Shield&&gear.Sword==(loadout=="sword_shield"),"exact Varangian loadout " + loadout);
            Check(gear.Axe==(loadout!="sword_shield")&&gear.CanStrikeShield,"Varangian sword/axe contact " + loadout);
        }
        Check(!SwordShieldPolicy.Tagged("byzantine:varangian","unknown").CanStrikeShield,"unknown loadout fails closed");
        var axes=new[]{s,SwordShieldPolicy.Tagged("byzantine:varangian","danish_axe"),SwordShieldPolicy.Tagged("byzantine:varangian","one_hand_axe")};
        foreach(var axe in axes)
        {
            for(int d=1;d<=90;d++)
                Check(SwordShieldPolicy.Eligible(axe,SwordShieldPolicy.Stock(d),100,90,true,true)==shieldTypes.Contains(d),"axe versus native shield mapping " + d);
            foreach(var defender in new[]{v,h,s,c,axes[1],axes[2],SwordShieldPolicy.Stock(85,1)})
                Check(SwordShieldPolicy.Eligible(axe,defender,100,90,true,true),"axe versus equipped shield");
            foreach(var defender in new[]{b,SwordShieldPolicy.Stock(85),SwordShieldPolicy.Stock(55)})
                Check(!SwordShieldPolicy.Eligible(axe,defender,100,90,true,true),"axe versus missing/broken shield excluded");
        }
        foreach(var excluded in new[]{h,c,b})
            Check(!SwordShieldPolicy.Eligible(excluded,v,100,90,true,true),"spear/mace attackers excluded");
        Check(!SwordShieldPolicy.Stock(85).Shield&&SwordShieldPolicy.Stock(85,1).Shield,"Demolisher shield can break");
        foreach(var attacker in new[]{v,axes[0],axes[1],axes[2]})
        foreach(var values in new[]{(100u,0u,true,true),(100u,100u,true,true),(100u,101u,true,true),
            (100u,90u,false,true),(100u,90u,true,false)})
            Check(!SwordShieldPolicy.Eligible(attacker,h,values.Item1,values.Item2,values.Item3,values.Item4),"sword/axe kill/no damage/reused identity excluded");
        var bank=ShieldHitPack.Read(bankPath);
        using var manifest=JsonDocument.Parse(File.ReadAllText(manifestPath));
        var meta=manifest.RootElement;
        string Sha(byte[] bytes)=>Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
        Check(bank.Length==7&&meta.GetProperty("clips").GetArrayLength()==7,"seven shield sources");
        byte[] packed=File.ReadAllBytes(bankPath);
        Check(Sha(packed)==meta.GetProperty("pack_sha256").GetString(),"shield pack manifest identity");
        var unique=new HashSet<string>();
        for(int i=0;i<bank.Length;i++)
        {
            byte[] pcm=new byte[bank[i].Samples.Length*2];Buffer.BlockCopy(bank[i].Samples,0,pcm,0,pcm.Length);
            var entry=meta.GetProperty("clips")[i];
            Check(entry.GetProperty("detected_strikes").GetInt32()==1&&bank[i].Rate==48000&&
                bank[i].Samples.Length==entry.GetProperty("samples").GetInt32()&&Sha(pcm)==entry.GetProperty("pcm_sha256").GetString(),"shield source/PCM identity");
            Check(bank[i].Samples[0]==0&&bank[i].Samples.Last()==0&&bank[i].Samples.Max(x=>Math.Abs((int)x))<=20675,"shield fade and peak ceiling");
            unique.Add(Sha(pcm));
        }
        Check(unique.Count==7,"seven distinct shield PCMs");
        var shuffle=new BowShotShuffle(7,20261004);int prev=-1;
        for(int bag=0;bag<10000;bag++)
        {
            var seen=new HashSet<int>();
            for(int i=0;i<7;i++){int next=shuffle.Next();Check(next!=prev,"no adjacent shield repeat");seen.Add(next);prev=next;}
            Check(seen.Count==7,"complete seven-clip shuffle");
        }
        string temp=Path.GetTempFileName();
        try
        {
            var wrongRate=(byte[])packed.Clone();BitConverter.GetBytes(44100).CopyTo(wrongRate,12);
            var huge=(byte[])packed.Clone();BitConverter.GetBytes(int.MaxValue).CopyTo(huge,16);
            foreach(var bytes in new[]{packed.Take(7).ToArray(),packed.Take(packed.Length-1).ToArray(),packed.Concat(new byte[]{0}).ToArray(),wrongRate,huge})
            {
                File.WriteAllBytes(temp,bytes);bool rejected=false;
                try{ShieldHitPack.Read(temp);}catch(Exception ex) when(ex is IOException || ex is InvalidDataException){rejected=true;}
                Check(rejected,"malformed shield bank rejected");
            }
        }
        finally{File.Delete(temp);}
        VerifyOwnerMetadata();
        Console.WriteLine($"PASS: ranged fatal/special/siege exclusions; 10% sample {kept}/1000000; 8100 stock sword/shield matchups, 270 axe/native matchups, exact mod sword/axe loadouts, kill/identity exclusions; seven distinct single-strike PCMs; 10000 complete seven-clip shuffles; installed identity-owner metadata.");
    }
    private static void VerifyOwnerMetadata()
    {
        string game=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),"Steam","steamapps","common","Stronghold Crusader Definitive Edition");
        void Verify(string path,string owner,string[] fields,string method,int parameterCount)
        {
            using var stream=File.OpenRead(path);using var pe=new PEReader(stream);var md=pe.GetMetadataReader();
            var type=md.TypeDefinitions.Select(md.GetTypeDefinition).Single(t=>md.GetString(t.Name)==owner);
            foreach(string field in fields)
                Check(type.GetFields().Select(md.GetFieldDefinition).Any(f=>md.GetString(f.Name)==field),"installed identity field " + owner+"."+field);
            var read=md.TypeDefinitions.Select(md.GetTypeDefinition).SelectMany(t=>t.GetMethods()).Select(md.GetMethodDefinition)
                .Single(m=>md.GetString(m.Name)==method);
            var sig=md.GetBlobReader(read.Signature);Check(sig.ReadSignatureHeader().IsInstance&&sig.ReadCompressedInteger()==parameterCount,"installed identity method " + method);
        }
        Verify(Path.Combine(game,"BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll"),"UnitSprites",new[]{"placement"},"TryReadTag",5);
        // Both preview identity owners use this name; inspect each declared owner directly.
        using var preview=File.OpenRead(Path.Combine(game,"BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll"));
        using var pe2=new PEReader(preview);var metadata=pe2.GetMetadataReader();
        var plugin=metadata.TypeDefinitions.Select(metadata.GetTypeDefinition).Single(t=>metadata.GetString(t.Name)=="PreviewPlugin");
        foreach(string f in new[]{"hoplites","borderRiders"})
            Check(plugin.GetFields().Select(metadata.GetFieldDefinition).Any(d=>metadata.GetString(d.Name)==f),"installed preview identity field " + f);
        foreach(string owner in new[]{"HoplitePlacement","BorderRiderPlacement"})
        {
            var t=metadata.TypeDefinitions.Select(metadata.GetTypeDefinition).Single(d=>metadata.GetString(d.Name)==owner);
            var m=t.GetMethods().Select(metadata.GetMethodDefinition).Single(d=>metadata.GetString(d.Name)=="ReadIdentity");
            var sig=metadata.GetBlobReader(m.Signature);Check(sig.ReadSignatureHeader().IsInstance&&sig.ReadCompressedInteger()==3,"installed preview identity signature " + owner);
        }
        using var audio=File.OpenRead(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed/UnityEngine.AudioModule.dll"));
        using var audioPe=new PEReader(audio);var am=audioPe.GetMetadataReader();
        var source=am.TypeDefinitions.Select(am.GetTypeDefinition).Single(t=>am.GetString(t.Name)=="AudioSource");
        int matching=0;
        foreach(var method in source.GetMethods().Select(am.GetMethodDefinition).Where(m=>am.GetString(m.Name)=="PlayOneShot"))
        {
            var signature=am.GetBlobReader(method.Signature);
            if(!signature.ReadSignatureHeader().IsInstance||signature.ReadCompressedInteger()!=2)continue;
            Check(signature.ReadByte()==1&&signature.ReadByte()==0x12,"final audio void/class signature");
            int coded=signature.ReadCompressedInteger();Check((coded&3)==0,"AudioClip type definition in Unity AudioModule");
            var clip=am.GetTypeDefinition(MetadataTokens.TypeDefinitionHandle(coded>>2));
            Check(am.GetString(clip.Name)=="AudioClip"&&signature.ReadByte()==12&&signature.RemainingBytes==0&&method.RelativeVirtualAddress!=0,
                "final PlayOneShot managed wrapper takes AudioClip,float");matching++;
        }
        Check(matching==1,"one exact final managed audio overload");
    }
}
