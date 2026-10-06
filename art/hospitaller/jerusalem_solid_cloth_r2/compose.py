"""Compose untouched R2 render pixels and matched R1 comparisons."""
import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("r1_sheet", ROOT/"art/hospitaller/mounted_lance_r1/compose.py")
r1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r1)


parser = argparse.ArgumentParser()
parser.add_argument("renders", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
teams = ("blue", "red", "black")
path = lambda name: args.renders/(name+".png")
r1.sheet([[(team.title()+" / "+view, path("foot_"+team+"_"+view)) for team in teams]
          for view in ("quarter", "rear")], args.output/"Jerusalem_Deep_Team_Solid_Cloak_R2.png",
         "Jerusalem - Deep Team Cloth, Solid Mantle and Cloak",
         "Quartered tabard retained. White Jerusalem shoulder cross. Approved Hospitaller R4 dye recipe.", tile=(440,420))
r1.sheet([[(team.title()+" / "+view, path("foot_"+team+"_"+view)) for team in teams]
          for view in ("front", "quarter", "side", "rear")], args.output/"Jerusalem_Deep_Team_Solid_Cloak_R2_All_Angles.png",
         "Jerusalem R2 - Front, Quarter, True Side and Rear",
         "Native RGB unchanged; colour-dye depth matches the Hospitaller recipe. Pose and mesh coordinates unchanged.", tile=(400,400))
r1.sheet([[("R1 / "+view, path("foot_blue_before_"+view)), ("R2 / "+view, path("foot_blue_"+view))]
          for view in ("quarter", "rear")], args.output/"Jerusalem_Deep_Team_Solid_Cloak_R2_Before_After.png",
         "Jerusalem - Matched R1 / R2",
         "Only materials change. Same pose, geometry, camera, lights and exposure.", tile=(440,440))
r1.sheet([[(view.title(), path("mounted_blue_"+view)) for view in pair]
          for pair in (("quarter", "opposite"), ("left", "rear"))], args.output/"Jerusalem_Deep_Team_Mounted_R2.png",
         "Mounted Jerusalem - Deep Dye and Solid Outer Cloth",
         "Shield, barding and pennon keep their quartering. Static review only, no new riding motion or installation.", tile=(440,440))

canvas = Image.new("RGB", (1210, 1000), (48,51,54))
draw = ImageDraw.Draw(canvas)
draw.text((20,15), "Jerusalem R2 - Native Scale and 4x Nearest-Neighbour", font=r1.font(24), fill="white")
for row, view in enumerate(("front", "quarter")):
    for col, team in enumerate(teams):
        image = Image.open(path("foot_"+team+"_native_"+view)).convert("RGBA")
        bounds = image.getchannel("A").getbbox()
        assert bounds
        crop = image.crop(bounds)
        large = crop.resize((crop.width*4,crop.height*4), Image.Resampling.NEAREST)
        assert large.width<=310 and large.height<=400
        x,y=20+col*395,68+row*440
        canvas.paste(crop,(x+8,y+300-crop.height),crop)
        canvas.paste(large,(x+80,y+405-large.height),large)
        draw.text((x,y+413),team.title()+" / "+view,font=r1.font(17),fill="white")
draw.text((20,971), "Existing native density: 20.553074 pixels/scene unit. Material proof, not an installed atlas.",font=r1.font(16),fill=(177,183,188))
canvas.save(args.output/"Jerusalem_Deep_Team_Solid_Cloak_R2_Native.png")
checks=[]
for prefix in ["foot_"+t for t in teams]+["mounted_blue"]:
    for view in ("front","quarter","rear"):
        before=np.array(Image.open(path(prefix+"_before_"+view)).convert("RGBA"))
        after=np.array(Image.open(path(prefix+"_"+view)).convert("RGBA"))
        assert before.shape==after.shape
        delta=int(np.abs(before[:,:,3].astype(int)-after[:,:,3].astype(int)).max())
        assert delta==0
        checks.append({"candidate":prefix,"view":view,"alpha_max_delta":delta})
(args.renders/"pixel_checks.json").write_text(json.dumps({"state":"PROPOSED","matched_alpha":checks,
    "native_renders":6,"native_scale_resampled":False},indent=2),encoding="utf-8")
