# Border Rider render-pass qualification

The newer Mameluk exporter writes model-authored team weights with the color
render. Its measured eight-facing sample went from 44.83 to 30.05 seconds,
with exact color and up to two values of team weight difference out of 255.
The Border Rider uses a different held-out layer and mask sampling policy, so
the same result needs to be verified on its own sprites. [Mameluk measurements](../../../../runtime/mameluk-voice-test/TENT_INTEGRATION.md)

- `render_pass_probe.py` opens the frozen moving bow scene once and runs the
  original color and ID controls, combined team/class IDs, same-render color
  and fields, and an original color bookend. All arms keep 384px framing and
  the same pose and eight facings. The optional field uses the author-specified
  material socket in red and the geometry classes in green and blue. The
  horse's upper-layer holdout retains the original material and carries no
  field writer.
- `verify_probe.py` checks the original saved pixels, new control repeatability,
  candidate RGBA, team weight error on opaque and edge pixels, class separation,
  and actual closed-job timing. It reports differences rather than declaring a
  new palette equivalent by assumption.
- `variant_materials.py` resolves the visible shield board in the action scene
  before running the original donor checks. The fixed preview name is absent
  from all 12 existing shooting receipts. The file-based regression exercises
  the recorded names and rejects a hidden, missing, ambiguous, or incompatible
  board. `variant_pass_probe.py` uses the actual approved material recipe for
  the next native coat/shield sample.
- `variant_schedule.py` accounts for every phase, facing, coat and pattern. If
  same-render fields pass, the projected fresh-unit call count drops from
  302,192 to 178,568. This is prospective render work, and still needs native
  per-pass timings and a complete action before extrapolating elapsed time.

The existing lower-shooting art was compared to aim zero for six phases and
eight facings across each available nonzero aim. Of 480 compared pairs, 325
match alpha, 320 match the team mask and 320 match the seat anchor. None match
decoded RGBA. Reusing a lower bank across aim directions would change the
approved sprites. Exact phase reuse may still be feasible for individual
scenes using unchanged evaluated poses and appearance.

The headless diagnostic admits one action pose only. It uses the retained
Windows Job, current whole-host physical/commit checks, disk reserve,
executable and source fingerprints, a 4 GiB Job limit, two allowed CPU cores,
and a finite wall time. The historical renderer's 12 GiB stable physical
admission remains the minimum. The tiny diagnostic output stays in `_work`
and does not substitute for production atlases, a complete bank or an install.

The separate CPU ID diagnostic compares six facings, with one core, a 2.5 GiB
owned Job and a 90-second render deadline. It requires at least 8 GiB or one
quarter of host physical memory, whichever is higher, plus the entire Job
budget before launch. It allows up to two concurrent Blender processes only
under the same fresh headroom check. The natural and cancellation sleeper
checks passed, including Job membership and retained handle closure.

On December 9 the OptiX and CPU admission windows closed without launching
Blender. The last CPU attempt saw 9.09 GiB free physical memory and three
other Blender processes. No candidate render measurements are available from
these attempts. Existing art and approved donor materials remain in place.
The shared installation now has SE 2.15.2. Border Rider's selector and bridge
check ran against that installed metadata and passed all 25,882 assertions.
The full sprite bank and in-game candidate remain pending.
