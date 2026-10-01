# Hoplite approval ledger

This is the current authority for the author's Hoplite greenlights. Preserve
earlier approvals when refreshing the costume or render process. A new-look
preview checks appearance; it does not erase an accepted motion. Reopen a
motion only after a motion edit, a visible regression or the author's request.
Keep gameplay integration and missing actions separate from art approval.

## Accepted work

| Item | Accepted version and evidence | Current-look review | Separate remaining work |
|---|---|---|---|
| Walk, including halfway poses | B3 `actions/b3/walk.json`. Earlier direction, 2026-09-26: keep the current walk as the slower gait (recorded in [round 1 notes](review/walk_round1_2026-09-30/changes.md)). Reaffirmed here, 2026-09-30: **"Walk is excellent"**; author recalls it already being fine. | **Approved**, [round 2](review/walk_round2_2026-09-30/changes.md), render/package commit `042b40a`; all 32 poses. Source/model/config hashes are in the package receipt. | None for this reviewed walk. |
| Idle / alert | Unchanged B4 private alert with separately labeled B3 native fallback. Delivered in `86eaf7d`; author, 2026-09-30: "Good, I think we've got all his animations complete then". Accepted for that delivered action, not blanket approval of unseen actions. | Refresh pending; **motion approval retained**. | New-look appearance check only unless a regression is found. |
| Relaxed rest | D3 `actions/b6_rest_relaxed/D3/rest.json`, build `229513c`; author, 2026-09-30: **"That's excellent, I like it"**. Atlas-path package `d82dbcb`. | Refresh pending; **motion approval retained**. | Final renderer must apply per-phase left fingers; details in [rest notes](actions/b6_rest_relaxed/README.md). |
| Dig and fill | Installed B4 `actions/b4_dig/dig.json`, including reverse-played filling. Earlier digging acceptance is recorded in [ISSUES H-04](../../ISSUES.md). Author reaffirmed both, 2026-09-30: **"Last I checked moat filling/digging was good"**. | **Both motions approved in game**; skip repeat motion approval. | Shovel and carried dirt brightness polish remains open; preserve the accepted motions. |
| Melee level / high / low | Current installed attacks: B3 `actions/b3/melee*.json` with B4 reach at phase 4. Author reaffirmed in-game approval, 2026-09-30: **"Last I checked, it was great in game for all melee, high low, level all"**. | **All three motions approved in game**; no repeat approval required for the sleeve-only change. | The separate smoother/slower B5 candidate remains unfinished and unapproved; it does not invalidate the accepted attacks. |
| Sleeve colour | Sleeves match trousers; shoulder coat stays team-coloured. Comparison `3b54c1e`; author, 2026-09-30: **"Oh, that's much better"**; approval recorded in `4f74105`. | **Approved** and used in walk round 2. | Apply the approved recipe to subsequent review packages and the eventual final build. |
| Darker team colour | Author-approved Archer-like darker colour, recorded in [ISSUES H-02](../../ISSUES.md). | Carried forward in the new-look walk. | Preserve it in final art. |
| Run body gait | Free `Sprint_Loop`, [run round 1](review/run_round1_2026-09-30/changes.md), package/build `bac5f4d`. Author, 2026-09-30: **"That will do if we slow it down"**, then requested lower right arm and spear angle. | **Gait accepted conditionally**; slower cadence and carry revision in round 2 need review. | Preserve the round 1 body gait; runtime travel matching and gait switching remain open. |

Historical baseline acceptance also covers the installed size, smaller chest
arrow and alert facing ([CURRENT_STATUS](../../CURRENT_STATUS.md), Hoplite
baseline row). It is not evidence of an individual verdict on every death
animation. The author's 2026-09-30 clarification establishes acceptance of all
installed melee heights. The separate smoother/slower candidate is not covered.

## Reviews and gaps still open

| Item | Status |
|---|---|
| Shovel / carried dirt brightness | Author, 2026-09-30: "The only issue I recall is the shovel and dirt was a bit too bright". Reduce their apparent brightness in a separate material/render pass; dig/fill motions stay approved. No colour correction or new verdict yet. |
| Smoother/slower melee candidate | B5 work remains unfinished; the existing installed attacks are approved. |
| Death back / arrow / forward | Individual motion verdicts not established in recovered evidence; review current versions. Smaller arrow appearance is already accepted. |
| Celebrate | Current action review pending. |
| Jog / run | **B3 jog rejected for excessive bounce**, author, 2026-09-30: "Ah, it's a bit too jumpy. We used this for the archer. Is there a run animation instead?" [Jog round 1](review/jog_round1_2026-09-30/changes.md) remains historical. **Run round 1 gait accepted subject to slower timing and lower carry**. [Run round 2](review/run_round2_2026-09-30/changes.md): 900 ms cycle, right-hand target lowered 15 cm, spear 40 degrees forward from vertical; awaiting revised carry/cadence verdict, not installed. |
| Ladder climb | Current action review pending; runtime integration separate. |
| Ladder-destruction fall | Missing; must be authored before review. |

## Existing spear-combat audio

Author, 2026-09-30: "I also downloaded/created custom sound effects for spear
combat". Preserve those supplied assets and the existing integration. Six
`wooden_spears_in_com_*.wav` sources remain in Downloads; the existing pack uses
four distinct sources, cropped to four 0.4-second impact cues. See
[sound recipe and route](../sfx/README.md) and
[exact source/crop manifest](../../runtime/preview/out/audio/SpearImpacts.json).

The local pack and installed `ByzantinePreview/SpearAudio/SpearImpacts.dat`
were hash-matched on 2026-09-30:
`E691A71563A79D782E7EDB95D24F3141B6D499551F7F68CEB93439886B790FFD`.
The runtime queues Hoplite/Pikeman impacts at the native melee contact counter
3, alongside the original pain/death audio. This verifies existing files and
source wiring, not a new listening verdict. No audio replacement is requested.

The [review queue](review/REVIEW_QUEUE_2026-09-30.md) schedules one action at a
time. Update this ledger immediately when the author gives a verdict, including
the exact version/package and any conditions. Pending refreshed media must
never be reported as loss of a prior greenlight. Latest steering: skip already
approved actions and proceed to the next action without a confirmed individual
greenlight. The author subsequently prioritized the jog, rejected its bounce,
and conditionally accepted the run gait. Round 2 slower cadence and lower carry
are the current review, followed by backward death. Digging and filling are accepted.
