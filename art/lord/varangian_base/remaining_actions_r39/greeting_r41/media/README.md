# Lord greeting R41 — offline media adapter

This is a separate copy of the reviewed R40 media route. It does not change the
model, animate, solve cloth, save a scene, install sprites, or launch the game.
The actual new actor and fresh greeting cloth must exist and pass their complete
saved audits before a bank can be frozen. A numerical/media pass is not author
acceptance.

The original three cameras, target, orthographic framing, 480×576 panels,
EEVEE32 lights and material/team display remain unchanged. The overview places
front-quarter, rear-quarter and right-side panels below an external caption;
there is no body rescale, crop, grading or altered playback speed.

The source manifest controls the clock. For 0..282 at60Hz the plan has142 unique
PNGs per view,141 advancing30Hz samples and30 declared endpoint frames:171 output
frames at30fps. If the native owner retimes the source, counts and coverage are
derived again. Odd60Hz frame spans place the endpoint at the next30Hz sample,
with the exact quantization recorded; they do not change the sampled source time.

The current paired-carry greeting keeps both hands on the mace in the approved
carry pose, with restrained torso and head movement from UAL1 `Idle_Talking_Loop`.
At every captured phase, the renderer compares the exact original
cloth-preparation `actor_hash`: all current visible world geometry and all four
rigs, including both active greeting actions. Those source signatures define the
actual hand and head motion for this greeting.
The actual supporting right-hand mace mount, original R26 fists/arms and R28
clavicle limits remain checked. All42 visible mesh IDs must persist, including
inherited empty donor placeholders; full nonempty geometry is framed.

## Final input binding and commands

Run from the repository root with Python3. Each explicit path must be accompanied
by its actual completed SHA256. `prepare_bank.py` requires the fresh native build,
full saved zero body/self-crossing audit, actual solve freeze, same-model material
proof, and actual greeting actor proof. Both proofs must already be dependencies
of that solve. It binds the original clean solve/audit completion receipts, actual
clothprepared `ACTOR_PHASES.json`, raw samples, phase audits and helper closure.
No path is selected by modification time or a `latest` alias.

```powershell
py -3 -B art/lord/varangian_base/remaining_actions_r39/greeting_r41/media/test_offline.py --receipt <fresh-private-audit.json>
py -3 -B art/lord/varangian_base/remaining_actions_r39/greeting_r41/media/prepare_bank.py --build <RESULTS.json> --build-sha256 <hash> --audit <saved-audit-RESULTS.json> --audit-sha256 <hash> --solve-freeze <SOLVE_FREEZE.json> --solve-freeze-sha256 <hash> --material-proof <material-proof.json> --material-proof-sha256 <hash> --actor-proof <ACTOR.json> --actor-proof-sha256 <hash>
```

Only after the root grants the exact frozen bank, run one view at a time:

```powershell
py -3 -B art/lord/varangian_base/remaining_actions_r39/greeting_r41/media/run_capture.py --bank caped_greeting_front_quarter_v1 --expected-freeze-sha256 <actual-bank-hash> --resource-grant <root-grant>
py -3 -B art/lord/varangian_base/remaining_actions_r39/greeting_r41/media/package_capture.py --bank caped_greeting_front_quarter_v1
```

Repeat with the actual rear-quarter and right-side bank hashes/grants. The runner
retains the tested process handle monitor, 5.5GiB sustained15s launch gate,2GiB
live reserve,600s child cap, two CPUs and BelowNormal priority. A failed/unknown
native exit is not relabeled clean. Packaging retains all original PNG metadata,
source/receipt hashes, codec/timebase and every-frame decoded-pixel checks.

```powershell
py -3 -B art/lord/varangian_base/remaining_actions_r39/greeting_r41/media/package_overview.py
```

Private output is `D:/CodexArtWork/Lord_Greeting_R41/media`. Existing banks and
receipts are immutable; a separate `--bank-label` creates a new named bank set.
Inspect every original and decoded chronological frame, all three views, complete
gesture/recovery and endpoint before author delivery. Five native game greeting
orders remain a separate sprite/native cadence requirement; this forward source
preview does not certify them. R40 source, cape and movies remain untouched.
