# Preview Recovery R19

State: **PROPOSED** local preview UI repair, not a model or game installation.
Baseline: `af2fd5d5` (R18 static mounted review).

The author reported that changing to the kite shield locked the preview. The
local worker completed Templar / Team on White / Kite / Bay / Gold / fittings
on (job `87af2f6ce51bbc67e679b08c`), with 24 raw images and eight successful
paired-alpha/framing/native-tint checks. The service returned Ready. This does
not establish why the author's existing browser stopped updating: its current
tab could not be inspected. The previous UI showed old dimmed images during
uncached renders, with no elapsed timer, fetch deadline or stale-error guard.

Only `shield_pennant_r18/index.html` changes. Add elapsed time and progress,
identify the shown look separately from the pending choice, bound network/image
waits to 15 seconds, ignore cancelled requests including their error handlers,
and share one debounce path between selects and the fittings checkbox. Preload
all eight selected images before declaring Ready. Store choices in the URL so
refresh restores the look and colour. Model, render worker, palette, cache
identity and existing rendered images remain unchanged; no restart needed.

R18's original manifest describes source files at `af2fd5d5`, not this later UI
revision. Original index SHA-256:
`159dcbd1a1c45fcc54d38f25eb257569425db308fc5581bbc3aee0651598a2fe`.
The original source and review evidence remain recoverable at that commit.

Run isolated headless QA with the local service already running:

```text
python qa.py --url LOCAL_URL --out NEW_QA_FOLDER --scene CANDIDATE_BLEND
```

QA covers the actual reported cached kite selection, slow progress and a real
uncached kite combination, rapid changes, stale failures, bounded hung fetches,
image errors, retry, refresh/colour restoration, and desktop/mobile screenshots.
Simulated failures are browser-local routes, not changes to the saved model.
Current browser recovery and author acceptance remain pending until retest.

## Verified

The recovery suite passed with zero page errors. The actual fresh kite composite
finished in 79.66 seconds; all eight views passed paired alpha, framing and
native-tint checks. A deliberately hung fetch reached visible retry feedback
in 15.67 seconds and recovered. The existing R18 suite also passed all nine
swatches, alternative shields/coats, enlargement, error feedback, route security
and non-overflow desktop/mobile layouts. Inspected screenshots show the pending
choice separately from the still-shown previous look. The scene SHA stayed
`29e9f57b2aeef2e9c1414e00f016f637d494b0e9e2de62f2e03d6bb0738755f1`.

Machine-readable recovery and original-suite receipts accompany this note.
Private screenshots remain with the local QA outputs; no licensed model media
is added to Git. These are programmatic checks, not author acceptance.

The author then changed to Triangular Kite in the still-open tab. That exact
Templar / Team on White / Bay / Gold / fittings-on job
`bf2704c562e79dd1a149e7f9` also completed successfully. A separate headless smoke
check of the refreshed selection loaded all eight images on desktop/mobile,
all nine team swatches and enlargement without errors. Both reported shields
are now cached. A second full recovery run chose another genuinely uncached
kite composite automatically and passed; its 140.39 seconds includes waiting
behind the author's triangular render. This distinguishes queue latency from
a failed render. The updated URL with `ui=r19` was sent to the author so the
old document is replaced; modifying a served file does not replace JavaScript
already loaded in a tab. Do not claim the author's browser was repaired until
they confirm the refreshed page.
