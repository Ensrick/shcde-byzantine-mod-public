# Carry an approved fitting to another action without carrying its motion

The downward source is not a copy of the forward animation. `preflight.py`
compares the actual original coordinates, full deform weights, topology/UVs,
rest rig and object/armature bind before permitting the approved local deltas.
The transfer touches only the recorded coordinate/weight IDs. Original fist
coordinates and deform weights are protected; the80 changed hand-group entries
are only the original glove's non-deforming visibility mask. Helmet material
graphs are read from the approved source, not recreated from guessed colors.

The clasp's49 barycentric body anchors can be reused on this exact topology;
the forward transform keys cannot. `clasp.py` evaluates the actual downward
body and bakes a separate rigid attachment action. It stores the downward
body cache too. Fresh saved checking compares against that cache, never the
forward body motion.

Fitting samples are a proposal, not a contact certificate. Trial A passed its
49 planning rays but failed the independent401-quarter-frame actual disk/body
geometry test. The retained reproducer identifies a measured2mm normal seating
allowance at the failed phases. Trial B applies a constant allowance, preserving
shape, thickness and motion orientation rather than reacting with a pop.
The original failing gate is retained unchanged for the saved B readback.
This allowance is specific to this source; it is not a default for every clasp.

All actions, original meshes/UV/material graphs/rigs and attachment state are
compared after saving. The body's91 affected collar edges are also measured
through201 native phases against the unchanged scoped stretch guard. Numerical
passes still require complete native-time material playback and multi-angle
inspection, followed by the author's review. No sprite or game acceptance is
inferred from a source-fit check.
