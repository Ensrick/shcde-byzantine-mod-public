# R118 upside-down celebration shield

Author: “No good, his shield is upside down, the right arm is fine”.

Failed source: R118 at commit 0bfe9e5a, scene SHA-256
9fe288140ab778f85f5ff94baf84ff00a0f16cf0e874dc9f776dc5ccd881fa9d.
The scene and all source media are preserved. This is a failed 3D review;
neither version has been exported or installed.

The complete Hoplite celebration was transferred to the matching original-rest
rig. Its round shield has no kite tip; preserving the Vanguard mount did not
preserve its visual upright orientation under the donor forearm rotation.
Inspection of the actual kite mesh identifies its tip at local -Z and broad
top at +Z, face normal Y. In source frame 1 the tip is at world Z 2.004 and
the broad top at Z 0.918: the failure is reproduced. The former donor/asset/
contact checks did not test this semantic direction. Self-review missed it.

Contract: correct the kite's orientation/support throughout the complete clip;
preserve the approved entire right arm and sword motion and all other body
curves, fingers, meshes, materials, timing and equipment. The narrow candidate
turns the shield 180 degrees in its own plane around the unchanged forearm
attachment origin. A full half-frame direction regression must fail on R118
and pass on R119. Reopened body/curve/asset preservation and equipped contact
checks plus complete material views are required before author review.

The new fitting and complete action remain proposed until the author reviews
the preview. Native rig migration, idle transitions, eight-facing export and
game routing remain separate open work. Review is a Sol self-audit, not an
independent technical review.
