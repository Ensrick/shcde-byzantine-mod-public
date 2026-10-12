extern alias provider;
using System;
using System.IO;
using System.Security.Cryptography;
using provider::ByzantinePreview;
using provider::ByzantineStartupArt;
using ByzantineStartupHash;
using ByzantineTeamHeraldry;
using ByzantineTroopDds;
using UnityEngine;

namespace ByzantineTroopDdsTemplates
{
    public static class Templates
    {
        public static ValueTuple<int,int> AppearanceSize(byte[] prefix)
        {
            var size = DdsHeader.Size(prefix, "appearance page");
            if (size.Item1 > 4096 || size.Item2 > 4096) throw new InvalidDataException("Invalid appearance page dimensions.");
            return size;
        }
        public static ValueTuple<int,int> PrivateAtlasSize(string path) { return DdsHeader.Size(DdsHeader.ReadPrefix(path), path); }
        public static Texture2D PrivateAtlasTexture(string path,string name)
        {
            byte[] data = File.ReadAllBytes(path);
            DdsInfo info = DdsHeader.Validate(data,data.LongLength,path);
            Texture2D texture = null;
            try { texture = DdsTexture.Upload(data,info.Width,info.Height,name); return SpriteArtwork.CaptureFile(PreviewArtLoader.Keep(texture),path); }
            catch { UnityEngine.Object.Destroy(texture); throw; }
        }
        public static Texture2D DeferredTexture(DeferredArt.Page page,string path,string hash,string name)
        {
            DeferredArt.totals.FileReads++;
            byte[] data = DdsTexture.ReadVerified(path,hash,page.Width,page.Height);
            Texture2D texture = null;
            try
            {
                DeferredArt.totals.DecodeAttempts++;
                texture = DdsTexture.Upload(data,page.Width,page.Height,name);
                DeferredArt.totals.TextureAllocations++;
                DeferredArt.Keep(texture);
                StandingPreview.SetContext(Path.GetDirectoryName(path));
                SpriteArtwork.CaptureBytes(texture,data);
                return texture;
            }
            catch { DeferredArt.Destroy(texture); throw; }
        }
        public static void ReadPage(string path,out int width,out int height,out string hash,out long length)
        {
            var size = DdsHeader.Size(DdsHeader.ReadPrefix(path),path);
            width=size.Item1; height=size.Item2;
            using(var stream=File.OpenRead(path))
            using(SHA256 sha=FastHash.Create()) { length=stream.Length; hash=BitConverter.ToString(sha.ComputeHash(stream)).Replace("-",""); }
        }
    }
}
