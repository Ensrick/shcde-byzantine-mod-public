# Border Rider R18: retain the original fist and correct the upright grip

**Rejected for the remaining pinky deformation.** R19 found that "original"
below meant the inherited experimental B3 wrap, not the source standing fist.
The R18 preservation measurements remain valid for that comparison but do not
establish preservation of the actual source hand. See [R19](SOURCE_FIST_R19.md).

Author rejected R17's visible grip: "Looks like you warped his fingers/fist
a bit." Inspection confirms a real fitting defect, even though the hand mesh
and all finger poses stayed unchanged. R17 forced the handle across the fist's
natural gripping axis. The 60 mm grip-region exclusion hid the severe contact
problem from the earlier body/equipment checks; those checks were insufficient.

## Diagnosis and correction

The evaluated hand has zero coordinate delta between the original R16 and R17
poses. A new per-region sampled 31 mm cylinder audit nevertheless finds up to
12.87 mm of handle intrusion in R17, including the palm, index and lower fingers.
R16 also has inherited pinky intrusion (about 5.23 mm), so it is preservation
history, not proof of a perfect grip. A small bow-only translation search could
not remove the new deep intrusion while retaining contact on the finger regions.

Instead align the complete forearm/grip:

- Turn the left forearm about its own elbow-to-wrist axis by about 21.6 degrees.
  Keep the shoulder, elbow and wrist locations fixed; retain the original wrist
  and all 20 finger-local matrices. No finger sculpting, curling or scaling.
- Carry the source hand and its existing prop mount together. The actual
  knuckle row now stands almost vertical (about 0.63 degrees residual).
- Apply only a 1.58-degree final upright handle correction and a 110-degree
  string-side roll from R13. No grip translation, bow geometry change or
  rebuilding of the accepted body/kit. The string remains on the inner side.

This changes forearm pronation, not the fist's shape. It is a bounded candidate
pose change, pending author review; the original R16 and rejected R17 are preserved.

## Checks and coverage

32 existing idle samples preserve all stored protected meshes/materials and
source files. Compared in hand-local coordinates, the evaluated left hand differs
by at most about 1.04 micrometres of numerical error, not a visible deformation.
The wrist has negligible floating-point position delta; original wrist/finger
local matrices remain unchanged. Unrelated bones stay fixed, and forearm/body
triangle contacts do not increase from the baseline.

The sampled cylinder audit now finds no vertex penetration deeper than 2 mm;
maximum measured depth is about 1.965 mm, with near-surface contact at the palm
and all four finger regions. The thumb's lack of direct shaft contact is inherited
and reported, not described as perfect thumb wrapping. Zero tested bow/string
contacts with outfit, horse, tack, quiver or spear, zero string/hand contacts,
and zero bow/hand contacts outside the 60 mm grip region across those samples.

These are finite vertex/cylinder and triangle checks, not watertight surface,
pressure, continuous-motion or animation-quality proofs. The close real Cycles
views remain the visual gate. No sprites, installation or game/desktop launch.

## Review and reproduce

Use `art/varangian/gear/run_blender.ps1` with the original uniform-scale humanoid
scene, a unique `-Tag` per step, and scripts in this directory:

1. `bow_grip_r18.py -ScriptArgs fit`: compare the unchanged hand and audit the
   rejected upright fit; bounded bow-only search kept as failure evidence.
2. `bow_forearm_fit_r18.py`: calibrate the real forearm/knuckle axes, preserve
   source wrist/fingers, and inspect sampled fitting candidates.
3. `bow_grip_proof_r18.py`: independently check the chosen 110-degree/no-shift
   candidate through all 32 poses and render actual grip/arm comparisons.
4. `compose_bow_grip_r18.py` with workspace Python/Pillow: labelled comparison
   layouts only, plus tracked `bow_grip_r18_receipt.json` with inputs and checks.

Output: `art/border_rider/review/bow_grip_r18/`. Three close grip angles, a wider
arm comparison, and an isolated hand-only diagnostic show the actual source
shape. The hand-only view hides all other meshes transiently; no scene is saved.

## Hardening the fitting process

The allowed grip-contact region is not a blanket pass. Measure depth and positive
contact inside it, name each affected finger/palm region, and inspect an actual
close rendering. A rigid prop can make an unchanged hand look mangled by cutting
through it. When an upright weapon conflicts with the fist's natural axis, first
investigate a whole-forearm pronation that preserves the source finger shape;
do not force the handle crosswise or hide the problem behind unchanged-mesh hashes.
