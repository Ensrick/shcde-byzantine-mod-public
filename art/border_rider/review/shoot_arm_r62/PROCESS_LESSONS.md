# R62 local lessons for subsequent arm corrections

1. Measure the actual source bend plane. `br_common.hinge_limb` assumes bone X;
   this baked model's hinge is 55.8 degrees away. Its calibration/sign check
   could not detect that mismatch. Do not reuse it on this arm without mapping
   the measured rest hinge. R62's frame mapping retains original joint lengths.
2. The old wrist score explicitly discards axial rotation. Low cost therefore
   never implied a valid forearm/wrist. A raw hand-bone quaternion is also an
   unreliable anatomical reference on this baked standing/grip rig. Calibrate
   wrist-to-knuckle and index-to-pinky axes, then inspect visible geometry.
3. Elbow guide and bow grip need a coupled fit. Fixing one while retaining an
   impossible old prop path just transfers the defect to the wrist. R62 keeps
   the drawn bow path but changes lift/return where preserving it failed.
4. A greedy per-frame solution reached good full draw, yet twisted during entry
   and recovery. Retain admissible anchor solutions, choose a complete path,
   and blend connected arm-local channels through corrected transitions. This
   is a local recipe, not evidence of a universal animation solver.
5. Keep original fingers and measure the nonempty actual fist core after posing.
   Grip-bone coincidence alone is not a grip. R62 also checks source models,
   materials, other body matrices, joint connections and complete recovery.
6. Quaternion sign wraps can masquerade as a 348-degree jump. Compare shortest
   physical differences. The fresh sweep covers both keys and half phases and
   deliberately tests a bad wrist turn and the original hinge failure.
7. Never inspect stale images as current evidence. A probe overwrites its owned
   files progressively; older phases can still show the previous attempt until
   it finishes. Final review media is bound to a completed native-frame receipt.
8. Correct anatomy can expose equipment fit. Here the existing shield mount
   intersects the bow; an arm pass does not approve that board's clearance.
   Keep that failure explicit and inspect an unobstructed arm before trusting
   a shield that covers it. R62 installs no global native joint constraints.
