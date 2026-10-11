# R90 rejection and R91 fitting investigation

Author: “Compare his head's position from before to where it is now. I think
the Scale Mail wasn't applied correctly.” Then: “The shoulders on teh scale
are hanging down low.” R90 narrowed the response to a local collar gap. That
was insufficient; its positive front-opening ray diagnostic did not establish
that the full upper suit fit the unchanged rider. R90 is frozen and withdrawn
as a complete-fitting answer; it is not erased or described as approved.

R85b/R89 actual geometry and rig measurements establish that the head was not
moved. Original lamellar shoulder-envelope tops are about 2.083 m; inherited
scale cap tops about 2.024 m left and 2.039 m right in the same frame. These
are current assembly measurements, not general human proportions. R91 fits
the upper garment toward this measured envelope instead of moving the head.
Direct donor-geometry preservation alone in R88/R89 was insufficient because
compatible rest frames do not establish a good garment placement under the
recipient's pose.

One JSON analysis incorrectly applied a 4,304-element original-vertex boolean
mask to a 3,381-vertex evaluated mesh and raised an IndexError. The original
lamellar object's Mask modifier changes the evaluated topology. No scene was
mutated. The comparison was corrected by selecting on actual evaluated world
coordinates. Future raw-to-evaluated correspondence must be explicitly mapped;
matching object identity alone does not imply vertex-index correspondence.

The first in-memory fitting trial began with verified nonempty component
selections but without the required labeled selection image. R91 source
selection proof was generated and inspected before the production candidate
save. Do not represent this as following the visual-selection gate before the
trial. Future trials must include that proof first.

Verification numbers protect preserved work and delimit operations; they do
not certify author acceptance or all animation contacts. Original upper-arm
and underarm seams require complete-action review after static fit approval.

Second-pass scope review identified 22 bracer-top vertices within the sleeve
falloff, alongside the 186 sleeve/trim vertices. The original comment saying
the entire bracer remains fixed was inaccurate and corrected; its distal cuff
does remain outside the positive falloff. This is disclosed adjoining-edge
fitting, not a change to the rig/hand or a separately redesigned bracer.

| Acceptance condition | Evidence / remaining gate |
|---|---|
| Shoulders no longer hang low relative to unchanged head | Original/candidate native true-side and quarter renders; author verdict pending |
| Head/helmet/fists, rig/actions, kit/horse preserved | Exact baseline signatures before save and after reopen; receipt records actual results |
| One coherent upper-outfit change, fixed lower suit | Exact unselected coordinates, topology/UV/weights; local selection recorded |
| Original colors/wear remain, all ten finishes available | Original material/packed-image signatures and ten saved binding sets |
| No clipping introduced through complete actions | Not certified; full-action contact/render review remains open |
| No game/source Cataphract/desktop interference | Private headless candidate only, installed=false |

Findings: F1, visible high-severity upper-suit fitting defect, reproduced in
original side images and geometry; correction proposed in R91, author review
open. F2, medium-severity process defect: exact donor preservation was mistaken
for recipient garment fit; corrected scope and separate static/motion gates.
F3, low-severity diagnostic indexing error: evaluated topology mapping required;
corrected analysis without scene mutation. This is a single-agent self-review,
not independent review. Geometry measurements support the garment-placement
cause with high confidence; they do not establish all-action clearance.

The first `compose.py` invocation began after the last PNG existed but before
the rendering process had finished final source hashing and written its
receipt. It raised `FileNotFoundError` for `design_r91/render_receipt.json`;
no compositions or scene modifications were written. The successful retry ran
only after the owned render runner exited zero. PNG existence is not the
render-completion gate; require runner completion and its verified receipt.
