// Offline review only. Link the actual compositor; never alter the native banks.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text.Json;
using ByzantineCataphractVariants;

internal static class Program
{
    private sealed class Bank
    {
        internal string Path;
        internal byte[] Index;
        internal byte[] Read(int slot)
        {
            int at=checked(8+slot*44);
            long offset=BitConverter.ToInt64(Index,at);int count=BitConverter.ToInt32(Index,at+8);
            byte[] packet=new byte[count];
            using(var stream=File.OpenRead(Path)){stream.Position=offset;stream.ReadExactly(packet);}
            if(!SHA256.HashData(packet).SequenceEqual(Index.Skip(at+12).Take(32)))throw new InvalidDataException("Changed selected packet.");
            return packet;
        }
    }
    private static string Hash(string path)
    {using(var stream=File.OpenRead(path))return Convert.ToHexString(SHA256.HashData(stream)).ToLowerInvariant();}
    private static void Main(string[] args)
    {
        if(args.Length!=1)throw new ArgumentException("Expected one closed native action directory.");
        string folder=System.IO.Path.GetFullPath(args[0]);
        using var document=JsonDocument.Parse(File.ReadAllBytes(System.IO.Path.Combine(folder,"receipt.json")));
        var receipt=document.RootElement;
        if(receipt.GetProperty("partial").GetBoolean()||!receipt.GetProperty("original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged").GetBoolean())throw new InvalidDataException("Complete source-guarded action required.");
        int phases=receipt.GetProperty("phases").GetInt32(),slots=receipt.GetProperty("slots").GetInt32();
        string action=receipt.GetProperty("source").GetProperty("action").GetString();
        if(phases<2||phases>256||slots!=phases*8||action!=new DirectoryInfo(folder).Name)throw new InvalidDataException("Action/slot mismatch.");
        var canvas=receipt.GetProperty("native_canvas");int width=canvas.GetProperty("width").GetInt32(),height=canvas.GetProperty("height").GetInt32();
        int ground=height-checked((int)canvas.GetProperty("pivot_px")[1].GetDouble());
        if(width!=height||(width!=384&&width!=512))throw new InvalidDataException("Frozen384/512px native canvas required.");
        var banks=new Dictionary<string,Bank>();long verifiedBytes=0;
        foreach(var item in receipt.GetProperty("banks").EnumerateArray())
        {
            string key=item.GetProperty("key").GetString(),file=item.GetProperty("file").GetString();
            if(file!=key+".bin"||file!=System.IO.Path.GetFileName(file))throw new InvalidDataException("Unexpected bank path.");
            string path=System.IO.Path.Combine(folder,file),indexPath=path+".idx";
            long length=item.GetProperty("bytes").GetInt64();
            if(new FileInfo(path).Length!=length||Hash(path)!=item.GetProperty("sha256").GetString()||Hash(indexPath)!=item.GetProperty("index_sha256").GetString())throw new InvalidDataException("Closed bank hash mismatch.");
            byte[] index=File.ReadAllBytes(indexPath);
            if(index.Length!=8+slots*44||BitConverter.ToUInt32(index,0)!=0x31584943||BitConverter.ToInt32(index,4)!=slots)throw new InvalidDataException("Changed index header.");
            long end=0;
            for(int slot=0;slot<slots;slot++)
            {int at=8+slot*44;int count=BitConverter.ToInt32(index,at+8);if(BitConverter.ToInt64(index,at)!=end||count<8||count>64*1024*1024||count>length-end)throw new InvalidDataException("Invalid index extent.");end+=count;}
            if(end!=length)throw new InvalidDataException("Unindexed bank tail.");
            banks.Add(key,new Bank{Path=path,Index=index});verifiedBytes+=length;
        }
        if(banks.Count!=80)throw new InvalidDataException("All80 closed action streams required.");
        int[] samples=Enumerable.Range(0,phases).Where(p=>p%4==0||p==phases-1).ToArray();
        var looks=(from style in new[]{"lamellar","scale"} from shield in new[]{0,10,16} select new{style,shield,shape=shield==0?"almond_kite":shield==10?"sentinel_round":"long_kite"}).ToArray();
        using var writer=new BinaryWriter(Console.OpenStandardOutput());
        writer.Write(0x31524143);writer.Write(phases);writer.Write(samples.Length);writer.Write(looks.Length);writer.Write(width);writer.Write(height);writer.Write(ground);
        long decoded=0;
        foreach(int phase in samples)for(int face=0;face<8;face++)
        {
            int slot=phase*8+face;var layers=new Dictionary<string,NativeLayer>();
            NativeLayer Layer(string key)
            {
                if(!layers.TryGetValue(key,out var layer)){byte[] packet=banks[key].Read(slot);using var stream=new MemoryStream(packet,false);layer=NativeLayer.Read(stream,packet.Length);layers.Add(key,layer);decoded++;}return layer;
            }
            for(int look=0;look<looks.Length;look++)
            {
                var choice=looks[look];byte[] shadow=NativeShadow.Read(banks["shadow_"+choice.style+"_"+choice.shape].Read(slot),width,height);decoded++;
                var frame=NativeComposer.Compose(new[]{Layer("core_"+choice.style+"_steel"),Layer("horse_Black"),Layer("shield_"+choice.shield.ToString("D2"))},shadow,width,height,ground);
                writer.Write(phase);writer.Write(face);writer.Write(look);writer.Write(frame.Width);writer.Write(frame.Height);writer.Write(frame.Left);writer.Write(frame.Top);writer.Write(frame.Colour);writer.Write(frame.Mask);
            }
        }
        writer.Flush();
        Console.Error.WriteLine(JsonSerializer.Serialize(new{action,phases,samplePhases=samples,facings=8,appearances=looks,frames=samples.Length*8*looks.Length,selectedPacketDecodes=decoded,completeBankHashBytes=verifiedBytes,actualProductionCompositor=true,limits="One closed action; every fourth phase plus final, all8 facings, two styles/three shield envelopes, one finish/coat/team class. No installation or game acceptance; complete all-packet verification remains separate."}));
    }
}
