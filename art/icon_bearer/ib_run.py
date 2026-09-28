"""Icon Bearer run: 16 phases and 16 x frames (Bedouin healer carrier, slots 1472-1599 + x), the gait an
ordinary move order shows; built like the walk (ib_walk.build).

Carrier (art/hoplite/CARRIER_BEDOUIN_HEALER.md): the run (state 101 on an ordinary move) draws slots
1472-1599, 16 phases x 8 facings, with x frames halfway between phases; about 3 updates a phase, 48 updates
(1.2 s) and four tile moves a cycle against the walk's two in 32 updates. The native run is a longer, more
dynamic stride than the walk.

UAL1 Jog_Fwd_Loop on the walk's upright layer, a steady run rather than the clip's charge: KEEP of its leg,
hip and chest motion, the hips PELVIS_UP higher than its crouch, the torso leaning LEAN deg forward. The
icon's pole is tipped TILT deg forward, the fist a little higher than the walk's; the right arm keeps the
clip's swing.

Run from the repository root (add "quick" for the checks only, "data" to save without the review renders):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/icon_bearer/outfit_icon_bearer_brass.blend \
      --python art/icon_bearer/ib_run.py
then:  py -3 art/icon_bearer/ib_sheet.py run
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ib_walk as iw  # noqa: E402
from ib_common import uvec  # noqa: E402

KEEP = {"core": 0.5, "legs": 0.55, "spine": 0.35, "neck": 0.3, "arm_r": 0.7, "arm_l": 0.2}
LEAN, TILT, PELVIS_UP = 8.0, 8.0, 0.06
RUN = dict(iw.WALK, name="run", action="Icon_Bearer_Run", donor=("UAL1", "Jog_Fwd_Loop"), keep=KEEP,
           grip=iw.GRIP + uvec(up=0.03), tilt_deg=TILT, lean_deg=LEAN, pelvis_up=PELVIS_UP, updates=(2, 1), cycle_s=1.2,
           title="Icon Bearer run: 16 phases + 16 x frames (Bedouin healer, slots 1472-1599 + x)",
           carrier="slots 1472-1599 (+x), 16 phases x 8 facings, x frames halfway between phases; about 3 updates a "
                   "phase (48 a cycle), four tile moves a cycle",
           coat_where="the arms and the tunic's sleeves under the armpits and at the shoulders, where the arms already "
                      "meet the tunic, the mail collar and the helmet's mail at the neck, and the tunic's front flap "
                      "and the thigh at the hem's front as each knee comes up, most with the right knee (the hem "
                      "follows the thighs, but less than the knee rises), where the thighs already meet the skirt")


def main():
    r = iw.build(RUN)
    if not iw.QUICK:
        iw.publish(RUN, r, f" A steady run: {KEEP['legs']:.0%} of the clip's leg motion, the hips "
                           f"{PELVIS_UP * 100:.0f} cm higher, the torso leaning {LEAN:.0f} deg.")


if __name__ == "__main__":
    main()
