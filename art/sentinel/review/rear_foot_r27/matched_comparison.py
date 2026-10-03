"""Same native frame/camera comparison of R26 and R27 full draw."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent/'profile_stance_r26';BG=(48,51,58)
def picture(path):
    im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,BG+(255,));bg.alpha_composite(im);return bg.convert('RGB')
def main():
    media=json.loads((HERE/'media_audit.json').read_text());font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
    source=SOURCE/'Sentinel_Profile_Stance_Bow_R26.blend';digest=hashlib.sha256(source.read_bytes()).hexdigest()
    assert digest=='517f02c2f578d0aeaac3e93ece9c0241eb3734906c0e373abc00badd7b1c2932'
    before=picture(SOURCE/'out/close_0133.png');after=picture(HERE/'out/close_0133.png');assert before.size==after.size
    paths=[]
    for name,frames in [('before_after_full_draw.jpg',[before,after]),('before_after_footwork.jpg',[im.crop((65,255,255,390)).resize((570,405),Image.Resampling.LANCZOS) for im in (before,after)])]:
        w,h=frames[0].size;sheet=Image.new('RGB',(2*w,h+35),BG);draw=ImageDraw.Draw(sheet)
        for i,(label,im) in enumerate(zip(('R26 - previous','R27 - farther around the back'),frames)):
            sheet.paste(im,(i*w,35));draw.text((i*w+8,5),label,font=font,fill='white')
        sheet.save(HERE/'out'/name);paths.append('out/'+name)
    media['matched_comparison']={'source_sha256':digest,'candidate_sha256':media['candidate_sha256'],'native_frame':133,'time_s':132/60,'same_camera':True,'paths':paths}
    (HERE/'media_audit.json').write_text(json.dumps(media,indent=2)+'\n')
if __name__=='__main__':main()
