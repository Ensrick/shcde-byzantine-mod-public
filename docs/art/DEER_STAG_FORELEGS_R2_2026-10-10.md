# Adult deer/stag foreleg correction and complete app review — R2

The author accepted the previous shown R3 deer Idle/Walk and asked to extend
that correction across remaining adult deer/stag actions and update the app.
L-28-LEG, L-28-ANIM and C-LAND-03 remain OPEN for corrected-version author
verification and native integration. No game, atlas, runtime or installer change.

Companion source and formal failure review:
`../shcde-landscape-themes/art/animals/deer_leg_timing_r2/README.md` and
`FAILURE_REVIEW.md`; exact evidence is `VERIFICATION.json`. Scoped prior approval
is `AUTHOR_APPROVAL_R3_2026-10-10.json`.

Both adult species have eleven review clips. Six standing/gait clips use the
approved fixed-length solver with bounded unreachable-target projection. Death
and ArrowDeath share a separately smoothed full fall, original chest arrow and
blood. Three approved rest actions/videos per species are retained exactly.
No standing IK is imposed on folded/fallen limbs. Original geometry, UVs,
weights, rest skeleton, materials, antlers and original actions are preserved.

Every complete selected action was reopened for eighth-frame skeleton and
quarter-frame skin checks. Regression gates pass for original-action integrity,
native lengths, unit scale, floor, angular impulses, foreleg skin stretch and
arrow floor. Relative gates do not certify original localized defects; not all
maximum hoof-downward speeds decrease, and original folded/hindquarter skin
risks remain disclosed. Motion approval still requires the author.

The updated offline app is `Downloads/Byzantine Animal Review App/index.html`.
Refresh an already-open page; its header identifies R2. All74 clips remain,
with16 revised adult deer/stag clips and58 exact retained clips. Both fixed
angles and every source frame are encoded, with final death holds. Playback,
slow speed, frame steps, phase sheets and SHA-bound review notes remain. Old
notes for changed hashes are archived rather than applied to new videos.
The old app is backed up before replacement. Fawn correction remains separate.

Original source restrictions remain: WildMesh DEER CC BY-NC4.0, Quaternius
Deer/Stag CC0, original recipe public licence UNDECIDED. Local personal preview
only. No public asset redistribution permission or in-game acceptance inferred.
