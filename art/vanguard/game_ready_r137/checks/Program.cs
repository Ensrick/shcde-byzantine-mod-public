using ByzantineUnits;
int checks = 0;
void Require(bool pass, string why) { if (!pass) throw new Exception(why); checks++; }
var paints = new VanguardShieldState();
var shapes = new VanguardShapeState();
int id = 1;
for (int player = 1; player <= 8; player++)
{
    var paintBag = new HashSet<int>();
    var shapeBag = new HashSet<int>();
    for (int n = 0; n < 180; n++, id++)
    {
        var paint = paints.Assign(id, player);
        var shape = shapes.Assign(id, player);
        Require(paintBag.Add((int)paint), "paint cannot repeat within nine draws");
        Require(shapeBag.Add((int)shape), "shape cannot repeat within two draws");
        Require(paints.Assign(id, player) == paint && shapes.Assign(id, player) == shape,
            "duplicate exact identity must not consume either bag");
        Require((int)shape*9+(int)paint >= 0 && (int)shape*9+(int)paint < 18,
            "runtime appearance index must remain in18-bank bounds");
        if (n % 9 == 8) { Require(paintBag.Count == 9, "all nine paints used"); paintBag.Clear(); }
        if (n % 2 == 1) { Require(shapeBag.Count == 2, "both shapes used"); shapeBag.Clear(); }
    }
}
for (int n = 0; n < 3; n++, id++) { paints.Assign(id, 1); shapes.Assign(id, 1); }
var savedPaint = paints.Save(); var savedShape = shapes.Save();
var nextPaint = new VanguardShieldState(); nextPaint.Load(savedPaint);
var nextShape = new VanguardShapeState(); nextShape.Load(savedShape);
Require(savedPaint.SequenceEqual(nextPaint.Save()), "paint save remains byte compatible");
Require(savedShape.SequenceEqual(nextShape.Save()), "shape identities and remaining bag persist");
Require(shapes.Assign(id, 1) == nextShape.Assign(id, 1), "remaining shape draw persists");
for (int n = 0; n < 6; n++, id++)
    Require(paints.Assign(id, 1) == nextPaint.Assign(id, 1), "remaining paint draws persist");
foreach (var bad in new[] { savedShape.Take(10).ToArray(), savedShape.Concat(new byte[]{0}).ToArray(), savedPaint })
{
    byte[] before = nextShape.Save();
    try { nextShape.Load(bad); throw new Exception("corrupt/wrong-axis save accepted"); }
    catch (InvalidDataException) { Require(before.SequenceEqual(nextShape.Save()), "invalid load must retain previous state"); }
}
Require(nextShape.GetOrDefault(0) == VanguardShieldShape.Kite, "ghost/unknown IDs use native shape");
Require(nextShape.GetOrDefault(99999) == VanguardShieldShape.Kite, "unassigned old-save ID uses native shape");
Require(nextShape.Remove(1) && !nextShape.Has(1), "deleted exact identity removed");
nextShape.Clear(); Require(nextShape.Count == 0, "new game clears shape state");
Require(nextPaint.Has(1), "shape deletion/reset cannot erase paint state");
Console.WriteLine($"PASS {checks} production independent shape/paint pool and save cases; no native hooks/game activated");
