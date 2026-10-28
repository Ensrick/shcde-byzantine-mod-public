using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Collections.Generic;
using ByzantineCataphractVariants;
internal static class PilotChecks
{
    private static byte[] Packet(string directory,string key,int slot)
    {
        byte[] row=new byte[44];using(var table=File.OpenRead(Path.Combine(directory,key+".idx.partial")))
        {table.Position=slot*44;if(table.Read(row,0,row.Length)!=row.Length)throw new InvalidDataException("Partial index missing.");}
        long offset=BitConverter.ToInt64(row,0);int length=BitConverter.ToInt32(row,8);if(offset<0||length<8||length>64*1024*1024)throw new InvalidDataException("Invalid pilot packet range.");
        var bytes=new byte[length];using(var stream=File.OpenRead(Path.Combine(directory,key+".bin.partial")))
        {stream.Position=offset;int read=0;while(read<length){int n=stream.Read(bytes,read,length-read);if(n==0)throw new InvalidDataException("Truncated pilot packet.");read+=n;}}
        using(var sha=SHA256.Create())if(!sha.ComputeHash(bytes).SequenceEqual(row.Skip(12)))throw new InvalidDataException("Changed pilot packet.");return bytes;
    }
    internal static void Run(string directory,string output)
    {
        Directory.CreateDirectory(output);int frames=0,checks=0;long bytes=0;
        foreach(string path in Directory.GetFiles(directory,"*.idx.partial"))if(new FileInfo(path).Length!=16*44)throw new InvalidDataException("Exactly two complete phases/all8 facings required.");
        if(Directory.GetFiles(directory,"*.idx.partial").Length!=80)throw new InvalidDataException("All80 pilot streams required.");
        string[] coats={"Bay","Black","IronGrey","Chestnut","Palomino","White"};
        for(int slot=0;slot<16;slot++)
        {
            var layers=new Dictionary<string,NativeLayer>();
            foreach(string file in Directory.GetFiles(directory,"*.idx.partial"))
            {
                string key=Path.GetFileName(file).Replace(".idx.partial","");byte[] packet=Packet(directory,key,slot);bytes+=packet.Length;
                if(!key.StartsWith("shadow_",StringComparison.Ordinal))using(var stream=new MemoryStream(packet,false))layers.Add(key,NativeLayer.Read(stream,packet.Length));
                else NativeShadow.Read(packet,384,384);
                checks++;
            }
            foreach(string style in new[]{"lamellar","scale"})foreach(string finish in new[]{"steel","fire_gilded"})foreach(string shape in new[]{"almond_kite","sentinel_round","long_kite"})
            {
                int shield=shape=="almond_kite"?0:shape=="sentinel_round"?10:16;
                byte[] shadow=NativeShadow.Read(Packet(directory,"shadow_"+style+"_"+shape,slot),384,384);
                foreach(string coat in coats)
                {
                    var frame=NativeComposer.Compose(new[]{layers["core_"+style+"_"+finish],layers["horse_"+coat],layers["shield_"+shield.ToString("D2")]},shadow,384,384,240);
                    bool visibleShadow=false;
                    for(int p=0;p<frame.Colour.Length;p+=4)
                    {if(frame.Colour[p]==0&&frame.Colour[p+1]==0&&frame.Colour[p+2]==0&&frame.Colour[p+3]>0&&frame.Colour[p+3]<=149&&frame.Mask[p]==0)visibleShadow=true;if(frame.Mask[p+3]!=frame.Colour[p+3])throw new InvalidDataException("Mask alpha mismatch.");}
                    if(!visibleShadow||frame.Width<50||frame.Height<50)throw new InvalidDataException("Missing body/shadow.");frames++;
                    if(coat=="Black"&&finish=="steel")using(var writer=new BinaryWriter(File.Create(Path.Combine(output,$"{style}_{shape}_s{slot}.cfr"))))
                    {writer.Write(0x31524643);writer.Write(frame.Width);writer.Write(frame.Height);writer.Write(frame.Left);writer.Write(frame.Top);writer.Write(frame.Colour);writer.Write(frame.Mask);}
                }
            }
        }
        File.WriteAllText(Path.Combine(output,"result.txt"),$"PASS {checks} actual native packet hashes/decodes; {frames} body/shadow compositions, two phases/all8 facings, two matching outfits/four finishes/six coats/three shield envelopes. Not full-action or game acceptance. Bytes read={bytes}\n");
        Console.WriteLine(File.ReadAllText(Path.Combine(output,"result.txt")));
    }
}
