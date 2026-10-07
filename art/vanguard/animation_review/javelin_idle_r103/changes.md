# R103 relaxed idle with javelins

Body source: approved R37 complete relaxed look-around idle (6.5 seconds),
`4567c8fc6f7d83e122175f2709e630082dc10f52b0fe7cf942fc65653f5d659f`.
Appearance source: approved R102 equipped sprint scene, current armor/helmet,
`cb3b1cf7d6e2cfd0ec6460ff43fcea7769dc99b8afa2e77c2b9bfd4dcaca9f2b`.
The underlying idle reference is Quaternius UAL1 `Idle_Loop`, CC0; the approved
R37 motion layers small coordinated idle offsets and slow, paused head glances.

All 65 source body bones have exactly matching rest matrices and hierarchy on
the current review rig. Copy the original idle action, retaining its full curves,
handles and interpolation. The one existing right-forearm skinning bridge remains
at an identity local basis. Original hands and fingers are preserved. Garments,
geometry and materials remain unchanged. The final carry fit permits only a
four-degree forward swing at the left shoulder; the elbow bend, wrist-local
pose, fingers and every other body-local channel stay unchanged.

Equip the current shield and actual javelins using original-fist R85 attachment
frames. The initial walking attachment orientation crosses the skirt and legs in
the lower relaxed pose; the complete 313-sample check rejected that combination.
Retain those diagnostic checks separately. Small fixed-axis turns and an upright
pair fit with the unchanged arm were tested and rejected. A four-degree forward
shoulder swing gives the lowered hand clearance for an upright pair. Rotate both
spares rigidly together around the original fist centre, retaining pair spacing;
slide only along the haft for ground clearance. The swing is applied to all four
shoulder quaternion curves AND their handles, preserving source timing and the
complete head-glance/body action. Do not alter individual fingers or the wrist.
Dense independent checking remains required after fitting.

Prepare three-, two- and one-javelin copies. The full three-javelin loop is the
review candidate. Fewer-count copies are prepared, not separately approved.
State: PROPOSED. No native migration, sprite export, installation or game launch.
