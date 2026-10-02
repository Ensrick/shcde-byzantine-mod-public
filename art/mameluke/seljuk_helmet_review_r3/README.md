# Seljuk eagle helmet — source review R3, 2026-10-02

The author's new `Downloads/seljuk-helmet-eagle.zip` is present. This review
shows that helmet alone, with no changes to a rider, production scene or game.

Source: [seljuk-helmet-eagle](https://www.cgtrader.com/free-3d-models/military/armor/seljuk-helmet-eagle)
by **bilaleraslan**. The downloaded archive comes from CGTrader's file store,
file 2324243. The primary model page lists **Royalty Free License (no AI)**,
verified 2026-10-02. The creator also publishes the model on
[Sketchfab](https://sketchfab.com/3d-models/seljuk-helmet-eagle-fefbd18a70da49d0bb020350d8084f0b)
under CC Attribution; the present download is recorded under its CGTrader source.
Raw meshes/textures remain git-ignored.

## Preview and check coverage

`seljuk_helmet_four_views.jpg` shows front, three-quarter, true side and rear.
The four PNGs retain 560×560 resolution and transparency. All are actual
headless Blender 4.4 Cycles renders, 12 samples, using the Hoplite sprite lights.

The FBX contains one `helmet` mesh, 138,451 vertices and 138,236 faces, with
the crown, nose guard and mail. Supplied base-color, roughness and normal PNGs
are connected explicitly to `all-baked-mat`. The archive has no metalness map;
the review uses the sprite steel shader coefficient, metallic 0.9. Its AO map
is retained in private source storage without multiplying it into the albedo.
No mesh, UV or source texture edits are made. Import/display object animations
are frozen for static framing only. The original ZIP hash is checked before
and after rendering; the manifest reports zero missing images.

The four views have been visually inspected. Author review is pending.
Head/eye clearance, final size, mail skinning and animation behavior are not
tested yet: this is an equipment selection preview, not a fitted unit.

```powershell
python art/mameluke/seljuk_helmet_review_r3/prepare_sources.py
pwsh -NoProfile -File art/shared_gear/run_blender.ps1 -Script art/mameluke/seljuk_helmet_review_r3/preview_helmet.py -Tag mameluke_seljuk_helmet_r3
python art/mameluke/seljuk_helmet_review_r3/compose_review.py
```

Requires Blender 4.4, the existing R1 rendering helpers and Pillow. The original
Downloads ZIP remains untouched. No desktop or game launch is used.
