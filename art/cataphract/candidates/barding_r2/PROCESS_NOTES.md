# Connected armor: local procedure and safeguards

This candidate is an experiment awaiting author review, not an established
quality benchmark. The horse's human-authored mesh supplies fit and anatomy.

1. Inspect evaluated geometry and actual anchors. The old skirt had twelve
   separate rigid islands; smoothing those alone could not make it continuous.
   Use the verified suspension path to construct a dense connected U-surface,
   keeping the tail opening and fixed upper suspension explicit.
2. Build shape before physics. Show the complete horse, chest, flank and tail
   opening in matched stills. Cloth cannot repair disconnected topology or
   compensate for a wrong initial fitting surface.
3. Keep small metal pieces on one backing. Here lamellae are surface relief
   over a stiff backing; only the backing is simulated. Preserve the human and
   horse rigs and source motion, with new armor objects given semantic names.
4. Skin the suspension to the actual horse. The moving pins and collider use
   a private action copy. Use the corrected outward-normal horse collider,
   not an unverified inside-facing surface. Pin the upper rows, leave the hem
   free, disable wind/turbulence, and evaluate native Cloth sequentially.
5. Do not change modifier visibility during that sequential evaluation. A zero
   motion report with a moving input is a failure needing diagnosis. Disable
   downstream thickness once before the bake, and restore it once afterward.
6. Record raw solver output separately from a corrected delivery loop. More
   settling did not eliminate drift in this local trial. Endpoint drift was
   removed using a smooth bounded post-bake correction; pin correction is zero.
   Check contacts and stretch **after** the correction. Position closure is
   not a guarantee of matching endpoint velocities or physical accuracy.
7. Keep the head fit separate. Head-weight dominance is not a reliable mesh
   segmentation at blended neck/brow seams. Bound the intended profile in the
   actual Head frame, query the original full surface, fail on missing rays,
   and verify eye/ear/muzzle openings visually. Bind new rigid armor to Head,
   preserving horse weights and geometry.
8. Verify all output poses, compare protected source geometry and complete
   rider matrices, then reopen the saved proof. Report actual sampled coverage
   and untested gaits/actions. Do not describe a contact count as visual approval.

Implemented: connected topology, named object/modifier roles, pinned/backing
controls, static source-mesh hashes, twelve-phase rider-matrix comparisons,
sampled triangle contacts, native simulation, bounded loop correction, recipe
fingerprints and fresh saved-model checks. Not implemented: arbitrary-gait
armor solving, individual lamella dynamics, continuous collision certification,
physics-based gold/horse-variant validation or a production exporter integration.
