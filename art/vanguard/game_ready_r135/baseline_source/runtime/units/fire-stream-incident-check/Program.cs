using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ByzantineUnits;
using ByzantineFlamePrototype;
using Mono.Cecil;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;

// Managed game/native callbacks are NOT executed here. Check the actual production
// binary's draw/aim handoff, plus production geometry with explicit synthetic grid bases.
if (args.Length != 2) throw new Exception("Pass candidate or failed installed DLL and game directory.");
using var module = ModuleDefinition.ReadModule(args[0]);
int count = 0;
void Check(bool value, string label) { if (!value) throw new Exception("FAIL " + label); count++; }
var rule = module.Types.Single(t => t.FullName == "ByzantineUnits.FireStreamRule");
// Reproduce the installed cone gap using its compiled method, not a rewritten rule.
AssemblyLoadContext.Default.Resolving += (context, name) =>
{
    foreach (string dir in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed" })
    {
        string path = Path.Combine(args[1], dir, name.Name + ".dll");
        if (File.Exists(path)) return context.LoadFromAssemblyPath(Path.GetFullPath(path));
    }
    return null;
};
var rangeRuntime = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.GetFullPath(args[0]));
var rangeHits = rangeRuntime.GetType("ByzantineUnits.FireStreamRule",true).GetMethod("Hits");
double halfway = Math.PI / 8;
Check((bool)rangeHits.Invoke(null,new object[]{56*Math.Cos(halfway),56*Math.Sin(halfway),0d,0d,0d,30d,1d,0d,0d,56d,30,int.MaxValue}),
    "actual production flame covers a target halfway between facings at native acquisition range");
var reachRule = rangeRuntime.GetType("ByzantineUnits.FireStreamRule",true);
var reach = reachRule.GetMethod("InReach");
var pursuit = reachRule.GetMethod("PursuitPoint");
var canPursue = reachRule.GetMethod("CanPursue");
var nativeRange = module.Types.Single(t => t.Name == "FireSiphonerRange");
Check(nativeRange.NestedTypes.Single(t => t.Name == "RangeDelegate").Methods.Single(m => m.Name == "Invoke").ReturnType.FullName == "System.Int32",
    "actual range callback matches the native caller's full EAX return");
Check(nativeRange.Methods.Single(m => m.Name == "Acquire").Body.Instructions.Select(i=>i.Operand).OfType<MethodReference>().Any(m=>m.Name=="PursuitPoint"),
    "native target-search entry invokes ordered-target approach policy");
Check(nativeRange.Methods.Single(m=>m.Name=="OnReadyRange").Body.Instructions.Select(i=>i.Operand).OfType<MethodReference>().Any(m=>m.Name=="ExactSource"),
    "hard-coded attack-ready radius changes only for exact live Siphoners");
var se = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(args[1],"BepInEx/plugins/000shcdese/SHCDESE.dll"));
var unitLayout=se.GetType("SHCDESE.Interop.GameUnit",true);
foreach(var expected in new Dictionary<string,int>{{"r_AIState",0x2bc},{"r_AI_LastIssuedTribeCommand",0x398},{"r_AI_ContextTargetUnitId",0x39a},{"r_AI_ContextTargetUnitGlobalId",0x39c}})
    Check(System.Runtime.InteropServices.Marshal.OffsetOf(unitLayout,expected.Key).ToInt32()==expected.Value,"actual installed extender matches native pursuit field "+expected.Key);
for(int degree=0;degree<360;degree++)
foreach(double distance in new[]{8d,24d,40d,55d,56d})
{
    double heading=degree*Math.PI/180, nearest=Math.Round(degree/45d)*Math.PI/4;
    double x=distance*Math.Cos(heading),y=distance*Math.Sin(heading),dx=Math.Cos(nearest),dy=Math.Sin(nearest);
    Check((bool)rangeHits.Invoke(null,new object[]{x,y,0d,0d,0d,30d,dx,dy,0d,56d,30,int.MaxValue}),"compiled footprint covers accepted heading "+degree+" distance "+distance);
    Check(!(bool)rangeHits.Invoke(null,new object[]{x*57/distance,y*57/distance,0d,0d,0d,30d,dx,dy,0d,56d,30,int.MaxValue}),"compiled footprint rejects beyond the acquisition radius");
    if(distance==56)
    {
        object[] point={3200d,3200d,3200+x*3,3200+y*3,0,0};
        Check((bool)pursuit.Invoke(null,point) && (bool)reach.Invoke(null,new object[]{(double)(int)point[4]*8-(3200+x*3),(double)(int)point[5]*8-(3200+y*3)}),"native path destination includes tile-rounding margin inside firing reach");
    }
}
foreach(var sample in new[]{(4,7u,7u,true,false,true),(0,7u,7u,true,false,false),(5,7u,7u,true,false,false),(4,7u,8u,true,false,false),(4,7u,0u,true,false,false),(4,7u,7u,false,false,false),(4,7u,7u,true,true,false)})
    Check((bool)canPursue.Invoke(null,new object[]{sample.Item1,sample.Item2,sample.Item3,sample.Item4,sample.Item5})==sample.Item6,"compiled pursuit rejects cancelled orders, recycled/dead targets and same-player units");
foreach(var p in new[]{new object[]{0d,0d,10d,0d,0,0},new object[]{double.NaN,0d,100d,0d,0,0},new object[]{0d,0d,100000d,100000d,0,0}})
    Check(!(bool)pursuit.Invoke(null,p),"no path request for in-range/invalid/outside-map destination");
// A 3/4-range neighbour 1.4 tiles off-centre must enter the requested fan;
// previously its radius was only seven fine units (< one tile).
Check(module.Types.Single(t => t.Name == "FireAimRule").Methods.Any(m => m.Name == "ProjectedWidth"),
    "actual renderer and damage need a shared distance-dependent fan width");
var visual = module.Types.Single(t => t.FullName == "ByzantineUnits.FireSiphonerFlames");
var drawCalls = visual.Methods.Single(m => m.Name == "Draw").Body.Instructions.Select(i => i.Operand).OfType<MethodReference>().ToArray();
Check(!drawCalls.Any(m => m.DeclaringType.Name == "FireAimRule" && m.Name == "Endpoint"), "actual Draw must not converge on a moving target independently of gun direction");
Check((int)rule.Fields.Single(f => f.Name == "PulseTicks").Constant == 4 &&
      (int)rule.Fields.Single(f => f.Name == "DamagePerPulse").Constant == 834,
      "actual production pulse: 0.1 second, twelve contacts kill 10000-HP Spearman");
Check(drawCalls.Any(m => m.Name == "SocketEndpoint"), "actual Draw preserves displayed gun direction");
Check(drawCalls.Any(m => m.DeclaringType.Name == "FireAimRule" && m.Name == "ProjectedWidth"), "actual renderer uses shared fan projection");
Check(rule.Methods.Single(m => m.Name == "Hits").Body.Instructions.Select(i => i.Operand).OfType<MethodReference>().Any(m => m.Name == "Width"), "actual hit checks use shared fan radius");
Check((int)rule.Fields.Single(f => f.Name == "RangeFine").Constant == 56, "actual production range must be seven tiles");
var basisCalls = visual.Methods.Single(m => m.Name == "FineBasis").Body.Instructions.Select(i => i.Operand).OfType<MethodReference>().ToArray();
Check(basisCalls.Any(m => m.Name == "mapGameTileToTilemapCoord") && basisCalls.Any(m => m.Name == "getCellCentre"), "actual map rotation and grid basis adapter");
var combat = module.Types.Single(t => t.FullName == "ByzantineUnits.FireSiphonerCombat");
var gunAim = combat.Methods.Single(m => m.Name == "SetGunAim").Body.Instructions.Select(i => i.Operand).OfType<MethodReference>().ToArray();
Check(gunAim.Any(m => m.Name == "Facing") && gunAim.Any(m => m.Name == "Pitch"), "actual combat ray is quantized to native facing and displayed pitch bank");
foreach (string method in new[] { "OnRelease", "KeepFiring" })
    Check(combat.Methods.Single(m => m.Name == method).Body.Instructions.Select(i => i.Operand).OfType<MethodReference>().Any(m => m.Name == "SetGunAim"), "release and held combat both use fixed gun aim");
var aim = combat.Methods.Single(m => m.Name == "TryGetAim");
Check(aim.Body.Instructions.Select(i => i.Operand).OfType<FieldReference>().Any(f => f.Name == "Global") &&
      aim.Body.Instructions.Select(i => i.Operand).OfType<FieldReference>().Any(f => f.Name == "Start"), "aim snapshot validates global identity and attack token");
// Test fixed native facings through rotated grid bases, not the rejected
// continuously steered endpoint. The displayed socket fixes the direction.
for (int rotation = 0; rotation < 4; rotation++)
for (int facing = 0; facing < 8; facing++)
foreach (double slope in new[] { -.15, 0, .2 })
{
    double r = rotation * Math.PI / 2;
    FireAimRule.Facing(facing,out double dx,out double dy);
    double xx = .125 * Math.Cos(r), xy = .0625 * Math.Sin(r),
           yx = -.125 * Math.Sin(r), yy = .0625 * Math.Cos(r);
    double px=(dx*xx+dy*yx)*56,py=(dx*xy+dy*yy+slope/32)*56;
    Check(FireAimRule.SocketEndpoint(.7,.35,px,py,out double x,out double y) && Math.Abs(x*.35-y*.7)<1e-9, "grid projection cannot turn fixed displayed gun direction");
    Check(FireStreamRule.Hits(dx * 40, dy * 40, 0, 0, 0, 30, dx, dy, 0, 56, 30, int.MaxValue), "intended body in continuous ray");
    Check(!FireStreamRule.Hits(dx * 64, dy * 64, 0, 0, 0, 30, dx, dy, 0, 56, 30, int.MaxValue), "out-of-range body rejected");
}
// Eight facings and four map rotations; same lateral offset is excluded nearby
// but included farther away. Projection retains foreshortening, not fixed pixels.
for (int rotation = 0; rotation < 4; rotation++)
for (int facing = 0; facing < 8; facing++)
{
    double a = (facing * 45 + rotation * 90) * Math.PI / 180;
    double dx = Math.Cos(a), dy = Math.Sin(a);
    Check(FireStreamRule.Hits(dx * 42 - dy * 11, dy * 42 + dx * 11, 0, 0, 0, 30, dx, dy, 0, 56, 30, int.MaxValue) &&
        !FireStreamRule.Hits(dx * 10 - dy * 11, dy * 10 + dx * 11, 0, 0, 0, 30, dx, dy, 0, 56, 30, int.MaxValue), "fan widens in every facing and map rotation");
    double ax = dx * .125 * 56, ay = dy * .0625 * 56, cx = -dy * .125, cy = dx * .0625;
    double near = FireAimRule.ProjectedWidth(0, ax, ay, cx, cy), far = FireAimRule.ProjectedWidth(56, ax, ay, cx, cy);
    Check(near > 0 && far == 0, "projected visual span rounds off at the shared seven-tile range");
}
Check(FireAimRule.ProjectedWidth(40, 7, 0, 0, .0625) == FireStreamRule.Width(40)*.125 &&
    FireAimRule.ProjectedWidth(40, 0, 3.5, -.125, 0) == FireStreamRule.Width(40)*.25, "orthogonal facings retain isometric foreshortening");
Check(FireAimRule.ProjectedWidth(56, 0, 0, .1, .1) == 0 &&
    FireAimRule.ProjectedWidth(double.NaN, 7, 0, 0, .0625) == 0, "invalid visual fan fails closed");
Check(!FireAimRule.SocketEndpoint(double.NaN, 0, 7, 1, out _, out _), "invalid gun direction fails closed");
Check(!FireAimRule.SocketEndpoint(1, 0, double.PositiveInfinity, 1, out _, out _), "invalid projected reach fails closed");
Check(!FireAimRule.SocketEndpoint(0, 0, 7, 1, out _, out _), "zero gun direction fails closed");
Check(FireStreamRule.Finished(0, 0) && FireStreamRule.Finished(1, -1) &&
    FireStreamRule.Finished(-1, 16) && !FireStreamRule.Finished(10000, int.MaxValue), "cancelled zero-emission stream cannot create invalid visual profile");
var particles = new List<FlameParticle>();
var profile = new FlameProfile { BurstTicks = int.MaxValue, Speed = 40.0 / 30, Rise = 0, Spread = 0 };
FlamePlan.Sample(profile, 60, 7, 2, particles);
Check(particles.Count == 30 && particles.All(p => Math.Abs(p.X - 7 * p.Age / 30.0) < 1e-9 && Math.Abs(p.Y - 2 * p.Age / 30.0) < 1e-9), "real particle sampler follows shared projected ray and travel clock");
foreach (var t in module.Types.Where(t => t.FullName.StartsWith("ByzantineUnits.FireSiphoner") || t.Name == "FireDamageHook"))
foreach (var m in t.Methods.Where(m => m.HasBody))
    Check(!m.Body.Instructions.Select(i => i.Operand).OfType<MethodReference>().Any(c => c.Name == "playSFX" || c.Name == "OnUnitTakeMeleeDamage"), "withdrawn attack audio remains absent");
// Execute the real getter on a synthetic immutable snapshot. Constructors, event
// subscribers, native hooks, Unity/GameMap and game startup are deliberately NOT run.
AssemblyLoadContext.Default.Resolving += (context, name) =>
{
    foreach (string dir in new[] { "BepInEx/core", "BepInEx/plugins/000shcdese", "Stronghold Crusader Definitive Edition_Data/Managed" })
    {
        string path = Path.Combine(args[1], dir, name.Name + ".dll");
        if (File.Exists(path)) return context.LoadFromAssemblyPath(Path.GetFullPath(path));
    }
    return null;
};
var runtime = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.GetFullPath(args[0]));
using (var stream = runtime.GetManifestResourceStream("ByzantineUnits.FireSockets"))
using (var reader = new StreamReader(stream))
{
    string line;
    int socketsChecked = 0;
    while ((line = reader.ReadLine()) != null)
    {
        if (line.Length == 0 || line[0] == '#') continue;
        string[] f = line.Split('\t'); int slot = int.Parse(f[0]);
        int first = slot < 2856 ? 384 : slot < 3112 ? 2856 : 3112;
        int phase = (slot-first)/8;
        if (phase != 20 && phase != 21) continue;
        FireAimRule.Facing((slot-first)%8, out double dx, out double dy);
        double pitch = FireAimRule.Pitch(first == 2856 ? -1 : first == 3112 ? 1 : 0);
        double px = (dx-dy)*.0625*56, py = (-(dx+dy)*.03125+pitch/32)*56;
        double sx = double.Parse(f[4],System.Globalization.CultureInfo.InvariantCulture), sy = double.Parse(f[5],System.Globalization.CultureInfo.InvariantCulture);
        double cross = Math.Abs(px*sy-py*sx)/Math.Sqrt((px*px+py*py)*(sx*sx+sy*sy));
        Check(cross < .015 && px*sx+py*sy > 0, "actual embedded held socket direction agrees with fixed combat facing/pitch");
        Check(FireAimRule.SocketEndpoint(sx,sy,px,py,out double ax,out double ay) && Math.Abs(ax*sy-ay*sx)<1e-9,
            "all eight held gun facings and three banks preserve exact nozzle angle");
        socketsChecked++;
    }
    Check(socketsChecked == 48, "complete phase 20/21 socket coverage across eight facings and three aim banks");
}
var liveRule = runtime.GetType("ByzantineUnits.FireStreamRule",true);
var width = liveRule.GetMethod("Width",BindingFlags.Public|BindingFlags.Static);
Check((double)width.Invoke(null,new object[]{0d}) == 2 &&
      (double)width.Invoke(null,new object[]{56d}) == 0,
      "actual production fan: half-tile nozzle and a circular cap at the exact acquisition limit");
Check(FireStreamRule.Hits(42,11,0,0,0,30,1,0,0,56,30,int.MaxValue) &&
      !FireStreamRule.Hits(10,11,0,0,0,30,1,0,0,56,30,int.MaxValue),
      "distant neighbour inside fan; same lateral neighbour near nozzle outside fan");
Check(!FireStreamRule.Hits(42,24,0,0,0,30,1,0,0,56,30,int.MaxValue) &&
      !FireStreamRule.Hits(42,11,0,0,0,30,1,0,0,32,30,int.MaxValue),
      "outside fan and behind clipped obstruction remain excluded");
var type = runtime.GetType("ByzantineUnits.FireSiphonerCombat",true);
const BindingFlags flags = BindingFlags.NonPublic | BindingFlags.Public | BindingFlags.Instance;
object host = RuntimeHelpers.GetUninitializedObject(type);
var stopType = type.GetNestedType("RenderStop",BindingFlags.NonPublic);
object stopRecord = RuntimeHelpers.GetUninitializedObject(stopType);
foreach (var pair in new Dictionary<string,object>{{"Unit",7},{"Global",90},{"Start",100L},{"Dx",.4},{"Dy",.9},{"Slope",.2},{"Distance",40d}})
    stopType.GetField(pair.Key,flags).SetValue(stopRecord,pair.Value);
Array snapshot = Array.CreateInstance(stopType,1);snapshot.SetValue(stopRecord,0);
type.GetField("renderStops",flags).SetValue(host,snapshot);
var getter = type.GetMethod("TryGetAim",flags);
foreach (var identity in new[] {(7,90,100L),(8,90,100L),(7,91,100L),(7,90,101L)})
{
    object[] call={identity.Item1,identity.Item2,identity.Item3,0d,0d,0d,0d};
    bool result=(bool)getter.Invoke(host,call), exact=identity==(7,90,100L);
    Check(result==exact && (double)call[3]==(exact?.4:0) && (double)call[6]==(exact?40:0),"real immutable aim getter: ID/global/token matching and zeroed rejection");
}
type.GetField("renderStops",flags).SetValue(host,Array.CreateInstance(stopType,0));
object[] emptyCall={7,90,100L,0d,0d,0d,0d};
Check(!(bool)getter.Invoke(host,emptyCall),"real getter rejects cleared map snapshot");
Console.WriteLine($"PASS {count} production-binary handoff and production-geometry assertions; live native damage/presentation pending author.");
