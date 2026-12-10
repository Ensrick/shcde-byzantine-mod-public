# Cataphract depth and team-color repair

The saved-frame repair uses the authenticated original render of the same
action, frame, facing and part for depth and team color. It preserves the
candidate beauty color, alpha, crop and shadows. It requires identical alpha
and crop, valid fields, and differences of at most one depth millimeter and
one TEAM half-float step. It refuses missing coverage and larger differences.
The [repair code](../retained_field_repair.py) uses the existing closed-bank
verifier. It writes separate packets with fresh hashes.

The production compositor reproduced the three failing facings before
applying the repair. For frame 0 facing 2, the maximum RGB difference fell
from 16 to 1 and all 24 final mask differences cleared. For frame 1 facings
4 and 5, the two raw TEAM differences cleared. Color, alpha and shadow
coverage remained within the existing gates. The original compositor
and all thresholds were preserved. The four unit controls also passed.

Both retained frames passed all eight facings after the repair. The
original comparator checked 1,280 packet pairs and 26,496 compositions.
The final maximum RGB difference was one byte. Masks, alpha, shadows and
bounds matched exactly. The repair restored 14,597 depth words and five
TEAM words. Four serial CPU Jobs completed in 31–36 seconds each and
peaked at 239,714,304 bytes of Job commit. Results are pinned in the
[machine-readable receipt](RETAINED_FIELD_REPAIR.json). The original
scratch-cap refusal and the single larger comparison timeout are retained
with their logs. Repeating smaller bounded groups completed the same
coverage.

## Limits of the repair

The cause of the saved mismatch is known. The source replay can still
cross a depth quantization boundary even with the original renderer. A
global one-millimeter tie rule was already tested and changed approved
reference output. This repair uses source-backed values and applies only
to the two retained frames it can identify and authenticate. It does
not derive missing animation data or establish the stability of a new
render. Its manifest identifies comparison output and cannot promote it
as a completed export.

The full production bank has one closed action, `mace_walk`. Its saved
`lance_walk` prefix runs through 103 of 128 frames. A two-frame
`mace_rest` pilot also exists. Other complete actions are absent.
The approved Blender sources remain the authority for every missing
frame. The older process receipt contains an end time and failure.
Its stale state field is not an active export.

## Native resumption

Keep the existing installation in service until the complete candidate
passes the maintained bank and installer checks. The desktop safety
hold still blocks the native export entry point. A staged release needs
independent review of admission, whole-Job ownership, desktop reserves
and cancellation under the [desktop incident rules](../incidents/20261104-desktop-freeze/README.md).
An existing exact admitted native role is the starting point for a
bounded diagnostic with the original/current TEAM and weight capture at
frame 1, facing 4 and facing 5. Keep the remaining actions held until the
new candidate has source, native, output and safety evidence.

The [scalar observer](../phase1_team_observer.py) is prepared for that
worker's existing read-only field observer interface. It retains the
exact float bits for alpha, depth numerator, TEAM numerator and weight.
It checks the TEAM and alpha words against the existing encoder before
reporting a sample. Two CPU controls passed using the actual packet
encoder, including wrong-frame, wrong-crop and wrong-word refusals.
Native worker integration and qualification remain pending.

### Original renderer observation

The [original scalar adapter](../phase1_original_observer.py) is ready for
a separately owned diagnostic worker. It verifies the frozen
`TiledCapture.batch` source hash and loaded code. It compiles a private
copy of that method with a check immediately before its original render
call and a read-only scalar observation after the original EXR decode.
It uses the original encoder and returns one packet and scalar receipt
from the selected 30-context film. The original export files and shared
renderer methods are untouched. The worker still needs to verify its
source inputs and process retirement.

Twenty-four CPU checks passed, including the actual frozen batch and
packet encoder with mocked Blender and EXR fields at both target
coordinates. The adapter refuses an altered loaded batch, film extent
changes and an out-of-crop sample. Current and original native samples
are still unavailable. The active hold and previous comparisons are
preserved.

Both sample adapters now require the measured film extents and validate
that the captured TEAM and depth numerators and weight reproduce the
actual encoded sample. This uses the original float32 normalization and
millimeter rounding. The 24 focused CPU tests passed, including refusal
of a packet carrying a different depth word and mismatched extents.

Independent source review identified that the current observer could use
the stock EXR fallback and leave a changed compositor mute flag. It now
requires the entered direct readback owner and verifies direct transport.
The original mute flag is restored even if the film fails. The focused
CPU suite passed all 24 checks after these changes. A native owner still
has to supply positive process closure, both source/image bookends and
fresh owned scratch for the original EXR capture.

The original diagnostic now refuses stale scratch before sampling and
requires one bounded regular EXR per field. The original method's EXR
decode and deletion still execute. A duplicate read is refused before
decoding it. Both original target fixtures, the refusal cases and the
current path passed all 25 focused CPU checks. Native storage admission
and independent process closure remain prerequisites for a fresh capture.
## Matched facing-four observation

The original and current phase 1 renders of shield 10 black used the same
30-context film, exact source and 64-sample policy. The whole decoded target
packet matched in all five color/coverage channels and every depth word.
At (382, 321), raw TEAM differs by one float32 step. Both runs encode
TEAM `14272` while the historical original encodes `14271`. Raw weight,
alpha and depth match. Both Jobs retired, with the restrictive hold
restored. Native sampling took 0.197 and 0.185 seconds and guarded wall
time was 191.72 and 214.43 seconds. The report is
`_work/cataphract-fast-export-20261102/phase1_owned_film_20261209/PHASE1_TEAM_FACE4_MATCHED.json`
(SHA-256 begins `f961ca829a72`). The facing-five run tests the other site.

In the authenticated phase 0 and 1 packet pairs, 9,824 of 14,597 changed
covered depth words overlap another eligible appearance layer. Five changed
words alter a depth comparison or equality at one or more eligible pairs.
This isolates where an exact-reference substitution can affect layering.
An unchanged compositor run is still required to validate the five-word
repair and all output gates.
