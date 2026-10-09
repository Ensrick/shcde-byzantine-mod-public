# Initial import guard correction

The first R72 build stopped before saving a candidate. It rejected an existing
disabled MASK modifier on the accepted teardrop board. R71's physical catalog
already recorded that modifier as disabled in both viewport and render.
The assertion incorrectly treated a disabled modifier as active deformation.

The initial script and log are preserved as `build_initial_rejected.py` and
`build_initial_log.txt` in the R72 scratch folder. The protected R71 source
and all its media remain unchanged; nothing was installed or rendered from
the incomplete import. No modifiers are removed or enabled by the correction.
The guard now rejects active modifiers, constraints and shape keys, permitting
the existing inactive MASK. Actual saved geometry and whole-action contacts
still require checks before presenting a compatible result.

The second build stopped at later designs with an active vertex-group MASK:
Chi Rho, B cross, four-disc cross, crescent-star and flower-border. These masks
are the accepted boss-removal geometry, already recorded in the R71 catalog.
The second script/log are preserved under `build_guard_v2` names. The corrected
guard allows that static MASK mode unchanged, still rejects other active
modifiers/constraints/shape keys, and requires actual local surface equality
through the complete motion. Do not disable the masks or restore hidden bosses.

The first saved-file check stopped because an original source material datablock
was missing after save/reopen (`Cataphract_Shield_Leather.001`). The initial scene,
receipt, checker and error log are preserved in the R72 scratch folder. The
builder now records original material user/fake-user state and enables fake
users on original materials/images so even unused data survives Blender's save.
No shader values, image pixels or material assignments are edited. The original
all-material hash guard remains mandatory; it is not narrowed to visible slots.

The direct shared-bake check passed all nine teardrop styles, with no sampled
body crossings. All seven round styles also cleared the body, but failed floor
checks at 289 phases each; the final rim was 36.29 mm below the floor. The exact
failed scene/receipt/checks are retained under `rejected_floor` scratch names.
The common carrier remains unchanged. One shared round-family support empty
adds only the necessary world-Z lift after release, from actual referenced
surface minima, to a 1 mm floor target. It is sampled at eighth frames and
applied uniformly to the whole rigid shield. No new simulation, per-design
animation, rotation, horizontal path, timing or body/finger deformation.
Actual saved-file checks and native visual review remain mandatory.

One check was dispatched before the lengthy fitted build finished and stopped
at the missing-scene/hash precondition. It made no changes and is not a geometry
failure. Its separate `cat_shared_shield_r72_fitted_shapes` log remains retained.
Subsequent checks are dispatched only after the owned build reports exit 0.

The initial native preview kept all 16 shield assemblies in the render scene
and took 8–15 seconds per frame. Its partial frames, script and log are retained
in scratch as `round_initial_slow_preview/`, `render_all_variants_initial.py`
and `render_all_variants_initial.log`. Only the verified owned Blender PID
55408 was interrupted; the checked master and other sessions were untouched.
The replacement renderer opens the exact checked master, removes only unused
R72 shield imports in memory, and verifies every original evaluated mesh at
frame 1 before rendering. It does not save or prune the master. The complete
master's 385-phase preservation/contact checks remain the numerical evidence;
the lightweight guard is specifically a frame-1 render-pruning check.
