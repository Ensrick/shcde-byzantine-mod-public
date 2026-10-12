using System.Security.Cryptography;
using ByzantineTeamHeraldry;
using UnityEngine;
int count=0;
void Check(bool v,string s){if(!v)throw new Exception(s);count++;}
string Hash(byte[] b)=>Convert.ToHexString(SHA256.HashData(b)).ToLowerInvariant();
byte[] Png(byte n){var b=new byte[25];b[0]=137;b[19]=64;b[23]=64;b[24]=n;return b;}
string root=AppContext.BaseDirectory;var gold=Png(1);var white=Png(2);var mask=Png(3);var source=Png(4);
File.WriteAllBytes(Path.Combine(root,"gold.png"),gold);File.WriteAllBytes(Path.Combine(root,"white.png"),white);File.WriteAllBytes(Path.Combine(root,"mask.png"),mask);
File.WriteAllText(Path.Combine(root,"pairs.tsv"),$"{Hash(gold)}\twhite.png\t{Hash(white)}\t64\t64\n");
File.WriteAllText(Path.Combine(root,"standing-pages.tsv"),$"pose\tgold.png\t{Hash(gold)}\tmask.png\t{Hash(mask)}\nother\tgold.png\t{Hash(gold)}\tmask.png\t{Hash(mask)}\n");
File.WriteAllText(Path.Combine(root,"standing-frames.tsv"),string.Join("",Enumerable.Range(0,8).Select(f=>$"pose\t{f}\t{f*8}\t0\t8\t32\t0.4\t0.8\nother\t{f}\t{f*8}\t0\t8\t32\t0.6\t0.8\n")));
File.WriteAllText(Path.Combine(root,"standing-rules.tsv"),$"{Hash(source)}\tByzantineUnits_body_archer-\t49152\t49663\tpose\tunits/Sentinel/body_archer\n{Hash(source)}\tByzantineUnits_body_archer-\t49152\t49663\tother\tunits/Vanguard/shared/body_archer\n");
StandingPreview.SetContext("X:/fixture/BepInEx/plugins/ByzantineUnits/units/Sentinel/body_archer");
var atlas=new Texture2D(64,64,TextureFormat.RGBA32,false);SpriteArtwork.CaptureBytes(atlas,source);
Check(Texture2D.Uploads==0,"Standing textures lazy");
StandingPreview.SetContext("X:/fixture/BepInEx/plugins/ByzantineUnits/units/Vanguard/shields/triangular/chi_rho_gold/body_skirmisher");
var sharedButOther=new Texture2D(64,64,TextureFormat.RGBA32,false);SpriteArtwork.CaptureBytes(sharedButOther,source);
var sharedSprite=Sprite.Create(sharedButOther,new Rect(0,0,10,20),new Vector2(.5f,.5f),64);sharedSprite.name="ByzantineUnits_body_archer-49152";
var otherRenderer=new SpriteRenderer {sprite=sharedSprite,sharedMaterial=new Material(),color=new Color(1,.823f,.137f)};
StandingPreview.Apply(otherRenderer);Check(otherRenderer.sprite==sharedSprite,"Shared identical PNG and carrier name from another loader directory cannot capture wrong appearance");
StandingPreview.SetContext("X:/fixture/BepInEx/plugins/ByzantineUnits/identity_units/Sentinel/body_archer");
var originalMaterial=new Material {cutoff=.3f};var yellow=new Color(1,.823f,.137f,.45f);var blue=new Color(.058f,.572f,.831f,.45f);
var renderer=new SpriteRenderer {sharedMaterial=originalMaterial,color=yellow};
for(int face=0;face<8;face++)
{
    var original=Sprite.Create(atlas,new Rect(0,0,10,20),new Vector2(.5f,.5f),75.29412f);original.name="ByzantineUnits_body_archer-"+(49152+face);
    renderer.sprite=original;renderer.sharedMaterial=originalMaterial;StandingPreview.Apply(renderer);
    var result=renderer.sprite;var mat=renderer.sharedMaterial;
    Check(result!=original && result.rect.x==face*8 && result.name==original.name,"Eight final facing assignments");
    Check(result.pixelsPerUnit==original.pixelsPerUnit && result.pivot.x==3.2f && result.pivot.y==25.6f,"Approved world origin and actual PPU retained");
    Check(mat!=originalMaterial && mat.cutoff==originalMaterial.cutoff && originalMaterial.Mask==null && mat.Mask!=null && renderer.color.a==.45f,"Native cutoff, original material and fade preserved; paired native mask assigned");
    Check(SpriteArtwork.Normal(result)==original,"Standing yellow normalizes to exact provider sprite");
    renderer.color=blue;StandingPreview.Apply(renderer);Check(renderer.sprite.texture!=result.texture,"Displayed color transition restores gold");
    var stable=renderer.sharedMaterial;for(int i=0;i<1000;i++)StandingPreview.Apply(renderer);
    Check(renderer.sharedMaterial==stable && renderer.sprite.pixelsPerUnit==original.pixelsPerUnit,"Repeated refresh has stable material/size");
    renderer.color=yellow;
}
StandingPreview.SetContext(@"X:\fixture\BepInEx\plugins\ByzantineUnits\units\Vanguard\shared\body_archer\");
var twinAtlas=new Texture2D(64,64,TextureFormat.RGBA32,false);SpriteArtwork.CaptureBytes(twinAtlas,source);
var twinSprite=Sprite.Create(twinAtlas,new Rect(0,0,10,20),new Vector2(.5f,.5f),64);twinSprite.name="ByzantineUnits_body_archer-49152";
var twinMaterial=new Material();var twinRenderer=new SpriteRenderer {sprite=twinSprite,sharedMaterial=twinMaterial,color=yellow};
StandingPreview.Apply(twinRenderer);
Check(twinRenderer.sprite!=twinSprite && twinRenderer.sprite.pivot.x==4.8f,"Declared identical PNG/name/slot in distinct loader folder selects its own page");
StandingPreview.SetContext(null);
var noContext=new Texture2D(64,64,TextureFormat.RGBA32,false);SpriteArtwork.CaptureBytes(noContext,source);
var noContextSprite=Sprite.Create(noContext,new Rect(0,0,10,20),new Vector2(.5f,.5f),64);noContextSprite.name=twinSprite.name;
twinRenderer.sprite=noContextSprite;twinRenderer.sharedMaterial=twinMaterial;StandingPreview.Apply(twinRenderer);
Check(twinRenderer.sprite==noContextSprite,"Missing loader context passes through");
StandingPreview.SetContext("X:/fixture/BepInEx/plugins/ByzantineUnits/identity_units/Sentinel/body_archer");
var nonIdle=Sprite.Create(atlas,new Rect(0,0,10,20),new Vector2(.5f,.5f),64);nonIdle.name="ByzantineUnits_body_archer-1176";
using(var scale=new ByzantineIconBearer.SpriteScale())
{
    var s=Sprite.Create(atlas,new Rect(0,0,10,20),new Vector2(.5f,.5f),64);s.name="ByzantineUnits_body_archer-49152";
    renderer.sprite=s;renderer.sharedMaterial=originalMaterial;
    for(int i=0;i<1000;i++)
    {
        renderer.sprite=scale.Frame(SpriteArtwork.Normal(renderer.sprite));StandingPreview.Apply(renderer);
        Check(renderer.sprite.pixelsPerUnit==64/.95f,"Actual Icon production scaling followed by standing final assignment is stable");
        Check(renderer.sharedMaterial.cutoff==.3f && renderer.sharedMaterial.Mask!=null,"Controller no-material refresh retains matching mask/cutoff");
    }
}
renderer.sprite=nonIdle;renderer.sharedMaterial=originalMaterial;StandingPreview.Apply(renderer);Check(renderer.sprite==nonIdle && renderer.sharedMaterial==originalMaterial,"Arrow death and other non-idle routes pass through");
var stockAtlas=new Texture2D(64,64,TextureFormat.RGBA32,false);SpriteArtwork.CaptureBytes(stockAtlas,Png(9));
var stock=Sprite.Create(stockAtlas,nonIdle.rect,new Vector2(.5f,.5f),64);stock.name="ByzantineUnits_body_archer-49152";
renderer.sprite=stock;StandingPreview.Apply(renderer);Check(renderer.sprite==stock,"Same name with undeclared PNG cannot capture stock or another unit");
var wrong=Sprite.Create(atlas,nonIdle.rect,new Vector2(.5f,.5f),64);wrong.name="ByzantineUnits_body_skirmisher-49152";
renderer.sprite=wrong;StandingPreview.Apply(renderer);Check(renderer.sprite==wrong,"Matching hash but different carrier remains untouched");
UnityEngine.Object.Destroy(atlas);UnityEngine.Object.Destroy(originalMaterial);UnityEngine.Object.Destroy(twinAtlas);UnityEngine.Object.Destroy(twinMaterial);SpriteArtwork.Prune();
Check(renderer.sprite==wrong,"Cleanup does not touch native renderer state");
// File corruption is checked at the real lazy upload boundary, never used silently.
var changedAtlas=new Texture2D(64,64,TextureFormat.RGBA32,false);SpriteArtwork.CaptureBytes(changedAtlas,source);
File.WriteAllBytes(Path.Combine(root,"gold.png"),Png(8));
var changed=Sprite.Create(changedAtlas,nonIdle.rect,new Vector2(.5f,.5f),64);changed.name="ByzantineUnits_body_archer-49152";
renderer.sprite=changed;renderer.sharedMaterial=new Material();StandingPreview.Apply(renderer);
Check(renderer.sprite==changed,"Corrupt declared page fails closed before output assignment");
Console.WriteLine("PASS "+count+" production standing-source checks; Unity boundary simulated, native pixels/Mono activation unverified");
