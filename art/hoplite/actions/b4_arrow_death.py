"""Offline B3 backward-arrow death with the original, smaller B2 arrow.

Run headless from the repository root with the uniform-scale base blend::

    blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/hoplite/actions/b4_arrow_death.py -- back_arrow

The B3 body, prop-release and blood-pool builder is unchanged. Outputs have their
own stage and names so approved B3 states, review frames and movies are preserved.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b2_death as d2  # noqa: E402
import b3_death as b3  # noqa: E402

assert d2.KIND_NAME == "back_arrow", "this candidate only changes the ranged backward death"

STAGE = "b4_arrow"
DATA, WORK = HERE / STAGE, HERE / "_work" / STAGE
b1.DATA = b2.DATA = DATA
b1.WORK = b2.WORK = WORK

# Reuse the B2 shaft, fletching, material and embedding exactly, while retaining
# every B3 body pose, equipment release transform and blood frame.
b3.ARROW = dict(d2.ARROW)
b3.make_arrow = d2.make_arrow

# Give the movie a unique name too; b3.main() otherwise uses its approved B3 name.
_render_mp4 = b1.render_mp4


def candidate_mp4(*args, **kwargs):
    kwargs["name"] = "b4_arrow_death_back_arrow"
    return _render_mp4(*args, **kwargs)


b1.render_mp4 = candidate_mp4
_write_manifest = b1.write_render_manifest


def candidate_manifest(state, blocks, extra):
    extra["title"] = "Hoplite candidate: B3 ranged-death fall with original B2-size arrow"
    extra["notes"] = [
        note.replace("(B2: 14 mm, 0.58 m).", "(original B2 dimensions and fletching).")
        for note in extra.get("notes", [])
    ]
    return _write_manifest(state, blocks, extra)


b1.write_render_manifest = candidate_manifest
b3.main()
