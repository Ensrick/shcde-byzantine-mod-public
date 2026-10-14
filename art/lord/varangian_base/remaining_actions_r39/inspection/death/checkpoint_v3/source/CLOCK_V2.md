# Death actor clock, V2 preparation

V1 remains frozen and was never run. It used source frames 0–162 at 30 Hz.
The current cloth manifest requires 60 Hz with integer frame keys. V2 must retain
the complete 5.4 seconds, rather than changing FPS alone or shortening the fall.

Import only the accepted complete `Varangian_Danish_Forward_Fall_R4` action from
the exact R9 death scene, copy it, and multiply every key and both Bezier handle
time coordinates by two. Values, interpolation, handle modes, original source
action and full rig/model remain unchanged. Compare all original key/handle
coordinates exactly and each curve at all 649 native half frames. Current main
rest and parents are already identical to the original source; this needs no
retargeting. Actual 325 source-equivalent evaluated body poses remain a separate
native check. Any later floor corrections must be new, explicitly declared
action changes, never represented as exact original world motion.

The current arm/mace plan's source half frames 0, 0.5, …, 162 map to native
integer keys 0, 1, …, 324. The left grasp is required through native 42 and
retreats over 42–48; the right grasp is required through 48. The weapon blends
over 48–60 and uses the complete original sampled world drop from 60. Its
original current hand parent and inverse stay intact. Native half frames add
between-key guard checks, making 649 poses in all. Cup closure and matrix samples
do not certify a continuously enclosed grip or continuous collision clearance.

Final held poses are tested at 325, 354 and 444. Fresh corpse-floor cape and
production multi-angle previews follow an actual equipped-floor-safe body.
The eventual in-game 2.1-second traversal and 4.725-second corpse cloth hold are
separate later derivatives. No actor manifest can be published before a real
native scene and its receipts exist.

The new outfit is not floor-safe merely because an earlier source fall was
approved. The source used an outfit-dependent root lift, and the current rigid
transport diagnostic found up to 54 mm helmet, 55 mm weapon and 122 mm right
bracer intrusion below today's ground. These require actual original-source and
current-equipped floor witnesses before minimal action-specific corrections.
Do not lower the floor, silently lift the entire Lord or relax the floor gate.
