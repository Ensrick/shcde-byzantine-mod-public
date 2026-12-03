using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using ByzantineCataphractVariants;

internal static class VerifyStreamChecks
{
    private sealed class TrackingBody : MemoryStream
    {
        internal int CloseCount;
        private readonly bool throwOnClose;

        internal TrackingBody(byte[] bytes,bool throwOnClose=false) : base(bytes,false)
        {
            this.throwOnClose=throwOnClose;
        }

        protected override void Dispose(bool disposing)
        {
            base.Dispose(disposing);
            if(!disposing)return;
            CloseCount++;
            if(throwOnClose)throw new IOException("Controlled file close failure.");
        }
    }

    private static void Need(bool check,string message)
    {
        if(!check)throw new InvalidOperationException(message);
    }

    private static void Refuse<T>(Action test,string message) where T:Exception
    {
        try{test();}
        catch(T error){Need(error.Message.Contains(message),error.Message);return;}
        throw new InvalidOperationException("Expected refusal: "+message);
    }

    private static (byte[] body,byte[] index) Track(params byte[][] rows)
    {
        using var index=new MemoryStream();
        using var table=new BinaryWriter(index);
        table.Write(new byte[]{67,73,88,49});
        table.Write(rows.Length);
        int offset=0;
        foreach(byte[] packet in rows)
        {
            table.Write((long)offset);
            table.Write(packet.Length);
            table.Write(SHA256.HashData(packet));
            offset+=packet.Length;
        }
        return (rows.SelectMany(item=>item).ToArray(),index.ToArray());
    }

    private static void MaintainsOrderAndOneOpen()
    {
        byte[][][] payloads={
            new[]{new byte[]{1,2,3,4,5,6,7,8},new byte[]{11,2,3,4,5,6,7,8}},
            new[]{new byte[]{2,2,3,4,5,6,7,8},new byte[]{12,2,3,4,5,6,7,8}},
        };
        var tracks=payloads.Select(rows=>Track(rows)).ToArray();
        var bodies=tracks.Select(track=>new TrackingBody(track.body)).ToArray();
        var opened=new List<string>();
        var seen=new List<byte>();
        using(var files=new NativeAssets.VerificationStreams(new[]{"core","shadow"},path=>{
            opened.Add(path);
            return bodies[path=="core"?0:1];
        }))
        {
            for(int slot=0;slot<2;slot++)for(int part=0;part<2;part++)
            {
                var decoded=NativeAssets.ReadIndexedPacket(files.Get(part),tracks[part].index,slot);
                Need(decoded.SequenceEqual(payloads[part][slot]),"Exact packet bytes changed.");
                seen.Add(decoded[0]);
            }
            Need(seen.SequenceEqual(new byte[]{1,2,11,12}),"Slot-major key order changed.");
            Need(opened.SequenceEqual(new[]{"core","shadow"}),"A stream was reopened or eagerly opened.");
            Need(bodies.All(body=>body.CloseCount==0),"A stream did not survive all its slots.");
        }
        Need(bodies.All(body=>body.CloseCount==1),"Every action stream must close once.");
    }

    private static void CorruptionAndTruncationFail()
    {
        var at=Track(new byte[]{1,2,3,4,5,6,7,8},new byte[]{9,10,11,12,13,14,15,16});
        var damaged=(byte[])at.body.Clone();
        damaged[10]^=1;
        using var body=new MemoryStream(damaged,false);
        Need(NativeAssets.ReadIndexedPacket(body,at.index,0)[0]==1,"Earlier valid packet changed.");
        Refuse<InvalidDataException>(()=>NativeAssets.ReadIndexedPacket(body,at.index,1),"checksum mismatch");

        using var truncated=new MemoryStream(at.body,0,15,false);
        Refuse<InvalidDataException>(()=>NativeAssets.ReadIndexedPacket(truncated,at.index,1),"Truncated native part");
        using var reordered=new MemoryStream(at.body,false);
        Need(NativeAssets.ReadIndexedPacket(reordered,at.index,1)[0]==9 &&
             NativeAssets.ReadIndexedPacket(reordered,at.index,0)[0]==1,
             "Explicit offsets were lost when an offline stream was already positioned.");
    }

    private static void PriorHandlesCloseOnFailure()
    {
        var body=new TrackingBody(new byte[8]);
        int opens=0;
        var read=new NativeAssets.VerificationStreams(new[]{"first","throws"},_=>{
            if(++opens==2)throw new IOException("Controlled open failure.");
            return body;
        });
        Refuse<IOException>(()=>{using(read){read.Get(0);read.Get(1);}},"Controlled open failure");
        Need(body.CloseCount==1,"Previously opened stream leaked on open failure.");
        Refuse<ObjectDisposedException>(()=>read.Get(0),"VerificationStreams");

        var first=new TrackingBody(new byte[8],true);
        var second=new TrackingBody(new byte[8]);
        var dispose=new NativeAssets.VerificationStreams(new[]{"first","second"},key=>key=="first"?first:second);
        dispose.Get(0);dispose.Get(1);
        Refuse<IOException>(()=>dispose.Dispose(),"Controlled file close failure");
        dispose.Dispose();
        Need(first.CloseCount==1 && second.CloseCount==1,"Disposal did not continue after a close failure.");
    }

    private static void BoundIsAppliedBeforeOpening()
    {
        int opens=0;
        Refuse<ArgumentOutOfRangeException>(()=>new NativeAssets.VerificationStreams(new string[81],_=>{
            opens++;
            return new MemoryStream();
        }),"paths");
        Need(opens==0 && NativeAssets.VerificationStreams.MaximumStreams==80,"Handle bound changed.");
    }

    internal static void Run()
    {
        MaintainsOrderAndOneOpen();
        CorruptionAndTruncationFail();
        PriorHandlesCloseOnFailure();
        BoundIsAppliedBeforeOpening();
        Console.WriteLine("PASS_OFFLINE_STREAM_VERIFIER_UNITS 4");
    }
}
