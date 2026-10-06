"""Lay out native renders only; no paint-over, geometry or colour correction."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

scratch,baseline,out,font=map(Path,sys.argv[1:5])
out.mkdir(parents=True,exist_ok=True)
title=ImageFont.truetype(str(font),32)
label=ImageFont.truetype(str(font),24)
bg=(48,52,55,255)
def sheet(filename,heading,rows,views,width=720,height=720,
          subtitle='Static fitting review | construction views have rider hidden'):
    canvas=Image.new('RGBA',(width*len(views),100+(height+46)*len(rows)),bg)
    draw=ImageDraw.Draw(canvas)
    draw.text((24,18),heading,font=title,fill='white')
    draw.text((24,60),subtitle,font=label,fill=(202,209,212))
    for r,(rowlabel,folder) in enumerate(rows):
        for c,(name,caption) in enumerate(views):
            src=Image.open(folder/(name+'.png')).convert('RGBA')
            src.thumbnail((width,height),Image.Resampling.LANCZOS)
            x=c*width+(width-src.width)//2
            y=100+r*(height+46)
            canvas.alpha_composite(src,(x,y+(height-src.height)//2))
            draw.text((c*width+20,y+height+7),rowlabel+' | '+caption,font=label,fill='white')
    path=out/filename
    canvas.convert('RGB').save(path)
    print(path,flush=True)

templar=scratch/'templar-j'/'render'
jerusalem=scratch/'jerusalem-j'/'render'
turn=[('construction_front','Front'),('construction_left','Side'),('construction_rear','Rear')]
sheet('Mounted_Crusader_Barding_R6_Fit.png','Closer rump drape and tucked saddle fit',
      [('Templar',templar),('Jerusalem',jerusalem)],turn,660,660)
sheet('Mounted_Crusader_Barding_R6_Comparison.png','R5 checkpoint above | R6 fitting below',
      [('R5',baseline),('R6',templar)],turn,660,660)
sheet('Mounted_Crusader_Barding_R6_Saddle.png','Saddle over blanket over barding',
      [('Templar',templar),('Jerusalem',jerusalem)],
      [('saddle_quarter','Quarter close-up'),('saddle_side','Side close-up')],800,720)
sheet('Mounted_Crusader_Barding_R6_Mounted.png','Mounted costume fitting | no motion bake',
      [('Templar',templar),('Jerusalem',jerusalem)],
      [('mounted_quarter','Quarter'),('mounted_opposite','Opposite quarter')],800,720,
      'Static fitting review | full rider visible')
