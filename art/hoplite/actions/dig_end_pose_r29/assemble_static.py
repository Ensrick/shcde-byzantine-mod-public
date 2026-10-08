"""Place exact static PNGs side by side, without pose or pixel retouching."""
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
REVIEW=REPO/'art/hoplite/review/dig_end_pose_r29'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    REVIEW.mkdir(parents=True,exist_ok=True)
    panel=480;margin=18;header=64;rowlabel=30
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23)
    small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
    receipts=[]
    for filename,views in [
        ('backswing_and_shove_side_oblique.png',[('right','Side - back shield hidden for arm review'),('front34','Three-quarter - equipped')]),
        ('backswing_and_shove_front_left.png',[('front','Front - equipped'),('left','Opposite side - equipped')])]:
        board=Image.new('RGB',(panel*2+margin*3,header+len(views)*(panel+rowlabel+margin)),'#eeede8')
        draw=ImageDraw.Draw(board)
        draw.text((margin,18),'Approved backswing',font=font,fill='#222b2c')
        draw.text((panel+2*margin,18),'Proposed shove finish',font=font,fill='#222b2c')
        inputs=[]
        for row,(view,label) in enumerate(views):
            y=header+row*(panel+rowlabel+margin)
            draw.text((margin,y+3),label,font=small,fill='#4b5353')
            for col,folder in enumerate(('start_review_cpu','end_review_cpu')):
                p=HERE/'out'/folder/view/'f00001.png'
                with Image.open(p) as im:
                    if im.size!=(panel,panel):raise ValueError('Native480px image required')
                    board.paste(im.convert('RGB'),(margin+col*(panel+margin),y+rowlabel))
                inputs.append({'path':p.relative_to(REPO).as_posix(),'sha256':sha(p)})
        output=REVIEW/filename;board.save(output)
        receipts.append({'output':output.relative_to(REPO).as_posix(),'output_sha256':sha(output),'native_inputs':inputs})
    (REVIEW/'comparison_receipt.json').write_text(json.dumps({
        'scope':'Two static poses from four matched cameras. No animation/interpolation or pose retouching.',
        'assembler_sha256':sha(Path(__file__)),'comparisons':receipts,'author_approved':False},indent=2)+'\n',encoding='utf-8',newline='\n')
    print('R29_COMPARISONS_DONE',json.dumps(receipts))
if __name__=='__main__':main()
