"""Finish the mirrored-shoulder GUI candidate without cropping."""
from pathlib import Path
from PIL import Image,ImageDraw
import finish_gui_r2 as finish
import preview_gui_r1 as layout

HERE=Path(__file__).resolve().parent
OUT=HERE/'review/gui_r3';LOCAL=HERE/'_native/gui_r3'

def main():
    LOCAL.mkdir(parents=True,exist_ok=True)
    finish.OUT=OUT;finish.LOCAL=LOCAL;finish.REVISION='R3';finish.RECEIPT=HERE/'gui_r3_icon_receipt.json'
    finish.main()
    layout.ART=OUT;layout.OUT=LOCAL;layout.RECEIPT=HERE/'gui_r3_layout_receipt.json';layout.main()
    # Comparison only: preserve all pixels and the matched render framing.
    sheet=Image.new('RGB',(800,446),finish.BG[:3]);d=ImageDraw.Draw(sheet)
    for i,(label,path) in enumerate([('Before',HERE/'review/gui_r2/quarter_raw.png'),('Matched shoulders',OUT/'quarter_raw.png')]):
        sheet.paste(finish.panel(Image.open(path).convert('RGBA')),(i*400,40))
        d.text((i*400+20,12),label,font=finish.FONT,fill='white')
    sheet.save(OUT/'before_after.png')
    turn=Image.new('RGB',(800,890),finish.BG[:3]);d=ImageDraw.Draw(turn)
    for i,name in enumerate(['front','quarter','side','back']):
        x=i%2*400;y=i//2*445
        turn.paste(finish.panel(Image.open(OUT/f'{name}_raw.png').convert('RGBA')),(x,y+40))
        d.text((x+20,y+12),name.title(),font=finish.FONT,fill='white')
    turn.save(OUT/'turnaround.png')

if __name__=='__main__':main()
