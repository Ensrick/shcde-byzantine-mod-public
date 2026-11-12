using System.Security.Cryptography;
using ByzantineTeamHeraldry;
using UnityEngine;
using Scale = ByzantineIconBearer.SpriteScale;

int checks = 0;
void Check(bool pass, string name) { if (!pass) throw new Exception(name); checks++; }
void Throws(Action call, string name) { bool caught=false; try {call();} catch (Exception) {caught=true;} Check(caught,name); }
string Hash(byte[] bytes) => Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
// Tiny valid BC1 fixtures, using the same header shape as the existing DDS checks.
byte[] Dds(byte seed)
{
    const int side=64,payload=side/4*(side/4)*8;
    var data=new byte[128+payload];
    void U(int offset,uint value) => Array.Copy(BitConverter.GetBytes(value),0,data,offset,4);
    U(0,0x20534444);U(4,124);U(8,0x81007);U(12,side);U(16,side);U(20,payload);
    U(24,1);U(28,1);U(76,32);U(80,4);U(84,0x31545844);U(108,0x1000);
    for(int i=128;i<data.Length;i++)data[i]=(byte)(i*37+seed);
    return data;
}
// Match the existing verified-page fixture's explicit BCL fallback. This tests
// the actual FastHash source without entering the WindowsCng/native provider.
void FixtureHashField(string name,object value) => typeof(ByzantineStartupHash.FastHash)
    .GetField(name,System.Reflection.BindingFlags.Static|System.Reflection.BindingFlags.NonPublic).SetValue(null,value);
FixtureHashField("checkedProvider",true);FixtureHashField("available",false);
FixtureHashField("reason","RuntimeChecks-existing-BCL-fallback");FixtureHashField("notices",1);
string root=AppContext.BaseDirectory;
byte[] normal=Dds(1), white=Dds(2), bad=Dds(3);
// Bounded StandingPreview registry for actual Apply hit/miss regressions below.
// The source hash/context is real; files use the existing tiny valid DDS helper.
byte[] standingColour=Dds(10),standingMask=Dds(11);
File.WriteAllBytes(Path.Combine(root,"standing-colour.dds"),standingColour);
File.WriteAllBytes(Path.Combine(root,"standing-mask.dds"),standingMask);
File.WriteAllText(Path.Combine(root,"standing-pages.tsv"),"fixture\tstanding-colour.dds\t"+Hash(standingColour)+"\tstanding-mask.dds\t"+Hash(standingMask)+"\n");
File.WriteAllText(Path.Combine(root,"standing-frames.tsv"),string.Concat(Enumerable.Range(0,8).Select(face=>
    "fixture\t"+face+"\t"+(face*4)+"\t0\t4\t4\t0.5\t0.5\n")));
File.WriteAllText(Path.Combine(root,"standing-rules.tsv"),Hash(normal)+"\thot-frame-\t0\t7\tfixture\tunits/RuntimeFixture/body\n"+
    Hash(normal)+"\thot-frame-\t16\t23\tfixture\tunits/RuntimeFixture/body\n");
StandingPreview.SetContext("X:/fixture/units/RuntimeFixture/body");
File.WriteAllBytes(Path.Combine(root,"white.dds"),white);
File.WriteAllText(Path.Combine(root,"pairs.tsv"),Hash(normal)+"\t../escape.dds\t"+Hash(white)+"\t64\t64\n");
var texture=new Texture2D(64,64,TextureFormat.RGBA32,false) {name="duplicate_name",filterMode=FilterMode.Point,wrapMode=TextureWrapMode.Clamp};
Throws(()=>SpriteArtwork.CaptureBytes(texture,normal),"Registry path escape refused");
File.WriteAllText(Path.Combine(root,"pairs.tsv"),Hash(normal)+"\twhite.dds\t"+Hash(white)+"\t64\t64\n"+Hash(bad)+"\tmissing.dds\t"+Hash(white)+"\t64\t64\n");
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
Check(Texture2D.Uploads==1 && ReferenceEquals(SpriteArtwork.Resolve(yellow,sprite),chosen),"Repeated yellow draw reuses DDS page and sprite");
Check(ByzantineTroopDds.DdsTexture.GetStatistics().FileReads==1 && ByzantineTroopDds.DdsTexture.GetStatistics().HashAttempts==1 &&
    chosen.texture.format==TextureFormat.DXT1 && !chosen.texture.isReadable,"Actual DDS read/hash/direct-upload path used");
Check(ReferenceEquals(SpriteArtwork.Resolve(colors[1],chosen),sprite),"Yellow to blue ownership/display transition");
Check(ReferenceEquals(SpriteArtwork.Normal(chosen),sprite),"White normalizes before existing scale adapter");
var unknownTexture=new Texture2D(64,64,TextureFormat.RGBA32,false) {name="duplicate_name"};
SpriteArtwork.CaptureBytes(unknownTexture,Dds(9));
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
// Exercise the whole production Observe entry, with the existing simulated Unity boundary.
// Reflection only resets this process-static diagnostic between fixture cases; production
// gains no reset/lifecycle entry. Measurement excludes reflection, setup and log output.
object DeathSamples() => typeof(SentinelDeathDiagnostics).GetField("samples",
    System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic).GetValue(null);
void ResetDeathSamples()
{
    object samples = DeathSamples();
    samples.GetType().GetMethod("Clear").Invoke(samples, null);
}
int DeathSampleCount()
{
    object samples = DeathSamples();
    return (int)samples.GetType().GetProperty("Count").GetValue(samples);
}
string CaptureDeath(Action call)
{
    TextWriter prior = Console.Out;
    using var output = new StringWriter();
    try { Console.SetOut(output); call(); return output.ToString(); }
    finally { Console.SetOut(prior); }
}
string[] DeathLines(string text) => text.Split('\n', StringSplitOptions.RemoveEmptyEntries)
    .Select(line => line.TrimEnd('\r')).ToArray();
System.Globalization.CultureInfo DeathCulture(string positive, string negative)
{
    var culture = (System.Globalization.CultureInfo)System.Globalization.CultureInfo.InvariantCulture.Clone();
    culture.NumberFormat.PositiveSign = positive; culture.NumberFormat.NegativeSign = negative;
    return culture;
}
bool LegacyDeathSlot(string suffix, out int slot)
{
    if (!int.TryParse(suffix, out slot)) return false;
    int local = slot % 2048;
    if (local < 1176 || local > 1367) return false;
    int phase = (local - 1176) / 8 + 1;
    return phase == 1 || phase == 13 || phase == 24;
}
var priorDeathCulture = System.Globalization.CultureInfo.CurrentCulture;
TextWriter priorDeathOutput = Console.Out;
const string deathPrefix = "ByzantineUnits_body_archer-";
try
{
    // The old culture-sensitive parser remains the behavioral oracle, including
    // signs/whitespace/NUL/overflow and digit-like custom signs. No asset files needed.
    string[] suffixes = { "1176", "0001176", "+1176", " 1176 ", "\t1176\r\n", "-1176",
        "1176\0", "1176\0\0", "", "1176x", "1,176", "1176.0", "\u0661\u0661\u0667\u0666",
        "2147483647", "2147483648", "-2147483648", "3224", "1272", "1360", "1312", "p1176", "~1176" };
    foreach (var culture in new[] { DeathCulture("+", "-"), DeathCulture("p", "~"), DeathCulture("1", "-") })
    {
        System.Globalization.CultureInfo.CurrentCulture = culture;
        foreach (string suffix in suffixes)
        {
            ResetDeathSamples(); diagSprite.name = deathPrefix + suffix;
            bool expected = LegacyDeathSlot(suffix, out int expectedSlot);
            string[] lines = DeathLines(CaptureDeath(() => SentinelDeathDiagnostics.Observe(diagRenderer, 1177, 4, 16)));
            Check(lines.Length == (expected ? 1 : 0), "Death name parser retains legacy acceptance: " + suffix);
            if (expected) Check(lines[0].Contains("|art=" + expectedSlot + "|"), "Death parser retains exact legacy slot");
        }
    }

    System.Globalization.CultureInfo.CurrentCulture = System.Globalization.CultureInfo.InvariantCulture;
    ResetDeathSamples(); diagSprite.name = deathPrefix + "1176";
    string[] identities = DeathLines(CaptureDeath(() => {
        SentinelDeathDiagnostics.Observe(diagRenderer, 1177, 4, 16);
        SentinelDeathDiagnostics.Observe(diagRenderer, 9999, 4, 1); // native image and positive fade magnitude are not key fields
        SentinelDeathDiagnostics.Observe(diagRenderer, 1177, 4, 0);
        SentinelDeathDiagnostics.Observe(diagRenderer, 1177, 4, -16);
        SentinelDeathDiagnostics.Observe(diagRenderer, 1177, 5, 0);
        diagSprite.name = deathPrefix + "0001176"; // parsed slot, not original spelling, owns identity
        SentinelDeathDiagnostics.Observe(diagRenderer, 1177, 5, 0);
        var alias = new SpriteRenderer { sprite = diagSprite, color = diagRenderer.color, sharedMaterial = diagRenderer.sharedMaterial };
        SentinelDeathDiagnostics.Observe(alias, 1177, 5, 0); // process-wide sample identity is not per renderer
    }));
    Check(identities.Length == 3 && DeathSampleCount() == 3, "Death samples keep slot/chop/positive-fade identity across name and renderer aliases");
    Check(identities[0] == "sentinel-death-r4|native=1176|art=1176|phase=1|facing=0|bank=0|chop=4|cutoff=0.25|fade=16|alpha=0.5|rect=30x40|ppu=64|assigned=true|pixels_observed=false",
        "Death first-record bytes and meaning unchanged");
    ResetDeathSamples(); diagSprite.name = deathPrefix + "1176";
    Check(DeathLines(CaptureDeath(() => SentinelDeathDiagnostics.Observe(diagRenderer, 1177, 4, 16))).Length == 1,
        "Fixture reset permits a fresh isolated case without adding a production reset contract");

    // Compare the original ordinal string identity over culture changes too. Rare
    // negative/custom-sign formatting may allocate; only ordinary hot inputs promise zero.
    ResetDeathSamples(); diagSprite.name = deathPrefix + "3224";
    var legacyKeys = new HashSet<string>(StringComparer.Ordinal);
    foreach (var input in new[] {
        (Culture: DeathCulture("+", "-"), Chop: -4, Fade: 16),
        (Culture: DeathCulture("+", "~"), Chop: -4, Fade: 16),
        (Culture: DeathCulture("+", "-"), Chop: -4, Fade: 1),
        (Culture: DeathCulture("+", ""), Chop: -4, Fade: 16),
        (Culture: DeathCulture("+", "-"), Chop: 4, Fade: 16),
        (Culture: DeathCulture("+", "1"), Chop: -23, Fade: 0),
        (Culture: DeathCulture("+", "-"), Chop: 123, Fade: 0),
        (Culture: DeathCulture("+", "~"), Chop: int.MinValue, Fade: 0) })
    {
        System.Globalization.CultureInfo.CurrentCulture = input.Culture;
        bool expected = LegacyDeathSlot("3224", out int parsedSlot) &&
            legacyKeys.Add(parsedSlot + ":" + input.Chop + ":" + (input.Fade > 0));
        int count = DeathLines(CaptureDeath(() => SentinelDeathDiagnostics.Observe(diagRenderer, 1177, input.Chop, input.Fade))).Length;
        Check(count == (expected ? 1 : 0), "Death ordinal sample identity matches old formatting across culture transitions");
    }

    System.Globalization.CultureInfo.CurrentCulture = System.Globalization.CultureInfo.InvariantCulture;
    ResetDeathSamples(); diagSprite.name = deathPrefix + "1176";
    using (var reentrant = new DeathReentrantWriter())
    {
        reentrant.Reenter = () => SentinelDeathDiagnostics.Observe(diagRenderer, 9999, 4, 1);
        try { Console.SetOut(reentrant); SentinelDeathDiagnostics.Observe(diagRenderer, 1177, 4, 16); }
        finally { Console.SetOut(priorDeathOutput); }
        Check(DeathLines(reentrant.ToString()).Length == 1 && DeathSampleCount() == 1,
            "Sample is committed before output; same-key synchronous writer reentry remains suppressed");
    }

    // Allocation checks and separate warmed timing observations; no FPS gain is inferred.
    // Unity boundary uses managed fields; real Unity name getters/Mono remain outside this fixture.
    ResetDeathSamples(); diagSprite.name = deathPrefix + "17";
    try
    {
        Console.SetOut(TextWriter.Null);
        for (int i = 0; i < 2000; i++) SentinelDeathDiagnostics.Observe(diagRenderer, 18, 0, 0);
        long before = GC.GetAllocatedBytesForCurrentThread();
        for (int i = 0; i < 20000; i++) SentinelDeathDiagnostics.Observe(diagRenderer, 18, 0, 0);
        long walkingAllocated = GC.GetAllocatedBytesForCurrentThread() - before;
        int walkingSamples = DeathSampleCount();
        var clock = System.Diagnostics.Stopwatch.StartNew();
        for (int i = 0; i < 20000; i++) SentinelDeathDiagnostics.Observe(diagRenderer, 18, 0, 0);
        clock.Stop(); double walkingMs = clock.Elapsed.TotalMilliseconds;
        diagSprite.name = deathPrefix + "1176";
        for (int i = 0; i < 2000; i++) SentinelDeathDiagnostics.Observe(diagRenderer, 1177, 4, 16);
        Check(DeathSampleCount() == 1, "Duplicate allocation check exercises uncapped sample admission");
        before = GC.GetAllocatedBytesForCurrentThread();
        for (int i = 0; i < 20000; i++) SentinelDeathDiagnostics.Observe(diagRenderer, 1177, 4, 16);
        long duplicateAllocated = GC.GetAllocatedBytesForCurrentThread() - before;
        int duplicateSamples = DeathSampleCount();
        clock.Restart();
        for (int i = 0; i < 20000; i++) SentinelDeathDiagnostics.Observe(diagRenderer, 1177, 4, 16);
        clock.Stop();
        priorDeathOutput.WriteLine("Sentinel Observe managed-field fixture; calls=20000/path; " +
            "walkingAllocatedBytes=" + walkingAllocated + "; duplicateAllocatedBytes=" + duplicateAllocated +
            "; separateWalkingMs=" + walkingMs.ToString("R", System.Globalization.CultureInfo.InvariantCulture) +
            "; separateDuplicateMs=" + clock.Elapsed.TotalMilliseconds.ToString("R", System.Globalization.CultureInfo.InvariantCulture) +
            "; Unity/Mono/game performance unverified");
        Check(walkingAllocated == 0 && walkingSamples == 0, "Canonical walking rejection allocates zero after warmup below the sample cap");
        Check(duplicateAllocated == 0 && duplicateSamples == 1, "Canonical seen death pose allocates zero after warmup below the sample cap");
    }
    finally { Console.SetOut(priorDeathOutput); }
    Check(ReferenceEquals(diagRenderer.sprite, diagSprite) && diagRenderer.color.a == .5f && diagRenderer.sharedMaterial.cutoff == .25f,
        "Allocation changes preserve renderer output");
}
finally
{
    Console.SetOut(priorDeathOutput);
    System.Globalization.CultureInfo.CurrentCulture = priorDeathCulture;
    ResetDeathSamples();
}

// Actual StandingPreview.Apply, with its registered source/context and real DDS
// loader/header/hash source. Only the existing Unity/diagnostic boundary is simulated.
var standingSource = new Texture2D(64,64,TextureFormat.RGBA32,false) {
    name="standing_source",filterMode=FilterMode.Point,wrapMode=TextureWrapMode.Clamp };
StandingPreview.SetContext("X:/fixture/units/RuntimeFixture/body");
SpriteArtwork.CaptureBytes(standingSource,normal);
var standingBaseMaterial = new Material { name="standing_base",cutoff=.25f };
var standingRenderer = new SpriteRenderer { sharedMaterial=standingBaseMaterial,color=colors[0] };
Sprite StandingInput(string name)
{
    var frame=Sprite.Create(standingSource,new Rect(5,8,14,23),new Vector2(.43f,.78f),64,
        0,SpriteMeshType.FullRect,new Vector4(1,2,3,4));
    frame.name=name;return frame;
}
bool LegacyStandingSlot(string name,out int slot)
{
    const string prefix="hot-frame-",scaleSuffix="-icon-95pct";
    slot=0;if(!name.StartsWith(prefix,StringComparison.Ordinal))return false;
    string tail=name.Substring(prefix.Length);
    if(tail.EndsWith(scaleSuffix,StringComparison.Ordinal))tail=tail.Substring(0,tail.Length-scaleSuffix.Length);
    if(tail.EndsWith("x",StringComparison.Ordinal))tail=tail.Substring(0,tail.Length-1);
    return int.TryParse(tail,System.Globalization.NumberStyles.None,System.Globalization.CultureInfo.InvariantCulture,out slot) &&
        (slot>=0 && slot<=7 || slot>=16 && slot<=23);
}
var standingBefore=ByzantineTroopDds.DdsTexture.GetStatistics();
int standingUploadsBefore=Texture2D.Uploads;
foreach(string name in new[] { "hot-frame-0","hot-frame-7","hot-frame-16","hot-frame-23","hot-frame-8","hot-frame-1000",
    "hot-frame-0001","hot-frame-1x","hot-frame-1-icon-95pct","hot-frame-1x-icon-95pct","hot-frame-1-icon-95pctx",
    "hot-frame-1xx","hot-frame-1-icon-95pct-icon-95pct","hot-frame-x-icon-95pct","hot-frame-","hot-frame-x",
    "hot-frame-+1","hot-frame- 1","hot-frame-1 ","hot-frame-1\0","hot-frame-1\0x-icon-95pct",
    "hot-frame-2147483647","hot-frame-2147483648","hot-frame-4294967296","hot-frame-\u0661","other-frame-1" })
{
    Sprite input=StandingInput(name);standingRenderer.sprite=input;standingRenderer.sharedMaterial=standingBaseMaterial;
    bool expected=LegacyStandingSlot(name,out int slot);
    StandingPreview.Apply(standingRenderer);
    Check(!ReferenceEquals(standingRenderer.sprite,input)==expected,"Standing Apply matches legacy suffix/numeric selection: "+name);
    if(expected)
    {
        Check(standingRenderer.sprite.rect.x==(slot&7)*4 && standingRenderer.sprite.rect.width==4 && standingRenderer.sprite.rect.height==4 &&
            standingRenderer.sprite.pixelsPerUnit==input.pixelsPerUnit && standingRenderer.sprite.border.Equals(input.border),
            "Standing hit preserves facing/geometry/PPU and border");
        Sprite hit=standingRenderer.sprite;Material material=standingRenderer.sharedMaterial;
        StandingPreview.Apply(standingRenderer);
        Check(ReferenceEquals(hit,standingRenderer.sprite) && ReferenceEquals(material,standingRenderer.sharedMaterial),
            "Standing successful Sprite/material cache is unchanged");
    }
    else Check(ReferenceEquals(standingRenderer.sharedMaterial,standingBaseMaterial),"Standing miss preserves original material");
}
var standingAfter=ByzantineTroopDds.DdsTexture.GetStatistics();
Check(standingAfter.FileReads==standingBefore.FileReads+2 && standingAfter.UploadAttempts==standingBefore.UploadAttempts+2 &&
    Texture2D.Uploads==standingUploadsBefore+2,"All standing hits share exactly one colour/mask page");

// No negative cache: a source Sprite rejected earlier can become a valid hit on
// its next call after a name change. Read the current name each invocation.
Sprite renamedStanding=StandingInput("hot-frame-1000");standingRenderer.sprite=renamedStanding;
standingRenderer.sharedMaterial=standingBaseMaterial;StandingPreview.Apply(standingRenderer);
Check(ReferenceEquals(standingRenderer.sprite,renamedStanding),"Standing control reaches a genuine interval miss");
renamedStanding.name="hot-frame-0";StandingPreview.Apply(standingRenderer);
Check(!ReferenceEquals(standingRenderer.sprite,renamedStanding),"Standing miss is not retained across caller name changes");

// Allocation checks and timing are separate warmed loops; do not infer a Mono or
// game FPS gain from managed-field doubles. Run both before either allocation assertion.
Sprite normalStandingMiss=StandingInput("hot-frame-1000");
Sprite suffixedStandingMiss=StandingInput("hot-frame-1000x-icon-95pct");
standingRenderer.sprite=normalStandingMiss;standingRenderer.sharedMaterial=standingBaseMaterial;
for(int i=0;i<2000;i++)StandingPreview.Apply(standingRenderer);
long standingAllocatedBefore=GC.GetAllocatedBytesForCurrentThread();
for(int i=0;i<20000;i++)StandingPreview.Apply(standingRenderer);
long standingNormalAllocated=GC.GetAllocatedBytesForCurrentThread()-standingAllocatedBefore;
var standingClock=System.Diagnostics.Stopwatch.StartNew();
for(int i=0;i<20000;i++)StandingPreview.Apply(standingRenderer);
standingClock.Stop();double standingNormalMs=standingClock.Elapsed.TotalMilliseconds;
Check(ReferenceEquals(standingRenderer.sprite,normalStandingMiss) && ReferenceEquals(standingRenderer.sharedMaterial,standingBaseMaterial),
    "Warmed normal miss keeps original assignment");
standingRenderer.sprite=suffixedStandingMiss;
for(int i=0;i<2000;i++)StandingPreview.Apply(standingRenderer);
standingAllocatedBefore=GC.GetAllocatedBytesForCurrentThread();
for(int i=0;i<20000;i++)StandingPreview.Apply(standingRenderer);
long standingSuffixedAllocated=GC.GetAllocatedBytesForCurrentThread()-standingAllocatedBefore;
standingClock.Restart();
for(int i=0;i<20000;i++)StandingPreview.Apply(standingRenderer);
standingClock.Stop();
Console.WriteLine("Standing Apply interval-miss managed-field fixture; calls=20000/path; normalAllocatedBytes="+standingNormalAllocated+
    "; suffixedAllocatedBytes="+standingSuffixedAllocated+
    "; separateNormalMs="+standingNormalMs.ToString("R",System.Globalization.CultureInfo.InvariantCulture)+
    "; separateSuffixedMs="+standingClock.Elapsed.TotalMilliseconds.ToString("R",System.Globalization.CultureInfo.InvariantCulture)+
    "; Unity/Mono/game performance unverified");
Check(standingNormalAllocated==0,"Warmed canonical standing interval miss allocates zero");
Check(standingSuffixedAllocated==0,"Warmed alternate/scaled standing interval miss allocates zero");
Check(ReferenceEquals(standingRenderer.sprite,suffixedStandingMiss) && ReferenceEquals(standingRenderer.sharedMaterial,standingBaseMaterial),
    "Warmed suffixed miss keeps original assignment");
var standingFinal=ByzantineTroopDds.DdsTexture.GetStatistics();
Check(standingFinal.FileReads==standingAfter.FileReads && standingFinal.HashAttempts==standingAfter.HashAttempts &&
    standingFinal.UploadAttempts==standingAfter.UploadAttempts && Texture2D.Uploads==standingUploadsBefore+2,
    "Warmed standing hits and misses perform no further DDS reads/hashes/uploads");

Console.WriteLine("PASS "+checks+" production-source checks; Unity image upload/lifetime boundary simulated; no live verdict");

sealed class DeathReentrantWriter : StringWriter
{
    internal Action Reenter;
    public override void WriteLine(string value)
    {
        base.WriteLine(value);
        Action call = Reenter; Reenter = null; call?.Invoke();
    }
}
