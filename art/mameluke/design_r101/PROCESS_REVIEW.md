# Wrist fitting lessons from the R100 rejection / R101 investigation

1. Zero armor/hand triangle crossings can be achieved by separating them. It does
   not establish a fitted sleeve. Include an actual wrist-opening fit proof.
2. Check the rendered visibility mask before creating replacement geometry. The
   original source wrist here is continuous; a mask removes some of its faces.
   Restoring local native visibility differs from adding duplicate raw-face patches.
3. An anatomical selection's boundary can be artificial. Check edge face counts
   on the whole evaluated mesh before calling it a garment or wrist boundary.
   The filtered 52-edge hand loop included 13 artificial edges; the real global
   mask boundary has 57. Neither loop was a useful simple circular wrist profile.
4. Fit the cuff against the complete original native wrist section, while preserving
   the original hand/finger geometry and pose. Bone centers are a reference frame,
   not proof of a garment's center or the occupancy of a masked opening.
5. Fit the padding and armor together. Moving only the outer cuff exposed an
   incorrectly aligned original inner fabric edge in the early trial.
6. Inspect a quick native close proof before expensive full-motion checks. Reject
   obvious holes/scoops even when numerical checks pass. Then compare against the
   actual source at all motion phases and repeat on the saved/reopened native.

These are verified local observations and a scoped candidate recipe, not a general
anatomical solver or a guarantee for other animations. Author review is separate.
