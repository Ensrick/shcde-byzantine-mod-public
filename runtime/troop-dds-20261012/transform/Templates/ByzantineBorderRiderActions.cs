using System;
using System.IO;
using ByzantineTroopDds;
using UnityEngine;
namespace ByzantineTroopDdsTemplates
{
    public static class Templates
    {
        public static ValueTuple<int,int> PageSize(string path){return DdsHeader.Size(DdsHeader.ReadPrefix(path),path);}
        public static Texture2D PageTexture(string path)
        {
            byte[] data=File.ReadAllBytes(path);var info=DdsHeader.Validate(data,data.LongLength,path);
            return DdsTexture.Upload(data,info.Width,info.Height,Path.GetFileName(path));
        }
    }
}
