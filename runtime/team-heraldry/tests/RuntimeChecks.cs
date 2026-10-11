using System.Security.Cryptography;
using ByzantineTeamHeraldry;
using UnityEngine;
using Scale = ByzantineIconBearer.SpriteScale;

int checks = 0;
void Check(bool pass, string name) { if (!pass) throw new Exception(name); checks++; }
void Throws(Action call, string name) { bool caught=false; try {call();} catch (Exception) {caught=true;} Check(caught,name); }
string Hash(byte[] bytes) => Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
byte[] Png(byte color) { var result=new byte[25];result[0]=137;result[19]=64;result[23]=64;result[24]=color;return result; }
string root=AppContext.BaseDirectory;
byte[] normal=Png(1), white=Png(2), bad=Png(3);
File.WriteAllBytes(Path.Combine(root,"white.png"),white);
File.WriteAllText(Path.Combine(root,"pairs.tsv"),Hash(normal)+"\t../escape.png\t"+Hash(white)+"\t64\t64\n");
var texture=new Texture2D(64,64,TextureFormat.RGBA32,false) {name="duplicate_name",filterMode=FilterMode.Point,wrapMode=TextureWrapMode.Clamp};
Throws(()=>SpriteArtwork.CaptureBytes(texture,normal),"Registry path escape refused");
File.WriteAllText(Path.Combine(root,"pairs.tsv"),Hash(normal)+"\twhite.png\t"+Hash(white)+"\t64\t64\n"+Hash(bad)+"\tmissing.png\t"+Hash(white)+"\t64\t64\n");
Check(ReferenceEquals(SpriteArtwork.CaptureBytes(texture,normal),texture),"Capture keeps source texture");
Check(Texture2D.Uploads==0,"White upload lazy");
var sprite=Sprite.Create(texture,new Rect(5,8,14,23),new Vector2(.43f,.78f),64,0,SpriteMeshType.FullRect,new Vector4(1,2,3,4));sprite.name="unit-frame";
var yellow=new Color(1,.823f,.137f,.45f);
Color[] colors=[new(.8f,.109f,.219f),new(.058f,.572f,.831f),new(.945f,.478f,.121f),yellow,new(.654f,.156f,.764f),new(.435f,.435f,.435f),new(.274f,.992f,.984f),new(.301f,.831f,.129f)];
foreach (Color c in colors)
{
    var selected=SpriteArtwork.Resolve(c,sprite);
    Check(ReferenceEquals(selected,sprite)==!TeamArtworkPolicy.IsDisplayedYellow(c.r,c.g,c.b),"Eight native displayed colors");
}
var chosen=SpriteArtwork.Resolve(yellow,sprite);
Check(chosen.texture!=texture && chosen.name==sprite.name,"Artwork texture changes, sprite name preserved");
Check(chosen.rect.Equals(sprite.rect) && chosen.pivot.Equals(sprite.pivot) && chosen.border.Equals(sprite.border) && chosen.pixelsPerUnit==sprite.pixelsPerUnit,"Rect pivot border PPU exact");
Check(chosen.texture.filterMode==texture.filterMode && chosen.texture.wrapMode==texture.wrapMode,"Texture sampling preserved");
Check(Texture2D.Uploads==1 && ReferenceEquals(SpriteArtwork.Resolve(yellow,sprite),chosen),"Repeated yellow draw reuses page and sprite");
Check(ReferenceEquals(SpriteArtwork.Resolve(colors[1],chosen),sprite),"Yellow to blue ownership/display transition");
Check(ReferenceEquals(SpriteArtwork.Normal(chosen),sprite),"White normalizes before existing scale adapter");
var unknownTexture=new Texture2D(64,64,TextureFormat.RGBA32,false) {name="duplicate_name"};
SpriteArtwork.CaptureBytes(unknownTexture,Png(9));
var unknown=Sprite.Create(unknownTexture,sprite.rect,new Vector2(.43f,.78f),64);
Check(ReferenceEquals(SpriteArtwork.Resolve(yellow,unknown),unknown),"Names cannot capture stock/unregistered art");
using (var scale=new Scale())
{
    Sprite current=SpriteArtwork.Resolve(yellow,scale.Frame(sprite));
    float ppu=current.pixelsPerUnit;
    for (int i=0;i<1000;i++) current=SpriteArtwork.Resolve(yellow,scale.Frame(SpriteArtwork.Normal(current)));
    Check(current.pixelsPerUnit==ppu && ppu==64/.95f,"Actual production Icon scale source stable across1000 refreshes");
    Check(ReferenceEquals(SpriteArtwork.Resolve(colors[0],current),scale.Frame(sprite)),"Scaled white switches back to original scaled frame");
}
var malformed=new Texture2D(63,64,TextureFormat.RGBA32,false);
Throws(()=>SpriteArtwork.CaptureBytes(malformed,normal),"Source dimension mismatch refused");
var missing=new Texture2D(64,64,TextureFormat.RGBA32,false);
SpriteArtwork.CaptureBytes(missing,bad);
var missingSprite=Sprite.Create(missing,sprite.rect,new Vector2(.43f,.78f),64);
Throws(()=>SpriteArtwork.Resolve(yellow,missingSprite),"Missing declared companion refused");
Check(ReferenceEquals(SpriteArtwork.Resolve(colors[0],missingSprite),missingSprite),"Failed companion keeps non-yellow source route");
UnityEngine.Object.Destroy(unknown);
Check(SpriteArtwork.Resolve(yellow,unknown)==null,"Destroyed Unity shell safe");
Throws(()=>SpriteArtwork.CaptureBytes(null,normal),"Null/destroyed source texture refused");
UnityEngine.Object.Destroy(texture);
SpriteArtwork.Prune();
Check(chosen==null,"White sprites released after source atlas disposal");
Check(chosen.texture==null,"White texture released after source atlas disposal");
var diagTexture=new Texture2D(64,64,TextureFormat.RGBA32,false) {name="ByzantineUnits_Sentinel_body_archer_page0"};
var diagSprite=Sprite.Create(diagTexture,new Rect(0,0,30,40),new Vector2(.5f,.5f),64);
var diagRenderer=new SpriteRenderer {sprite=diagSprite,color=new Color(1,1,1,.5f),sharedMaterial=new Material {cutoff=.25f}};
TextWriter savedOutput=Console.Out;
using (var captured=new StringWriter())
{
    Console.SetOut(captured);
    for (int bank=0;bank<7;bank++) for(int facing=0;facing<8;facing++) foreach(int phase in new[]{0,12,23})
    {
        int slot=1176+phase*8+facing+bank*2048;
        diagSprite.name="ByzantineUnits_body_archer-"+slot;
        SentinelDeathDiagnostics.Observe(diagRenderer,1177+phase*8+facing,4,16);
        SentinelDeathDiagnostics.Observe(diagRenderer,1177+phase*8+facing,4,16);
    }
    Console.SetOut(savedOutput);
    string[] records=captured.ToString().Split('\n',StringSplitOptions.RemoveEmptyEntries);
    Check(records.Length==64,"Death observations bounded and deduplicated");
    Check(records[0].Contains("cutoff=0.25") && records[0].Contains("alpha=0.5") && records[0].Contains("pixels_observed=false"),"Actual cutoff/fade assignment fields; live pixel gap explicit");
    Check(ReferenceEquals(diagRenderer.sprite,diagSprite) && diagRenderer.color.a==.5f && diagRenderer.sharedMaterial.cutoff==.25f,"Observation does not mutate output");
}
Console.WriteLine("PASS "+checks+" production-source checks; Unity image upload/lifetime boundary simulated; no live verdict");
