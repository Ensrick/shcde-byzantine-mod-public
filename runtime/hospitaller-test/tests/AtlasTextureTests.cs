// Uses actual Atlas/Manifest/Policy, real temporary files and OS crypto.
// Only Unity objects/decoder are doubled; no native codec, game, GPU or timing claim.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.Json;
using HospitallerTest;
using UnityEngine;

static class AtlasTextureTests
{
    static readonly byte[] Png=Convert.FromBase64String("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVQIHWP4z8DwHwAFgAI/ScLbtAAAAABJRU5ErkJggg==");
    static string Hash(byte[] bytes)
    {
        using(var sha=SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
    }
    static void Reset()
    {
        UnityEngine.Object.Created.Clear(); Shader.Queries.Clear(); ImageConversion.Calls.Clear();
        ImageConversion.FailCall=0; Texture2D.Constructed=null;
    }
    sealed class Fixture : IDisposable
    {
        internal readonly string TemporaryParent,DirectoryPath,ImagePath,MaskPath,ManifestPath;
        internal Fixture(string imageName="image.png",string imageSha=null)
        {
            TemporaryParent=Path.GetFullPath(Path.GetTempPath());
            DirectoryPath=Path.GetFullPath(Path.Combine(TemporaryParent,"HospitallerAtlasFixture-"+Guid.NewGuid().ToString("N")));
            if (!DirectoryPath.StartsWith(TemporaryParent.TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))
                throw new IOException("Fixture root escaped its saved temporary parent.");
            try { File.GetAttributes(DirectoryPath); throw new IOException("Fixture root already exists."); }
            catch(FileNotFoundException) { }
            catch(DirectoryNotFoundException) { }
            Directory.CreateDirectory(DirectoryPath);
            ImagePath=Path.Combine(DirectoryPath,"image.png"); MaskPath=Path.Combine(DirectoryPath,"mask.png");
            ManifestPath=Path.Combine(DirectoryPath,"atlas.json");
            File.WriteAllBytes(ImagePath,Png); File.WriteAllBytes(MaskPath,Png);
            var cell=new { page=0,x=0,y=0,w=1,h=1,pivotX=.25f,pivotY=.75f };
            var clips=Policy.Clips.Select(key=>new { key,count=1,seconds=1f,loop=true,cells=Enumerable.Repeat(cell,8).ToArray() }).ToArray();
            File.WriteAllText(ManifestPath,JsonSerializer.Serialize(new { schema=1,pages=new[] { new { image=imageName,mask="mask.png",imageSha=imageSha??Hash(Png),maskSha=Hash(Png) } },clips }));
        }
        public void Dispose()
        {
            string target=Path.GetFullPath(DirectoryPath);
            string parentPrefix=TemporaryParent.TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)+Path.DirectorySeparatorChar;
            if (!target.StartsWith(parentPrefix,StringComparison.OrdinalIgnoreCase) ||
                (File.GetAttributes(target)&FileAttributes.ReparsePoint)!=0)
                throw new IOException("Unsafe computed fixture deletion target.");
            Directory.Delete(target,true);
        }
    }
    static void Reject<T>(Action<bool,string> check,Action action,string label) where T : Exception
    {
        bool rejected=false;
        try { action(); } catch(T) { rejected=true; }
        check(rejected,label);
    }
    static void Cleaned(Action<bool,string> check,string label)
    {
        check(UnityEngine.Object.Created.All(asset=>asset.Destroyed),label+": every created owned object destroyed");
    }
    internal static void Run(Action<bool,string> check)
    {
        Console.WriteLine("ATLAS boundary: actual constructor/Texture, real OS filesystem/SHA; Unity and decoder are declared doubles.");
        Reset();
        using(var f=new Fixture())
        {
            check(Atlas.Sha(f.ImagePath)==Hash(Png),"unchanged file-SHA helper uses real bytes");
            using(var atlas=new Atlas(f.ManifestPath))
            {
                var textures=UnityEngine.Object.Created.OfType<Texture2D>().ToArray();
                var materials=UnityEngine.Object.Created.OfType<Material>().ToArray();
                var sprites=UnityEngine.Object.Created.OfType<Sprite>().ToArray();
                check(textures.Length==2 && materials.Length==7 && sprites.Length==112,"eager complete one-page fourteen-clip bank");
                check(Shader.Queries.SequenceEqual(new[]{"Unlit/TeamColour"}),"native team-colour shader name unchanged");
                check(ImageConversion.Calls.Count==2 && ImageConversion.Calls.All(c=>c.Bytes.SequenceEqual(Png) && c.MarkNonReadable),"verified image/mask bytes and nonreadable flag unchanged");
                foreach(var t in textures)
                    check(t.InitialWidth==2 && t.InitialHeight==2 && t.Format==TextureFormat.RGBA32 && !t.MipChain && t.FilterAssigned && t.WrapAssigned && t.filterMode==FilterMode.Point && t.wrapMode==TextureWrapMode.Clamp,"texture constructor/filter/wrap arguments unchanged");
                foreach(var asset in UnityEngine.Object.Created) check(asset.hideFlags==HideFlags.HideAndDontSave,"owned object hide flags unchanged");
                for(int cut=0;cut<7;cut++)
                {
                    check(ReferenceEquals(materials[cut].Textures["_TeamMask"],textures[1]),"every material retains exact mask texture");
                    check(materials[cut].Floats["_SpriteCutoff"]==(cut==0?0:(cut+4)/20f),"native material cutoff unchanged");
                }
                for(int clip=0;clip<Policy.Clips.Length;clip++) for(int facing=0;facing<8;facing++) for(int cut=0;cut<7;cut++)
                {
                    var renderer=new SpriteRenderer(); atlas.Draw(renderer,Policy.Clips[clip],99,facing,cut);
                    check(ReferenceEquals(renderer.sprite,sprites[clip*8+facing]) && ReferenceEquals(renderer.sharedMaterial,materials[cut]),"each facing/cell and chop material selects original bank entry");
                }
                foreach(var sprite in sprites)
                    check(ReferenceEquals(sprite.Texture,textures[0]) && sprite.Rect.x==0 && sprite.Rect.y==0 && sprite.Rect.width==1 && sprite.Rect.height==1 && sprite.Pivot.x==.25f && sprite.Pivot.y==.75f && sprite.PixelsPerUnit==64 && sprite.Extrude==0 && sprite.MeshType==SpriteMeshType.FullRect,"sprite creation arguments unchanged");
            }
            Cleaned(check,"normal Dispose");
        }
        Console.WriteLine("ATLAS valid bank/draw/disposal checks completed");

        Reset(); using(var f=new Fixture(imageSha:new string('0',64)))
        {
            Reject<InvalidDataException>(check,()=>new Atlas(f.ManifestPath),"hash mismatch rejected");
            check(UnityEngine.Object.Created.Count==0 && ImageConversion.Calls.Count==0,"hash mismatch before texture creation/decoder");
        }
        Reset(); using(var f=new Fixture())
        {
            File.WriteAllBytes(f.ImagePath,new byte[]{1,2,3});
            Reject<InvalidDataException>(check,()=>new Atlas(f.ManifestPath),"initial corrupt bytes rejected");
            check(UnityEngine.Object.Created.Count==0 && ImageConversion.Calls.Count==0,"initial corruption before texture creation/decoder");
        }
        Reset(); using(var f=new Fixture("../escape.png"))
        {
            Reject<InvalidDataException>(check,()=>new Atlas(f.ManifestPath),"unsafe path rejected");
            check(UnityEngine.Object.Created.Count==0 && ImageConversion.Calls.Count==0,"unsafe path before texture creation/decoder");
        }
        Reset(); using(var f=new Fixture())
        {
            File.Delete(f.ImagePath);
            Reject<FileNotFoundException>(check,()=>new Atlas(f.ManifestPath),"missing image rejected");
            check(UnityEngine.Object.Created.Count==0 && ImageConversion.Calls.Count==0,"missing path before texture creation/decoder");
        }
        Console.WriteLine("ATLAS hash/corruption/unsafe/missing input checks completed");

        Reset(); using(var f=new Fixture())
        {
            File.Delete(f.MaskPath);
            Reject<FileNotFoundException>(check,()=>new Atlas(f.ManifestPath),"missing mask rejected");
            check(UnityEngine.Object.Created.OfType<Texture2D>().Count()==1 && ImageConversion.Calls.Count==1,"missing mask occurs after first image construction");
            Cleaned(check,"missing mask");
        }

        Reset(); using(var f=new Fixture())
        {
            ImageConversion.FailCall=2;
            Reject<InvalidDataException>(check,()=>new Atlas(f.ManifestPath),"mask decoder failure rejected");
            check(ImageConversion.Calls.Count==2 && UnityEngine.Object.Created.OfType<Texture2D>().Count()==2,"decoder failure exercises both image and failed mask objects");
            check(!UnityEngine.Object.Created.OfType<Material>().Any() && !UnityEngine.Object.Created.OfType<Sprite>().Any(),"decoder failure before material/sprite publication");
            Cleaned(check,"mask decoder failure");
        }
        Console.WriteLine("ATLAS decoder-failure cleanup checks completed");

        // Last case intentionally fails for the original two-read implementation.
        Reset(); using(var f=new Fixture())
        {
            byte[] replacement=Png.Concat(new byte[]{42}).ToArray(); bool mutated=false;
            Texture2D.Constructed=texture=>
            {
                Texture2D.Constructed=null; File.WriteAllBytes(f.ImagePath,replacement); mutated=true;
            };
            using(var atlas=new Atlas(f.ManifestPath))
            {
                check(mutated && File.ReadAllBytes(f.ImagePath).SequenceEqual(replacement),"controlled same-image replacement happened after verification");
                check(ImageConversion.Calls.Count==2,"controlled replacement completed actual constructor");
                bool verifiedInput=ImageConversion.Calls[0].Bytes.SequenceEqual(Png);
                Console.WriteLine("ATLAS_REPLACEMENT verified_input="+verifiedInput+" mutation="+mutated+" decoded_input_sha="+Hash(ImageConversion.Calls[0].Bytes)+" expected_sha="+Hash(Png));
                check(verifiedInput,"ATLAS_VERIFIED_BUFFER_REGRESSION: decoder must receive exactly the image bytes whose SHA was accepted");
                check(ImageConversion.Calls[1].Bytes.SequenceEqual(Png),"unchanged mask stays independently verified");
            }
            Cleaned(check,"controlled replacement Dispose");
        }
        Reset(); Console.WriteLine("ATLAS controlled replacement checks completed");
    }
}
