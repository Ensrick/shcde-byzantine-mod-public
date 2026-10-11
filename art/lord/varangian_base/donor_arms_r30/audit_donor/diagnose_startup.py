"""Compare native process-start and explicitly reopened candidate read states."""
import bpy,json,sys,hashlib
from pathlib import Path
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path.insert(0,str(repo/'art/lord/varangian_base/skirt_restore_r29'))
from model_signature import signature
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=False)
p=Path(bpy.data.filepath)
original=Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29/attachment_v1/Lord_R29_Attachment_Prototype.blend')
def capture():
 return {'signature':signature(),'shape_values':{o.name:[(k.name,k.value) for k in o.data.shape_keys.key_blocks] for o in bpy.data.objects if o.type=='MESH' and o.data.shape_keys}}
def diff(a,b):
 return {c:{n:([k for k in v if v[k]!=b[c].get(n,{}).get(k)] if isinstance(v,dict) else 'signature') for n,v in rows.items() if v!=b[c].get(n)} for c,rows in a.items() if any(v!=b[c].get(n) for n,v in rows.items())}
states={'startup_preframe':capture()};print('## Startup preframe captured',flush=True)
bpy.context.scene.frame_set(240);bpy.context.view_layer.update();states['startup_frame240']=capture();print('## Startup frame240 captured',flush=True)
bpy.ops.wm.open_mainfile(filepath=str(original));bpy.context.scene.frame_set(240);bpy.context.view_layer.update();states['reopened_original']=capture();print('## Original independently reopened',flush=True)
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.scene.frame_set(240);bpy.context.view_layer.update();states['reopened_candidate']=capture();print('## Candidate independently reopened',flush=True)
report={'candidate_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'comparisons':{key:diff(states['reopened_original']['signature'],row['signature']) for key,row in states.items()},'shape_value_equality_to_original':{key:row['shape_values']==states['reopened_original']['shape_values'] for key,row in states.items()}}
for key,row in states.items():(out/(key+'.json')).write_text(json.dumps(row,indent=2))
(out/'report.json').write_text(json.dumps(report,indent=2));print('## Startup diagnosis',json.dumps(report),flush=True)
