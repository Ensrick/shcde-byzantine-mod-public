# Enlarged Kite Shields R20

State: **PROPOSED**, static size correction only; author review pending.
No game files or installed unit configuration changed. The original R18 preview
remains available as a before reference; the new service has a separate scene,
cache and port. Open its URL with `?review=R20` for the correct round label.

Both the kite and clean triangular kite grow **15% uniformly** around the
fixed palm's projected board anchor. No additional outward translation was
needed. The kite changes from 0.5203 x 1.0800 m to 0.5983 x 1.2420 m; the
triangular kite from 0.4969 x 1.0200 m to 0.5715 x 1.1730 m. These are dimensions
along the boards' own width/height axes, not world-space bounding boxes.

The existing fixed palm handles, forearm strap guides and arm pose stay exact.
Only the dependent strap/return endpoints are reseated on the enlarged boards.
The original boards and straps remain hidden checkpoints, never overwritten.
Triangle topology, UVs, paint assignments and the triangular shield's clean
undecorated edge remain intact. Heater, rider, horse, cloak/mantle, lance and
pennant, coat recipes, materials and all other cosmetic options stay unchanged.

Fresh reopening preserves all **119 source meshes, 140 object bases/parents,
three rigs, 191 material output networks and 47 packed images**. Each shield
covers all 134 actual hand vertices. There are zero board crossings with the
27 equipped/protected meshes plus the actual hand region, including the helmet,
clasp, cape/mantle, horse/tack, lance and pennant. The enlarged boards' maximum
uniform-scale residuals are below 0.0003 mm. Fixed handle/arm-guide differences
are zero; source/candidate UV coordinates match exactly.

Three real current-look renders (Templar, Team on White, Bay, gold, fittings on)
are cached across eight angles and nine native palette entries: 216 PNGs, from
72 raw Cycles renders. Other appearances still render on demand. All 24 paired
alpha/framing/tint checks pass. The protected heater silhouettes are identical
in all 72 colour/view comparisons; RGB values differ by at most one 8-bit code
value, so **pixel identity is not claimed**. Shader/geometry preservation is
checked independently. No new paint, normal maps or image-generator output.

Six inspected comparison PNGs are delivered to Downloads: before/after, three
shields, both eight-angle sheets, red/blue and a 128-pixel reduced proof. The
reduced proof is not a frozen mounted-game sprite size. Isolated headless UI QA
passes all three shield switches, nine swatches, enlargement, refresh retention
and desktop/mobile layout. It does not inspect or control the author's browser.

## Reproduce

Private inputs and output roots are supplied as arguments. Keep a new folder for
each trial. Uses the unchanged R18 rendering service/worker and inherited atlas
lights, Cycles CUDA, Standard/None/0, 32 samples and native RGB tint.

```text
blender -b -t 2 --python-exit-code 1 --python build.py -- R18_SOURCE_BLEND NEW_TRIAL
blender -b -t 2 --python-exit-code 1 --python verify.py -- R18_SOURCE_BLEND CANDIDATE_BLEND NEW_REPORT
python serve.py --scene CANDIDATE_BLEND --work PRIVATE_QUEUE --public PUBLIC_PNGS --palette NATIVE_PALETTE_JSON --blender BLENDER_EXE --port FREE_LOOPBACK_PORT
python review.py --before-url OLD_URL --after-url NEW_URL --before-public OLD_PNGS --after-public NEW_PNGS --out NEW_REVIEW_FOLDER --font FONT_FILE --downloads DOWNLOADS_FOLDER
python qa.py --url NEW_URL --out NEW_QA_FOLDER
python record.py --scratch SCRATCH_ROOT --downloads DOWNLOADS_FOLDER --palette NATIVE_PALETTE_JSON
```

## Diagnostic Lesson

The first seating check used a 3-micrometre bound and rejected a 7.6-micrometre
residual at a return-ring centroid after a bone-parent local/world round trip.
The geometry was not moved to chase that rounding difference. The saved-file
seat check uses a declared **25-micrometre** tolerance and rejects a deliberate
1 mm offset fixture. Its diagnostic output is retained privately. This is a
local precision calibration, not a universal attachment or collision guarantee.
The coverage check also rejects a displaced hand and uniform-scale checks reject
an anisotropic fixture. Full mounted actions and the inherited mount/saddle and
upper-mail/tunic contacts remain outside this static correction.

Prior source rights remain restrictive: purchased rider redistribution is not
resolved, the Kenchoo horse is CC BY-NC-SA despite its legacy CC0 object name,
and Naminoff tack is CC BY. Candidate and review binaries stay private; only
recipes, small metadata and check receipts are committed.
