# Mameluke R115 — sling beneath back shield

The author accepted the shown R114 shooting review and asked: “Great! Can you
make sure the belt is not over the shield?” The crossing object is the native
`Mameluke_R113_Sling`, not the waist sash or a painted sprite artifact.

Only the sling route and its two shaft-cuff positions change. The shield mount,
body, original fists, bow, lance, horse, materials and complete source actions
remain unchanged. R114/R113 scenes, media and approvals remain preserved.

The selected B fit translates each existing six-vertex sling cross-section
together. An expanded shield footprint guides the strap beneath the back
surface, including its rim. When an endpoint would be pulled off its shaft
cuff, that cuff slides along the unchanged lance beyond the rim and the nearby
sling follows it. The endpoint-to-cuff relationship is preserved. This is
geometric drape, not a new cloth simulation. The rejected A fit and native
before/after evidence are retained in `INCIDENTS.md` and the input snapshots.

`build_fast.py` fits all eight relative aims on both outfits standing/riding,
46 source phases per action. The shield is an actual rigid bone child with no
modifiers: its unchanged mesh and native mounting transform support fast local
triangle checks. Four complete actual native readbacks per action verify that
source matrices reproduce the equipped shield. The retained full-native
standing-scale run supplies an additional all-368-phase equivalence check.
This optimization changes computation, not the fitting algorithm or source.
`validation_summary.json` records the measured results. Actual triangle
crossings, front-of-shield vertices, endpoint relations, cross-section shape,
protected appearance fingerprints and support UV/topology/materials are checked.

## Replay and review

Use Blender4.4 headless. Recipes and immutable input snapshots/logs live here;
native banks and caches live in the owned CodexArt output from `TASK.json`.

```powershell
& ./art/mameluke/design_r115/run.ps1 -Script replay.py -Tag FRESH_REPLAY -Case 'scale_riding 6 55 lance'
```

Replay uses the actual saved R115 native, verified action/cache hashes and the
unchanged original full-body/horse/bow arrays from R114/R113. Each bank is an
equipped initial pose plus exact sampled replay, **not** a continuous baked
timeline or game export. The fresh gallery shows matched before/after views,
two angles at full draw for every relative aim, and a complete four-second
aim6 loop on each outfit/state. The other aims retain their accepted full R114
motion review; this round's new visual chronology coverage is explicitly aim6.

For full regeneration use a fresh owned task/output namespace; the build and
render scripts refuse existing artifact paths. Run `build_fast.py`, then
`render.py` for each of the four cases, followed by `summarize.py` and
`compose.py` with the bundled Python. Original slow `build.py` is retained as
the native reference, not the preferred repeated computation.

The verified delta backup includes new native scenes/caches/media/recipes and
failure evidence. Unchanged body/motion dependencies are retained in the prior
verified R113/R114 backups identified by hash in its receipt. Restore those
dependencies as well; the delta is not a standalone all-history archive.
Game installation, continuous clocks, sprite facings/export and other outfit
or garment-contact issues remain separate. Author review of this correction
is pending until the corrected previews receive a verdict.
