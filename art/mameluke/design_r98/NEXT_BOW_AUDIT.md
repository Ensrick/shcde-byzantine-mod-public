# Mounted-bow gate remains open

R98 validates saber relaxed idle and slow walk only. Seeing the stowed detailed bow in these previews is not a firing-action, layering or runtime check.

Local source review on 2026-10-12: the Border Rider's `game_ready_r138/README.md` describes 29 equipped action inputs, eight relative firing aims for standing/riding, and 64 horse/target-facing combinations per firing bank. Its source approvals remain scoped; a base export is not all-coat/shield coverage or live routing. `CURRENT_ART.json` and action-specific receipts must be reread and hashed before reuse because dated README headings can lag later approvals.

Action-specific lessons relevant to Mameluke's actual scale assembly:

- R130 demonstrates a dormant rig versus actual frozen display-surface mismatch. Identify the owning rider/horse rig and rendered body separately; both can contain a `Head`. R98's equipped anatomy is evaluated on the fitted scale rig. Do not import Border Rider pose checks and assume they drive it.
- R135 bow-case fitting shows that following a horse transform is insufficient. Inspect actual case gaps and strap endpoints; captured fittings and curved body surfaces need the same display clock and interpolation at half phases and seams. Preserve the Mameluke's approved closer R60 case placement rather than copying another unit's offset blindly.
- R75 is an eight-relative-aim stationary review, not 64 facings or a moving firing bank. Later separate riding sources must be resolved, including turn, retrieval, draw, release and return. Old compressed rear-turn timing is not evidence of natural transitions.
- R138 separates horse/tack/legs from upper rider with native camera occlusion. Verify independent aim and gait clocks, fixed pivot, correct composite occlusion and no duplicated/missing props. A pose locked to one shared clock will not establish arbitrary game phase combinations.
- Keep original mitten hands, calibrated bow grip/string orientation and complete arm-chain motion; verify actual elbow sleeves against scale shoulder/chest armor and the Seljuk shield at all aims. The changed armor style needs its own finite contact and visual review.
- Lance loadouts use the approved diagonal under-shield back carry while firing; saber loadouts do not gain a lance. Cases, quiver, tassel/cloth and all visible attachments must remain supported. Test actual head tracking and rider-seat connection against the moving horse.

Before export: saved-scene checks at whole/half phases and cycle seams; all eight aim directions standing and moving; independent gait/aim phase combinations; native Cycles multi-angle complete cycles; then horse-facing expansion and actual lower/upper layer composition, masks/pivots/cadence. Keep geometric sample coverage, observed source residual contacts, author native approval and live game acceptance separate. This is a queued audit plan, not executed evidence or a new bow approval.
