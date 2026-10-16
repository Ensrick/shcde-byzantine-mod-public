// runtime/selftest/src/GhostVerdict.cs
//
// PURPOSE: The verdict of S1's editor placement-preview probe (EditorGhostProbe.cs, GitHub #2), kept free of game and
//          Unity types so tools/selftest/GuardTests compiles and tests it offline.
//
// RULES (one probed kind):
//   not armed                          SKIP (the probe never hovered it)
//   a unit created during the hover    FAIL (the hover clicked: a harness fault, never a pass)
//   the tool disarmed during the hover SKIP (e.g. UnitPlacement.Sync left the session: not the preview defect)
//   no engine tick saw the hover tile  SKIP (preDLLCallActions did not run, or refused the tile)
//   no preview sample                  SKIP (the engine drew no cursor, new fly, new unit entry or other new renderer)
//   only marker paints                 SKIP ("paint" and "pixie" samples count only on a unit body sheet, body_*: the
//                                      2026-10-15 run saw a pooled marker, file 172 image 261 'floats_new-260', painted
//                                      in every hover, stock controls included; it has no Byzantine art, so judging it
//                                      would FAIL every Byzantine kind for good)
//   stock control                      PASS when every sample shows the stock sprite of its request, else FAIL
//   Byzantine kind                     PASS when no sample shows the stock sprite of its request, else FAIL (#2:
//                                      the preview shows the donor's own frame)
//
using System;
using System.Collections.Generic;
using System.Linq;

namespace ByzantineSelfTest
{
    /// <summary>One LateUpdate look at a preview renderer: what it was last asked to paint and what it shows.</summary>
    internal sealed class GhostSample
    {
        public string Source = "";   // "cursor1", "cursor2" (GameMap.mouseCursorGO/GO2), "fly" (GameMap.flies), "chimp" (GameMap.chimps),
                                     // "pixie" (GameMap.pixies, records 8/9) or "paint" (a renderer of no entry alive before the
                                     // hover, painted during it)
        public int ObjectId = -1;    // fly or chimp object id, or the painted renderer's probe index
        public int ObjectType = -1;  // its gameObjectType (-1: none)
        public int File, Image;      // the last SetBodySprite request on that renderer
        public bool ShownIsStock;    // renderer.sprite == SpriteMapping.getBodyImage(File, Image, false)
        public string Shown = "", Stock = "";
    }

    internal static class GhostVerdict
    {
        internal static (string Status, string Detail) Judge(bool stockControl, bool armed, string armDetail, int created,
            int hoverCalls, int tileAccepted, IReadOnlyList<GhostSample> samples, int disarmedFrames = 0)
        {
            if (!armed) return ("SKIP", "not armed: " + armDetail);
            if (created > 0) return ("FAIL", $"{created} unit(s) created during the hover: the hover clicked (harness fault)");
            if (disarmedFrames > 0) return ("SKIP", $"the tool was not armed in {disarmedFrames} hover frame(s): the preview of a disarmed session says nothing about #2");
            if (hoverCalls == 0) return ("SKIP", "no engine tick ran EditorDirector.preDLLCallActions during the hover");
            if (tileAccepted == 0) return ("SKIP", $"the hover tile was refused in all {hoverCalls} ticks (mouseOverX -1)");
            if (samples == null || samples.Count == 0)
                return ("SKIP", $"the engine drew no placement preview (no cursor paint, no new fly, display entry or other renderer) in {hoverCalls} hover ticks");
            var judged = samples.Where(Judged).ToList();
            string where = Describe(samples);
            int markers = samples.Count - judged.Count;
            if (judged.Count == 0)
                return ("SKIP", $"the engine drew no unit body preview: all {samples.Count} samples are marker paints, not judged ({where})");
            string note = markers > 0 ? $"; {markers} marker paint sample(s) not judged" : "";
            int stock = judged.Count(s => s.ShownIsStock);
            if (stockControl)
                return stock == judged.Count
                    ? ("PASS", $"stock preview unchanged in all {judged.Count} samples ({where}{note})")
                    : ("FAIL", $"a stock preview showed other art in {judged.Count - stock} of {judged.Count} samples ({where}{note})");
            return stock == 0
                ? ("PASS", $"the preview showed non-stock art in all {judged.Count} samples ({where}{note})")
                : ("FAIL", $"the preview showed the stock (donor) sprite in {stock} of {judged.Count} samples ({where}{note})");
        }

        /// <summary>Whether a sample is judged: every cursor, fly and unit entry; a "paint" or "pixie" only on a unit body sheet.</summary>
        internal static bool Judged(GhostSample s) =>
            (s.Source != "paint" && s.Source != "pixie") || (s.Stock ?? "").StartsWith("body_", StringComparison.Ordinal);

        /// <summary>Each distinct preview renderer: source, fly id/type, request and the last sprite shown.</summary>
        internal static string Describe(IReadOnlyList<GhostSample> samples) =>
            string.Join("; ", samples
                .GroupBy(s => s.Source + "#" + s.ObjectId)
                .Select(g =>
                {
                    var last = g.Last();
                    string id = last.ObjectId < 0 ? last.Source : last.ObjectType < 0 ? $"{last.Source} {last.ObjectId}" : $"{last.Source} {last.ObjectId} type {last.ObjectType}";
                    return $"{id}: file {last.File} image {last.Image}, {g.Count(s => s.ShownIsStock)}/{g.Count()} stock, shown '{last.Shown}' (stock '{last.Stock}')";
                }));
    }
}
