# Finite assembled standing-shot review

`compose_standing_review.py` prepares an offline review of the already complete
standing_aim_3 finished/atlas export. It never launches Blender, renders new
source art, repacks sprites, changes the source bank, installs, updates Preview
identity, or publishes a whole-action/whole-bank audit. Semantic classification
and this standing assembly's author verdict remain pending.

The source, fixture and admission plan must be reviewed before media creation.
Plan mode reads metadata/hashes and calculates bounds; it does not decode art,
invoke FFmpeg or create a review directory. Production-art pixel decoding happens
only in run mode after the maintained storage guards and strict plan/source checks.

## Pixel and native assembly contract

The checker requires all64 phases by8 facings, exact receipt identities, complete
unique native slots (`phase*8+facing`), alt0/PPU64, page hashes, top/bottom atlas
coordinates and pivots. Each reconstructed atlas beauty/mask crop must equal its
finished source. Full-canvas alpha and every nontransparent pixel must match;
RGB hidden behind zero alpha outside the native trim is not reconstructed.
All512 saved
synchronized composites are checked. Pages and layers have bounded caches.

Both layers use their matching mask. The captured CPU shader helper in
`runtime/troop-dds-20261012/conversion/quality.py` supplies continuous R tint:
`RGB=C.rgb*(1-R+R*teamRGB)`. Normal preview cutoff0 preserves beauty alpha.
G is the native cutaway gradient, not a shadow selector. Do not multiply beauty
alpha by mask alpha, threshold tint R, or add another shadow. The actual lower
beauty already contains the black projected shadow; upper receives none.
The source mask's alpha equality/B0/transparent-channel invariants are checked.
Red and blue are the helper's illustrative palette, not a live Unity/gamma test.

For independent native clocks, upper moves by the measured lower-seat minus
upper-seat delta, X rounded normally and top-origin Y negated. The real engine
keeps fractional offsets; this preview discloses nearest-pixel rounding.
All64x64x8 anchor pairs determine one fixed padded full384-square display canvas.
Every alpha bound must fit; no historical crop, per-pose recentering, smoothing
or sprite repainting is used. Shadow remains with the chosen lower phase; it is
not recomputed for the independently chosen upper phase.

The frozen R164 C# production-selector plan supplies offsets0/7/17. Each movie
has78 native ticks x25ms, repeated twice,156 frames/3.90s at40fps. This is distinct
from the four-second source-action loop. FFmpeg decodes each whole movie to a
bounded frame-MD5 report; count, timestamps, dimensions and duration must match.
The same sequential decode also extracts actual encoded ticks0/39/77 into a
compact, labelled half-size filmstrip per movie, without per-frame files. Root
can inspect these decoded pixels before sharing; source-only screenshots cannot
stand in for encoded output.
This exercises a saved production-selector simulation, not installed engine
routing, shader, sorting, contact, gamma or gameplay.

## Outputs and guards

The only permitted review destination is
`C:/CodexArtReviews/border-r169-standing-aim3-review-1`, initially absent.
Evidence stays outside disposable media, in an explicit new directory beneath
this R169 `_work` root. Existing results and historical pilot media are refused.

The package contains three eight-facing MP4s, three actual decoded filmstrips,
eight lossless64-tile phase sheets
covering all512 synchronized pairs, one native1x/fixed96px nearest4x red/blue/mask
proof, and five-line changes text. Movies and sheets say semantic pending;
the package is partial approval, never a completed action/bank. The central4x
detail is labelled as a crop; native full-frame panels and phase sheets retain
the complete body/equipment. Root must inspect the decoded media before sharing.

Target and enforced output ceiling:128MiB allocated file bytes. Individual
movies are capped5MiB and truncation fails decode/count verification. The
maintenance script also enforces its1GiB per-review/10GiB aggregate/24h expiry.
Reserve0.25GiB conservative new peak on C, including media, TEMP, logs and proof;
keep C200GiB free. Live handle resolution checks existing and created output,
TEMP and evidence paths. No D small-file output is allowed.

Before creating media the runner invokes Retention, then Check RequiredGiB0.25
on the actual managed review destination. Check already enforces C200GiB plus
the requested peak and all review quotas. FreeSpace intentionally refuses paths
inside managed review roots and is not the mode for this under1GiB review.
The runner invokes Retention again on completion/failure after media admission.
Run Retention once more after sending the package. No retention/media operation
has been run merely by authoring these sources.

The producer's existing O_EXCL worker lock is held only for the finite read/
compose operation. No R165 frozen progress or receipt is rewritten. Start with
at least3GiB host available RAM; monitor2GiB live,900s overall and the disk/output
limits. Encoding streams frames to one owned CPU FFmpeg child at a time, two
threads, without per-frame files. Decodes also run sequentially. TEMP/TMP and
thread settings exist only in copied child environments. Immutable start/exit
records retain actual PID/Windows creation time and waited exit status; only
owned handles may be stopped. Failures preserve partial media/evidence and
release the exact owned lock. CPU/GPU Job-memory containment is not claimed.

## Reviewable invocation

Use the same bundled Python and exact pinned existing FFmpeg specified in the
private admission record. No dependency installation or build is needed.

```text
python -B art/border_rider/production/r169/compose_standing_review.py plan
  --plan <new-private-plan.json>
  --destination C:/CodexArtReviews/border-r169-standing-aim3-review-1
  --evidence <R>/art/border_rider/production/r169/_work/assembled-review-standing-aim3-1
  --ffmpeg <existing-pinned-FFmpeg7.1.exe>
```

Root reviews that exact source commit, source/binary/image-library identities,
calculated fixed bounds and canonical plan hash. Only after explicit admission:

```text
python -B art/border_rider/production/r169/compose_standing_review.py run
  --plan <same-private-plan.json> --plan-sha256 <reviewed-canonical-sha256>
```

No command here is authorization to run it. Fixtures use tiny synthetic PNG/TSV
assets and the actual CPU tint helper; no actual review/native encoder is run by
the source qualification. Their checked boundaries must remain explicit.

The first actual1777deda/cd480812 attempt refused at the redundant FreeSpace
call before any review/evidence directory, pixel decode or encoder. Worker41400
and controller7928 exited1 and are absent, the source lease was released, and
post-failure Retention passed. Original source/plan/stderr and guard identity
evidence are retained privately. Only the redundant call was removed; a new
committed plan and separate Root review precede any corrected actual run.

R160 approved carried-lance placement/sliding, not this independent-clock export.
R165's shown sprite approval covers moving-forward/offset7 only. Obtain a
distinct author verdict on this finite standing package before further full-bank
exports. Full29-action semantic audit,319 new appearance layers/all6 coats/7
patterns, extreme pairings/joins/team/shadows, residency/DDS convergence,
promotion/ABI/coexistence/deploy/silent installed launch and author live QA remain
open. R166 still prohibits a base-only next in-game test.
