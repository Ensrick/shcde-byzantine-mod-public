// tools/selftest/GuardTests/GhostVerdictTests.cs
//
// PURPOSE: Offline proof of the placement-preview probe's verdict (runtime/selftest/src/GhostVerdict.cs, compiled here
//          from the same file; GitHub #2). Called from Program.Main.
//
using System;
using System.Collections.Generic;

namespace ByzantineSelfTest.GuardTests
{
    internal static class GhostVerdictTests
    {
        private static int _passed, _failed;

        internal static (int Passed, int Failed) Run()
        {
            Gates();
            Byzantine();
            Stock();
            Console.WriteLine($"GhostVerdictTests: {_passed} PASS, {_failed} FAIL");
            return (_passed, _failed);
        }

        private static void T(string name, bool ok, string detail = "")
        {
            if (ok) _passed++; else _failed++;
            Console.WriteLine($"{(ok ? "PASS" : "FAIL")} GHOST {name}{(detail.Length > 0 ? ": " + detail : "")}");
        }

        private static GhostSample Fly(bool stock, int id = 9001, string shown = null) => new GhostSample
        {
            Source = "fly", ObjectId = id, ObjectType = 5, File = 41, Image = 1, ShownIsStock = stock,
            Shown = shown ?? (stock ? "body_skirmisher_0" : "ByzantineUnits_body_skirmisher-3712"), Stock = "body_skirmisher_0",
        };

        private static GhostSample Cursor(bool stock) => new GhostSample
        {
            Source = "cursor1", File = 41, Image = 1, ShownIsStock = stock, Shown = stock ? "body_skirmisher_0" : "ByzantineUnits_x", Stock = "body_skirmisher_0",
        };

        private static List<GhostSample> Many(Func<int, GhostSample> f, int n)
        {
            var list = new List<GhostSample>();
            for (int i = 0; i < n; i++) list.Add(f(i));
            return list;
        }

        private static void Gates()
        {
            var some = Many(_ => Fly(false), 8);
            T("not armed is SKIP, with the arm detail", GhostVerdict.Judge(false, false, "tile refused", 0, 5, 5, some) is var a && a.Status == "SKIP" && a.Detail.Contains("tile refused"));
            T("a unit created during the hover is FAIL even with good samples", GhostVerdict.Judge(false, true, "", 1, 5, 5, some).Status == "FAIL");
            T("a unit created during a stock control's hover is FAIL", GhostVerdict.Judge(true, true, "", 2, 5, 5, Many(_ => Fly(true), 8)).Status == "FAIL");
            T("disarmed during the hover is SKIP, not a #2 FAIL", GhostVerdict.Judge(false, true, "", 0, 9, 9, Many(_ => Fly(true), 8), disarmedFrames: 3) is var x && x.Status == "SKIP" && x.Detail.Contains("3 hover frame"));
            T("a unit created outranks a disarm (FAIL)", GhostVerdict.Judge(false, true, "", 1, 9, 9, some, disarmedFrames: 3).Status == "FAIL");
            T("no hover tick is SKIP", GhostVerdict.Judge(false, true, "", 0, 0, 0, some).Status == "SKIP");
            T("hover tile refused in every tick is SKIP", GhostVerdict.Judge(false, true, "", 0, 7, 0, some) is var r && r.Status == "SKIP" && r.Detail.Contains("7"));
            T("no preview sample is SKIP, never PASS", GhostVerdict.Judge(false, true, "", 0, 7, 7, new List<GhostSample>()).Status == "SKIP");
            T("null samples is SKIP", GhostVerdict.Judge(false, true, "", 0, 7, 7, null).Status == "SKIP");
            T("no preview sample for a stock control is SKIP too", GhostVerdict.Judge(true, true, "", 0, 7, 7, new List<GhostSample>()).Status == "SKIP");
        }

        private static void Byzantine()
        {
            T("Byzantine kind, every sample custom art: PASS", GhostVerdict.Judge(false, true, "", 0, 9, 9, Many(_ => Fly(false), 8)).Status == "PASS");
            var donor = GhostVerdict.Judge(false, true, "", 0, 9, 9, Many(_ => Fly(true), 8));
            T("Byzantine kind, every sample the donor's stock sprite: FAIL (#2)", donor.Status == "FAIL" && donor.Detail.Contains("8 of 8"), donor.Detail);
            T("the FAIL names the fly, its type, file and image", donor.Detail.Contains("fly 9001 type 5") && donor.Detail.Contains("file 41 image 1"), donor.Detail);
            var flicker = GhostVerdict.Judge(false, true, "", 0, 9, 9, Many(i => Fly(i % 4 == 0), 8));
            T("Byzantine kind, stock in some samples (flicker): FAIL", flicker.Status == "FAIL" && flicker.Detail.Contains("2 of 8"), flicker.Detail);
            var mixed = new List<GhostSample> { Cursor(false), Cursor(false), Fly(true) };
            T("custom cursor but a stock preview fly: FAIL", GhostVerdict.Judge(false, true, "", 0, 9, 9, mixed).Status == "FAIL");
            var two = new List<GhostSample> { Fly(false, 1), Fly(false, 2), Fly(false, 1) };
            var d = GhostVerdict.Describe(two);
            T("Describe lists each preview renderer once", d.Split(';').Length == 2 && d.Contains("fly 1 ") && d.Contains("fly 2 "), d);
            var paint = new GhostSample { Source = "paint", ObjectId = 3, File = 41, Image = 1, ShownIsStock = true, Shown = "body_skirmisher_0", Stock = "body_skirmisher_0" };
            var painted = GhostVerdict.Judge(false, true, "", 0, 9, 9, new List<GhostSample> { paint, paint });
            T("a stock frame on an unowned painted renderer: FAIL naming it without a type", painted.Status == "FAIL" && painted.Detail.Contains("paint 3: file 41") && !painted.Detail.Contains("type -1"), painted.Detail);
            // 2026-10-15 run-20261015-193200: the pooled marker floats_new-260 is painted in every hover, stock controls included.
            var marker = new GhostSample { Source = "paint", ObjectId = 1, File = 172, Image = 261, ShownIsStock = true, Shown = "floats_new-260", Stock = "floats_new-260" };
            var body = new GhostSample { Source = "paint", ObjectId = 2, File = 212, Image = 1, ShownIsStock = false, Shown = "ByzantineUnits_body_vanguard-0", Stock = "body_skirmisher-0" };
            var fixedPreview = GhostVerdict.Judge(false, true, "", 0, 4, 4, new List<GhostSample> { marker, marker, body });
            T("Byzantine body paint custom beside a stock marker paint: PASS, marker not judged", fixedPreview.Status == "PASS" && fixedPreview.Detail.Contains("all 1 samples") && fixedPreview.Detail.Contains("2 marker"), fixedPreview.Detail);
            var donorBody = GhostVerdict.Judge(false, true, "", 0, 4, 4, new List<GhostSample> { marker, new GhostSample { Source = "paint", ObjectId = 2, File = 212, Image = 1, ShownIsStock = true, Shown = "body_skirmisher-0", Stock = "body_skirmisher-0" } });
            T("Byzantine body paint showing the donor: FAIL counting the body sample only", donorBody.Status == "FAIL" && donorBody.Detail.Contains("1 of 1"), donorBody.Detail);
            T("marker paints only: SKIP, never PASS", GhostVerdict.Judge(false, true, "", 0, 4, 4, new List<GhostSample> { marker, marker }).Status == "SKIP");
            var pixieMarker = new GhostSample { Source = "pixie", ObjectId = 7, File = 172, Image = 261, ShownIsStock = true, Shown = "floats_new-260", Stock = "floats_new-260" };
            var pixieDonor = new GhostSample { Source = "pixie", ObjectId = 8, File = 212, Image = 1, ShownIsStock = true, Shown = "body_skirmisher-0", Stock = "body_skirmisher-0" };
            var px = GhostVerdict.Judge(false, true, "", 0, 4, 4, new List<GhostSample> { pixieMarker, pixieDonor });
            T("a pixie on the donor body sheet: FAIL naming the pixie; a marker pixie is not judged", px.Status == "FAIL" && px.Detail.Contains("pixie 8: file 212") && px.Detail.Contains("1 of 1"), px.Detail);
        }

        private static void Stock()
        {
            T("stock control, every sample stock: PASS", GhostVerdict.Judge(true, true, "", 0, 9, 9, Many(_ => Fly(true), 8)).Status == "PASS");
            var changed = GhostVerdict.Judge(true, true, "", 0, 9, 9, Many(i => Fly(i == 3), 8));
            T("stock control showing other art: FAIL", changed.Status == "FAIL" && changed.Detail.Contains("7 of 8"), changed.Detail);
        }
    }
}
