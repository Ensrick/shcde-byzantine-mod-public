extern alias provider;
using System;
using System.IO;
using provider::ByzantineTeamHeraldry;
using ByzantineTroopDds;
using UnityEngine;
namespace ByzantineTroopDdsTemplates
{
    public static class Templates
    {
        public static Texture2D White(Texture2D normal,SpriteArtwork.Pair pair)
        {
            if(pair.Failure!=null)throw pair.Failure;
            Texture2D texture;
            if(SpriteArtwork.whites.TryGetValue(normal,out texture)&&texture!=null)return texture;
            texture=null;
            try
            {
                byte[] data=DdsTexture.ReadVerified(pair.Path,pair.Hash,pair.Width,pair.Height);
                texture=DdsTexture.Upload(data,pair.Width,pair.Height,normal.name+"_yellow_artwork");
                texture.filterMode=normal.filterMode;texture.wrapMode=normal.wrapMode;
                SpriteArtwork.whites[normal]=texture;return texture;
            }
            catch(Exception failure){UnityEngine.Object.Destroy(texture);pair.Failure=failure;throw;}
        }
        public static Texture2D StandingTexture(string path,string hash)
        {
            var size=DdsHeader.Size(DdsHeader.ReadPrefix(path),path);
            return DdsTexture.Load(path,hash,size.Item1,size.Item2,"ByzantineStanding_R4_"+Path.GetFileName(path));
        }
    }
}
