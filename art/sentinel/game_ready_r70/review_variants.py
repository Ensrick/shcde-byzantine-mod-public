"""Equipped spot sheets for every shield, facing and native player colour."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);args=ap.parse_args();root=args.root
    colours={c['index']:np.array(c['rgb']) for c in read(HERE.parent/'review/team_palette_r64/native_palette.json')['colours']}
    picks={'chop':(0,18,37,63),'sweep':(0,12,36,87),'chop_to_sweep':(0,15),'sweep_to_chop':(0,15)}
    crop=read(root/'review_receipt.json')['shared_crop'];cw=220;ch=220;font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',12);outputs=[]
    for action,phases in picks.items():
        manifests=[read(root/f'pattern_{p}/finished/{action}/frames.json') for p in range(1,8)]
        for phase in phases:
            sheet=Image.new('RGB',(8*cw,7*ch),(42,45,48));draw=ImageDraw.Draw(sheet)
            for bank,manifest in enumerate(manifests):
                folder=root/f'pattern_{bank+1}/finished/{action}'
                for facing in range(8):
                    row=manifest['frames'][phase*8+facing];assert row['phase']==phase+1 and row['facing']==facing
                    colour=np.array(Image.open(folder/row['image']).convert('RGBA'));mask=np.array(Image.open(folder/row['mask']).convert('RGBA'))
                    assert np.array_equal(colour[:,:,3],mask[:,:,3])
                    alpha=mask[:,:,:1]/255
                    colour[:,:,:3]=np.rint(colour[:,:,:3]*((1-alpha)+alpha*colours[facing+1])).clip(0,255).astype(np.uint8)
                    image=Image.fromarray(colour).crop(crop);x=facing*cw;y=bank*ch
                    draw.text((x+4,y+3),f"{manifest['pattern']['key']} / f{facing} / team {facing+1}",font=font,fill='white')
                    sheet.paste(image,(x+8,y+25),image)
            path=root/f'variants_{action}_{phase+1:02d}.png';sheet.save(path)
            outputs.append(dict(file=path.name,sha256=sha(path),action=action,phase=phase+1))
    (root/'variants_review.json').write_text(json.dumps(dict(outputs=outputs,cells=len(outputs)*56,
        patterns=7,facings=list(range(8)),native_player_colours=list(range(1,9)),agent_pixel_review='pending'),indent=2)+'\n')
    print('Prepared',len(outputs),'eight-facing/seven-pattern spot sheets; all eight native player colours.')
if __name__=='__main__':main()
