using System;
using System.Buffers.Binary;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using ByzantineUnits;
using ByzantineTroopDds;

// Tiny constructed files exercise the maintained production parsers/verifier; no game or decoder added.
internal static class SourceArtFormatChecks
{
    internal static void Check(string pngFixture,string output,Action<bool,string> report)
    {
        if(Directory.Exists(output)||File.Exists(output))throw new InvalidOperationException("Fresh owned fixture output required.");
        Directory.CreateDirectory(output);
        void Check(bool value,string name)=>report(value,"art-format/"+name);
        byte[] png=File.ReadAllBytes(pngFixture);var pngSize=SourcePngAtlas.Size(png,"source.png");
        var variant=new UnitVariant(0,"fixture",null,"Fixture","Fixture","Fixture","Fixture","CHIMP_FIXTURE",1,"MAPPER_FIXTURE",1,new CarrierFile("fixture","GM_FIXTURE",1,4),"fixture");
        byte[] colour=Dds(true),mask=Dds(false);
        string source=Path.Combine(output,"source-png"),native=Path.Combine(output,"native-dds");
        MakeBank(source,".png",png,png,pngSize.Width,pngSize.Height);
        MakeBank(native,".dds",colour,mask,16,16);
        string sourceJson=File.ReadAllText(Path.Combine(source,"manifest.json")),nativeJson=File.ReadAllText(Path.Combine(native,"manifest.json"));
        Check(typeof(TextureFormat).Assembly.GetName().Name=="UnityEngine.CoreModule","real_CoreModule_TextureFormat_alias");
        Check(DdsHeader.Validate(colour,colour.Length,"colour").Format==TextureFormat.BC7&&DdsHeader.Validate(mask,mask.Length,"mask").Format==TextureFormat.DXT5,"real_header_uses_actual_format_enum");
        Check(SourcePngAtlas.Size(png,"button.png")==pngSize&&pngSize.Width>0&&pngSize.Height>0&&pngSize.Width<=256&&pngSize.Height<=256,"explicit_PNG_UI_dimensions");
        Check(SourcePngAtlas.ReadVerified(source,variant).Frames.Count==1,"source_PNG_accepts_complete_identity");
        Check(AtlasManifest.ReadVerified(native,variant).Frames.Count==1,"public_DDS_accepts_complete_identity");
        Check(Rejects<InvalidDataException>(()=>AtlasManifest.Parse(sourceJson,variant)),"public_DDS_parse_refuses_PNG");
        Check(Rejects<InvalidDataException>(()=>AtlasManifest.ParseSourcePng(nativeJson,variant)),"source_PNG_parse_refuses_DDS");
        Check(Rejects<InvalidDataException>(()=>AtlasManifest.ReadVerified(source,variant)),"public_DDS_read_refuses_PNG");
        Check(Rejects<InvalidDataException>(()=>SourcePngAtlas.ReadVerified(native,variant)),"source_PNG_read_refuses_DDS");
        Check(Rejects<InvalidDataException>(()=>AtlasManifest.PngSize(png,"button.png")),"legacy_named_public_size_is_DDS_only");
        Check(Rejects<InvalidDataException>(()=>SourcePngAtlas.Size(colour,"colour.dds")),"source_size_is_PNG_only");
        bool teamMaskReported=false;TeamMaskChecks.Check(source,"fixture",(pass,name)=>teamMaskReported=pass);
        Check(teamMaskReported&&TeamMaskChecks.CountRed(png)>=0,"unchanged_PNG_team_mask_decoder");
        foreach(var bank in new[]{(source,".png",png,png),(native,".dds",colour,mask)})
        {
            string folder=bank.Item1,suffix=bank.Item2,role=suffix==".png"?"source":"native";
            Func<VerifiedAtlas> read=suffix==".png"?()=>SourcePngAtlas.ReadVerified(folder,variant):()=>AtlasManifest.ReadVerified(folder,variant);
            string manifest=Path.Combine(folder,"manifest.json"),original=File.ReadAllText(manifest),table=Path.Combine(folder,"frames.tsv");byte[] originalTable=File.ReadAllBytes(table);
            string extra=Path.Combine(folder,"page1"+suffix);
            try {File.WriteAllBytes(extra,bank.Item3);Check(Rejects<InvalidDataException>(()=>read()),role+"_unlisted_page_refused");}finally{File.Delete(extra);}
            foreach(var file in new[]{("page0"+suffix,bank.Item3),("page0_m"+suffix,bank.Item4)})
            {
                string path=Path.Combine(folder,file.Item1);byte[] changed=(byte[])file.Item2.Clone();changed[^1]^=1;
                try {File.WriteAllBytes(path,changed);Check(Rejects<InvalidDataException>(()=>read()),role+"_full_hash_"+file.Item1);}finally{File.WriteAllBytes(path,file.Item2);}
            }
            try {var changed=JsonNode.Parse(original).AsObject();changed["pages"].AsArray()[0]["width"]=999;File.WriteAllText(manifest,changed.ToJsonString());Check(Rejects<InvalidDataException>(()=>read()),role+"_manifest_dimensions_refused");}finally{File.WriteAllText(manifest,original);}
            try {var changed=JsonNode.Parse(original).AsObject();changed["pages"].AsArray()[0]["mask"]="page0_m"+(suffix==".png"?".dds":".png");File.WriteAllText(manifest,changed.ToJsonString());Check(Rejects<InvalidDataException>(()=>read()),role+"_mixed_page_mask_names_refused");}finally{File.WriteAllText(manifest,original);}
            try {File.AppendAllText(table,"bad-row\n");Check(Rejects<InvalidDataException>(()=>read()),role+"_frame_hash_refused");var changed=JsonNode.Parse(original).AsObject();changed["framesSha256"]=AtlasManifest.Sha256(File.ReadAllBytes(table));File.WriteAllText(manifest,changed.ToJsonString());Check(Rejects<FormatException>(()=>read()),role+"_hashed_malformed_frames_refused");}finally{File.WriteAllBytes(table,originalTable);File.WriteAllText(manifest,original);}
            try {var changed=JsonNode.Parse(original).AsObject();changed["normal"]=2;File.WriteAllText(manifest,changed.ToJsonString());Check(Rejects<InvalidDataException>(()=>read()),role+"_frame_count_refused");}finally{File.WriteAllText(manifest,original);}
            Check(read().Frames.Count==1&&File.ReadAllText(manifest)==original&&File.ReadAllBytes(table).SequenceEqual(originalTable),role+"_fixture_restored");
        }
        foreach(var bytes in new[]{colour,mask})
        {
            Check(Rejects<InvalidDataException>(()=>AtlasManifest.PngSize(bytes[..^1],"short.dds")),"DDS_truncated_"+bytes.Length);
            Check(Rejects<InvalidDataException>(()=>AtlasManifest.PngSize(bytes.Concat(new byte[]{0}).ToArray(),"trailing.dds")),"DDS_trailing_"+bytes.Length);
        }
    }
    private static bool Rejects<T>(Action action) where T:Exception
    {try{action();return false;}catch(T){return true;}}
    private static void MakeBank(string folder,string suffix,byte[] colour,byte[] mask,int width,int height)
    {
        Directory.CreateDirectory(folder);File.WriteAllBytes(Path.Combine(folder,"page0"+suffix),colour);File.WriteAllBytes(Path.Combine(folder,"page0_m"+suffix),mask);
        byte[] frames=Encoding.UTF8.GetBytes("slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n0\t0\t0\t0\t0\t4\t4\t0.5\t0.5\t24\n");File.WriteAllBytes(Path.Combine(folder,"frames.tsv"),frames);
        var manifest=new{schema=AtlasManifest.Schema,unit="Fixture",file="fixture",normal=1,alternate=0,framesSha256=AtlasManifest.Sha256(frames),teamColour="fixture",pages=new[]{new{name="page0"+suffix,mask="page0_m"+suffix,width,height,sha256=AtlasManifest.Sha256(colour),maskSha256=AtlasManifest.Sha256(mask)}}};File.WriteAllText(Path.Combine(folder,"manifest.json"),JsonSerializer.Serialize(manifest));
    }
    private static byte[] Dds(bool bc7)
    {
        byte[] data=new byte[(bc7?148:128)+256];
        void U(int offset,uint value)=>BinaryPrimitives.WriteUInt32LittleEndian(data.AsSpan(offset,4),value);
        U(0,0x20534444);U(4,124);U(8,0x81007);U(12,16);U(16,16);U(20,256);U(76,32);U(80,4);U(84,bc7?0x30315844u:0x35545844u);U(108,0x1000);
        if(bc7){U(128,98);U(132,3);U(140,1);U(144,1);}return data;
    }
}
