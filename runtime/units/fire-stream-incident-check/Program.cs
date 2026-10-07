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
var visual = module.Types.Single(t => t.FullName == "ByzantineUnits.FireSiphonerFlames");
var drawCalls = visual.Methods.Single(m => m.Name == "Draw").Body.Instructions.Select(i => i.Operand).OfType<MethodReference>().ToArray();
Check(drawCalls.Any(m => m.Name == "TryGetAim") && drawCalls.Any(m => m.DeclaringType.Name == "FireAimRule"), "actual Draw must receive combat aim and assign projected endpoint");
Check((int)rule.Fields.Single(f => f.Name == "RangeFine").Constant == 56, "actual production range must be seven tiles");
var basisCalls = visual.Methods.Single(m => m.Name == "FineBasis").Body.Instructions.Select(i => i.Operand).OfType<MethodReference>().ToArray();
Check(basisCalls.Any(m => m.Name == "mapGameTileToTilemapCoord") && basisCalls.Any(m => m.Name == "getCellCentre"), "actual map rotation and grid basis adapter");
var combat = module.Types.Single(t => t.FullName == "ByzantineUnits.FireSiphonerCombat");
var aim = combat.Methods.Single(m => m.Name == "TryGetAim");
Check(aim.Body.Instructions.Select(i => i.Operand).OfType<FieldReference>().Any(f => f.Name == "Global") &&
      aim.Body.Instructions.Select(i => i.Operand).OfType<FieldReference>().Any(f => f.Name == "Start"), "aim snapshot validates global identity and attack token");
// Non-cardinal world aim: 22.5 degrees between two baked facings. Projection is
// deliberately anisotropic; normalizing the projected vector destroys its length.
for (int rotation = 0; rotation < 4; rotation++)
for (int degrees = 0; degrees < 360; degrees += 5)
foreach (double slope in new[] { -.15, 0, .2 })
foreach (double targetDistance in new[] { 24d, 40, 56 })
{
    double a = degrees * Math.PI / 180, r = rotation * Math.PI / 2;
    double dx = Math.Cos(a), dy = Math.Sin(a);
    double xx = .125 * Math.Cos(r), xy = .0625 * Math.Sin(r),
           yx = -.125 * Math.Sin(r), yy = .0625 * Math.Cos(r);
    Check(FireAimRule.Endpoint(dx, dy, slope, 56, targetDistance, xx, xy, yx, yy, .2, -.1, out double x, out double y), "valid arbitrary projected aim");
    double expectedX = ((dx * xx + dy * yx) * targetDistance - .2) * 56 / targetDistance;
    double expectedY = ((dx * xy + dy * yy + slope / 32) * targetDistance + .1) * 56 / targetDistance;
    Check(Math.Abs(x - expectedX) < 1e-9 && Math.Abs(y - expectedY) < 1e-9, "endpoint contains nozzle offset, exact direction, elevation and full range");
    Check(FireStreamRule.Hits(dx * 40, dy * 40, 0, 0, 0, 30, dx, dy, 0, 56, 30, int.MaxValue), "intended body in continuous ray");
    Check(!FireStreamRule.Hits(dx * 64, dy * 64, 0, 0, 0, 30, dx, dy, 0, 56, 30, int.MaxValue), "out-of-range body rejected");
}
Check(!FireAimRule.Endpoint(double.NaN, 0, 0, 56, 56, .1, 0, 0, .1, 0, 0, out _, out _), "invalid direction fails closed");
Check(!FireAimRule.Endpoint(1, 0, 0, -1, 56, .1, 0, 0, .1, 0, 0, out _, out _), "invalid range fails closed");
Check(!FireAimRule.Endpoint(1, 0, 0, 56, 64, .1, 0, 0, .1, 0, 0, out _, out _), "out-of-range target fails closed");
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
