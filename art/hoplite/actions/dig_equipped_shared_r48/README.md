# R48 equipped approved digging and shared receivers

The author approved the complete R47 3.2-second digging action, including its
smooth timing, grips, dirt toss and recovery. `R47_AUTHOR_APPROVAL.json` pins the
exact source and verdict. R47 files remain immutable; their historical pending
flags do not supersede this later approval.

Hoplite `out/hoplite_equipped_dig.blend` displays the approved smooth cream-gold
Chi-Rho shield on the unchanged spine-local back mount. Ground objects are
removed; spear hidden. All 65 body bones and coordinated shovel/dirt actions
match the approved source exactly across 769 whole/half-frame samples. The
shield mount stays fixed; 17 shield/coat/arm surface samples have no crossings.

The reusable entry is `art/shared_motions/banks/dig_r47_approved.json`, with
`art/shared_motions/apply_dense_human_dig.py`. This descriptor references the
existing dense source rather than duplicating its large bank. The importer
requires matching rest pose, hierarchy, inheritance and root placement, preserves
receiver meshes/UVs/weights and original fingers, and verifies the saved motion.
It transfers the approved body, new shovel and dirt together. Different rigs
need a named adapter; equipment fitting remains separate from motion approval.

Vanguard `out/vanguard_dig_trial2.blend` retains its actual 66-bone R73 rig and
approved R132/R134 paint/material recipes. The existing extra forearm helper
follows its original parent; skin weights are unchanged. Its own kite shield
is mounted upright on the back, with paint facing outward. Javelins, sword and
scabbard are hidden for digging. The hidden 70-bone reference rig is excluded.

Sentinel `out/sentinel_dig_trial3.blend` retains its approved R65 body/materials,
own round shield, hip quiver and belt axe. Bow/string are stowed as a rigid pair
across the back shield; active arrow hidden. Only the visible three-piece shield
assembly participates in fitting. The excluded reference duplicate is untouched.

Both final receiver scenes pass 769 saved pose/prop/mount samples: maximum body
matrix departure is below 0.000001. Bound mesh geometry, UVs and weights remain
exact. Nine equipped kit/body triangle samples per unit have no crossings.
Their new equipped appearance awaits the author's verdict; other unit chats
retain ownership of their authority and deployment records. No sprites or game
files were written. Reverse fill and native game-window mapping remain future
work, alongside separately tracked inherited costume/grasp surface coverage.

`out/motion_4view.gif` and MP4 show the whole equipped Hoplite action. Receivers
have four-cardinal key boards and full three-view/game loops. Native 480px beauty
and team-mask pixels are retained; compact GIFs/overview sheets are resized.
All loops preserve 3.2 seconds. `manifest.json` pins scenes, checks and media.

## Bounded failure review

| Observed failure | Preserved evidence | Correction and verification |
|---|---|---|
| Render preflight missed direction receipt, then legacy blank-shield material selector | `out/render_preflight_red.log`, `out/render_old_selector_red.log` | Copied pinned camera receipt; used approved Chi-Rho production neutralization/mask hooks; final manifests complete |
| Vanguard initial paint key lookup failed | `out/build_vanguard_pattern_key_red.log` | Correct actual `chi_rho_gold` catalog key; final native pixels show the symbol |
| Sentinel first fit included an excluded duplicate board, placing the active shield above the head | `out/sentinel_bad_reference_transfer.json`, `out/sentinel_bad_reference_checks.json`, first key boards | Select only visible actor shield; final rigid mount checks and actual four-angle pixels pass |
| Vanguard first fit used world-up on a held kite, turning it sideways and facing wood outward | First boards, `out/vanguard_bad_orientation_transfer.json` | Preserve board's intrinsic Z and painted face normal; final equipped views upright/outward |
| Sentinel second fit had two triangle witnesses at dump frame289 | `out/sentinel_clearance2_checks.json`, key boards2 and recorded mounts | Increase entire constant back-kit stand-off 2cm; final nine sampled kit/body checks clear |

These were isolated Blender trials, with no installed-byte or runtime incident.
Body/tool/dirt motion was unchanged through every kit correction. Numeric and
same-agent visual reviews establish their stated coverage, not independent or
whole-unit approval.

Only the final three native scenes are retained. After final checks passed,
`cleanup_trials.py` removed this case's redundant temporary failed scene copies;
`out/cleanup_receipt.json` records exact deleted hashes and recovered space.
Failed logs, checks, pixel boards and original receiving/source scenes remain.
`replay_equipment_trial.py` can recreate attachment state from the recorded
mounts and unchanged final body, but does not recreate the original byte hash.
Final scenes are tracked through this case's scoped Git LFS attributes.

Tracking validation checks the structured references/dependencies and the two
owned Hoplite rows. The global no-argument ledger check reports a line-ending
byte mismatch; normalized delivery lines match exactly. Other owners' ledger
bytes remain preserved; `out/tracking_validation.json` records this distinction.
