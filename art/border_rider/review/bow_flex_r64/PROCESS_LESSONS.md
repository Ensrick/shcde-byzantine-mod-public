# Equipment deformation lessons — R64

These are scoped implementation details, not proof of a general animation tool.

1. **Classify the defect from actual geometry.** The shooting head was a constant
   radius capped tube, not a tapered head. Do not replace whole arrows or edit
   their aim to disguise that. Head region is material 1; shaft/fletching are 0/2.
   The new head alone has a steel material. Compare non-head material geometry,
   not just low-Z vertices: the shaft's top overlaps the head's socket range.
2. **A string is coupled to the actual bow limbs.** Measure its full polyline,
   including its resting recurve contacts; do not measure only tip-to-tip distance.
   Keeping fixed tips while moving the nock produced 27% apparent stretch here.
   The implemented geometry solve preserves the working-limb centerline lengths
   and grip, maps limb tips/belly points consistently, and solves fixed string
   length. Cross-section widths and original UVs remain on the copied native mesh.
3. **Bound the solve in its valid contact domain.** A large arbitrary bracket
   folded a tip past the early high nocking point and invalidated the upper/lower
   hull order. The revised solver brackets from brace outward and stops before
   crossing that point. It raises on infeasible targets rather than altering an
   approved hand/arm target or silently stretching the string.
4. **Contact state is authoritative.** Only nocked phases 9–21 may load this bow.
   Legacy lift/return hand-space carry also moved an already released nock; this
   would pull the bow again during recovery. Inactive phases use the actual
   braced bow-local string point. A later source with different contact states
   needs its own mapping; do not reuse these phase numbers universally.
5. **Keep review isolation separate from posing.** Hiding all body equipment
   before calling a full pose helper tripped its preserved-quiver visibility
   guard. The isolated before/after equipment diagnostic now only swaps the
   bow/arrow data and rebuilds that string, without calling the full pose helper.
   Visibility and transforms are restored before the next real action pose.
6. **Native scale needs a real low-resolution render.** Render at the documented
   GAME_PPM (57.37) under the existing lights; a scaled-down close render isn't
   native proof. Direct-front archery hides an arrow pointed at the camera, so
   include side/quarter samples. Nearest-neighbor enlargements are labeled and
   never used as production art. Actual in-game acceptance remains pending.

The initial bracket failure and review-isolation assertion were harness failures,
not accepted alternatives. A six-pose render reached completion but its receipt
serialization exposed a NumPy boolean; the fresh complete review converts it to
a Python boolean and must pass before any candidate is reported complete.
