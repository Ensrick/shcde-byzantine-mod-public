using System;
using System.IO;
using System.Text;
using ByzantineUnits;

// Editable source-art audit only. This file is not compiled into the runtime owner.
internal static class SourcePngAtlas
{
    internal static VerifiedAtlas ReadVerified(string directory, UnitVariant variant)
    {
        string path=Path.Combine(directory,"manifest.json");
        if(!File.Exists(path))throw new FileNotFoundException("No manifest.json.",path);
        AtlasManifest manifest=AtlasManifest.ParseSourcePng(File.ReadAllText(path,Encoding.UTF8),variant);
        return AtlasManifest.ReadVerifiedPages(directory,variant,manifest,Size,".png");
    }

    // Same source-PNG IHDR contract as the former source-art checker; no decoder or fallback.
    internal static (int Width,int Height) Size(byte[] data,string label)
    {
        if(data==null||data.Length<24||data[0]!=0x89||data[1]!=(byte)'P'||data[2]!=(byte)'N'||
            data[3]!=(byte)'G'||data[12]!=(byte)'I'||data[13]!=(byte)'H'||data[14]!=(byte)'D'||data[15]!=(byte)'R')
            throw new InvalidDataException("Not a PNG file: "+label);
        int width=data[16]<<24|data[17]<<16|data[18]<<8|data[19];
        int height=data[20]<<24|data[21]<<16|data[22]<<8|data[23];
        return(width,height);
    }
}
