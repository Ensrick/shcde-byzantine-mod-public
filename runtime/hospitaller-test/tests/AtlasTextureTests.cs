// Uses actual Atlas/Manifest/Policy, real temporary files, OS crypto and real background threads.
// Only Unity objects/decoder are doubled; no native codec, game, GPU or timing claim.
// 0.1.4.1: the Atlas is the installed 0.1.3.4 deferred loader. The constructor reads only the manifest; page files are
// SHA-256 verified on background threads and become textures on the calling thread (Pump, EnsureReady or a first
// draw). Only Unity's LoadImage route is exercised here (Upload.Native); the managed decoder and the installed pages
// are covered by tests/StartupArt.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using System.Threading;
using HospitallerTest;
using UnityEngine;

static class AtlasTextureTests
{
    internal static readonly byte[] Png=Convert.FromBase64String("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVQIHWP4z8DwHwAFgAI/ScLbtAAAAABJRU5ErkJggg==");
    internal static string Hash(byte[] bytes)
    {
        using(var sha=SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
    }
    internal static void Reset()
    {
        UnityEngine.Object.Created.Clear(); Shader.Queries.Clear(); ImageConversion.Calls.Clear();
        ImageConversion.FailCall=0; Texture2D.Constructed=null;
        MainThread.Id=Thread.CurrentThread.ManagedThreadId;
    }
    internal static Atlas Open(string path,List<string> log=null,int threads=0)
        => new Atlas(path,Upload.Native("policy test"),log==null ? null : (Action<string>)log.Add,threads);
    internal static T Field<T>(object owner,string name)
        => (T)owner.GetType().GetField(name,BindingFlags.Instance|BindingFlags.NonPublic).GetValue(owner);
    internal static Texture2D Page(Atlas atlas) => Field<Texture2D[]>(atlas,"pages")[0];
    internal static Texture2D Mask(Atlas atlas) => Field<Texture2D[]>(atlas,"masks")[0];
    // One Unity frame per iteration, as TestDriver.Update calls Pump.
    internal static bool Settle(Atlas atlas,int maxMs=20000)
    {
        atlas.Begin();
        var clock=Stopwatch.StartNew();
        while(!atlas.Complete && atlas.Failure==null && clock.ElapsedMilliseconds<maxMs) { atlas.Pump(); Thread.Sleep(1); }
        return atlas.Complete;
    }
    internal static Exception Catch(Action action)
    {
        try { action(); return null; } catch(Exception ex) { return ex; }
    }
    internal sealed class Fixture : IDisposable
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
            ManifestPath=Bank(DirectoryPath,imageName,imageSha);
            ImagePath=Path.Combine(DirectoryPath,"image.png"); MaskPath=Path.Combine(DirectoryPath,"mask.png");
        }
        // A complete one-page fourteen-clip bank (image.png, mask.png, atlas.json) in its own folder.
        internal static string Bank(string directory,string imageName="image.png",string imageSha=null)
        {
            Directory.CreateDirectory(directory);
            File.WriteAllBytes(Path.Combine(directory,"image.png"),Png); File.WriteAllBytes(Path.Combine(directory,"mask.png"),Png);
            var cell=new { page=0,x=0,y=0,w=1,h=1,pivotX=.25f,pivotY=.75f };
            var clips=Policy.Clips.Select(key=>new { key,count=1,seconds=1f,loop=true,cells=Enumerable.Repeat(cell,8).ToArray() }).ToArray();
            string manifest=Path.Combine(directory,"atlas.json");
            File.WriteAllText(manifest,JsonSerializer.Serialize(new { schema=1,pages=new[] { new { image=imageName,mask="mask.png",imageSha=imageSha??Hash(Png),maskSha=Hash(Png) } },clips }));
            return manifest;
        }
        public void Dispose()
        {
            string target=Path.GetFullPath(DirectoryPath);
            string parentPrefix=TemporaryParent.TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)+Path.DirectorySeparatorChar;
            if (!target.StartsWith(parentPrefix,StringComparison.OrdinalIgnoreCase) ||
                (File.GetAttributes(target)&FileAttributes.ReparsePoint)!=0)
                throw new IOException("Unsafe computed fixture deletion target.");
            // A cancelled background thread may still be finishing its current read (Cancel does not wait for it).
            for(int attempt=0;;attempt++)
            {
                try { Directory.Delete(target,true); return; }
                catch(Exception ex) when ((ex is IOException || ex is UnauthorizedAccessException) && attempt<100) { Thread.Sleep(20); }
            }
        }
    }
    static void Reject<T>(Action<bool,string> check,Action action,string label) where T : Exception
    {
        check(Catch(action) is T,label);
    }
    internal static void Cleaned(Action<bool,string> check,string label)
    {
        check(UnityEngine.Object.Created.All(asset=>asset.Destroyed),label+": every created owned object destroyed");
    }
    // The bank refuses with the wrapped cause, and the refused file never became a texture.
    static void Refused<T>(Action<bool,string> check,Atlas atlas,string label,Func<Atlas,Texture2D> file) where T : Exception
    {
        Exception error=Catch(atlas.EnsureReady);
        check(error is InvalidOperationException && error.InnerException is T,label+" refuses the bank");
        check(atlas.Failure is T,label+": failure visible to the per-frame check that switches the test off");
        check(file(atlas)==null && !UnityEngine.Object.Created.OfType<Material>().Any() && !UnityEngine.Object.Created.OfType<Sprite>().Any(),
            label+": refused file never becomes a texture; no material or sprite");
        Reject<InvalidOperationException>(check,()=>atlas.Draw(new SpriteRenderer(),Policy.Clips[0],0,0,0),label+": draws refuse afterwards");
    }
    internal static void Run(Action<bool,string> check)
    {
        Console.WriteLine("ATLAS boundary: actual deferred Atlas (installed 0.1.3.4 loader), real OS filesystem/SHA/threads; Unity and decoder are declared doubles.");
        int violations=MainThread.Violations;
        Reset();
        using(var f=new Fixture())
        {
            check(Atlas.Sha(f.ImagePath)==Hash(Png),"unchanged file-SHA helper uses real bytes");
            var log=new List<string>();
            using(var atlas=Open(f.ManifestPath,log))
            {
                check(!UnityEngine.Object.Created.Any() && ImageConversion.Calls.Count==0,"constructor reads only the manifest: no texture, material, sprite or decode");
                check(Shader.Queries.SequenceEqual(new[]{"Unlit/TeamColour"}),"native team-colour shader name unchanged");
                check(!atlas.Started && !atlas.Complete,"nothing loads before Begin or a first use");
                check(Settle(atlas),"background verification and per-frame upload complete the bank");
                check(log.Count(l=>l.StartsWith("Hospitaller art deferred: 1 pages, 14 clips and 112 cells validated at startup;"))==1 &&
                    log.Count(l=>l.StartsWith("Hospitaller art ready "))==1,"installed log lines unchanged for the original bank");
                var textures=UnityEngine.Object.Created.OfType<Texture2D>().ToArray();
                var materials=UnityEngine.Object.Created.OfType<Material>().ToArray();
                check(textures.Length==2 && materials.Length==7 && !UnityEngine.Object.Created.OfType<Sprite>().Any(),"one page: two textures and seven materials; sprites wait for first use");
                Texture2D page=Page(atlas),mask=Mask(atlas);
                check(page!=null && mask!=null && !ReferenceEquals(page,mask) && textures.Contains(page) && textures.Contains(mask),"image and mask are separate owned textures");
                check(ImageConversion.Calls.Count==2 && ImageConversion.Calls.All(c=>c.Bytes.SequenceEqual(Png) && c.MarkNonReadable),"verified image/mask bytes and nonreadable flag unchanged");
                foreach(var t in textures)
                    check(t.InitialWidth==2 && t.InitialHeight==2 && t.Format==TextureFormat.RGBA32 && !t.MipChain && t.FilterAssigned && t.WrapAssigned && t.filterMode==FilterMode.Point && t.wrapMode==TextureWrapMode.Clamp,"texture constructor/filter/wrap arguments unchanged");
                for(int cut=0;cut<7;cut++)
                {
                    check(ReferenceEquals(materials[cut].Textures["_TeamMask"],mask),"every material retains exact mask texture");
                    check(materials[cut].Floats["_SpriteCutoff"]==(cut==0?0:(cut+4)/20f),"native material cutoff unchanged");
                }
                var drawn=new Sprite[Policy.Clips.Length*8];
                for(int clip=0;clip<Policy.Clips.Length;clip++) for(int facing=0;facing<8;facing++) for(int cut=0;cut<7;cut++)
                {
                    var renderer=new SpriteRenderer(); atlas.Draw(renderer,Policy.Clips[clip],99,facing,cut);
                    int cell=clip*8+facing;
                    if(drawn[cell]==null) drawn[cell]=renderer.sprite;
                    check(ReferenceEquals(renderer.sprite,drawn[cell]) && ReferenceEquals(renderer.sharedMaterial,materials[cut]),"each facing/cell and chop material selects one bank entry");
                }
                var sprites=UnityEngine.Object.Created.OfType<Sprite>().ToArray();
                check(sprites.Length==112 && sprites.SequenceEqual(drawn),"each cell's sprite is created once, at its first use");
                foreach(var sprite in sprites)
                    check(ReferenceEquals(sprite.Texture,page) && sprite.Rect.x==0 && sprite.Rect.y==0 && sprite.Rect.width==1 && sprite.Rect.height==1 && sprite.Pivot.x==.25f && sprite.Pivot.y==.75f && sprite.PixelsPerUnit==64 && sprite.Extrude==0 && sprite.MeshType==SpriteMeshType.FullRect,"sprite creation arguments unchanged");
                foreach(var asset in UnityEngine.Object.Created) check(asset.hideFlags==HideFlags.HideAndDontSave,"owned object hide flags unchanged");
            }
            Cleaned(check,"normal Dispose");

            Reset();
            var gone=Open(f.ManifestPath);
            check(Settle(gone),"second bank completes");
            gone.Dispose(); gone.Dispose();
            Cleaned(check,"repeated Dispose");
            int before=UnityEngine.Object.Created.Count;
            Reject<ObjectDisposedException>(check,()=>gone.Draw(new SpriteRenderer(),Policy.Clips[0],0,0,0),"draw after Dispose refused");
            check(UnityEngine.Object.Created.Count==before,"nothing is created after Dispose");
        }
        Console.WriteLine("ATLAS valid bank/draw/disposal checks completed");

        Reset(); using(var f=new Fixture()) using(var atlas=Open(f.ManifestPath,threads:1))
        {
            var renderer=new SpriteRenderer(); atlas.Draw(renderer,Policy.Clips[0],0,0,0);
            check(atlas.Started && renderer.sprite!=null && ReferenceEquals(renderer.sprite.Texture,Page(atlas)),"a first draw realizes its page without waiting for Begin");
            check(ImageConversion.Calls.Count==2 && UnityEngine.Object.Created.OfType<Material>().Count()==7,"first use decodes exactly its page's two files");
        }
        Cleaned(check,"first-use Dispose");

        Reset(); using(var f=new Fixture(imageSha:new string('0',64))) using(var atlas=Open(f.ManifestPath))
            Refused<InvalidDataException>(check,atlas,"hash mismatch",Page);
        Cleaned(check,"hash mismatch");
        Reset(); using(var f=new Fixture())
        {
            File.WriteAllBytes(f.ImagePath,new byte[]{1,2,3});
            using(var atlas=Open(f.ManifestPath)) Refused<InvalidDataException>(check,atlas,"corrupt bytes",Page);
        }
        Cleaned(check,"corrupt bytes");
        Reset(); using(var f=new Fixture("../escape.png"))
        {
            Reject<InvalidDataException>(check,()=>Open(f.ManifestPath),"unsafe path rejected at startup");
            check(UnityEngine.Object.Created.Count==0 && ImageConversion.Calls.Count==0,"unsafe path before texture creation/decoder");
        }
        Reset(); using(var f=new Fixture())
        {
            File.Delete(f.ImagePath);
            using(var atlas=Open(f.ManifestPath)) Refused<FileNotFoundException>(check,atlas,"missing image",Page);
        }
        Cleaned(check,"missing image");
        Reset(); using(var f=new Fixture())
        {
            File.Delete(f.MaskPath);
            using(var atlas=Open(f.ManifestPath)) Refused<FileNotFoundException>(check,atlas,"missing mask",Mask);
        }
        Cleaned(check,"missing mask");
        Console.WriteLine("ATLAS hash/corruption/unsafe/missing input checks completed");

        // Fails for a texture owned only after LoadImage succeeded (0.1.3.4): the failed texture would never be destroyed.
        Reset(); using(var f=new Fixture())
        {
            ImageConversion.FailCall=2;
            using(var atlas=Open(f.ManifestPath))
            {
                Exception error=Catch(atlas.EnsureReady);
                check(error is InvalidOperationException && error.InnerException is InvalidDataException,"decoder failure refuses the bank");
                check(ImageConversion.Calls.Count==2 && UnityEngine.Object.Created.OfType<Texture2D>().Count()==2,"decoder failure exercises both page files");
                check(!UnityEngine.Object.Created.OfType<Material>().Any() && !UnityEngine.Object.Created.OfType<Sprite>().Any(),"decoder failure before material/sprite publication");
            }
            Cleaned(check,"decoder failure, including the failed texture");
        }
        Reset(); using(var f=new Fixture())
        {
            ImageConversion.FailCall=1;
            using(var atlas=Open(f.ManifestPath))
            {
                check(!Settle(atlas) && atlas.Failure is InvalidDataException,"a decoder failure during Pump is reported through Failure");
                atlas.Pump();
                check(ImageConversion.Calls.Count==1,"nothing is uploaded after the failure");
            }
            Cleaned(check,"pump decoder failure");
        }
        Console.WriteLine("ATLAS decoder-failure cleanup checks completed");

        // The image is replaced on disk after it was verified; the decoder must still get the verified bytes.
        Reset(); using(var f=new Fixture())
        {
            byte[] replacement=Png.Concat(new byte[]{42}).ToArray(); bool mutated=false;
            Texture2D.Constructed=texture=>
            {
                Texture2D.Constructed=null; File.WriteAllBytes(f.ImagePath,replacement); mutated=true;
            };
            using(var atlas=Open(f.ManifestPath,threads:1))
            {
                atlas.EnsureReady();
                check(mutated && File.ReadAllBytes(f.ImagePath).SequenceEqual(replacement),"controlled same-image replacement happened after verification");
                check(ImageConversion.Calls.Count==2,"controlled replacement completed the bank");
                bool verifiedInput=ImageConversion.Calls.All(c=>c.Bytes.SequenceEqual(Png));
                Console.WriteLine("ATLAS_REPLACEMENT verified_input="+verifiedInput+" mutation="+mutated+" expected_sha="+Hash(Png));
                check(verifiedInput,"ATLAS_VERIFIED_BUFFER_REGRESSION: decoder must receive exactly the bytes whose SHA was accepted");
            }
            Cleaned(check,"controlled replacement Dispose");
        }
        check(MainThread.Violations==violations,"every Unity call stayed on the calling thread");
        Reset(); Console.WriteLine("ATLAS controlled replacement and thread checks completed");
    }
}
