"""Stage B3 shared settings: the Hoplite revised from the author's review of B2 (art/NIGHT_SHIFT.md).

Import it right after b2_common. A B3 process then writes its actions and renders under b3/ and
_work/b3/ (B2's files stay as they are), and the right hand takes its digit pose from
grip/power_grip_hand_local_b3.json: grip-wrap's power grip with the pinky curled round the shaft
(item 1, b3_grip_pinky.py). The palm socket, the knuckle row and the straight-wrist channel are the
same as in B2, so every B2 grip check still applies unchanged.
"""

import sys
from pathlib import Path

from mathutils import Quaternion

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402

GRIP_FILE = b1.ACTIONS / "grip" / "power_grip_hand_local_b3.json"
DATA = b1.ACTIONS / "b3"
WORK = b1.ACTIONS / "_work" / "b3"

b2.GRIP_FILE = GRIP_FILE
b2.POWER = b2.sockets.load_manifest(GRIP_FILE)
b2.DIGITS.clear()
b2.DIGITS.update({n: Quaternion(q) for n, q in b2.POWER["digit_pose"]["rotation_wxyz"].items()})
b2.DATA, b2.WORK = DATA, WORK
b1.DATA, b1.WORK = DATA, WORK
