using System;
using System.IO;
using System.Collections.Generic;
using System.Security.Cryptography;
using HospitallerTest;

static class Tests
{
    static int assertions;
    static void Check(bool condition,string message) { assertions++; if(!condition) throw new Exception(message); }
    static void Main(string[] args)
    {
        AppearanceTests.Run(Check);
#if NETFRAMEWORK
        if(args.Length>2) AppearanceConfigTests.Run(Check,args[2]);
#endif
        var ids=new Identities();
        Check(!ids.Add(0),"zero global"); Check(ids.Add(123),"new exact tag");
        Check(!ids.Has(123,26) && !ids.Has(124,27),"carrier and global both required");
        Check(!ids.Add(123),"no duplicate HP application");
        byte[] save=ids.Save(); ids.Clear(); ids.Load(save); Check(ids.Has(123,27),"saved identity");
        ids.Load(null); Check(ids.Count==0,"no data map clears tags");
        ids.Add(456); try { ids.Load(new byte[]{1,2,3}); } catch(EndOfStreamException) { }
        Check(ids.Count==0,"malformed data fails closed");
        ids.Load(save); ids.Remove(123); Check(ids.Count==0,"delete cleanup");
        Check(Policy.DoubleHealth(25000)==50000,"HP2x");
        Check(Policy.DoubleHealth(uint.MaxValue)==int.MaxValue,"HP saturation");
        Check(Policy.DoubleDamage(1800)==3600 && Policy.DoubleDamage(-1)==-1 && Policy.DoubleDamage(0)==0,"damage rules");
        Check(Policy.DoubleDamage(int.MaxValue)==int.MaxValue,"damage saturation");
        foreach(var pair in new[]{new[]{26,16},new[]{29,12},new[]{51,20}})
            for(int flag=0;flag<32;flag++)
                Check(Policy.Active((flag&1)!=0,(flag&2)!=0,(flag&4)!=0?1:0,
                    (flag&8)!=0?pair[0]:27,(flag&16)!=0?pair[1]:15)==(flag==31),"standalone troop visibility gate");
        for(int sub=0;sub<70;sub++) for(int screen=0;screen<30;screen++)
            Check(Policy.Active(true,true,1,sub,screen)==
                ((sub==26 && screen==16)||(sub==29 && screen==12)||(sub==51 && screen==20)),"no overlay on ruins or unrelated menus");
        Check(Policy.Clips.Length==14,"all fourteen gameplay banks retained");
        bool ClearOf(float x,float y,float width,float height) =>
            Policy.SpawnPanelLeft+Policy.SpawnPanelWidth<=x || x+width<=Policy.SpawnPanelLeft ||
            Policy.SpawnPanelTop+Policy.SpawnPanelHeight<=y || y+height<=Policy.SpawnPanelTop;
        Check(ClearOf(284,44,64,34),"placement panel clears Cheer including its background");
        Check(ClearOf(360,44,150,27),"placement panel clears native-size landscape toggle");
        for(int flags=0;flags<512;flags++)
            Check(Policy.CanPlace((flags&1)!=0,(flags&2)!=0,(flags&4)!=0?275:274,(flags&8)==0,
                (flags&16)==0,(flags&32)!=0?3:2,(flags&64)==0,(flags&128)!=0?7:1,(flags&256)!=0?275:270)==(flags==511),"exact editor invocation gate");
        for(int count=2;count<=192;count++)
        {
            Check(Policy.Frame(0,4,count,true)==0 && Policy.Frame(4,4,count,true)==0,"loop boundary");
            Check(Policy.Frame(4,4,count,false)==count-1,"complete nonloop endpoint");
            for(int p=0;p<24;p++) Check(Policy.Phase(p,24,count)>=0 && Policy.Phase(p,24,count)<count,"native slot bound");
        }
        var playback=new Playback();
        foreach(string key in Policy.Attacks)
        {
            int previous=-1;
            for(int p=0;p<=110;p++)
            {
                int frame=Policy.AttackFrame(key,p/10.0,48);
                Check(frame>=previous && frame>=0 && frame<48,"monotonic combat time map"); previous=frame;
            }
            Check(Policy.AttackFrame(key,0,48)==0 && Policy.AttackFrame(key,11,48)==47,"attack and recovery endpoints");
        }
        for(int attack=0;attack<10;attack++)
            for(int phase=0;phase<12;phase++)
            {
                string key=playback.Action(224+(attack%2)*96+phase*8,false,attack*45+phase,out _,out int nativePhase);
                Check(key==Policy.Attacks[attack%5] && nativePhase==phase,"all five attacks in cycle");
            }
        playback.State(111,100); playback.Action(1080,false,120,out _,out _); playback.State(110,140);
        Check(playback.Action(1080,false,150,out _,out _)=="death_arrow","corpse preserves arrow identity");
        playback=new Playback();
        for(int stride=0;stride<9;stride++) for(int p=0;p<16;p++)
        {
            Check(playback.Action(p*8,false,0,out _,out int phase)=="walk" && phase==p,"walk phase mapping");
            Check(playback.Stride==stride,"all three cloth strides retained");
        }
        Check(playback.Action(0,true,0,out _,out _)=="sprint","faster stat selects sprint");
        playback.State(106,12); playback.State(0,14); Check(playback.LastState==106,"transient0 retains state");
        playback.Reset(100); Check(playback.AttackNumber==-1 && playback.Stride==0 && playback.Death=="death_forward","pooled global reset");
        var fixture=Manifest.Parse("{\"schema\":1,\"pages\":[],\"clips\":[{\"key\":\"fixture\",\"count\":1,\"seconds\":0.25,\"loop\":false,\"cells\":[{\"page\":0,\"x\":2,\"y\":3,\"w\":8,\"h\":9,\"pivotX\":4.5,\"pivotY\":-1.25}]}]}");
        Check(fixture.schema==1 && fixture.pages.Length==0 && fixture.clips.Length==1,"managed manifest fields populated");
        Check(fixture.clips[0].seconds==.25f && fixture.clips[0].cells[0].pivotX==4.5f &&
            fixture.clips[0].cells[0].pivotY==-1.25f,"fractional durations and off-rect pivot retained");
        bool missing=false; try { Manifest.Parse("{\"schema\":1}"); } catch(KeyNotFoundException) { missing=true; }
        Check(missing,"missing required fields rejected");
        bool wrong=false; try { Manifest.Parse("{\"schema\":2,\"pages\":[],\"clips\":[]}"); } catch(InvalidDataException) { wrong=true; }
        Check(wrong,"unsupported schema rejected");
        if(args.Length>0) CheckAtlas(args[0]);
        VoiceTests.Run(Check,args.Length>1?args[1]:null);
        AtlasTextureTests.Run(Check);
#if NETFRAMEWORK
        AppearanceBankTests.Run(Check);
#endif
        Console.WriteLine($"PASS {assertions} assertions; managed atlas parser, identity, stats, UI gating and animation routing. Live native acceptance pending.");
    }
    static void CheckAtlas(string path)
    {
        Manifest atlas=Manifest.Parse(File.ReadAllText(path));
        Check(atlas.schema==1 && atlas.pages.Length==22 && atlas.clips.Length==14,"actual runtime atlas parsed");
        string directory=Path.GetDirectoryName(path);
        foreach(Page page in atlas.pages)
        {
            Check(Path.GetFileName(page.image)==page.image && Path.GetFileName(page.mask)==page.mask,"page path contained");
            foreach(var pair in new[]{new[]{page.image,page.imageSha},new[]{page.mask,page.maskSha}})
                using(var sha=SHA256.Create()) using(var stream=File.OpenRead(Path.Combine(directory,pair[0])))
                    Check(BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","").ToLowerInvariant()==pair[1],"actual page hash");
        }
        int frames=0;
        for(int i=0;i<atlas.clips.Length;i++)
        {
            Clip clip=atlas.clips[i];
            Check(clip.key==Policy.Clips[i] && clip.seconds>0 && clip.cells.Length==clip.count*8,"all runtime action fields and facings");
            foreach(Cell cell in clip.cells)
            {
                Check(cell.page>=0 && cell.page<atlas.pages.Length && cell.x>=0 && cell.y>=0 &&
                    cell.w>0 && cell.h>0 && cell.x+cell.w<=2048 && cell.y+cell.h<=2048,"actual atlas cell bounds");
                Check(!float.IsNaN(cell.pivotX) && !float.IsNaN(cell.pivotY) &&
                    !float.IsInfinity(cell.pivotX) && !float.IsInfinity(cell.pivotY),"actual pivot fields");
            }
            frames+=clip.cells.Length;
        }
        Check(frames==7760,"all 7760 real runtime cells decoded");
    }
}
