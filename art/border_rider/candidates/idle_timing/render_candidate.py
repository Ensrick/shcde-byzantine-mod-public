"""Isolated Border Rider mounted-idle timing experiment.

Use the existing body/horse/kit and fixed private-atlas camera. Only the source
horse's Idle_Headlow sample times change; the native 32 phases, table, rider
gesture, layers, pivot and team mask remain unchanged. Output stays in this
candidate directory. Run headless with ``-- smoke`` first, then ``-- full`` and
``-- mask`` only if the native-size review passes. Never run while SHCDE needs
the computer's CPU.
"""

import sys
from pathlib import Path

from mathutils import Matrix

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
import br_common as br  # noqa: E402
import build_idle_death as bid  # noqa: E402
import render_private_frames as rp  # noqa: E402

# Derived from the 2026-09-26 native-pixel cumulative change survey in
# review_carrier_timing.py. Baseline used linear 4-frame steps (12-24), then
# 6.5-frame steps (24-32). Its head drop concentrated in 13-16 and its rise
# in 29-31. Equal visual-distance sampling spreads both across the phases.
HEADLOW_FRAME = {
    13: 3.35, 14: 5.16, 15: 6.60, 16: 8.03,
    17: 9.32, 18: 10.60, 19: 11.88, 20: 13.91,
    21: 16.04, 22: 21.59, 23: 37.80, 24: 48.00,
    25: 66.26, 26: 81.92, 27: 85.14, 28: 87.92,
    29: 90.09, 30: 92.26, 31: 95.45, 32: 100.00,
}
assert len(HEADLOW_FRAME) == 20
assert all(HEADLOW_FRAME[p] < HEADLOW_FRAME[p + 1] for p in range(13, 32))
assert HEADLOW_FRAME[24] == 48 and HEADLOW_FRAME[32] == 100

original_idle_frames = bid.idle_frames


def retimed_idle_frames(stage):
    frames = original_idle_frames(stage)
    for f in frames:
        p = f["p"]
        if p <= 12:
            continue
        frame = HEADLOW_FRAME[p]
        hp, _rear = stage.horse_pose("Idle_Headlow", frame)
        S = br.saddle_frame(hp, stage.s0, stage.torso_rest)
        gest = (bid.smooth((p - 12) / 12.0) if p <= 24
                else 1.0 - bid.smooth((p - 24) / 8.0))
        pose, rep, bow = stage.seated(S, hp, lean=br.LEAN + 5.0 * gest,
                                     look=(28.0 * gest, br.HEAD_DOWN + 4.0 * gest))
        f.update(action="Idle_Headlow", frame=frame, hp=hp, S=S, pose=pose,
                 rep=rep, bow=bow, rear=Matrix.Identity(4))
    return frames


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    assert len(args) == 1 and args[0] in ("smoke", "full", "mask"), "pass -- smoke|full|mask"
    mode = args[0]
    bid.idle_frames = retimed_idle_frames
    out = HERE / ("smoke_frames" if mode == "smoke" else "frames")
    writer = rp.FrameWriter(root=out, size=rp.SIZE, resume=False, mask_pass=mode == "mask")
    if mode == "smoke":
        write_frame = writer.frame

        def selected_frame(layer, block, index, facing, alternate=False):
            # Eight hot phases in both directions, at side and near-side views.
            if index + 1 in (12, 13, 14, 15, 16, 17, 29, 30, 31, 32) and facing in (1, 4):
                write_frame(layer, block, index, facing, alternate)

        writer.frame = selected_frame
    rp.idle_or_death(writer, "idle")
    writer.finish("idle", complete=mode != "smoke")
    print("## isolated candidate", mode, out, flush=True)


if __name__ == "__main__":
    main()
