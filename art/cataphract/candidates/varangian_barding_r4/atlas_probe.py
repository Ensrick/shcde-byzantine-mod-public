from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[4];out=R/'art/cataphract/review/varangian_barding_r4/_work';out.mkdir(exist_ok=True)
im=Image.open(R/'art/varangian/gear/_source/nordwar_armour/textures/Torso_albedo.jpeg').convert('RGB').resize((1024,1024))
d=ImageDraw.Draw(im)
for p in range(0,1024,64):
 d.line((p,0,p,1024),fill=(30,190,180));d.line((0,p,1024,p),fill=(30,190,180))
 d.text((p+2,3),str(p),fill='white');d.text((3,p+2),str(p),fill='white')
im.save(out/'atlas_grid.jpg',quality=93)
