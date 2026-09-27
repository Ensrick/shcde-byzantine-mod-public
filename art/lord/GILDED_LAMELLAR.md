# Gilded lamellar Lord candidate

`Lord_Gilded_Lamellar_Candidate.blend` is a separate, editable costume pass on
`Lord_Rough.blend`. It adds a dark purple undercoat, 90 raised gold lamellar
plates, and gold shoulder caps. The circlet, crimson mantle, sword, six actions,
and native carrier slot mapping are preserved. The original Lord blend and its
installed-package source remain intact while this candidate is reviewed.

The Lord keeps the existing 72 rendered px/m native camera, 256×256 canvas,
and ground pivot at `(128, 80)` from the bottom. The atlas still declares 64
pixels per unit for the game. At a matching walk slot and facing, the candidate
has a 117 px opaque body height versus 116 px for the stock Lord; its crown is
106 px above the pivot versus 100 px for the stock helmet. The current Hoplite's
helmet reaches about 75 px above the pivot at its in-game scale, making the
candidate's crown about 41% higher. The candidate's 64 px walk width exceeds
stock's 50 px, chiefly because of its mantle and lamellar silhouette. The
final defeat pose has only about 8 px of edge clearance, so the camera and
model are not enlarged further.

The [review sheet](review/gilded_lamellar/native_sheet.png) shows eight carrier
poses at native 1× size; [the larger sheet](review/gilded_lamellar/sheet.png)
shows the plate pattern. A local 1× stock Lord/Hoplite comparison and detailed
measurements are in ignored `out/audit/gilded_lord_vs_stock_and_hoplite_native.png`
and `out/audit/gilded_lord_size_report.json`; stock game pixels are not committed.

## Rebuild and verify

From the repository root with Blender 4.4 and Python 3.13:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 1 --factory-startup art/lord/Lord_Rough.blend --python art/lord/build_gilded_lamellar.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 1 --factory-startup art/lord/Lord_Gilded_Lamellar_Candidate.blend --python art/lord/validate_lord.py
$env:LORD_REVIEW_SUBDIR = 'gilded_lamellar'
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 1 --factory-startup art/lord/Lord_Gilded_Lamellar_Candidate.blend --python art/lord/render_review.py
py -3.13 art/lord/make_review_sheet.py
$env:LORD_ATLAS_VARIANT = 'gilded_lamellar'
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 1 --factory-startup art/lord/Lord_Gilded_Lamellar_Candidate.blend --python art/lord/render_atlas.py
py -3.13 art/lord/pack_atlas.py
py -3.13 art/lord/check_private_atlas.py
py -3.13 art/lord/make_portrait.py
```

The candidate package is
`runtime/preview/out/gilded_lamellar/units/Lord/`: 1,936 verified source
frames packed into two private atlas pages, plus a 60×60 Options portrait.
That output is ignored by Git. The existing installer reads
`runtime/preview/out/units/Lord/`. The verified candidate was promoted to that
tracked default on 2026-09-27, with the prior default preserved under ignored
`runtime/preview/out/old/lord_before_gilded_20260927/`. Game selection,
save/reload, and all Lord action groups still need live QA.

Once promoted, verify the tracked default package against the candidate's raw
source with `LORD_ATLAS_SOURCE_VARIANT=gilded_lamellar` and no
`LORD_ATLAS_VARIANT`. The default path then remains the package under test.
