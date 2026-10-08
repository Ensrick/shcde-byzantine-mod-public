# R135 bow-mount source review incident — 2026-10-08

Related open delivery items: U-BOR-01, U-BOR-03, U-BOR-06.
Review by Sol (self-audit; no independent reviewer).

## Contract and preserved source

FAILED author source review: “The bow and it's sheath are both floating off to
the side, not secured to the horse, it's easy to see from the front”. The report
does not identify an installed build; no live game failure or acceptance is
inferred. R134 source commit `d871c7587ea8823dfad0b7fa279f4e5d7bec33ff`
and its bound scene are retained. R133 riding-motion approval remains valid and
separate from equipment approval. No game files, dependencies or logs are changed.

| Requirement | Evidence / state |
|---|---|
| Case fits against saddle and horse | Original/candidate gap measurements and identical-camera comparison; author appearance review pending |
| Straps physically connect both surfaces through the gait | Reopened 49 whole/half-frame endpoint checks, unchanged 0.5mm tolerance |
| Preserve rider, horse, lance, grips, cloth and other equipment | All original action curves and other visible surfaces compared |
| No body or cloak intersection introduced by case/straps | Actual evaluated geometry checks; finite sampled coverage |
| Preserve prior sources and concurrent work | Separate A/B/C review copies and scoped evidence; no source overwrite |
| Correct all exported actions / installed game | Outside this single-assembly preview; propagation and final export/live QA remain open |

## Findings and causal evidence

1. High severity, high confidence: visible R134 case/bow were correctly moving
   with the horse but approximately 25cm from its surface at the worst sampled
   minimum gap. A transform-follow test missed physical fit. `inventory.json`,
   `fit_probe.json` and the original bound scene reproduce the defect.
2. High severity, high confidence: the fitted A copy's separate rigid fittings
   match whole source phases but disagree with the captured case/tack at 234.5.
   Saddle/case endpoints miss by up to 72.373/30.759mm. `verify.py` fails with
   `endpoint_diagnostics_rejected_a.json`; the A scene is retained.
3. Disproved hypothesis: quaternion antipodes cause the seam. Adjacent quaternion
   dot products are all positive (minimum 0.999654228). No sign-flip candidate
   was saved; the failed assertion/log is retained.
4. Rejected hypothesis: holding the final root phase matches the captured clock.
   B still misses by 64.859/24.497mm at 234.5. B scene, clock audit and endpoint
   diagnostics are retained, and B is not promoted.
5. Implementation guard failures: the initial capture builder refused to copy
   an expression with unresolved driver variables, then failed on Blender's
   read-only shape-key `frame`. Neither produced a candidate. The corrected
   builder links directly to the existing case Key's `eval_time` and checks
   generated absolute-key frames rather than writing the read-only field.

## Narrow correction and evidence

The physical fit moves only the complete case/bow assembly inward and aft and
replaces the two thin suspension curves with flat leather straps. Each strap's
centerline endpoints are projected onto actual evaluated saddle/case triangles.
The final C copy captures the four small fittings onto the existing case display
clock. The original native root action remains intact; original body, horse and
lance curves are unchanged. Protected visible surfaces are checked at all 49
poses, and fitting shape/appearance at all 24 whole phases plus closure.

`fit_receipt.json`, `captured_fittings_audit.json`, `saved_attachment_audit.json`
and `review_manifest.json` bind the final candidate and coverage. The original
physical-fit regression fails before correction; the final endpoint test must
pass without tolerance changes before final renders are composed. Native media
are checked by input hashes and complete video decode. Visual self-review
records all phases and angles in `visual_review.json`.

## Coverage limits and next review

Checks are finite sampled geometry, not a continuous collision proof. This is
one complete frozen spear-riding assembly, not every animation or loadout.
Remaining work: author front/side/full-loop verdict, propagation to the native
action/variant sources, complete export/facing/mask/pivot/timing verification,
committed installation with rollback, and author live QA. No issue is closed.
Rollback is simply continuing to use untouched R134 inputs; C is uninstalled.

Logs are immutable per unique job tag in `art/varangian/_scratch/logs`; copies
replace the local repository root with `<repository>`. Both original and copied
hashes are bound after each owned process completes. No live
game log is collected because this is a source-art-only round.
