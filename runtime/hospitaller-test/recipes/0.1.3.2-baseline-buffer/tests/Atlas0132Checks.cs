// Uses actual Atlas/Manifest/Policy, real temporary files and OS crypto.
// Only Unity objects/decoder are doubled; no native codec, game, GPU or timing claim.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.Json;
using HospitallerTest;
using UnityEngine;

static class Atlas0132Checks
{
    static string FixtureParent;
    static bool CandidateBufferContractPassed,BaselineBufferContractPassed;
    static int Main(string[] args)
    {
        if(args.Length!=1) { Console.Error.WriteLine("Usage: Atlas0132Checks <owned-output-root>"); return 2; }
        FixtureParent=Path.GetFullPath(args[0]); Directory.CreateDirectory(FixtureParent);
        if((File.GetAttributes(FixtureParent)&FileAttributes.ReparsePoint)!=0) throw new IOException("Output root is a reparse point.");
        string result=Path.Combine(FixtureParent,"RESULT.json");
        if(File.Exists(result)) throw new IOException("Fresh result required.");
        int assertions=0; var failed=new System.Collections.Generic.List<string>(); string unexpected=null;
        Action<bool,string> check=(ok,name)=>{assertions++;if(!ok){failed.Add(name);Console.WriteLine("FAIL "+name);}};
        try { Run(check); RunBaselineControl(check); }
        catch(Exception ex) { unexpected=ex.ToString(); failed.Add("unexpected exception"); }
        File.WriteAllText(result,JsonSerializer.Serialize(new {
            passed=failed.Count==0,assertions,failed,unexpected,CandidateBufferContractPassed,BaselineBufferContractPassed,
            expectedHistoricalBufferContractRed=!BaselineBufferContractPassed,
            boundary="Exact candidate Atlas/Manifest/Policy; real filesystem/SHA; recording Unity/decoder doubles. Historical Atlas control differs only in namespace/import and shares unchanged Manifest/Policy.",
            noNativeLifetimeDecoderGpuOrPerformanceProof=true,noProductionRuntimeOrOwnerPortExecution=true
        },new JsonSerializerOptions { WriteIndented=true }));
        Console.WriteLine("RESULT "+(failed.Count==0?"PASS":"FAIL")+" assertions="+assertions+" baseline_buffer_contract="+BaselineBufferContractPassed+" candidate_buffer_contract="+CandidateBufferContractPassed);
        return failed.Count==0?0:1;
    }
    static void RunBaselineControl(Action<bool,string> check)
    {
        Reset(); using(var f=new Fixture())
        {
            byte[] replacement=Png.Concat(new byte[]{42}).ToArray(); bool mutated=false;
            Texture2D.Constructed=texture=>{Texture2D.Constructed=null;File.WriteAllBytes(f.ImagePath,replacement);mutated=true;};
            var old=new Hospitaller0132Control.Atlas(f.ManifestPath);
            BaselineBufferContractPassed=ImageConversion.Calls[0].Bytes.SequenceEqual(Png);
            check(mutated && ImageConversion.Calls.Count==2 && ImageConversion.Calls[0].Bytes.SequenceEqual(replacement),"historical actual Atlas control decodes replaced file bytes");
            check(!BaselineBufferContractPassed,"EXPECTED_BASELINE_RED: historical decoder input differs from accepted hash bytes");
            check(old.Clips.Count==14,"historical control completes original eager bank");
        }
        Reset();
    }
    static readonly byte[] Png=Convert.FromBase64String("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVQIHWP4z8DwHwAFgAI/ScLbtAAAAABJRU5ErkJggg==");
    static string Hash(byte[] bytes)
    {
        using(var sha=SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
    }
    static void Reset()
    {
        UnityEngine.Object.Created.Clear(); Shader.Queries.Clear(); ImageConversion.Calls.Clear(); Boundary.Events.Clear();
        ImageConversion.FailCall=0; Texture2D.Constructed=null;
    }
    sealed class Fixture : IDisposable
    {
        internal readonly string TemporaryParent,DirectoryPath,ImagePath,MaskPath,ManifestPath;
        internal Fixture(string imageName="image.png",string imageSha=null)
        {
            TemporaryParent=FixtureParent;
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
    internal static void Run(Action<bool,string> check)
    {
        Console.WriteLine("ATLAS boundary: actual constructor/Texture, real OS filesystem/SHA; Unity and decoder are declared doubles.");
        Reset();
        using(var f=new Fixture())
        {
            check(Atlas.Sha(f.ImagePath)==Hash(Png),"unchanged file-SHA helper uses real bytes");
            {
                var atlas=new Atlas(f.ManifestPath);
                var textures=UnityEngine.Object.Created.OfType<Texture2D>().ToArray();
                var materials=UnityEngine.Object.Created.OfType<Material>().ToArray();
                var sprites=UnityEngine.Object.Created.OfType<Sprite>().ToArray();
                check(textures.Length==2 && materials.Length==7 && sprites.Length==112,"eager complete one-page fourteen-clip bank");
                check(Shader.Queries.SequenceEqual(new[]{"Unlit/TeamColour"}),"native team-colour shader name unchanged");
                check(ImageConversion.Calls.Count==2 && ImageConversion.Calls.All(c=>c.Bytes.SequenceEqual(Png) && c.MarkNonReadable),"verified image/mask bytes and nonreadable flag unchanged");
                var roots=(System.Collections.Generic.List<UnityEngine.Object>)typeof(Atlas).GetField("roots",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).GetValue(atlas);
                check(roots.Count==121 && roots.Distinct().Count()==121 && roots.SequenceEqual(UnityEngine.Object.Created),"actual private roots retain exactly the created121 objects in baseline order");
                check(!typeof(IDisposable).IsAssignableFrom(typeof(Atlas)) && !UnityEngine.Object.Created.Any(o=>o.Destroyed),"baseline Atlas has no IDisposable/new destruction policy");
                foreach(var t in textures)
                {
                    check(Boundary.Events.Where(e=>e.StartsWith(t.Id+"|",StringComparison.Ordinal)).SequenceEqual(new[]{t.Id+"|construct",t.Id+"|decode-ok",t.Id+"|filter",t.Id+"|wrap",t.Id+"|hide"}),"baseline texture order: construct decode Point Clamp Keep-hide");
                    check(t.InitialWidth==2 && t.InitialHeight==2 && t.Format==TextureFormat.RGBA32 && !t.MipChain && t.FilterAssigned && t.WrapAssigned && t.filterMode==FilterMode.Point && t.wrapMode==TextureWrapMode.Clamp,"texture constructor/filter/wrap arguments unchanged");
                }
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
        }
        Console.WriteLine("ATLAS valid bank/draw/managed roots checks completed");

        Reset(); using(var f=new Fixture(imageSha:new string('0',64)))
        {
            Atlas published=null;
            Reject<InvalidDataException>(check,()=>published=new Atlas(f.ManifestPath),"hash mismatch rejected");
            check(published==null && Shader.Queries.Count==1,"hash mismatch does not publish Atlas; shader lookup already occurred");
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
            check(UnityEngine.Object.Created[0].hideFlags==HideFlags.HideAndDontSave && !UnityEngine.Object.Created.Any(o=>o.Destroyed),"baseline kept colour is not cleaned on missing mask");
        }

        Reset(); using(var f=new Fixture())
        {
            ImageConversion.FailCall=2;
            Reject<InvalidDataException>(check,()=>new Atlas(f.ManifestPath),"mask decoder failure rejected");
            check(ImageConversion.Calls.Count==2 && UnityEngine.Object.Created.OfType<Texture2D>().Count()==2,"decoder failure exercises both image and failed mask objects");
            check(!UnityEngine.Object.Created.OfType<Material>().Any() && !UnityEngine.Object.Created.OfType<Sprite>().Any(),"decoder failure before material/sprite publication");
            var failed=UnityEngine.Object.Created.OfType<Texture2D>().Last();
            check(!failed.FilterAssigned && !failed.WrapAssigned && failed.hideFlags==(HideFlags)0 && !UnityEngine.Object.Created.Any(o=>o.Destroyed),"baseline failed mask receives no sampler/Keep and no new cleanup policy");
        }
        Console.WriteLine("ATLAS decoder-failure baseline no-cleanup checks completed");

        // Candidate case would fail the original two-read implementation; separate historical control below records that RED.
        Reset(); using(var f=new Fixture())
        {
            byte[] replacement=Png.Concat(new byte[]{42}).ToArray(); bool mutated=false;
            Texture2D.Constructed=texture=>
            {
                Texture2D.Constructed=null; File.WriteAllBytes(f.ImagePath,replacement); mutated=true;
            };
            {
                var atlas=new Atlas(f.ManifestPath);
                check(atlas.Clips.Count==14,"controlled replacement still completes all14 clips");
                check(mutated && File.ReadAllBytes(f.ImagePath).SequenceEqual(replacement),"controlled same-image replacement happened after verification");
                check(ImageConversion.Calls.Count==2,"controlled replacement completed actual constructor");
                bool verifiedInput=ImageConversion.Calls[0].Bytes.SequenceEqual(Png); CandidateBufferContractPassed=verifiedInput;
                Console.WriteLine("ATLAS_REPLACEMENT verified_input="+verifiedInput+" mutation="+mutated+" decoded_input_sha="+Hash(ImageConversion.Calls[0].Bytes)+" expected_sha="+Hash(Png));
                check(verifiedInput,"ATLAS_VERIFIED_BUFFER_REGRESSION: decoder must receive exactly the image bytes whose SHA was accepted");
                check(ImageConversion.Calls[1].Bytes.SequenceEqual(Png),"unchanged mask stays independently verified");
            }
        }
        Reset(); Console.WriteLine("ATLAS controlled replacement checks completed");
    }
}
