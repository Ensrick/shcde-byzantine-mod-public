# Hoplite ladder-climb art candidate (offline review)

This is a **12-phase × 8-facing review candidate**, not a game-ready animation or an installed mod. It reuses `Shared_Ladder_Climb` from `art/shared_motions/data/ladder.json` for the complete body motion; it does not hand-pose the Hoplite's joints. The source outfit and approved B3 files are opened read-only. The full-size oval shield rides on `spine_03`; the spear is absent throughout the climb. Nothing here changes ordinary Pikemen.

Review [the native-size 8×12 sheet](review_native_8x12.png) first. [The front/back sheet](review_front_back_3x.png) uses 3× nearest-neighbor enlargement only to inspect the shield mount. Its source pixels are unchanged.

The shield was raised after the first review. Its socket is now 0.33 m behind the character center and 1.52 m high. Its long axis stays within 4° of vertical. Across all 12 motion phases, the body and ladder intersection tests report zero shield triangles crossing either. The eight facings rotate the same complete model, so these 12 geometric tests apply to every facing; all 96 rendered frames are present and fit the native-scale review sheet. The spear is hidden in all phases.

The original full-size shield is about 1.10 m tall. With its top near the helmet/shoulders, the bottom reaches around the knee. It cannot span only shoulder blades to upper thighs without changing its size, which would cause a visible size pop from the other actions. The review keeps its full size.

From the repository root, regenerate with headless Blender 4.4 and Python 3 with Pillow:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_hoplite.blend --python art/hoplite/actions/b4_ladder_climb.py
py -3 art/hoplite/actions/b4_ladder_climb/make_sheet.py
```

The Blender builder writes `validation.json`, `frames.json`, and the individual PNGs under `_work/ladder/`. Pass `-- --quick` for geometry validation without rendering. It exits unsuccessfully if the shield intersects the body or ladder, becomes too tilted or inward facing, or if the spear reappears. `make_sheet.py` checks all 96 PNGs and their native-size bounds.

These are Blender Workbench previews with the outfit's existing textures, not a final lit atlas. The on-screen ladder is hidden because the game supplies it. The runtime path remains a static design in `runtime/preview/HOPLITE_LADDER_ROUTE.md`: a later exact-tagged hook must grant only the Hoplite the ladder route and select a private atlas for state 104. Ordinary Pikemen have no ladder animation slots, and their 888–983 slots are used by arrow death. Hook ABI, ascent/descent, top arrival, ladder destruction, and renderer binding need in-game proof before claiming this action works in play.
