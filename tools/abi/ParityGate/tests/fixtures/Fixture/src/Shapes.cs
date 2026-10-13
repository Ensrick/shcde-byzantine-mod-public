using System;

namespace ParityFixture
{
    public class Renderer
    {
        public int Color { get; set; }
        public string Sprite { get; set; }
        public object Material { get; set; }
    }

    public sealed class SpriteRenderer : Renderer
    {
    }

    public static class Art
    {
        public static int Calls;
        public static string Resolve(int color, string sprite) => sprite + "#" + color;
        public static void Apply(SpriteRenderer r) { r.Color++; }
        public static string Next() { Calls++; return "n" + Calls; }
        public static SpriteRenderer Make() { Calls++; return new SpriteRenderer(); }
    }

    public struct Unit
    {
        public ushort X;
        public ushort Y;
    }

    // The natural C# of what the repository's IL patches did (A6 self-test). The a6-pregraft variant holds
    // the code before the patch; tests/fixtures/Mutator applies the same IL edits as
    // runtime/team-heraldry/tools/Graft.cs and the quiet recipe's "remove-call", and the gate must find
    // the patched build equal to this one under A6. The a6-natural-wrong variant holds three folds that
    // are NOT equal (order of effects changed, an effect dropped, a value computed twice).
    public sealed unsafe class Shapes
    {
        public delegate void SoundAtDelegate(IntPtr p, int x, int y, int id);

        SoundAtDelegate soundAt = (p, x, y, id) => { };
        public int Sounded;

        // Graft.cs sprite site, value a plain local: r.sprite = Resolve(r.color, s).
        public static void Paint(SpriteRenderer r, string s)
        {
            r.Sprite = Art.Resolve(r.Color, s);
        }

        // Graft.cs sprite site, value with an effect: the fold keeps the value in a local first.
        public static void PaintNext(SpriteRenderer r)
        {
            var s = Art.Next();
            r.Sprite = Art.Resolve(r.Color, s);
        }

        // Graft.cs standing site: r.sharedMaterial = m; StandingPreview.Apply(r).
        public static void Dress(SpriteRenderer r, object m)
        {
            r.Material = m;
            Art.Apply(r);
        }

        // Quiet recipe "remove-call": the SoundAt call is gone.
        public void Drive(Unit* u, bool c)
        {
            if (c)
            {
                Sounded = 1;
            }
        }

        // Same, but one argument of the removed call had an effect, which the patch kept.
        public void DriveEffect(Unit* u, bool c)
        {
            if (c)
            {
                Sounded = 2;
                _ = Art.Next().Length;
            }
        }

        // Graft.cs sprite site on a renderer that is computed once.
        public static void PaintMade(string s)
        {
            var r = Art.Make();
            r.Sprite = Art.Resolve(r.Color, s);
        }
    }
}
