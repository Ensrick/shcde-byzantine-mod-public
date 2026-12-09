# Lord greeting cape contact correction

The author approved the three-angle R43 greeting and then asked to fix the
remaining cape intersections. The [exact approved motion](../approved_motion_preview/AUTHOR_APPROVAL.json)
is the reference for the fit, gestures, and recovery. The original saved cape
and its [failed contact audit](../preview_setup_20261208/CONTACT_FAILURE_20261208.md)
are preserved. This trial changes cape physics only and saves a separate scene.

The rejected audit counted 294 shell and helmet crossing pairs, all during
frames 42–57, plus 1,229 self pairs. Most self pairs involve the rendered rim
and the adjacent fold near the shortened front gore. The clasp attachment
point clears the helmet even while the adjoining triangles cross it. The
trial preserves both clasp pins, the tailored pattern, material, original
2 mm display shell, and the complete body animation. It increases the cloth
self-distance setting from 2 to 3 mm and the hidden helmet collider margin
from 3 to 6 mm. Only that collider uses face normals for its cloth impulses.
These are physical inputs to the fresh solve. The saved replay remains raw.

The [Blender 4.4 collision documentation](https://docs.blender.org/api/4.4/bpy.types.CollisionSettings.html)
defines the face-normal response. A larger self distance may unfold the dense
hem, but the self solver skips triangles that share a vertex. If the same
near-neighbor crossings persist, the next candidate should target the
measured folding hinges and preserve the lower cape's flexibility.

`trial.py --stage solve` freezes the input plan and separate case. The
guarded `native_worker.py` runs the existing complete preparation and native
solve, checks their receipts, and verifies the actual collision settings.
`trial.py --stage audit` prepares the original full saved-scene audit against
the new candidate and raw replay. The audit still requires zero measured
crossings for a pass. Body and cloth contact checks cover all 433 integer
phases, with 865 integer and linear half-frame replay checks. This is the
existing audit scope, rather than a continuous collision certificate.

`transport.py` adapts the maintained finite CPU Job launcher for this exact
trial. The previous launcher and receipts stay immutable. Each stage uses a
frozen scene and plan, the existing whole-host admission and runtime reserve,
two CPU threads, and a 1,500-second native wall cap. Other sessions' Blender
processes are left to finish before admission. Two 90-second admission windows
and a seven-minute checked queue closed without starting Blender for this trial.
At the final sample two unrelated Blender jobs were running and 8.73 GiB RAM
was available, below the 9 GiB entry requirement. The trial plan and 156 verified
launch input hashes are frozen for reuse. No trial solve, audit, or render ran.

`preview.py` uses the original three cameras from the approved movie. The
proposed review samples the complete action at 15 fps, including the final
pose. Any fully measured rejected result shown for diagnosis remains visibly
labelled. Perform the required retention and storage checks before review,
then inspect the movie and remove its reproducible PNG intermediates.
