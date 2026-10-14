using System.Buffers.Binary;
using System.Drawing;
using System.IO.Compression;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text.Json;

internal static class PngPreparationChecks
{
    private static readonly List<string> Checks=new();
    private static void Check(string name,bool value)
    { if(!value)throw new InvalidOperationException(name);Checks.Add(name); }
    private static void Refuse(string name,Action operation)
    { try{operation();}catch(Exception){Checks.Add(name);return;}throw new InvalidOperationException("Missing refusal: "+name); }
    private static int Main()
    {
        try
        {
            byte[] rgba={19,31,211,0, 213,12,77,1, 2,250,63,77,
                         198,4,33,128, 17,156,230,254, 248,222,9,255};
            using(var png=PngPreparation.Open(Encode(3,2,rgba,6)))
                Check("actual RGBA PNG alpha0/1/77/128/254/255 channel+topdown parity",png.ExportRgba().SequenceEqual(rgba));
            byte[] rgb={12,35,251, 247,8,41, 65,201,92, 166,31,89, 10,234,53, 212,172,19};
            byte[] expected=new byte[24];
            for(int i=0;i<6;i++){Array.Copy(rgb,i*3,expected,i*4,3);expected[i*4+3]=255;}
            using(var png=PngPreparation.Open(Encode(3,2,rgb,2)))
                Check("actual RGB PNG expands alpha255 with no channel/row change",png.ExportRgba().SequenceEqual(expected));
            byte[] native=new byte[32];
            for(int row=0;row<2;row++)for(int x=0;x<3;x++)
            {int src=row*12+x*4,dst=row*16+x*4;native[dst]=rgba[src+2];native[dst+1]=rgba[src+1];native[dst+2]=rgba[src];native[dst+3]=rgba[src+3];}
            IntPtr block=Marshal.AllocHGlobal(32);
            try
            {
                Marshal.Copy(native,0,block,32);
                Check("positive padded stride omits row padding",PngPreparation.CopyBgraRows(block,16,3,2).SequenceEqual(rgba));
                byte[] reversed=native[16..].Concat(native[..16]).ToArray();Marshal.Copy(reversed,0,block,32);
                Check("negative padded stride preserves logical row order",PngPreparation.CopyBgraRows(IntPtr.Add(block,16),-16,3,2).SequenceEqual(rgba));
                Refuse("short stride refuses before pointer reads",()=>PngPreparation.CopyBgraRows(block,11,3,2));
                Refuse("stride overflow refuses before pointer reads",()=>PngPreparation.CopyBgraRows(block,int.MaxValue,3,3));
            }
            finally{Marshal.FreeHGlobal(block);}
            Refuse("null pointer refusal",()=>PngPreparation.CopyBgraRows(IntPtr.Zero,16,3,2));
            Refuse("missing PNG header",()=>PngPreparation.Open(new byte[24]));
            byte[] huge=Encode(3,2,rgba,6);BinaryPrimitives.WriteUInt32BigEndian(huge.AsSpan(16,4),4097);
            Refuse("oversized PNG refuses before native decode",()=>PngPreparation.Open(huge));
            foreach(string fail in new[]{"stream","bitmap","locked"})
            {
                MemoryStream? stream=null;Bitmap? bitmap=null;PngPreparation? locked=null;
                PngPreparation.Observer=(stage,owned)=>{
                    if(stage=="stream")stream=(MemoryStream)owned;
                    if(stage=="bitmap")bitmap=(Bitmap)owned;
                    if(stage=="locked")locked=(PngPreparation)owned;
                    if(stage==fail)throw new InvalidOperationException("injected "+fail);};
                try{Refuse("actual native/stream ownership cleanup after "+fail,()=>PngPreparation.Open(Encode(3,2,rgba,6)));}
                finally{PngPreparation.Observer=null;}
                Check("owned stream closed after "+fail,stream is not null&&!stream.CanRead);
                if(bitmap is not null)Refuse("actual bitmap disposed after "+fail,()=>{_ = bitmap.Width;});
                if(locked is not null)Check("locked owner disposed after failure",locked.IsDisposed);
            }
            PngPreparation normal=PngPreparation.Open(Encode(3,2,rgba,6));normal.Dispose();normal.Dispose();
            Check("successful disposal idempotent",normal.IsDisposed);
            Refuse("export after disposal refuses",()=>normal.ExportRgba());
            Console.WriteLine(JsonSerializer.Serialize(new{schema="troop_png_preparation_checks/1",passed=true,count=Checks.Count,checks=Checks,
                drawingSHA256=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(typeof(Bitmap).Assembly.Location))).ToLowerInvariant(),
                limits="Actual Windows PNG decoder on tiny original RGBA/RGB fixtures; actual native bitmap/stream cleanup and controlled signed/padded unmanaged rows. No atlas, Pfim fitter, GPU, Unity or game."}));return 0;
        }
        catch(Exception error){Console.Error.WriteLine(error);return 1;}
    }
    private static byte[] Encode(int w,int h,byte[] pixels,byte colourType)
    {
        using var output=new MemoryStream();output.Write(new byte[]{137,80,78,71,13,10,26,10});
        byte[] header=new byte[13];BinaryPrimitives.WriteInt32BigEndian(header.AsSpan(0,4),w);BinaryPrimitives.WriteInt32BigEndian(header.AsSpan(4,4),h);header[8]=8;header[9]=colourType;
        Chunk(output,"IHDR",header);using var compressed=new MemoryStream();
        using(var zlib=new ZLibStream(compressed,CompressionLevel.SmallestSize,true))
            for(int row=0;row<h;row++){zlib.WriteByte(0);zlib.Write(pixels,row*w*(colourType==6?4:3),w*(colourType==6?4:3));}
        Chunk(output,"IDAT",compressed.ToArray());Chunk(output,"IEND",Array.Empty<byte>());return output.ToArray();
    }
    private static void Chunk(Stream output,string name,byte[] data)
    {
        byte[] type=System.Text.Encoding.ASCII.GetBytes(name), length=new byte[4];BinaryPrimitives.WriteInt32BigEndian(length,data.Length);output.Write(length);output.Write(type);output.Write(data);
        uint crc=uint.MaxValue;foreach(byte value in type.Concat(data)){crc^=value;for(int bit=0;bit<8;bit++)crc=(crc&1)!=0?(crc>>1)^0xedb88320:crc>>1;}
        BinaryPrimitives.WriteUInt32BigEndian(length,~crc);output.Write(length);
    }
}
