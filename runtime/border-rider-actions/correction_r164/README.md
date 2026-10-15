# R164: Border Rider clock and layer correction

State: **source candidate and native sprite pilots; not installed**. The author
approved the displayed R163 non-shooting equipment/actions, then requested this
timing/layer step. Exact art verdict is in
`art/border_rider/review/other_actions_check_r163/approval.json`.

Committed verification: source `16d9c4a60fe231ed0af1e8df45c24d7e883ba77b`,
candidate 0.1.2, warning-free build and candidate native ABI PASS. The isolated
committed export passed 26,057 routing/contract/atlas assertions, 43 production
lifecycle checks, four actual-atlas regressions and four incomplete-release
refusals. All 29 frozen scene hashes and 180 actual installed files remained
unchanged. Exact receipts and boundaries: [VERIFICATION.json](VERIFICATION.json).

## Preserved evidence and reproduced failures

`capture.json` inventories the actual installed 0.1.1 component and the latest
existing author log. All180 installed files and the log were copied read-only
to `_work` before correction. The current installed Preview hash differs from
the component's pin; the actual log records startup refusal. The installed
component is not this new source candidate.

The historical October9 native semantic pixel regression reproduces torso/head/
bow pixels in the horse layer (1,605 and1,723 upper pixels in opposite views).
Its camera-ray correction existed only as a limited probe. R164 freezes the
currently approved R160/R162 shooting sources and uses camera visibility after
frame evaluation in every lower pass; keyed `hide_render` cannot restore the
upper actor into that pass. Original model, motion, hands and cloth are unchanged.

New production regressions, before correction:

| Failure | Narrow correction |
|---|---|
| Standing shot upper pivot ignores independent horse-idle phase | Apply the actual measured seat anchors to standing as well as moving shots |
| Rider shot does not advance between native keys | Track native rider and horse phase changes separately; sample each from its own simulation clock |
| Nocked arrow disappears at the first phase22 entry | Retain the aim frame until the native second entry that releases the projectile |
| Late same-identity Preview repaint leaves a fallback layer | Repair recognized Preview output, including a pre-camera refresh; preserve another mod's output |
| Presentation clocks run through pauses/wall-clock delays | Use public `GameTimeManagerAPI.GetElapsedMapTicks`, with map reset handling |
| Fixed32 assumptions lose higher-resolution frames | Use each track's actual phase count;64-sample shooting bank and corrected gait permutation |

The native counter tables and release event come from the installed carrier
analysis in `art/hoplite/CARRIER_HORSE_ARCHER.md`. This changes presentation,
not native damage, attack rate, projectile creation, orders, stats or audio.

## Checks and boundaries

- `R164Checks` first reproduced three failures against the original production
  selector/pivots, then passed all four focused cases with actual old atlas
  tables/anchors. Their old pixels are failure evidence, not corrected art.
- The complete production lifecycle harness exercises late repaint, independent
  rider/horse clocks, pause, actual registered camera callbacks, bounded camera
  readback, unknown-asset refusal and protected stock/other-mod/pooling behavior.
  Unity, texture loading, MonoMod dispatch and the native record store are test
  boundaries; one-pixel fixtures do not establish real visual quality.
- Actual installed metadata guards the private Preview members, public
  simulation-time API and public Unity camera callbacks. Builds treat warnings
  as errors. No new native detour or unit-memory write is added.
- Native Cycles source pilots, 3D-derived masks and projected shadows are under
  `art/border_rider/production/r164`. `pilot_review.json` binds the actual images
  to plans produced by the production C# router. Red tint in review is
  illustrative; the real Unity palette/shader remains author QA.
- `[BZSTAT]` emits writer/profile, capped first-sight and post-camera assignment
  readback. A surviving assignment is not proof of rendered pixels or gameplay;
  offscreen/unsampled units remain unknown. Game acceptance is still the author's.

Raw failed sources/logs remain in `_work`. The initial partial art proof's
overbroad `complete` metadata is preserved with a separate scope correction;
the renderer and packer now require actual full phase/facing coverage. An
intermediate lifecycle fixture omitted newly required standing anchors and was
correctly refused; its log is retained and the explicit fixture was completed.

## Promotion remains separate

The new runtime refuses the old R138 bank unless the complete corrected
`layer-contract.tsv` is present. The packager requires all29 current exports,
full audit, masks/pivots and exact round trips before creating a fresh package;
a forward pilot cannot be published as a complete unit. The old assets and live
game are unchanged. The stale Preview pin must be refreshed only after actual
installed-contract verification in that completed package.

Next delivery work is the complete accepted facing/horse-coat/shield bank,
remaining transitions/joins and disease variant, then a committed, guarded
installation and author live QA. Existing variant pools, hybrid gameplay and
other unit owners are untouched. This record does not close whole-unit delivery.

## Committed-source reproduction

Run `build_source_candidate.py --commit <commit> --game <game> --out <fresh-owned-work-folder>`
with the bundled Python. It exports the committed component and production
recipes, verifies the preserved pilot bytes, checks actual installed private
contracts, and builds only this component. A clearly marked nonreleasable fixture
combines the actual forward pilot with historical other tracks; its Preview pin
is bound to the validated current dependency for tests only. It has no corrected
layer contract and cannot activate the runtime. The old assets and live pin are
preserved. Production `stage.py` still refuses them.

The first committed build compiled without warnings, then refused the historical
bank's stale Preview pin as designed. That failed log is retained; no gate was
removed. The source-only runner now distinguishes that historical input from
the explicit fixture. Revision attributes preserve hashed JSON, TSV and render
recipe bytes across Git export; normal runtime C# uses canonical Git text.
