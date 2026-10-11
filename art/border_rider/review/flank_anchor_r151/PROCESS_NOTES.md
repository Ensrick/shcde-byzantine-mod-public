# R151 correction contract

R150's passing surface/rigidity tests did not protect the lower endpoint's
anatomical side. The actual failed native scene is the RED fixture; the new
saved scene must measure its endpoint in the horse/tack frame at every sampled
phase, not merely pass a right-shoulder check at rest.

The R147 actor is the source. Canonical spear geometry and original animations,
fists, materials, packed textures and cloth are protected. The new fitting is
rigid reconstruction with keyed support, not a physical spear simulation.
Upper contact is allowed to slide; the lower endpoint is the fixed reference.
Standing matched clocks do not establish independent riding-clock safety.

Initial low-butt probes failed cloak clearance. Search A also contained a bad
rear-region assumption: local cloth shoulder Y actually ranges -0.367 to
-0.009, so a Y>=0 region test selected no shoulder surface. Native measurements
expose that rather than silently loosening the selection. Search B corrects the
region and still fails several phases. Search C raises the butt to the right
hind flank and reruns the same original-mesh clearance path. All results remain
separate files. Any subsequent native/visual failure remains open.

Review must show the full horse and complete shot/recovery from fixed side,
rear and front-quarter views with original materials. Numerical checks are
preflight only; the author judges height, contact and natural movement.
