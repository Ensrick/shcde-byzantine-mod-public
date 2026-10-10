# R89 multiple-angle inspection

User2026-10-10 sees something odd in the R88 scale armor preview and requests multiple angles. Eight fresh native rider closeups of the exact saved R88 scene: front/rear, both sides and all four diagonals. Source hash verified before and after; no geometry/material/pose change and no saved native replacement. Original equipped spear/shield and inherited static cape are visible. Same hoplite-b lighting; no raster edits beyond sheet backgrounds/labels.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/scale_angles_r89/render.py -Tag cat_r89_angles -TimeoutSec 600
py -3 art/cataphract/review/scale_angles_r89/compose.py
```

Inspection only. No inferred defect correction or author approval, no sprites or game writes. Existing R87/R88 review states remain open; these views help identify the next bounded correction.
