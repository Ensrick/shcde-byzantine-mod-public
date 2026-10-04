# Sentinel direct down shot R31

Request: go straight to the selected up/down aim instead of drawing level then changing height.
Frozen native source: R30 scene SHA256 333da0cd89be8bdd698c1440d6c9a5a73b14fa1df5ed6631774d009d3bc418c2, retaining R27 level/R29 upward/R30 downward. Shared action: saved R27 level, bow law: accepted R29 bow.py SHA256 219d3514e87d54bf5b3fbd95db41cbc7a958303ab6b90dd33eb09e1186f14c8e.
Allowed: shift connected three-spine aiming bend into raising/nocking/drawing; remove separate 0.6s level-to-angle interval; synchronize native body/prop channels. Target -20 degrees relative to level. Recovery and endpoint protected.
Protected: all 172 prior actions, original model/material/UV/weights/rest/mounts, original finger/local arm/leg channels, face anchor, bow-local draw, accepted recurve law. No sprite export/install/game input.
References: historical original Quaternius source inventory and rejected KayKit firearm audition retained for provenance; original human references in R29/R30 cases are bounded pose context. This is a requested local timing correction, no new donor or claim of human motion ground truth.
Checks: fresh native save, protected channels vs source, accepted endpoint vs saved angled source, half-frame equipped contact/shaft/sole/bow audit, complete fixed-camera review including recovery. Pending author review.

Initial earlier downward preparation was rejected by equipped checks: bow/outfit crossings around1.283-1.308s while nocking. Final correction delays downward bend until after nocking1.425s and reaches target1.870s during the draw, before full draw2.050s; no level-aim hold. Same clearance selections/exclusions/tolerances retained.
