"""Arrange unpainted Blender views for review; never change the model imagery."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent/'aligned';frames=HERE/'frames'
receipt=json.loads((HERE/'render_all.json').read_text());meta=json.loads((HERE/'manifest.json').read_text())
assert receipt['scene_sha256']==meta['candidate_sha256']
canvas=Image.new('RGB',(1210,705),(34,37,38));d=ImageDraw.Draw(canvas)
try:font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
except OSError:font=ImageFont.load_default()
d.text((15,8),'Lord R8 — original fists restored; static grip review',font=font,fill=(237,237,237))
front=Image.open(frames/'front.png').convert('RGB');canvas.paste(front,(10,30))
for i,(name,label) in enumerate([('left_hand','Left / lower grip'),('right_hand','Right / upper grip')]):
 image=Image.open(frames/(name+'.png')).convert('RGB')
 # A single 640px column is split into two 320px views, retaining original
 # view aspect ratio. This is a contact sheet, never generative post-editing.
 image=image.resize((320,320),Image.Resampling.LANCZOS)
 x=560+325*i;canvas.paste(image,(x,60));d.text((x,35),label,font=font,fill=(237,237,237))
side=Image.open(frames/'left_hand_side.png').convert('RGB').resize((300,300),Image.Resampling.LANCZOS)
canvas.paste(side,(560,400));d.text((875,420),'Original finger pose and mesh retained.',font=font,fill=(224,224,224))
d.text((875,451),'Arms refitted to the native fists.',font=font,fill=(224,224,224))
d.text((875,482),'No game export in this review.',font=font,fill=(224,224,224))
canvas.save(HERE/'fist_review.png')
