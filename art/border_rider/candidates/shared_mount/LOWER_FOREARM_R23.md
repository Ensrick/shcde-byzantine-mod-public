# R23: visible elbow opening and removal of reins

Rejected wrist orientation: the author subsequently directed the hand and bow
to follow the forearm, instead of holding their actor-space orientation fixed.
[R24](FOREARM_FOLLOW_R24.md) keeps the elbow opening and removed reins, restores
R22's wrist-to-forearm relationship and lets the bow rotate with that chain.

Author: reins in the hand are unnecessary and the arm did not appear to move.
Clarification: the wrist/bow **did** tilt inward. Preserve that accepted facing.

Start from R22. Open the internal elbow angle another 18 degrees around the
fixed elbow pivot; shoulder and bicep remain fixed. The hand moves visibly down
the forearm arc, below elbow height. Restore the exact R22 hand orientation at
that new location so the bow's accepted lean, string-side roll and source fist
remain unchanged. No bone scale/length changes, finger edits, independent bow
turn or shoulder lowering. The earlier socket is preserved.

Remove the reins in the candidate frame data (`reins=[]`), producing an empty
reins mesh after each ordinary frame application. Hide that empty object in
viewport and renders as well. Keep bridle, bit, saddle, spear sling and all
other kit unchanged. Do not edit or delete the original production builder.
Future approved action/export recipes must use this candidate policy; merely
hiding a review object is not an installed change.

## Evidence

32 idle samples check independent source-fist shape; unchanged segment lengths
and tail-to-head gaps; fixed shoulder/elbow and unrelated bones; unchanged bow
orientation; and zero reins vertices. Record sampled outfit/forearm and bow/string
equipment contacts, including inherited grip contacts. The automatic visible
change gate requires at least 50 mm of further hand descent from R22 and at
least 10 mm below the elbow in every sample. It is a geometric visibility aid,
not an anatomical-quality certificate.

Review compares the exact R22 and R23 poses from a fixed front, left and
three-quarter camera using actual Cycles materials and sprite lighting.
Run `lower_forearm_r23.py` headlessly with the uniform-scale source scene through
`art/varangian/gear/run_blender.ps1`, then run `compose_lower_forearm_r23.py`
with workspace Python/Pillow. Outputs:
`art/border_rider/review/lower_forearm_r23/`. The tracked receipt records hashes,
joint positions, hand descent and contacts.

Author review pending. Bow tilt is accepted for continuation only; source
mount fitting, shooting and riding gait reviews remain pending. No assembly
save, sprite export, installation, game launch or desktop control.

Completed review: first sample opens the elbow from 94.1 to 112.1 degrees.
The hand descends 69.7 mm from R22 and sits 31.0 mm below the elbow.
All 32 samples pass the rigid source-fist, joint-length and empty-reins checks.
Sampled forearm/body and bow contacts outside the existing grip remain zero.
Front, side and three-quarter renders visibly show the lowered hand and absent
reins. Keeping the accepted hand orientation while lowering the forearm increases
the metacarpal/forearm angle from 28.9 to 46.9 degrees in the first sample;
this is recorded for author review, not certified as an anatomical limit.
