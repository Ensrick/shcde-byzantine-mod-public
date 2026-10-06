"""Contact sheets from saved native renders, without paint-over or colour edits."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

scratch,baseline,out,font=map(Path,sys.argv[1:5])
out.mkdir(parents=True,exist_ok=True)
heading_font=ImageFont.truetype(str(font),30)
label_font=ImageFont.truetype(str(font),24)
def sheet(filename,heading,rows,views,width=760,height=760):
    canvas=Image.new('RGBA',(width*len(views),100+(height+44)*len(rows)),(48,52,55,255))
    draw=ImageDraw.Draw(canvas)
    draw.text((22,17),heading,font=heading_font,fill='white')
    draw.text((22,57),'Static fitting review | rider hidden to show the cloth',font=label_font,fill=(202,209,212))
    for r,(rowname,folder) in enumerate(rows):
        for c,(name,label) in enumerate(views):
            src=Image.open(folder/(name+'.png')).convert('RGBA')
            src.thumbnail((width,height),Image.Resampling.LANCZOS)
            y=100+r*(height+44)
            canvas.alpha_composite(src,(c*width+(width-src.width)//2,y+(height-src.height)//2))
            draw.text((c*width+18,y+height+7),rowname+' | '+label,font=label_font,fill='white')
    path=out/filename
    canvas.convert('RGB').save(path)
    print(path,flush=True)

templar=scratch/'templar-e'/'render'
jerusalem=scratch/'jerusalem-e'/'render'
sheet('Mounted_Crusader_Barding_R7_Rear_Wrap.png','Wrapped rear barding with a tail parting',
      [('Templar',templar),('Jerusalem',jerusalem)],
      [('construction_rear','Rear'),('rear_quarter','Rear quarter')])
sheet('Mounted_Crusader_Barding_R7_Comparison.png','R6 open back above | R7 wrapped back below',
      [('R6',baseline),('R7',templar)],
      [('construction_rear','Rear'),('construction_left','Side')])
sheet('Mounted_Crusader_Barding_R7_Turnaround.png','R7 fitting | front, side and back',
      [('Templar',templar),('Jerusalem',jerusalem)],
      [('construction_front','Front'),('construction_left','Side'),('construction_rear','Rear')],600,600)
