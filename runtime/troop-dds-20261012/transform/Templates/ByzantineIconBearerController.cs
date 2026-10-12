extern alias provider;
using provider::ByzantineIconBearer;
using ByzantineTeamHeraldry;
using ByzantineTroopDds;
using UnityEngine;
namespace ByzantineTroopDdsTemplates
{
    public static class Templates
    {
        public static Texture2D PageTexture(AttackArt owner,byte[] data,AttackManifest.Page page)
        {
            Texture2D texture=null;
            try { texture=DdsTexture.Upload(data,page.Width,page.Height,page.Name);owner.Keep(texture);return SpriteArtwork.CaptureBytes(texture,data); }
            catch { UnityEngine.Object.Destroy(texture);throw; }
        }
    }
}
