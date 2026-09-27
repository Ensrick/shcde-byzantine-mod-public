"""Does the string's pass through the bow arm's shoulder at full draw show in the game? The level shot's draw 6, 7 and 8
(string/body crossings 47, 50 and 6 pairs, data/shot.json) at the game's 57.37 px/m in facings 1, 3 and 7, as rendered
and again with the string flat red, so any pixel of it that shows is found. Reuses build_shot.py (imported, so its
main() does not run) with the author's kit (gear/sentinel_gear.dress). Read only: the .blend is never saved. Writes
art/sentinel/_work/string_shoulder/; compose_string_shoulder.py (system Python) makes the review image.

  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
       -Script art/sentinel/b3/string_shoulder_check.py -Tag string_shoulder
"""

import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_shot as bs  # noqa: E402

DRAWS = (6, 7, 8)
VIEWS = ("g1", "g3", "g7")
bs.hc.WORK = HERE.parent / "_work" / "string_shoulder"


def main():
    sen = bs.Sentinel()
    base = bs.shot_phases("level")
    prm = sen.search_grip(base, [sen.body_pose(s, pt)[0] for _b, _p, s, pt in base])
    frames, _rest = sen.solve("level", prm)
    red = bpy.data.materials.new("String_Check_Red")
    red.diffuse_color = (1.0, 0.0, 0.0, 1.0)
    sen.show(frames[0])
    own = list(sen.string.data.materials)          # (each new string mesh keeps the last one's materials)

    def meshes():
        return sen.body + [sen.bow, sen.arrow, sen.string, sen.quiver, sen.shield]

    def painted(f, mats):
        def show(_k):
            sen.show(f)
            sen.string.data.materials.clear()
            for m in mats:
                sen.string.data.materials.append(m)
        return show

    for ph in DRAWS:
        f = next(fr for fr in frames if (fr["block"], fr["phase"]) == ("draw", ph))
        for tag, show in (("plain", painted(f, own)), ("red", painted(f, [red]))):
            m = bs.hc.render_views(f"draw{ph}", 1, show, meshes, [f"draw {ph}"], views=VIEWS, tag=tag,
                                   ppm={v: bs.hc.GAME_PPM for v in VIEWS}, turntable=sen.tt)
            for v in VIEWS:
                print("## rendered", ph, tag, v, m["views"][v]["paths"][0])


main()
