using System.Security.Cryptography;

namespace OwnedBc7;

internal sealed record HardAlpha(int AlphaMax, int ClearPixelsRaisedAbove64, int OpaquePixelsErased,
    int Alpha128ClassificationChanges, bool Passed);
internal sealed record Candidate(string PayloadHex, int Mode, int Rotation, int IndexSelector,
    string DecodedNativeRGBAHex, double Objective, double FitObjective, HardAlpha HardAlpha);

internal static class Codec
{
    internal static readonly int[] W2 = [0, 21, 43, 64];
    internal static readonly int[] W3 = [0, 9, 18, 27, 37, 46, 55, 64];
    private static readonly int[] Steps = [-1, 1];
    internal static readonly int[][] Three = [[4,0,0], [4,0,1], [5,0,0]];
    internal static readonly int[][] Twelve = Enumerable.Range(0,4).SelectMany(r => new[]{new[]{4,r,0}, new[]{4,r,1}})
        .Concat(Enumerable.Range(0,4).Select(r => new[]{5,r,0})).ToArray();
    internal static void Require(bool value, string reason) { if (!value) throw new InvalidDataException(reason); }
    internal static string Hex(byte[] value) => Convert.ToHexString(value).ToLowerInvariant();
    internal static int Expand(int q, int bits) { int a=q<<(8-bits); return a|(a>>bits); }
    internal static void Configuration(int mode,int rotation,int selector) => Require((mode==4||mode==5)&&rotation>=0&&rotation<4&&(selector==0||(mode==4&&selector==1)), "Unsupported BC7 configuration");
    internal static HardAlpha Alpha(byte[] a,byte[] b)
    {
        Require(a.Length==64&&b.Length==64,"RGBA block size");
        int max=0,clear=0,opaque=0,classification=0;
        for(int i=3;i<64;i+=4){int x=a[i],y=b[i];max=Math.Max(max,Math.Abs(x-y));if(x==0&&y>64)clear++;if(x>=224&&y<160)opaque++;if((x>=128)!=(y>=128))classification++;}
        return new(max,clear,opaque,classification,max<=64&&clear==0&&opaque==0);
    }
    private sealed class Bits
    {
        internal UInt128 Word; internal int Offset;
        internal void Put(int value,int bits){Require(bits>=0&&value>=0&&(UInt128)value<((UInt128)1<<bits),"Packed field range");Word|=(UInt128)value<<Offset;Offset+=bits;}
        internal int Get(int bits){int v=(int)((Word>>Offset)&(((UInt128)1<<bits)-1));Offset+=bits;return v;}
    }
    internal static byte[] Pack(int mode,int rotation,int selector,int[] v,int[] s,int[] vi,int[] si)
    {
        Configuration(mode,rotation,selector);Require(v.Length==6&&s.Length==2&&vi.Length==16&&si.Length==16,"Packed shape");
        int cb=mode==4?5:7,ab=mode==4?6:8,vb=mode==4&&selector==1?3:2,sb=mode==4&&selector==0?3:2;
        Require(v.All(x=>x>=0&&x<(1<<cb))&&s.All(x=>x>=0&&x<(1<<ab))&&vi.All(x=>x>=0&&x<(1<<vb))&&si.All(x=>x>=0&&x<(1<<sb)),"Packed endpoint/index range");
        v=(int[])v.Clone();s=(int[])s.Clone();vi=(int[])vi.Clone();si=(int[])si.Clone();
        if(vi[0]>=(1<<(vb-1))){for(int c=0;c<3;c++)(v[c],v[3+c])=(v[3+c],v[c]);for(int i=0;i<16;i++)vi[i]=(1<<vb)-1-vi[i];}
        if(si[0]>=(1<<(sb-1))){(s[0],s[1])=(s[1],s[0]);for(int i=0;i<16;i++)si[i]=(1<<sb)-1-si[i];}
        var b=new Bits();b.Put(1<<mode,mode+1);b.Put(rotation,2);if(mode==4)b.Put(selector,1);
        for(int c=0;c<3;c++)for(int e=0;e<2;e++)b.Put(v[e*3+c],cb);
        for(int e=0;e<2;e++)b.Put(s[e],ab);
        int[] primary=selector==0?vi:si,secondary=selector==0?si:vi;
        for(int i=0;i<16;i++)b.Put(primary[i],2-(i==0?1:0));
        int secondaryBits=mode==4?3:2;
        for(int i=0;i<16;i++)b.Put(secondary[i],secondaryBits-(i==0?1:0));
        Require(b.Offset==128,"BC7 pack bit count");byte[] result=new byte[16];for(int i=0;i<16;i++)result[i]=(byte)(b.Word>>(8*i));return result;
    }
    internal static byte[] Decode(byte[] payload)
    {
        Require(payload.Length==16,"BC7 payload length");var b=new Bits();for(int i=0;i<16;i++)b.Word|=(UInt128)payload[i]<<(8*i);
        int mode=0;while(b.Get(1)==0){mode++;Require(mode<=7,"Reserved BC7 payload");}
        Require(mode==4||mode==5,"Only modes4/5 supported");int rotation=b.Get(2),selector=mode==4?b.Get(1):0;
        int cb=mode==4?5:7,ab=mode==4?6:8;int[] v=new int[6],s=new int[2];
        for(int c=0;c<3;c++)for(int e=0;e<2;e++)v[e*3+c]=b.Get(cb);
        for(int e=0;e<2;e++)s[e]=b.Get(ab);
        int[] primary=new int[16],secondary=new int[16];for(int i=0;i<16;i++)primary[i]=b.Get(2-(i==0?1:0));
        for(int i=0;i<16;i++)secondary[i]=b.Get((mode==4?3:2)-(i==0?1:0));
        int[] vi=selector==0?primary:secondary,si=selector==0?secondary:primary;
        int[] vw=mode==4&&selector==1?W3:W2,sw=mode==4&&selector==0?W3:W2;
        byte[] result=new byte[64];
        for(int i=0;i<16;i++){
            for(int c=0;c<3;c++)result[4*i+c]=(byte)(((64-vw[vi[i]])*Expand(v[c],cb)+vw[vi[i]]*Expand(v[3+c],cb)+32)>>6);
            result[4*i+3]=(byte)(((64-sw[si[i]])*Expand(s[0],ab)+sw[si[i]]*Expand(s[1],ab)+32)>>6);
            if(rotation>0)(result[4*i+rotation-1],result[4*i+3])=(result[4*i+3],result[4*i+rotation-1]);
        }
        Require(b.Offset==128,"BC7 decode bit count");return result;
    }
    private static int Quantize(double value,int bits)
    {
        value=Math.Clamp(value,0,255);int lo=0,hi=(1<<bits)-1;
        while(lo<hi){int mid=(lo+hi)/2;if(Expand(mid,bits)<value)lo=mid+1;else hi=mid;}
        return lo>0&&value-Expand(lo-1,bits)<=Expand(lo,bits)-value?lo-1:lo;
    }
    private static double Choose(double[] values,double[] weights,int channels,int[] q,int bits,int[] indexWeights,int alphaColumn,bool classification,Span<int> indices)
    {
        Span<int> pal=stackalloc int[24];int entries=indexWeights.Length;
        for(int k=0;k<entries;k++)for(int c=0;c<channels;c++)pal[k*channels+c]=((64-indexWeights[k])*Expand(q[c],bits)+indexWeights[k]*Expand(q[channels+c],bits)+32)>>6;
        double total=0;
        for(int i=0;i<16;i++){
            double best=double.PositiveInfinity;int bestIndex=0;
            int at=i*channels;
            double v0=values[at],w0=weights[at],v1=channels==3?values[at+1]:0,w1=channels==3?weights[at+1]:0,v2=channels==3?values[at+2]:0,w2=channels==3?weights[at+2]:0;
            for(int k=0;k<entries;k++){
                int p=k*channels;double d0=v0-pal[p],score=d0*d0*w0;
                if(channels==3){double d1=v1-pal[p+1],d2=v2-pal[p+2];score+=d1*d1*w1;score+=d2*d2*w2;}
                if(alphaColumn>=0){double a=values[i*channels+alphaColumn];int b=pal[k*channels+alphaColumn];if(Math.Abs(a-b)>64||(a==0&&b>64)||(a>=224&&b<160))score+=1e12;if(classification&&(a>=128)!=(b>=128))score+=1e7;}
                if(score<best){best=score;bestIndex=k;}
            }
            indices[i]=bestIndex;total+=best;
        }
        return total;
    }
    private sealed record Fit(double Score,int[] Q,int[] Indices);
    private static int Lex(int[] a,int[] b){for(int i=0;i<a.Length;i++){int v=a[i].CompareTo(b[i]);if(v!=0)return v;}return 0;}
    private static ulong Key(int[] q,int bits){ulong key=0;for(int i=0;i<q.Length;i++)key|=(ulong)q[i]<<(i*bits);return key;}
    private static List<Fit> FitStream(double[] values,double[] weights,int channels,int bits,int indexBits,int alphaColumn,bool classification,int starts,int iterations)
    {
        int[] iw=indexBits==2?W2:W3;List<int> active=[];for(int i=0;i<16;i++){double w=0;for(int c=0;c<channels;c++)w+=weights[i*channels+c];if(w>1e-12)active.Add(i);}
        var seeds=new Dictionary<ulong,int[]>();
        void Add(int[] q){seeds.TryAdd(Key(q,bits),q);}
        int[] extrema=new int[2*channels];
        for(int c=0;c<channels;c++){double lo=255,hi=0;foreach(int i in active){lo=Math.Min(lo,values[i*channels+c]);hi=Math.Max(hi,values[i*channels+c]);}extrema[c]=Quantize(active.Count==0?0:lo,bits);extrema[channels+c]=Quantize(active.Count==0?0:hi,bits);}Add(extrema);
        for(int ai=0;ai<active.Count;ai++)for(int aj=ai;aj<active.Count;aj++){int i=active[ai],j=active[aj];int[] q=new int[2*channels];for(int c=0;c<channels;c++){q[c]=Quantize(values[i*channels+c],bits);q[channels+c]=Quantize(values[j*channels+c],bits);}Add(q);}
        Span<int> indices=stackalloc int[16];List<(double Score,int[] Q)> ranked=[];
        foreach(int[] q in seeds.Values)ranked.Add((Choose(values,weights,channels,q,bits,iw,alphaColumn,classification,indices),q));
        ranked.Sort((a,b)=>{int d=a.Score.CompareTo(b.Score);return d!=0?d:Lex(a.Q,b.Q);});
        var best=new Dictionary<ulong,Fit>();
        foreach(var seed in ranked.Take(starts)){
            int[] q=(int[])seed.Q.Clone();
            for(int iteration=0;iteration<iterations;iteration++){
                double score=Choose(values,weights,channels,q,bits,iw,alphaColumn,classification,indices);int[] updated=(int[])q.Clone();
                for(int c=0;c<channels;c++){
                    double aa=0,bb=0,cc=0,dy0=0,dy1=0;
                    for(int i=0;i<16;i++){double t=iw[indices[i]]/64.0,u=1-t,w=weights[i*channels+c],y=values[i*channels+c];aa+=w*u*u;bb+=w*u*t;cc+=w*t*t;dy0+=w*u*y;dy1+=w*t*y;}
                    double det=aa*cc-bb*bb;
                    if(det>1e-12*Math.Max(1,aa*cc)){updated[c]=Quantize((dy0*cc-dy1*bb)/det,bits);updated[channels+c]=Quantize((dy1*aa-dy0*bb)/det,bits);}
                    else if(aa>1e-12&&cc<=1e-12)updated[c]=Quantize(dy0/aa,bits);
                    else if(cc>1e-12&&aa<=1e-12)updated[channels+c]=Quantize(dy1/cc,bits);
                    // An underdetermined mixed-index system retains its endpoints.
                }
                double updatedScore=Choose(values,weights,channels,updated,bits,iw,alphaColumn,classification,indices);
                if(updatedScore<score){q=updated;score=updatedScore;}
                bool changed=false;
                for(int e=0;e<2;e++)for(int c=0;c<channels;c++)foreach(int step in Steps){
                    int at=e*channels+c,prior=q[at];q[at]=Math.Clamp(prior+step,0,(1<<bits)-1);
                    double trial=Choose(values,weights,channels,q,bits,iw,alphaColumn,classification,indices);
                    if(trial<score){score=trial;changed=true;}else q[at]=prior;
                }
                if(!changed&&q.SequenceEqual(updated))break;
            }
            double final=Choose(values,weights,channels,q,bits,iw,alphaColumn,classification,indices);
            best[Key(q,bits)]=new(final,(int[])q.Clone(),indices.ToArray());
        }
        return best.Values.OrderBy(x=>x.Score).ThenBy(x=>x.Q,Comparer<int[]>.Create(Lex)).Take(3).ToList();
    }
    // Spare-slot search only: original candidates and mask results are never replaced.
    private static IEnumerable<Candidate> AdjacentAlpha(byte[] source,double[] weights,Candidate[] originals)
    {
        var originalPayloads=originals.Select(c=>c.PayloadHex).ToHashSet(StringComparer.Ordinal);
        var alternatives=new Dictionary<string,Candidate>(StringComparer.Ordinal);
        foreach(Candidate parent in originals.Where(c=>c.Mode==4&&c.Rotation==0).OrderBy(c=>c.PayloadHex,StringComparer.Ordinal)){
            byte[] priorPayload=Convert.FromHexString(parent.PayloadHex),priorDecoded=Decode(priorPayload);
            UInt128 word=0;for(int i=0;i<16;i++)word|=(UInt128)priorPayload[i]<<(8*i);
            Require((word&31)==16&&((word>>5)&3)==0&&(int)((word>>7)&1)==parent.IndexSelector,"Adjacent alpha parent configuration");
            int scalarBits=parent.IndexSelector==0?3:2;
            for(int pixel=1;pixel<16;pixel++){
                // Clear/fully opaque source texels and the anchor are never changed.
                if(source[4*pixel+3]==0||source[4*pixel+3]==255)continue;
                int offset=parent.IndexSelector==0?80+3*pixel:49+2*pixel;
                UInt128 mask=((UInt128)1<<scalarBits)-1;int prior=(int)((word>>offset)&mask);
                foreach(int step in Steps){
                    int next=prior+step;if(next<0||next>=(1<<scalarBits))continue;
                    UInt128 changed=(word&~(mask<<offset))|((UInt128)next<<offset);
                    byte[] payload=new byte[16];for(int i=0;i<16;i++)payload[i]=(byte)(changed>>(8*i));
                    string hex=Hex(payload);if(originalPayloads.Contains(hex)||alternatives.ContainsKey(hex))continue;
                    byte[] decoded=Decode(payload);
                    for(int i=0;i<64;i++)Require(i==4*pixel+3||decoded[i]==priorDecoded[i],"Adjacent alpha changed RGB or another texel");
                    if(decoded[4*pixel+3]==priorDecoded[4*pixel+3])continue;
                    HardAlpha hard=Alpha(source,decoded);if(!hard.Passed)continue;
                    double objective=0;for(int i=0;i<64;i++){double d=decoded[i]-source[i];objective+=d*d*weights[i];}
                    double fitObjective=objective;
                    for(int i=3;i<64;i+=4){int a=source[i],b=decoded[i];if(Math.Abs(a-b)>64||(a==0&&b>64)||(a>=224&&b<160))fitObjective+=1e12;if((a>=128)!=(b>=128))fitObjective+=1e7;}
                    alternatives.Add(hex,new(hex,4,0,parent.IndexSelector,Hex(decoded),objective,fitObjective,hard));
                }
            }
        }
        return alternatives.Values;
    }
    internal static List<Candidate> Encode(byte[] source,string role,byte[]? paired,int[][] configurations,int starts,int iterations)
    {
        Require(source.Length==64&&(role=="colour"||role=="mask"),"Source/role differs");Require(role=="colour"?paired==null:paired?.Length==16,"Original paired alpha contract");
        Require((starts==1&&iterations==1)||((starts==6||starts==12)&&iterations==8),"Budget outside reviewed pairs");
        double[] values=source.Select(x=>(double)x).ToArray(),weights=new double[64];
        for(int i=0;i<16;i++){if(role=="colour"){for(int c=0;c<3;c++)weights[4*i+c]=source[4*i+3]/255.0;weights[4*i+3]=16;}else{double a=paired![i]/255.0;weights[4*i]=weights[4*i+1]=a*a;weights[4*i+2]=.01;weights[4*i+3]=.05;}}
        var results=new Dictionary<string,Candidate>(StringComparer.Ordinal);
        foreach(int[] config in configurations){int mode=config[0],rotation=config[1],selector=config[2];Configuration(mode,rotation,selector);int cb=mode==4?5:7,ab=mode==4?6:8,vb=mode==4&&selector==1?3:2,sb=mode==4&&selector==0?3:2;
            double[] working=(double[])values.Clone(),w=(double[])weights.Clone();if(rotation>0)for(int i=0;i<16;i++){(working[4*i+rotation-1],working[4*i+3])=(working[4*i+3],working[4*i+rotation-1]);(w[4*i+rotation-1],w[4*i+3])=(w[4*i+3],w[4*i+rotation-1]);}
            double[] vectors=new double[48],vectorWeights=new double[48],scalars=new double[16],scalarWeights=new double[16];for(int i=0;i<16;i++){for(int c=0;c<3;c++){vectors[3*i+c]=working[4*i+c];vectorWeights[3*i+c]=w[4*i+c];}scalars[i]=working[4*i+3];scalarWeights[i]=w[4*i+3];}
            int alphaColumn=rotation==0?3:rotation-1;
            var vf=FitStream(vectors,vectorWeights,3,cb,vb,alphaColumn<3?alphaColumn:-1,role=="colour",starts,iterations);
            var sf=FitStream(scalars,scalarWeights,1,ab,sb,alphaColumn==3?0:-1,role=="colour",starts,iterations);
            foreach(var v in vf)foreach(var s in sf){byte[] payload=Pack(mode,rotation,selector,v.Q,s.Q,v.Indices,s.Indices);byte[] decoded=Decode(payload);double objective=0;for(int i=0;i<64;i++){double d=decoded[i]-values[i];objective+=d*d*weights[i];}string hex=Hex(payload);results[hex]=new(hex,mode,rotation,selector,Hex(decoded),objective,v.Score+s.Score,Alpha(source,decoded));}
        }
        int retainedFits=Math.Min(starts,3),candidateCap=Math.Min(108,configurations.Length*retainedFits*retainedFits);
        if(role=="colour"&&results.Count<candidateCap){
            Candidate[] originals=results.Values.ToArray();int capacity=candidateCap-originals.Length;
            var adjacent=AdjacentAlpha(source,weights,originals).OrderBy(c=>!c.HardAlpha.Passed)
                .ThenBy(c=>c.HardAlpha.Alpha128ClassificationChanges).ThenBy(c=>c.Objective)
                .ThenBy(c=>c.PayloadHex,StringComparer.Ordinal).Take(capacity);
            foreach(Candidate candidate in adjacent)results.Add(candidate.PayloadHex,candidate);
        }
        return results.Values.OrderBy(c=>!c.HardAlpha.Passed).ThenBy(c=>role=="colour"?c.HardAlpha.Alpha128ClassificationChanges:0).ThenBy(c=>c.Objective).ThenBy(c=>c.PayloadHex,StringComparer.Ordinal).ToList();
    }
}
