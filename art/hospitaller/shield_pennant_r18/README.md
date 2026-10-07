# Shield, Pennant And Mounted Options R18

State: **PROPOSED**, static mounted appearance only. R17's shown proportions are
3D-APPROVED, not the inherited mount/saddle contacts or any mounted animation.
No game files, editor buttons, unit stats or installed configuration changed.

## Candidate

Build from the exact R17 trial E SHA in DESIGN.md. All original 102 meshes,
123 object bases/parents, three rigs, 131 material networks and 43 packed images
remain available. Protected evaluated horse, rider, cape, mantle and lance
surfaces are unchanged. The derivative boards/straps and pennant are separate
objects; their sources stay hidden as rollback checkpoints. Original materials
have fake users so switching coats cannot silently discard the source shader.

The heater board is 110% of its R17 size, moved 55 mm toward the wrist and tipped
10 degrees inward at the top. A 20 mm outward clearance is necessary in the
unchanged pose. Narrower kite boards use a 120 mm wristward mount correction
and their own board-return straps; no fingers, bones or pose were edited.
All 134 actual left-hand vertices project inside each board. Board intersections
with the equipped body, cape, mantle, lance and sampled mount meshes are tested
independently. These checks do not certify complete grip enclosure or anatomy.

The triangular kite loses 1,414 vertices of disconnected edge/stud metalwork
on a Crusader-only copy. The 360-vertex board is retained; donor handles are
replaced by the fixed-palm grip and forearm enarme. A separate 652-vertex clean
checkpoint preserves its donor handles. Byzantine shield sources are untouched.

The swallowtail fly is 25% longer with the hoist unchanged. Its Emblem UV uses
equal 0.20 m units on orthogonal physical axes, separately from normalized
fabric/quartering UVs. Cross artwork is not stretched with the longer fly.

## Review Options

Three crosses times three patterns times three shields times two metal finishes
times fittings on/off times six horse coats gives **648 static looks**. Nine
distinct native palette entries and eight fixed views give 46,656 possible
team/view images. The duplicate native black entry 9 is represented by entry 6.

The local gallery pre-renders 19 representative looks across all eight angles
and all nine palette entries. Other combinations are real Cycles renders on
demand, then cached. They have not all been pre-rendered or visually approved.
Each uncached look takes roughly a minute on the review GPU. Team changes use
cached native pixel tint, not a new 3D render or browser approximation.

Bay, Black, Iron Grey and Chestnut use the shared Cataphract/Border Rider UV
coat recipes, including the existing Black density/specular settings. Palomino
and White reuse the shared opt-in R49 shaders and remain static preview options,
not a claim that all six coats are installed on the Byzantine units.

The gallery uses actual Cycles PNGs, inherited atlas lights, Standard/None/0
colour management, 32 samples and fixed world cameras. Native tint is exactly
`sourceRGB*(1-maskR+maskR*rendererTeamRGB)`. Black alone uses a reversible copy
of the previously approved 0.13 cloth density; other teams keep 0.32. White
prints/fields, leather gloves and metal stay outside the team density/tint mask.

The service binds only to loopback, validates an enumerated selection, and serves
only the HTML and generated PNGs. It does not expose the private .blend or accept
paths or executable commands. Its worker is headless Blender, not Steam/game
automation. The author-facing sheets are also placed in Downloads.

## Reproduce

Pass private paths as arguments; licensed inputs and generated outputs are not
stored in Git. Use a new output folder for every retained trial.

```text
blender -b -t 4 --python-exit-code 1 --python build.py -- SOURCE_BLEND NEW_TRIAL
blender -b -t 4 --python-exit-code 1 --python verify.py -- SOURCE_BLEND CANDIDATE_BLEND NEW_REPORT_JSON
python server.py --scene CANDIDATE_BLEND --work PRIVATE_QUEUE --public PUBLIC_PNGS --palette NATIVE_PALETTE_JSON --blender BLENDER_EXE --port FREE_LOOPBACK_PORT
python review.py --url LOCAL_URL --public PUBLIC_PNGS --out NEW_SHEET_FOLDER --font FONT_FILE
blender -b -t 2 --python-exit-code 1 --python details.py -- SOURCE_BLEND CANDIDATE_BLEND NEW_DETAIL_FOLDER
python compose_details.py --raw DETAIL_FOLDER --out SHEET_FOLDER --palette NATIVE_PALETTE_JSON --font FONT_FILE
python qa.py --url LOCAL_URL --out NEW_QA_FOLDER
python record.py --scratch SCRATCH_ROOT --downloads DOWNLOADS_FOLDER --palette NATIVE_PALETTE_JSON
```

The QA script requires Playwright and a headless Chromium installation. It uses
an isolated headless browser, never the author's existing browser/game windows.
To stop the worker gracefully, create a file named `stop` in its private queue
folder; then stop the corresponding local server process. Startup and cache
identity are recorded privately in server.json.

## What The Trials Taught

- Fixed mount offsets did not cover every actual glove vertex on the narrower
  kite. Bounded whole-hand projection replaces the guess; a deliberately shifted
  hand fixture must fail the same test. This is coverage, not grip enclosure.
- An unreferenced source horse shader vanished on save. Retain the original
  materials and verify source networks after reopening the candidate.
- Shield slot numbers do not identify the front. The kite front is slot 1;
  the generated heater also has inherited reversed winding. Verify painted
  surface depth independently of winding and reject a front/back paint swap.
- The inherited close framing cropped rear lance tips. Use wider fixed cameras
  and reject a silhouette within two pixels of a gallery frame edge.
- Restore original material slots between beauty/mask/black passes. Otherwise
  non-team equipment can retain the emission-mask shader in the next beauty.

These are implemented local checks, not universal reliability claims. Five
private modeling trials and failed render/check diagnostics are retained. The
unchanged inherited 45 upper mail/tunic intersections and mount/saddle/barding
contacts remain unresolved; full mounted action and cloth-bake QA follows
appearance approval. No sprite export or installation is authorised here.

Rights remain inherited: purchased rider redistribution unresolved, Kenchoo
horse CC BY-NC-SA despite the legacy CC0 object name, Naminoff tack CC BY. The
candidate and review media are private; no licensed binaries are committed.
