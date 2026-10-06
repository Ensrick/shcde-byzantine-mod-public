"""Assemble actual Cycles close-ups, without retouching the model pixels."""
import argparse
import importlib.util
import json
from pathlib import Path

from PIL import Image,ImageDraw


root = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("r1_sheets",root/"art/hospitaller/mounted_lance_r1/compose.py")
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
parser = argparse.ArgumentParser()
parser.add_argument("renders",type=Path)
parser.add_argument("proof",type=Path)
parser.add_argument("output",type=Path)
args = parser.parse_args()
args.output.mkdir(parents=True,exist_ok=True)
image = lambda name: args.renders/(name+".png")
outputs = []


def sheet(rows,name,title,footer,tile):
    path = args.output/(name+".png")
    loaded = [[(label,Image.open(p).convert("RGBA")) for label,p in row] for row in rows]
    sizes = {im.size for row in loaded for _,im in row}
    assert len(sizes)==1
    source_width,source_height = sizes.pop()
    bounds = [im.getchannel("A").getbbox() for row in loaded for _,im in row]
    assert all(bounds), "Blank render"
    crop = (max(0,min(b[0] for b in bounds)-12),max(0,min(b[1] for b in bounds)-12),
            min(source_width,max(b[2] for b in bounds)+12),min(source_height,max(b[3] for b in bounds)+12))
    width,height = tile
    canvas = Image.new("RGB",(width*len(rows[0])+40,(height+38)*len(rows)+132),(48,51,54))
    draw = ImageDraw.Draw(canvas)
    draw.text((22,18),title,font=helpers.font(26),fill=(244,245,246))
    for ri,row in enumerate(loaded):
        for ci,(label,im) in enumerate(row):
            x,y = 20+width*ci,72+(height+38)*ri
            pic = im.crop(crop)
            pic.thumbnail((width-24,height-10),Image.Resampling.LANCZOS)
            canvas.paste(pic,(x+(width-pic.width)//2,y+(height-pic.height)//2),pic)
            draw.text((x+12,y+height),label,font=helpers.font(18),fill=(225,228,230))
    draw.text((22,canvas.height-34),footer,font=helpers.font(16),fill=(177,183,188))
    canvas.save(path)
    outputs.append(path.name)


sheet([[("Templar / horse left",image("templar_close_left")),("Templar / horse right",image("templar_close_right"))],
       [("Jerusalem / horse left",image("close_left")),("Jerusalem / horse right",image("close_right"))]],
      "Mounted_Crusader_Barding_R3_Sides","Crusader Cloth Barding - Close Side Views",
      "Head and neck covered. Ears, eyes and muzzle exposed. Actual static model; no Cataphract armor.",(680,680))
sheet([[(style+" / "+view,image(prefix+"head_"+view)) for view in ("left","front","right")]
       for style,prefix in (("Templar","templar_"),("Jerusalem",""))],
      "Mounted_Crusader_Barding_R3_Head","Crusader Hood - Eyes, Ears, Muzzle and Neck",
      "Smooth eye openings and outer head straps. Neck/rein contacts and sewn joins remain static fitting work.",(480,450))
sheet([[("Horse left / garment cutaway",image("saddle_cutaway_left")),
        ("Horse right / garment cutaway",image("saddle_cutaway_right"))]],
      "Mounted_Crusader_Barding_R3_Saddle_Cutaway","Existing Saddle - Garment Cutaway",
      "Diagnostic only: rider garments and shield hidden to reveal the unchanged leather saddle, blanket and stirrups.",(680,650))
sheet([[(style+" / "+view,image(prefix+"full_"+view)) for view in ("quarter","opposite")]
       for style,prefix in (("Templar","templar_"),("Jerusalem",""))],
      "Mounted_Crusader_Barding_R3_Overview","Mounted Crusader - Complete Assembly",
      "Deep native team colour retained. Same lance and pennon geometry. Static fitting proposal, not an installed unit.",(600,600))
sheet([[("R2 / "+side,args.proof/("head_before_"+side+".png")),
        ("R3 / "+side,args.proof/("head_after_"+side+".png"))] for side in ("left","right")],
      "Mounted_Crusader_Barding_R3_Before_After","Head and Neck - Matched Before / After",
      "Same saved pose, lights, camera, exposure and size. Only new fitted textile and derived head straps differ.",(600,550))

canvas = Image.new("RGB",(1600,2190),(48,51,54))
draw = ImageDraw.Draw(canvas)
draw.text((20,15),"Mounted Barding R3 - Native Density and 4x Nearest",fill="white",font=helpers.font(24))
for row,style in enumerate(("templar","jerusalem")):
    for col,view in enumerate(("quarter","opposite")):
        pic = Image.open(args.proof/(style+"_native_"+view+".png")).convert("RGBA")
        bounds = pic.getchannel("A").getbbox()
        assert bounds
        crop = pic.crop(bounds)
        zoom = crop.resize((crop.width*4,crop.height*4),Image.Resampling.NEAREST)
        assert zoom.width<=630 and zoom.height<=970
        x,y = 20+col*800,65+row*1030
        canvas.paste(crop,(x+5,y+965-crop.height),crop)
        canvas.paste(zoom,(x+145,y+970-zoom.height),zoom)
        draw.text((x,y+985),style.title()+" / "+view,fill="white",font=helpers.font(19))
draw.text((20,2155),"57.37 pixels/metre, 30-degree camera. Four untouched native renders; not an exported atlas.",fill=(178,184,190),font=helpers.font(16))
path = args.output/"Mounted_Crusader_Barding_R3_Native.png"
canvas.save(path)
outputs.append(path.name)
(args.proof/"sheet_receipt.json").write_text(json.dumps({"state":"PROPOSED","outputs":outputs,
    "pixel_edits":False,"native_zoom":"4x nearest-neighbour; 1x crop untouched"},indent=2),encoding="utf-8")
