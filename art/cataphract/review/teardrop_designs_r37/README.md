# R37 — current teardrop cavalry shield designs

Author accepted these seven previews with "Great" and requested the remaining Hoplite designs on this shape (2026-10-04). R38 adds those options without replacing these seven. See `../hoplite_teardrop_r38/README.md` and the combined review catalog `../../shields/teardrop_review_catalog.json`.

Author accepted R36 deeper team colors and requested the designs on the new teardrop cavalry shield. This previews all seven current R31 almond/teardrop libraries on the approved R35 carry and current R36 rider. No older rider, fist, collar or helmet is imported from the historical shield scenes.

Designs: white/gold chevrons, white/gold straight diagonal stripes, gold Chi Rho, cross with four Bs, and cross with four discs. Existing motifs and fixed paint are retained. White and gold are not team-colored. Shields retain their original material-based team eligibility and surface texture; the board's existing team tint receives R36's 0.56 linear depth multiplier after palette setup.

`designs.png` shows isolated actual 3D shield close-ups at identical camera/scale; `mounted_designs.png` shows every design on the current cavalry rider. The renderer is Cycles with production hoplite-b lighting. Isolation occurs after saving: the horse and rider remain present in each candidate scene.

`manifest.json` records original libraries, source/candidate/render hashes and exact protected rider/horse geometry, poses, equipment states and original material checks. `verified.json` independently reloads all seven saved assemblies. Shield geometry/UV/weights/material indices remain exact after loading and tinting. Only the three variant objects are replaced; their parent remains the original rigid shield carrier. This is a static design review, not complete-action or in-game acceptance. Source libraries and production recipes are untouched; no sprites exported or installed.

Reproduce headlessly from the repository root using Blender 4.4:

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/teardrop_designs_r37/render.py -Tag cat_teardrop_r37
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/teardrop_designs_r37/verify.py -Tag cat_teardrop_r37_verify
python art/cataphract/candidates/teardrop_designs_r37/compose.py
```

Pillow is required for contact-sheet assembly. Full mounted candidates reside in ignored `_work/<design>.blend`; hashes are in the manifest. The current canonical rider stays R36. These seven static design previews are accepted; new R38 options and complete-action/game acceptance remain separate.
