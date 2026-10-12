extern alias provider;
using System;
using System.IO;
using System.Security.Cryptography;
using provider::ByzantineUnits;
using provider::ByzantineStartupArt;
using ByzantineStartupHash;
using ByzantineTeamHeraldry;
using ByzantineTroopDds;
using UnityEngine;

namespace ByzantineTroopDdsTemplates
{
    public static class Templates
    {
        public static ValueTuple<int,int> AtlasSize(byte[] data,string label)
        { var info=DdsHeader.Validate(data,data==null?0:data.LongLength,label);return new ValueTuple<int,int>(info.Width,info.Height); }
        public static Texture2D AtlasTexture(byte[] data,string name,ManifestPage info)
        {
            Texture2D texture=null;
            try { texture=DdsTexture.Upload(data,info.Width,info.Height,name);return SpriteArtwork.CaptureBytes(UnitArtLoader.Keep(texture),data); }
            catch { UnityEngine.Object.Destroy(texture);throw; }
        }
        public static Texture2D DeferredTexture(DeferredArt.Page page,string path,string hash,string name)
        {
            DeferredArt.totals.FileReads++;
            byte[] data=DdsTexture.ReadVerified(path,hash,page.Width,page.Height);
            Texture2D texture=null;
            try
            {
                DeferredArt.totals.DecodeAttempts++;
                texture=DdsTexture.Upload(data,page.Width,page.Height,name);
                DeferredArt.totals.TextureAllocations++;
                DeferredArt.Keep(texture);
                StandingPreview.SetContext(Path.GetDirectoryName(path));
                SpriteArtwork.CaptureBytes(texture,data);
                return texture;
            }
            catch { DeferredArt.Destroy(texture);throw; }
        }
        public static void ReadPage(string path,string name,string expectedHash,out int width,out int height,out long length)
        {
            if(!File.Exists(path))throw new FileNotFoundException("Missing "+name+".",path);
            var size=DdsHeader.Size(DdsHeader.ReadPrefix(path),name);width=size.Item1;height=size.Item2;
            using(var stream=File.OpenRead(path))
            using(SHA256 sha=FastHash.Create())
            {
                length=stream.Length;
                if(!string.Equals(BitConverter.ToString(sha.ComputeHash(stream)).Replace("-",""),expectedHash,StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException(name+" does not match its manifest hash.");
            }
        }
    }
}
