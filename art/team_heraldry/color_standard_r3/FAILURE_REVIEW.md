# Color source review failure, 2026-10-11

Owner/reviewer: Sol (self-audit; no independent review claimed).
Owned work items: U-HOP-12, U-SEN-11, U-VAN-15, U-ICO-12, all remain open.
Failed baseline: source review `colors_r2`, commit `c26f8e957a`, reusing R1
source material renders. This was **rejected source appearance**, not a failed
installed release. No game bytes were changed by this color work.

Author: “Icon Bearer is a tad too dark. The Hoplite shield color is too bright.
Colors on the Sentinel shield are too dark. Fix them all. Please make sure the
colors match the way the game's RGB shows up. Use the Archer and Spearman for
reference. The team color parts. The kite shields in the previews you show me
all look dark and shadowed”. Then: “We need to document and build a standard
for how color should show up. Gold on Yellow doesn't work, so we'll use white
in those instances.”

## Required result and protections

| Requirement | Correction/check | Stage |
|---|---|---|
| Match native team-color behavior | Current Archer/Spearman extraction, unchanged palette, exact native encoded-RGB multiply | Offline source evidence |
| Hoplite shield too bright | Team-branch source gain; original artwork/material coverage retained | Candidate visual verdict pending |
| Sentinel shield too dark | Field-only bounded ambient blend and albedo adjustment; verified sprite lights; separate field measurement | Candidate visual verdict pending |
| Icon Bearer too dark | Separate garment/banner gains on tagged team material branches | Candidate visual verdict pending |
| Kite paint dark and shapes differ | Field calibration, controlled grain contribution for opaque paint, matched key-light view | Candidate visual verdict pending |
| White artwork on displayed yellow | Existing semantic white source bank; gold other colors; equipment metal excluded | Candidate; production selector integration pending |
| Preserve unit appearance/motion | Named material edits, object/bone transform and other-material assertions, read-only source files, same poses | Source coverage only |
| Build reusable standard | UNIT_COLOR_STANDARD.md, standard.json, current-stock extraction and region-specific checker | Prepared for review |

## Reproduced findings

The palette/math in R2 was correct, but its source brightness choices were not
calibrated against the requested stock units. Representative unsegmented
native views had neutral team medians Hoplite202, Sentinel98, Icon Bearer120,
Vanguard kite110 and triangular166. The current stock pooled reference is128
(Archer131, Spearman118). These initial overall figures do not certify each
component: the shader region and its visible coverage matter.

R3 preserves these R2 inputs and their committed hashes. Fresh extraction
confirms all sixteen stock color/mask pairs pixel-exact with the previous
reference; the game asset remained unchanged during collection.

The kite's opaque art inherited the underlying leather multiplier. Its paint
and field therefore looked dull despite facing the key light. Calibration
keeps the grain at a controlled contribution, independently of the team field.
The triangular shield has a different source surface. Both now use neutral
field branches and full tint strength; the native palette remains unchanged.

The first R3 trials exposed additional preview/check defects:

- Overall Icon Bearer median131 hid garment median115. The cloth-specific
  gate failed (`pilot2/region_gate_RED.log`). The garment gain was increased
  independently, leaving the already calibrated banner gain alone.
- The first diagnostic inferred "shield" from a generic mask-node prefix,
  which also exists on Sentinel clothing. The corrected diagnostic identifies
  the actual board mesh data and its used polygon material slots, with clothing
  separate. Region labels require concrete source identity. After that fix,
  the .42 albedo trial still measured188 over eight shield facings: this was
  a real excessive angular response, not solely a classification error.
  Pilot4 uses .18 albedo with 55% neutral ambient .30 in the painted field,
  retaining45% original directional shading; its actual shield medians are
  128.5 canonical and141.9 across all eight directions.
- The R1 Sentinel route did not explicitly initialize sprite lights. This
  prompted a premature claim that its saved studio lights caused the issue.
  Direct inspection shows its studio lights are hidden and its visible
  `Sprite_Key`/`Sprite_Fill` already match the shared rig. That lighting-cause
  claim is withdrawn. The current route initializes the rig explicitly and
  records before/after light state. Rejected albedo is rerendered with the
  same current setup for a controlled comparison.

The diagnostic correction briefly failed on Blender's material-collection
membership API, then on an omitted wrapper-scope variable. Both failed logs
remain in pilot3; no source scene or game file was changed. The guarded retry
uses a concrete material set and an explicit output scope.

The later material guard correctly refused to apply the field blend to an
unused material slot without a mask signal. The final route selects materials
actually used by board polygons; the failed log is retained in pilot4.

Raw Vanguard/Icon Bearer auxiliary region renders did not preserve native mask
Red, although their alpha was exact. Selecting the active Surface emitter
did not resolve the discrepancy. The render/denoising cause is not established.
Raw passes remain unchanged. The diagnostic data contract is now explicit:
only G/B come from those label passes; Red/alpha come byte-exactly from the
actual native tint mask. `bind_regions.py` records all24 pairs and raw deltas.
The checker requires exact bound Red/alpha; preview tint never uses the raw
diagnostic Red. This is a diagnostic composition, not a production mask fix.

The code/material snapshots and logs under pilot1 through pilot4 remain available.
The minimal regression reads the actual before/after source PNGs with semantic
region coverage and the actual native shader; it does not replace the native
shader with a different tint. The checker records numeric screening separately
from the author's requested change direction and visual verdict.

## Remaining limits and self-audit

This round samples one approved pose per unit, eight native facings and close
views; it does not export every animation/pattern bank. The semantic routes
must be carried through the current approved sources after source acceptance.
Vanguard clothing and its separately proposed R140/R141 material changes remain
with its owner. No shared plugin, game dependency, audio or installed atlas was
rebuilt. The existing runtime selector is prepared source, not activated code.

Paired white source RGB uses the exact normal matte through the strict existing
pair helper. The checker reports any raw transparent-edge discrepancy rather
than declaring it raw-alpha exact. Final production masks, pivots, frame tables,
scales and native shader assignments require export/install checks later.

The final40-pair check found one raw thin-edge pixel on Icon Bearer facing5
(alpha delta11); every protected output uses the exact normal alpha. All six
named brightness regions pass the requested direction and screening guide.
Sol inspected the five all-color sheets, stock comparison, matched before/after
and all-eight-facing red/yellow contact sheet. This is self-review, not author
acceptance or an independent art verdict.

Source checks, figures and receipts are review evidence. Keep all four items
open until the author's appropriate source verdict and later installed-version
in-game acceptance exist. No live correction or acceptance is inferred here.
