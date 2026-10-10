# R75 stiff mounted rider — R76 correction

Exact author complaint, protected native scene and GIF hashes are frozen in
intake.json. R75 has FAILED native review, was never installed, and is retained
unchanged; R74 relaxed idle approval still stands. No game/session evidence
applies to this offline animation correction.

Observed cause: R75 transports the complete fixed rider through the horse's
Torso2 frame. Its lower back, chest and neck remain at constant local angles,
passing the complete 12.65° saddle-pitch range into the head. Its old grip and
geometry checks pass because they check attachment/clearance, not head/trunk
coordination. Those passes never established good rider motion.

The candidate retains the full human-authored CC0-derived horse stride and
adds small coordinated counter-pitch at three spine joints and the neck.
Pelvis, legs, fingers and calibrated arm controls retain their source bases.
Only the trunk/head chain rotates; no body translation/stretch, wrist edits,
cloth resimulation, shader changes or game installation is authorized.

Reference: Olivier et al. (2017), *Head Stability and Head-Trunk Coordination
in Horseback Riders*, DOI 10.3389/fnhum.2017.00011. Their simulator gallop
measurements support head/trunk/pelvis coordination, but do not prescribe this
unit's joint weights or prove its motion. The correction is our limited
adaptation on the existing complete action, not human mounted mocap.

Regression: measure actual source and candidate head fore/aft travel and pitch
over 65 half-frame phases. Source is the negative baseline; candidate must
reduce pitch by at least 60% and fore/aft motion by at least 20%, retain exact
saddle/leg/finger bases and the rigid palm mount, and pass the unchanged native
arm/weapon contact gates. Save/reopen and remeasure the actual candidate.
Limits are task-specific; visual author acceptance stays pending.

Discovery failure: initial inventory assumed lowercase `head`; the actual
bone is `Head`. No scene was changed. Exact failed script remains in local
R76 output, inventory_failed_name.py, and wrapper log mam_r76_inventory.
Corrected read-only discovery uses the original source's actual named anatomy.

Self-audit only. Multi-angle full-loop native rendering and author verdict
are required; numbers do not certify natural motion or general anatomy.

Preservation-check failure: the first baked candidate passed all 65 actual
saved equipped/contact/saddle phases, then an exact signature equality failed.
Actual source/candidate diagnostic found only 0.00000013 m or smaller rounding
differences in **posed** bone-length calculations. Actual bind-length change
is ZERO, with no other signature differences. Comparing Bone.length rather
than computed PoseBone.length corrects the intended rest-length check.
Exact failed programs remain in local R76 output; the native candidate is
unchanged. audit_saved.py rechecks every actual saved phase, protected meshes,
shaders, original actions and exact real-bind/control signatures. It does not
weaken contact, grip, finger or joint guards, or invent an author verdict.
