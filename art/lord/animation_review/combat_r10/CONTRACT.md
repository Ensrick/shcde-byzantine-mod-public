# Lord combat stance — R10, 2026-10-02

Author: "Excellent, now let's see a combat stance." This accepts the visible
R9 lower carrying pose, not its documented armor clearance or complete motion.
Preserve `../carry_r9/translation/Lord_R9_Lowered_Carry.blend` at SHA256
`d8ce0e59afe9d8c37e8c1439543ad26d75d61900af532ef98e3ba058c24057eb`.

One separate static combat-ready pose: broader planted stance, modest knee
flexion, upright upper body and raised two-handed mace. Human-authored posture
reference is Quaternius CC0 UAL1 `Sword_Idle`; inspect the actual source before
adapting it. No new attack or animated transition is requested yet.

Allowed: full body pose needed for the stance, both bounded native arm chains
and the rigid mace transform. Preserve original fist geometry/finger local
poses, hand scale, mesh coordinates/UVs/weights, equipment shape/materials,
muted mace gold and existing actions. Keep original hand-to-haft registration
and spacing. No joint stretch, guessed hinge roll or bypass of native bounds.
Dependent rigid equipment must follow the actual pose; flag fixed cloth rather
than falsely claiming a new simulated drape.

Validate nonempty hands/foot regions, native arms and actual sole support,
protected asset/action fingerprints, equipment contacts and all-angle actual
saved-scene renders. New pose-specific artistic checks are distinct from
anatomical limits and must not be used to justify broken source joints.
Review front, true side, quarter and uncloaked full arm chains, with matched R9
comparison. No geometry/material editing, sprite export, runtime, game launch
or desktop control in this pass. Stance author review pending.
