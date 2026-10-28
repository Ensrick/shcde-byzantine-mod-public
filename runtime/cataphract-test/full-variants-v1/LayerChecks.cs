using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Diagnostics;
using ByzantineCataphractVariants;

internal static class LayerChecks
{
    private static int count;
    private static void Yes(bool value,string text){count++;if(!value)throw new Exception(text);}
    private static byte[] Packet(ushort red,ushort green,ushort blue,ushort alpha,ushort team,ushort depth)
    {
        using(var s=new MemoryStream())using(var w=new BinaryWriter(s))
        {
            w.Write(0x31594c43);w.Write((ushort)4);w.Write((ushort)4);w.Write((ushort)4);w.Write((ushort)4);w.Write((ushort)2);w.Write((ushort)0);w.Flush();
            using(var zip=new DeflateStream(s,CompressionMode.Compress,true))using(var p=new BinaryWriter(zip))
                for(int i=0;i<16;i++){p.Write(red);p.Write(green);p.Write(blue);p.Write(alpha);p.Write(team);p.Write(depth);}
            return s.ToArray();
        }
    }
    private static NativeLayer Read(byte[] a){using(var s=new MemoryStream(a))return NativeLayer.Read(s,a.Length);}
    private static void Refuse(Action action,string what)
    {bool failed=false;try{action();}catch(InvalidDataException){failed=true;}Yes(failed,what);}
    internal static void Run()
    {
        var back=Read(Packet(0x3c00,0,0,0x3c00,0,32000));
        var middle=Read(Packet(0,0x3c00,0,0x3c00,0x3c00,31000));
        var front=Read(Packet(0,0,0x3800,0x3800,0,30000));
        Yes(Math.Abs(front.Values[2]-.5)<1e-8&&front.Width==4&&front.X==4,"Real half/depth/frame decoding");
        byte[] shadow=new byte[64];shadow[4*8+4]=149;
        var f=NativeComposer.Compose(new[]{front,back,middle},shadow,8,8,5);
        int pixel=((2-f.Top)*f.Width+2-f.Left)*4;
        Yes(f.Colour[pixel]==0&&f.Colour[pixel+1]==188&&f.Colour[pixel+2]==188&&f.Colour[pixel+3]==255,"Depth sorting and scene-linear alpha, not encoded-space averaging");
        Yes(f.Mask[pixel]==128&&f.Mask[pixel+3]==255,"3D-authored team coverage follows actual foreground occlusion");
        int sh=((4-f.Top)*f.Width+4-f.Left)*4;
        Yes(f.Colour[sh]==0&&f.Colour[sh+3]==149&&f.Mask[sh]==0&&f.Mask[sh+3]==149,"Shadow retained without team tint");
        Yes(f.Mask[sh+1]==188,"Native top-origin ground/cutaway ramp");
        var shuffled=NativeComposer.Compose(new[]{middle,front,back},shadow,8,8,5);
        Yes(f.Colour.SequenceEqual(shuffled.Colour)&&f.Mask.SequenceEqual(shuffled.Mask),"Layer argument order does not substitute for geometric depth");
        for(int n=0;n<16;n++)Refuse(()=>Read(Packet(0,0,0,0x3c00,0,65535)),"Covered source pixels require finite camera depth");
        Refuse(()=>Read(Packet(0x7c00,0,0,0x3c00,0,30000)),"Infinite source radiance refused");
        Refuse(()=>Read(Packet(0x7e00,0,0,0x3c00,0,30000)),"NaN source radiance refused");
        Refuse(()=>Read(Packet(0,0,0,0x3800,0x3c00,30000)),"Team coverage cannot exceed actual opacity");
        byte[] bad=Packet(0,0,0,0x3c00,0,30000);bad[0]^=1;Refuse(()=>Read(bad),"Changed format magic refused");
        bad=Packet(0,0,0,0x3c00,0,30000);bad[4]=0;bad[5]=0;Refuse(()=>Read(bad),"Empty declared image refused");
        Refuse(()=>Read(new byte[16]),"Invalid compressed extent refused");
        Refuse(()=>NativeComposer.Compose(new[]{back,middle},shadow,8,8,5),"Missing component refused");
        Refuse(()=>NativeComposer.Compose(new[]{back,middle,front},new byte[1],8,8,5),"Missing full3D shadow refused");
        Console.WriteLine($"PASS {count} candidate native-layer codec/compositor checks; synthetic radiance/depth/3D-mask inputs. Native asset export/Unity upload/cache/pixels remain unqualified.");
    }
    internal static void RunNative(string directory,string output)
    {
        Directory.CreateDirectory(output);var rows=new System.Collections.Generic.List<string>{"facing\tleft\ttop\twidth\theight\tCPU_ms\tlayer_decoded_bytes"};
        for(int facing=0;facing<8;facing++)
        {
            NativeLayer[] layers=new[]{"core","horse","shield"}.Select(role=>
            {string file=Path.Combine(directory,$"f{facing}_{role}.cly");using(var input=File.OpenRead(file))return NativeLayer.Read(input,checked((int)input.Length));}).ToArray();
            var timer=Stopwatch.StartNew();var frame=NativeComposer.Compose(layers,new byte[384*384],384,384,240);timer.Stop();
            using(var writer=new BinaryWriter(File.Create(Path.Combine(output,$"f{facing}.cfr"))))
            {writer.Write(0x31524643);writer.Write(frame.Width);writer.Write(frame.Height);writer.Write(frame.Left);writer.Write(frame.Top);writer.Write(frame.Colour);writer.Write(frame.Mask);}
            rows.Add($"{facing}\t{frame.Left}\t{frame.Top}\t{frame.Width}\t{frame.Height}\t{timer.Elapsed.TotalMilliseconds.ToString(System.Globalization.CultureInfo.InvariantCulture)}\t{layers.Sum(x=>x.Bytes)}");
        }
        File.WriteAllLines(Path.Combine(output,"native_decode.tsv"),rows);
        Console.WriteLine("Decoded/composed24 actual native packets at8 facings; body-only comparison uses zero shadow input. First-call CPU timing includes JIT. Pixel comparison, Unity/cache and game remain separate.");
    }
    internal static void RunGallery(string directory,string output)
    {
        Directory.CreateDirectory(output);int[] yellow={1,3,4,5,6,9,12,13,14,17,19,20,21,22};
        Action<string,string,string,string> compose=(name,core,horse,shield)=>
        {
            NativeLayer[] layers=new[]{core,horse,shield}.Select(key=>{using(var input=File.OpenRead(Path.Combine(directory,key+"_f4.cly")))return NativeLayer.Read(input,checked((int)input.Length));}).ToArray();
            var f=NativeComposer.Compose(layers,new byte[384*384],384,384,240);
            using(var writer=new BinaryWriter(File.Create(Path.Combine(output,name+".cfr")))){writer.Write(0x31524643);writer.Write(f.Width);writer.Write(f.Height);writer.Write(f.Left);writer.Write(f.Top);writer.Write(f.Colour);writer.Write(f.Mask);}
        };
        for(int shield=0;shield<23;shield++)for(int palette=1;palette<=8;palette++)
        {string key="shield_"+shield.ToString("D2");compose(key+"_owner"+palette,"core_scale_steel"+(palette==6?"_black":""),"horse_Black",key+(palette==6?"_black":palette==4&&yellow.Contains(shield)?"_yellow":""));}
        foreach(string style in new[]{"scale","lamellar"})foreach(string finish in new[]{"steel","fire_gilded"})for(int palette=1;palette<=8;palette++)
            compose(style+"_"+finish+"_owner"+palette,"core_"+style+"_"+finish+(palette==6?"_black":""),"horse_Black","shield_10"+(palette==6?"_black":""));
        foreach(string coat in new[]{"Bay","Black","IronGrey","Chestnut","Palomino","White"})compose("coat_"+coat,"core_scale_steel","horse_"+coat,"shield_10");
        Console.WriteLine("Composed222 native packet appearance/color diagnostics using the actual C# decoder/compositor. Shadow omitted; game/Unity acceptance separate.");
    }
}
