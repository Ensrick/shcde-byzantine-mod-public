using System;
using System.IO;
using System.Linq;

namespace HospitallerTest
{
    public enum Outfit { Hospitaller, Templar }

    internal static class AppearancePolicy
    {
        internal static bool ShowOptions(bool options, bool playerPage, bool networked) => options && playerPage && !networked;
        internal static Outfit Resolve(Outfit requested, bool templarReady) =>
            requested == Outfit.Templar && templarReady ? Outfit.Templar : Outfit.Hospitaller;
        internal static bool NativeBlack(float r, float g, float b) =>
            Math.Abs(r-.435f)<.002f && Math.Abs(g-.435f)<.002f && Math.Abs(b-.435f)<.002f;

        internal static void RequireCompatible(Manifest baseline, Manifest variant)
        {
            if (variant.clips.Length != baseline.clips.Length) throw new InvalidDataException("Incomplete outfit bank");
            foreach (Clip old in baseline.clips)
            {
                Clip next = variant.clips.SingleOrDefault(c => c.key == old.key);
                if (next == null || old.count != next.count || old.seconds != next.seconds || old.loop != next.loop ||
                    old.cells.Length != next.cells.Length) throw new InvalidDataException("Outfit changes action " + old.key);
                for (int i=0; i<old.cells.Length; i++)
                {
                    Cell a=old.cells[i], b=next.cells[i];
                    if (a.w!=b.w || a.h!=b.h || a.pivotX!=b.pivotX || a.pivotY!=b.pivotY)
                        throw new InvalidDataException("Outfit changes framing " + old.key);
                }
            }
        }
    }
}
