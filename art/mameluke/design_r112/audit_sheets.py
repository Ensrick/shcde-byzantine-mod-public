"""Early/full visual QA from the exact selected source PNGs, independently of GIFs."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,sys
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r112/visual_audit');O.mkdir(exist_ok=True)
style=sys.argv[1];assert style in ['scale','lamellar']
p=H/(style+'_selected_render_receipt.json')
if not p.exists():p=H/(style+'_render_receipt.json')
rows=json.loads(p.read_text())['images'];assert len(rows)==360
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14)
def pic(p,size):
    im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(28,33,41,255));bg.alpha_composite(im);return bg.convert('RGB').resize(size,Image.Resampling.LANCZOS)
sheets=[]
for ident in sorted({r['id'] for r in rows}):
    for view in ['quarter','game','proofs']:
        selected=sorted([r for r in rows if r['id']==ident and (r['kind']=='proof' if view=='proofs' else r['kind']=='loop' and r['view']==view)],key=lambda r:(r['source_index'],r['view']))
        assert len(selected)==(10 if view=='proofs' else 40)
        w=320 if view=='proofs' else 224;cols=5 if view=='proofs' else 8;canvas=Image.new('RGB',(w*cols,(w+28)*((len(selected)+cols-1)//cols)),(20,24,31));d=ImageDraw.Draw(canvas)
        for j,r in enumerate(selected):
            assert sha(r['path'])==r['sha256'];x=j%cols*w;y=j//cols*(w+28);canvas.paste(pic(r['path'],(w,w)),(x,y));d.text((x+5,y+w+3),r['view']+' '+str(round(r['time_seconds'],2))+'s',font=font,fill='white')
        path=O/(ident+'_'+view+'.jpg');assert not path.exists();canvas.save(path,quality=95);sheets.append({'path':str(path),'sha256':sha(path),'id':ident,'view':view,'source_pngs':[{'path':r['path'],'sha256':r['sha256']} for r in selected]})
(H/(style+'_visual_sheets.json')).write_text(json.dumps(sheets,indent=2)+'\n');print(json.dumps({'sheets':len(sheets),'selected_PNGs':sum(len(s['source_pngs']) for s in sheets)}))
