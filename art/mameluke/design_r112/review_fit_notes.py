from pathlib import Path
import json,hashlib,shutil
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r112');root=O/'review'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
notes=[]
for style in ['scale','lamellar']:
    src=O/(style+'_left_cuff_localization.png');dst=root/src.name;assert not dst.exists();shutil.copyfile(src,dst);assert sha(src)==sha(dst);notes.append({'file':dst.name,'sha256':sha(dst)})
p=root/'index.html';text=p.read_text();marker='<p>Native Cycles renders using';assert text.count(marker)==1
note='<p class="note"><strong>Fit cleanup remains:</strong> the lamellar underarm opening is exposed at full draw, and both left metal cuffs overlap the black glove at the wrist/palm base. These are recorded for correction before export; this preview reviews the source bow motion on the current outfit. <a target="_blank" href="scale_left_cuff_localization.png">Scale left cuff</a> · <a target="_blank" href="lamellar_left_cuff_localization.png">Lamellar left cuff</a> · <a target="_blank" href="lamellar_stationary_saber_hands_055.jpg">Lamellar underarm</a></p>'
p.write_text(text.replace(marker,note+marker,1),encoding='utf-8')
p=H/'media_receipt.json';z=json.loads(p.read_text());z['fit_notes']=notes;z['known_fit_sha256']=sha(H/'OPEN_FIT_OBSERVATIONS.json');p.write_text(json.dumps(z,indent=2)+'\n')
