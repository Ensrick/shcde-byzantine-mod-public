# R35 attachment preflight stop

`attachment_gate.py` is an implemented pure-array preflight. It saves or alters no model, cloth sample, fitting recipe or geometry. Run it after the proposed input and its full contact receipt are written, before dispatching the native physics solve; a nonzero exit must stop that dispatch. The current R35 V6 recovered full walk remains a **prototype**, with newly introduced neckline contacts and an approximately28.3cm loop seam unfinished. This gate does not retrofit V6 or certify that recovered walk for export.

The script checks actual frame240 capture hashes, nonempty source/candidate arrays, source-sheet indexing, actual contact-record IDs and coordinates. It recomputes every contact pair against the five watched source surfaces: torso, original body, throat, neck guard and helmet. Removing records or reporting a zero count cannot bypass that check. It rejects newly introduced pin-adjacent pairs compared with the source; on this1073-vertex source sheet they are the row0→1 attachment strip.

Actual source evidence:

- Native capture SHA256 `1df97af0279ece43543fec48406796fd943f56a555f00c22910ff97bfbf6ff04`.
- Source contact receipt SHA256 `451a6958f3267438623c4be22ae8f4780bfa6528015809dc9fd26d468efa896b`.
- Actual V6 contact receipt SHA256 `76dd611f703522d5441137c1d80e11ea5d76c93ca251ea22575c6584b79db416`.
- Actual V6 input SHA256 `8b7a1558249517c8892c91caab35d39eb389a1917d482af2222e129458110c5d`.

V6 creates94 torso,24 original-body,1 throat,244 neck and146 helmet **new** pairs. There are152 total candidate helmet pairs, of which6 already existed; total and introduced counts are intentionally different. These intersections are not remote free-sheet holes, but they were created by moving row1 behind the armor while holding old front-neckline pins fixed. They cannot be renamed retained source seams.

## Execute the actual V6 gate

From the repository root, use the configured Python interpreter:

```powershell
$taskPython = 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$gateRoot = 'C:/CodexArtBackups/lord-varangian/walk_cloak_r35'
& $taskPython art/lord/varangian_base/walk_cloak_r35/input_gate_review/attachment_gate.py `
  --source-receipt "$gateRoot/input_fit_review/arrays_v2/localization.json" `
  --candidate-receipt "$gateRoot/input_fit_review/v6_contacts_v1/receipt.json" `
  --source-capture "$gateRoot/input_fit_review/diagnostic_v1/source_surfaces.npz" `
  --candidate-capture "$gateRoot/native_v6/INPUT_FIT.npz" `
  --inventory "$gateRoot/source/inventory.json" `
  --out "$gateRoot/input_gate_review/v6_gate_new_run.json"
if ($LASTEXITCODE -ne 0) { throw 'Attachment gate rejected input; do not dispatch Cloth.' }
```

Outputs never overwrite existing evidence. A rejected input exits2; invalid, missing, empty or mismatched evidence also exits2. Exceptions are not interactive approval requests.

## Fit the next cape correctly

The author already authorized a new cape and fitting it to the current armor. Fit the **new garment's complete upper attachment strip**, not only its free rear sheet; retaining old front pins blindly is the diagnosed error. The approved body and original hidden cloth remain immutable. New garment pins may be chosen as part of that authorized fit, but their exact vertex IDs, binding transforms and native target samples must be recorded and audited on the current source rigs and complete carry motion. `--binding-scope` supplies that audited new-garment declaration when pins or their locations change; it does not require a new author permission step.

Ordinary physics dispatch requires real attachment clearance. A new crossing can be exempted only by a **preexisting explicit covered-attachment review record**, not by a guessed seam classification, a blanket object exemption or a new tool-generated permission prompt. The optional `--approval` argument reads such an existing author-approved record: exact source/input/contact hashes, exact allowed new pairs, actual author evidence and a passing new-binding audit. No such record exists for V6. The program neither grants approval nor authenticates a human identity; those supplied records remain trusted project review evidence.

This version is deliberately limited to an input retaining the frozen source sheet's native vertex/topology correspondence. A remeshed new cape requires a new declared capture/indexing contract and the same actual pair comparison, not fabricated old IDs. A pin/contact pass is only one preflight: free-sheet clearance, complete native movement and pin targets, body/old-cloth preservation, simulation stability, covered-seam visual review, loop continuity and author review remain separate requirements.

## Actual regression evidence

Run `test_attachment_gate.py --out <fresh-owned-external-folder>` with Python. The persisted fixtures do not alter real source evidence. Tests reject actual V6, missing capture, hashed empty source capture, hashed empty candidate capture, empty watched receipt and a false-zero contact list. An unchanged **actual source** positive control passes this attachment-only comparison; its other original arm intersections are not declared clear.

The final test receipt and actual V6 CLI rejection are indexed in `RECEIPT_INDEX.json`. The triangle predicate is the frozen tested two-sided inclusive segment/face helper. It is not a closed-volume or coplanar clearance certificate, and the gate cannot substitute for native and visual review.
