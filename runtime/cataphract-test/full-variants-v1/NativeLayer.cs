using System;
using System.IO;
using System.IO.Compression;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

namespace ByzantineCataphractVariants
{
    /// <summary>Native Cycles data, not a colour-keyed or hand-painted sprite mask.
    /// Each pixel has premultiplied scene-linear RGB, alpha, authored team coverage
    /// (five IEEE halfs) and camera depth in mm. Color/mask composition stays linear
    /// until the existing native encoded-RGB team shader's final input.</summary>
    internal sealed class NativeLayer
    {
        internal readonly int X,Y,Width,Height;
        private readonly byte[] pixels; // Five original halfs and exact depth word; owned, validated, never exposed.
        internal readonly PackedValues Values; // Read-only RGB, alpha, team-premult, depth-metres view.
        internal long Bytes=>pixels.LongLength;
        private NativeLayer(int x,int y,int width,int height,byte[] pixels)
        { X=x;Y=y;Width=width;Height=height;this.pixels=pixels;Values=new PackedValues(this); }
        internal sealed class PackedValues
        {
            private readonly NativeLayer layer;
            internal PackedValues(NativeLayer layer){this.layer=layer;}
            internal int Length=>layer.pixels.Length/2;
            internal float this[int index]
            {
                [MethodImpl(MethodImplOptions.AggressiveInlining)]
                get
                {
                    if((uint)index>=(uint)Length)throw new IndexOutOfRangeException();
                    int at=index*2,word=layer.pixels[at]|layer.pixels[at+1]<<8;
                    return index%6==5?(word==65535?float.PositiveInfinity:word*.001f):Halfs[word];
                }
            }
        }
        // Caller-owned, bounded scratch; the immutable retained pixels never
        // escape. Out-of-range rows are ignored by the original Pixel guard.
        internal int ReadRow(int y,float[] target)
        {
            if(target==null||target.Length!=Width*6)throw new ArgumentException("One complete native row buffer required.",nameof(target));
            if(y<Y||y>=Y+Height)return 0;
            int row=y-Y,at=row*Width*12;
            for(int x=0;x<Width;x++,at+=12)
            {
                int p=x*6;
                target[p]=Halfs[pixels[at]|pixels[at+1]<<8];
                target[p+1]=Halfs[pixels[at+2]|pixels[at+3]<<8];
                target[p+2]=Halfs[pixels[at+4]|pixels[at+5]<<8];
                target[p+3]=Halfs[pixels[at+6]|pixels[at+7]<<8];
                target[p+4]=Halfs[pixels[at+8]|pixels[at+9]<<8];
                int depth=pixels[at+10]|pixels[at+11]<<8;
                target[p+5]=depth==65535?float.PositiveInfinity:depth*.001f;
            }
            return row*Width*6;
        }
        [StructLayout(LayoutKind.Explicit)] private struct FloatBits
        { [FieldOffset(0)]internal uint Bits;[FieldOffset(0)]internal float Value; }
        private static readonly float[] Halfs=MakeHalfs();
        private static float[] MakeHalfs()
        {
            var a=new float[65536];
            for(int i=0;i<a.Length;i++)
            {
                uint sign=(uint)(i&0x8000)<<16, exponent=(uint)(i>>10)&31, fraction=(uint)i&1023,bits;
                if(exponent==0)
                {
                    if(fraction==0)bits=sign;
                    else{int e=-14;while((fraction&1024)==0){fraction<<=1;e--;}bits=sign|(uint)(e+127)<<23|(fraction&1023)<<13;}
                }
                else bits=sign|(exponent==31?255:exponent+112)<<23|fraction<<13;
                a[i]=new FloatBits{Bits=bits}.Value;
            }
            return a;
        }
        internal static NativeLayer Read(Stream input,int length)
        {
            if(input==null||length<16||length>64*1024*1024)throw new InvalidDataException("Invalid native layer extent.");
            byte[] encoded=new byte[length];ReadExact(input,encoded);
            using(var s=new MemoryStream(encoded,false))using(var r=new BinaryReader(s))
            {
                if(r.ReadUInt32()!=0x31594c43)throw new InvalidDataException("Unknown native layer format."); // CLY1
                int w=r.ReadUInt16(),h=r.ReadUInt16(),x=r.ReadUInt16(),y=r.ReadUInt16();
                if(r.ReadUInt16()!=2||r.ReadUInt16()!=0||w<1||h<1||w>2048||h>2048||w*h>1048576||x+w>4096||y+h>4096)
                    throw new InvalidDataException("Invalid native layer dimensions/scale/flags.");
                byte[] raw=new byte[w*h*12];using(var deflate=new DeflateStream(s,CompressionMode.Decompress,true))
                { ReadExact(deflate,raw);if(deflate.ReadByte()!=-1)throw new InvalidDataException("Native layer expands beyond its declared bounds."); }
                for(int pixel=0;pixel<w*h;pixel++)
                {
                    int a=pixel*12;float alpha=0,team=0;
                    for(int k=0;k<5;k++)
                    {float v=Halfs[raw[a+k*2]|raw[a+k*2+1]<<8];if(float.IsNaN(v)||float.IsInfinity(v)||v<0||v>64)throw new InvalidDataException("Invalid native radiance/coverage.");if(k==3)alpha=v;else if(k==4)team=v;}
                    if(alpha>1.001f||team>alpha+.002f)throw new InvalidDataException("Invalid native alpha/team coverage.");
                    int depth=raw[a+10]|raw[a+11]<<8;
                    if(alpha>0&&depth==65535)throw new InvalidDataException("Missing depth on covered native pixel.");
                }
                return new NativeLayer(x,y,w,h,raw);
            }
        }
        private static void ReadExact(Stream input,byte[] bytes)
        { int read=0;while(read<bytes.Length){int n=input.Read(bytes,read,bytes.Length-read);if(n==0)throw new InvalidDataException("Truncated native layer.");read+=n;} }
        internal int Pixel(int x,int y)=>x<X||y<Y||x>=X+Width||y>=Y+Height?-1:((y-Y)*Width+x-X)*6;
    }
    internal sealed class ComposedFrame
    {
        internal readonly int Width,Height,Left,Top;
        internal readonly byte[] Colour,Mask;
        internal ComposedFrame(int width,int height,int left,int top,byte[] colour,byte[] mask)
        { Width=width;Height=height;Left=left;Top=top;Colour=colour;Mask=mask; }
        internal long Bytes=>(long)Colour.Length+Mask.Length;
    }
    internal static class NativeComposer
    {
        private static byte B(double x)=>(byte)Math.Max(0,Math.Min(255,Math.Round(x)));
        private static double Encode(double v)=>v<=.0031308?12.92*v:1.055*Math.Pow(v,1/2.4)-.055;
        private static readonly byte[] Gamma=MakeGamma();
        private static byte[] MakeGamma(){var a=new byte[65536];for(int i=0;i<a.Length;i++)a[i]=B(255*Encode(i/65535.0));return a;}
        private static byte Encoded(double value)=>Gamma[(int)Math.Max(0,Math.Min(65535,Math.Round(value*65535)))];
        internal static ComposedFrame Compose(NativeLayer[] layers,byte[] shadow,int width,int height,int groundY)
        {
            if(layers==null||layers.Length!=3||Array.Exists(layers,x=>x==null)||width<1||height<1||width>2048||height>2048||shadow==null||shadow.Length!=width*height)
                throw new InvalidDataException("Exactly three qualified native layers and a complete3D-derived shadow are required.");
            int left=width,top=height,right=0,bottom=0;
            foreach(var layer in layers)
            {
                if(layer.X+layer.Width>width*2||layer.Y+layer.Height>height*2)throw new InvalidDataException("Layer exceeds frozen canvas.");
                left=Math.Min(left,layer.X/2);top=Math.Min(top,layer.Y/2);right=Math.Max(right,(layer.X+layer.Width+1)/2);bottom=Math.Max(bottom,(layer.Y+layer.Height+1)/2);
            }
            for(int i=0;i<shadow.Length;i++)if(shadow[i]>0){left=Math.Min(left,i%width);top=Math.Min(top,i/width);right=Math.Max(right,i%width+1);bottom=Math.Max(bottom,i/width+1);}
            if(left<1||top<1||right>=width||bottom>=height)throw new InvalidDataException("Native layer/shadow touches canvas; enlarge canvas without shrinking model.");
            int w=right-left,h=bottom-top;var colour=new byte[w*h*4];var mask=new byte[colour.Length];
            // Fixed three-element sort and scalar locals avoid per-pixel allocations.
            int[] offsets=new int[3];float[] z=new float[3];
            // Two source rows per component, allocated once for this call.
            // At the accepted 2048px limit the float row payload is at most 288 KiB.
            var rows=new float[6][];var rowOffsets=new int[6];
            for(int k=0;k<3;k++)for(int dy=0;dy<2;dy++)rows[k*2+dy]=new float[layers[k].Width*6];
            for(int py=top;py<bottom;py++)
            {
                for(int k=0;k<3;k++)for(int dy=0;dy<2;dy++)rowOffsets[k*2+dy]=layers[k].ReadRow(py*2+dy,rows[k*2+dy]);
                for(int px=left;px<right;px++)
                {
                    double red=0,green=0,blue=0,alpha=0,team=0;
                    for(int dy=0;dy<2;dy++)for(int dx=0;dx<2;dx++)
                    {
                        for(int k=0;k<3;k++)
                        {
                            int p=layers[k].Pixel(px*2+dx,py*2+dy);
                            if(p>=0)p-=rowOffsets[k*2+dy];offsets[k]=p;float[] v=rows[k*2+dy];
                            z[k]=p<0||v[p+3]<=0?float.PositiveInfinity:v[p+5];
                        }
                        int a=0,b=1,c=2;
                        if(z[a]<z[b]){int t=a;a=b;b=t;}if(z[b]<z[c]){int t=b;b=c;c=t;}if(z[a]<z[b]){int t=a;a=b;b=t;}
                        double rr=0,gg=0,bb=0,aa=0,tt=0;
                        for(int n=0;n<3;n++)
                        {
                            int k=n==0?a:n==1?b:c,p=offsets[k];if(p<0)continue;float[] v=rows[k*2+dy];double remain=1-v[p+3];
                            rr=v[p]+rr*remain;gg=v[p+1]+gg*remain;bb=v[p+2]+bb*remain;tt=v[p+4]+tt*remain;aa=v[p+3]+aa*remain;
                        }
                        red+=rr*.25;green+=gg*.25;blue+=bb*.25;alpha+=aa*.25;team+=tt*.25;
                    }
                    double final=alpha+shadow[py*width+px]/255.0*(1-alpha);int index=((py-top)*w+px-left)*4;
                    if(final<=0)continue;
                    // Match the established finishing path: encode the body first,
                    // then alpha-composite it over black shadow in encoded RGB.
                    if(alpha>0)
                    { double share=alpha/final;colour[index]=B(Encoded(red/alpha)*share);colour[index+1]=B(Encoded(green/alpha)*share);colour[index+2]=B(Encoded(blue/alpha)*share); }
                    colour[index+3]=mask[index+3]=B(final*255);mask[index]=B(255*team/final);mask[index+1]=B(189.84+2.23457*(py-groundY));
                }
            }
            return new ComposedFrame(w,h,left,top,colour,mask);
        }
    }
}
