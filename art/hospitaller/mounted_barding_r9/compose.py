"""Arrange native candidate and matched baseline render sheets."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

scratch,out,font=map(Path,sys.argv[1:4])
out.mkdir(parents=True,exist_ok=True)
heading_font=ImageFont.truetype(str(font),30)
label_font=ImageFont.truetype(str(font),24)

def sheet(filename,heading,rows,views,width=700,height=700,note='Static fitting review'):
    canvas=Image.new('RGBA',(width*len(views),100+(height+44)*len(rows)),(48,52,55,255))
    draw=ImageDraw.Draw(canvas)
    draw.text((22,17),heading,font=heading_font,fill='white')
    draw.text((22,57),note,font=label_font,fill=(202,209,212))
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

templar=scratch/'templar-b'/'render'
jerusalem=scratch/'jerusalem-b'/'render'
sheet('Mounted_Crusader_Barding_R9_Barding.png','Refitted crosses clear of the saddle',
      [('Templar',templar),('Jerusalem',jerusalem)],
      [('construction_left','Side'),('rear_quarter','Rear quarter')])
sheet('Mounted_Crusader_Barding_R9_Comparison.png','R8 above | R9 remapped prints below',
      [('R8',scratch/'baseline'),('R9',templar)],
      [('construction_left','Side'),('print_side','Print detail')])
sheet('Mounted_Crusader_Barding_R9_Stirrups.png','Quarter-turned stirrup irons',
      [('R8',scratch/'baseline'),('R9',templar)],
      [('boot_left_quarter','Left boot'),('boot_right_quarter','Right boot')],
      note='Diagnostic: cape/mantle hidden | boot contacts remain under review')
sheet('Mounted_Crusader_Barding_R9_Turnaround.png','R9 front, side and back',
      [('Templar',templar),('Jerusalem',jerusalem)],
      [('construction_front','Front'),('construction_right','Opposite side'),('construction_rear','Rear')],600,600)
sheet('Mounted_Crusader_Barding_R9_Mounted.png','R9 mounted appearance',
      [('Templar',templar),('Jerusalem',jerusalem)],
      [('mounted_quarter','Quarter'),('mounted_opposite','Opposite quarter')])
