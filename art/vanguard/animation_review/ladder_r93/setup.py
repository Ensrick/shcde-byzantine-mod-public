"""Freeze current-model climbing scope and extract read-only native references."""
import json,sys,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];OUT=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-ladder-r93');OUT.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=REPO/'art/reference_workflow/cases/vanguard-ladder-r93/case.json';case=json.loads(p.read_text())
case['allowed_changes']=['New action using existing complete Shared_Ladder_Climb body phases, original current finger locals and inherited bone scales; two rung progression; existing shield stowed on spine_03 and sword sheathed.','Preview-only ladder mesh/material and 30-degree rigid rig/guide tilt.']
case['protected_details']=['Exact approved R92 and R90 source scenes/actions','All original unit mesh/UV/weights/materials/textures, native guarded rig and original closed fingers','Existing weapon meshes, sword/scabbard belt mounts; no gear substitution or new digit pose']
case['source_motion']=dict(path='art/shared_motions/data/ladder.json',sha256=sha(REPO/'art/shared_motions/data/ladder.json'),action='Shared_Ladder_Climb',origin='Existing AI-authored shared whole-body ladder motion used by legacy Vanguard; preservation checkpoint, not human-motion evidence.')
case['reference']['role']='Discovery only: ClimbUp_1m is not used as a ladder donor; no unviewed clip suitability claim.'
case['required_views']=['front_quarter','side','rear_quarter','sword_side'];case['required_phases']=['initial_support','right_hand_left_foot_reach','push','left_hand_right_foot_reach','push','next_rung_seam']
p.write_text(json.dumps(case,indent=2)+'\n')
# Read the owned game asset without starting the game. Extracted pixels stay on D: and are not distributed.
sys.path.insert(0,str(REPO.parent/'ranger-sprite-prototype/.deps'))
import UnityPy
from PIL import Image,ImageDraw
asset=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition/Stronghold Crusader Definitive Edition_Data/resources.assets')
env=UnityPy.load(str(asset));dest=OUT/'native_reference';dest.mkdir(exist_ok=True);records=[]
wanted={f'body_archer-{888+8*i+f}' for i in range(12) for f in (0,2,5)}
for o in env.objects:
 if o.type.name!='Sprite' or o.peek_name() not in wanted:continue
 name=o.peek_name();s=o.read();tree=o.read_typetree();im=s.image.convert('RGBA');rect=tree['m_Rect'];pivot=tree['m_Pivot'];im.save(dest/(name+'.png'))
 records.append(dict(name=name,path=str(dest/(name+'.png')),sha256=sha(dest/(name+'.png')),rect=rect,pivot=pivot))
assert len(records)==36,len(records)
for facing in (0,2,5):
 sheet=Image.new('RGB',(960,720),(70,65,59))
 for phase in range(12):
  name=f'body_archer-{888+8*phase+facing}';r=next(r for r in records if r['name']==name);im=Image.open(r['path']);panel=Image.new('RGBA',(120,120),(70,65,59,255));pv=r['pivot'];rc=r['rect']
  panel.alpha_composite(im,(round(60-pv['x']*rc['width']),round(105-(1-pv['y'])*rc['height'])));panel=panel.convert('RGB').resize((240,240),Image.Resampling.NEAREST);ImageDraw.Draw(panel).text((5,5),f'Native Archer / facing {facing} / phase {phase+1}',fill='white');sheet.paste(panel,(phase%4*240,phase//4*240))
 sheet.save(dest/f'full_native_climb_f{facing}.png')
receipt=dict(asset=str(asset),asset_size=asset.stat().st_size,asset_mtime_ns=asset.stat().st_mtime_ns,source_asset_full_hash_computed=False,sprites=records,scope='Exact extracted original native Archer climbing pixels; 12 phases in 3 facings. Read-only human-authored body/contact benchmark; no shield equipment match, footage or redistribution.')
(dest/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');(HERE/'native_reference_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('Frozen R93 scope; extracted 36 original climbing sprites to D: for local reference.')
