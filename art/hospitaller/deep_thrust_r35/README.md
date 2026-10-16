# Deep Chamber Thrust R35

## Current State

Author "Good! Next?" on2026-10-16 approves the shown T bare thrust/recovery
body preview. Exact candidate/media and exclusions are recorded in
`author_verdict_20261016.json`; the two shown GIFs are preserved with SHA256
readback outside disposable review storage as approval evidence. Cloth, the
inherited precision gate, combinations, full bank and game remain OPEN.

On2026-10-16, storage Retention/Check passed and T scene8cdaa32c completed
single-agent inspection of all37 chronological phases in six views plus the
same-camera R34 comparison. The level blade, actual backward preparation,
forward extension and recovery are visible; this is not author acceptance or
proof of natural movement. Current review: `C:/CodexArtReviews/hospitaller-thrust-r35`.
See `checkpoint.json`. `pending_checkpoint.json` preserves the earlier blocked
state; the initial storage-cleanup gate was not bypassed.

Editable scenes, frozen recipes and112 source/evidence files were moved with
SHA256 readback to `D:/CodexPreservedAssets/20261015/hospitaller-deep-thrust-r35-project`.
Its `source_map.json` maps historical paths without altering frozen receipts.
Current PNGs were moved to C for finishing after the storage gate. Full-frame
intermediates are removed after verified GIF/sheet readback; editable scenes,
frozen records and required metadata remain outside disposable review roots.
The prior E raw frames/composites were also removed after its GIF readback.
Author review, the inherited donor precision gate, fresh garments, joins,
variants, export and in-game verification remain OPEN. Nothing was installed.

X-ORDERS-03 remains OPEN. R34 is AUTHOR REJECTED for inadequate blade preparation
and travel. Preserve commitfa38de46d3 and scene8afe88ed3c9326825253609f7f136abc72902fc52453cfb6560b4be8aa309ab4.

Author: "Now the he doesn't ready the blade properly. It's barely brought back
at all. You seem intent on reducing the distance he uses to thrust?"
"The blade appears almost to never move at all, like he's jest stepping forward
and straightening his arm a bit."

Latest direction after the E comparison: "The rejected one was closer, but his
blade doesn't stay straight and he doesn't pull back the weapon for the stab".
The level blade and general posture of R34 are the reference; E's raised blade
is not the requested correction.

## Contract

- Restore a visibly deeper draw-back beside the sword-side hip before the drive.
- Hold the blade level and forward through the drive, without a wrist flick.
- Measure actual sword travel in world and torso-relative coordinates; stepping
  alone must not satisfy preparation or thrust distance.
- Preserve the low/in elbow and progressive near-straight extension, original
  physical grasp/fingers/native bounds/assets, with coordinated whole-body room.
- Do not solve the larger travel by reversing the grip, flaring the elbow,
  shortening the model/weapon or changing the animation's original equipment.
- Review complete preparation, drive and recovery from six angles, with garments
  hidden until the body motion is correct. Existing cloth and game remain unchanged.

R34's drive travelled0.90503 in world coordinates. Its movement classifier required
only0.75 and had no minimum torso-relative windup, so it could pass despite the
author's observed weak chamber. That is a test coverage defect, not evidence of
an acceptable thrust. Preserve its logs and media; no preview/install overwrite.

## Reproduced Failure

The fresh R35 audit of the exact rejected R34 scene measures actual handle
draw-back -0.26161 and actual blade-tip draw-back -0.37625: both travelled
forward during preparation. Removing hip movement leaves tip draw-back-0.06850.
The blade's drive is only0.90503. The new action classifier marks preparation
and deep travel RED while keeping R34's passing elbow/extension subsections.
`baseline_r34_b.json` is fresh native geometry, not inferred from the GIF.

## Correction Method

The source lower body remains at its initial phase during preparation. The
forward step is retimed into the drive; its exact source clock is recorded.
Pelvis and chest rotate the sword-side shoulder rearward to make room for a
direct rearward hand target. R34's front-of-shoulder wrist-Y square root forced
the weapon forward even during preparation; it is not used for the chamber.
The current chamber is behind the shoulder by0.25, deriving its elbow flexion
from the unchanged limb lengths. The blade stays level through the drive and
the hand extends toward the existing low8deg finish. The original closed fist
and physical sword mount are unchanged. Arm, body and foot controls are
reconstructed analytically. T uses output121->143.5 preparation,143.5->157 drive,
157->193 recovery; the explicit source-body clock is separate from output timing.

A/B showed why valid key poses are insufficient: A stopped at145.75 with no
native wrist fit; removing the drive palm-roll bell produced valid poses there,
not a complete continuous action. B/C then stopped at148 despite185 native valid low-elbow
poses because the additional80deg elbow-guide preference was treated as a hard
anatomical bound. C's guide error minimum was84.30deg. D kept the guide moving
down/forward, treating its direction as an optimization preference, but the
full native path still failed at148. The fine145.75 pose grid showed that a
3deg blade-pitch increase connects the feasible palm/forearm alternatives.
E raised chamber pitch32->36deg and retained a smooth15deg palm-roll bell.
It completed but failed167 forearm/torso samples and was shown only as a
disclosed intermediate. The author prefers R34's level blade; do not promote E.
F->M bounded probes retain the original native guard while testing a level
blade, direct chamber and whole-body space. M had valid native poses at the
middle but every elbow exceeded the unchanged0.30 outward action cap. A
bounded middle-phase torso sweep found that10deg additional shoulder/chest
advance, leaving the hip heading unchanged, provides native low-elbow poses
without sampled forearm/torso intersection. N applied that additional rotation
as a smooth drive-only bell, but failed the next quarter phase147.25. Q's20deg
version failed148.5. O/P's early forward-hand interpolation either exceeded
the fixed link reach or failed low-elbow fitting; they were not completed.
Those failures are preserved, not promoted as fixes.

S removes those added lateral root/yaw pulses. Chest and hips advance smoothly
from the rearward chamber toward the R34-like square finish. Instead of a
straight world-space hand chord, the shoulder-relative hand direction follows
an arc while its reach is computed from fixed link lengths and a smoothly
opening114.42->8deg elbow. This couples the arm path to the moving shoulder
and makes the extension explicit without pitching the blade. The nine-phase
probe found native fits and zero sampled forearm/torso intersections at every
phase. S completed and passed the actual draw-back/drive/level-blade classifier,
but the full equipped audit found68 contact phases, predominantly the
crossguard against the coat, plus four right-forearm/torso phases. Its maximum
speed17.95283 was traced to the left leg at147.75, not the right-arm path or
recovery. S is not a completed correction.

T moves the chamber hand0.25 farther out alongside the hip, keeping the
original grasp. The sampled guard/body and forearm/torso counts are zero at
all nine probe phases. It uses a symmetric32/36 control-clock scale and a cubic
source-step ease instead of double-quintic retiming; the native body-only speed
preflight measures14.00539 against the unchanged15deg half-frame gate. The
whole action stays121->193 at30fps. These bounded probes are not proof of a
complete corrected motion. Native feasibility, path
continuity and equipped geometry are checked separately on the saved candidate. Original
anatomical limits, low-elbow gates and the complete native quaternion-step gate
are still hard and unchanged. This is not a widened anatomical profile.

The saved T native audit measures handle draw-back0.957934 world/hip-relative,
tip draw-back0.843292, drive2.124568 world/1.612393 hip-relative, and blade
forward alignment>=0.99999994 throughout the drive. Elbow105.5555->7.9999deg,
outward<=0.211483, final reach0.997594. All289 equipped samples have zero
contact failures and original asset deficits; maximum half-frame-equivalent
joint speed14.005394, original physical mount difference3.8147e-6 and ready
return error0. The overall equipped gate remains FAIL on its inherited
donor-ankle precision comparison5.7583154e-5 versus unchanged2e-5. Do not call
that gate green or export this body preview. Fresh source-foot comparison,
native negative fixtures, full RGB review and the author's verdict are separate.
The separately mapped saved-source protection audit measures zero protected
raw-control difference, source-foot position error1.2097394e-5 (PASS2e-5), and
three actual native guard mutations rejected. This does not waive the earlier
donor-precision gate or establish whole-foot surface contact or author approval.

Exact rejected A/B recipes, C/D effective builders/controllers, failed logs and
probe results are preserved in the owned work root. No saved failed scene is
relabeled as a completed attack. The guide's actual deviation and full visible
motion must be reported, not concealed by a native-pose pass.

## Verification

The action audit measures the actual evaluated handle and blade tip in world
space and relative to the hips. Both preparation and drive must contain arm/
weapon movement independent of the step. A folded finish, flared elbow,
backwards tip progression or changed native equipment/constraints remain failures.
Blade alignment must exceed0.9995 forward throughout the drive; the additional
tilted-blade classifier fixture must fail, independently of its travel distance.
Synthetic classifier cases are distinct from actual native guard mutations and
equipped surface checks. Numerical checks do not establish motion quality.

Render with the same fixed11.2 orthographic camera,400x480 native RGB frames and
timing as R34. The comparison uses one fixed crop shared across both entire
actions, no per-frame recentering, no timing shifts and no repaint. Review all
37 phases/six views as well as this enlarged side comparison. Fresh garments,
joins, variants, export and game acceptance remain separate and OPEN.
