"""Reuse original complete Mameluke R58/R80–R88 action callback, all seven aims."""
from pathlib import Path
import bpy,numpy as np,sys,json,hashlib,types
H=Path(__file__).resolve().parent;task=json.loads((H/'TASK.json').read_text());O=Path(task['output']);(O/'motion').mkdir(exist_ok=True)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
bpy.ops.wm.open_mainfile(filepath='C:/Users/danjo/source/repos/shcde-byzantine-mod/art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend')
src=H.parent/'design_r57/scene.py';module=types.ModuleType('scene');module.__file__=str(src);exec(compile(src.read_text(),str(src),'exec'),module.__dict__);sys.modules['scene']=module
src=H.parent/'design_r58/review.py';code=src.read_text().split('# Prove the fast path against the original full solver before adjusting gear.')[0];needle="x=scene.build(receipt_path=H/'setup_receipt.json')";assert code.count(needle)==1;code=code.replace(needle,f"x=scene.build(receipt_path=Path({str(H/'motion_setup_receipt.json')!r}))")
(H/'motion_recipe.json').write_text(json.dumps({'source':str(src),'sha256':sha(src),'compiled_prefix_sha256':hashlib.sha256(code.encode()).hexdigest(),'scope':'Original callback, only isolated receipt path. Current horse gear reused from already approved R112/R113 caches, not recaptured by aim.'},indent=2)+'\n')
env={'__file__':str(src),'__name__':'r114_original_motion'};exec(compile(code,str(src),'exec'),env);x=env['x'];rig=env['rig'];g=env['g'];s=env['s'];records=[]
for mode in ['stationary','riding']:
    for aim in range(1,8):
        ident=mode+'_'+str(aim);dest=O/'motion'/(ident+'.npz');assert not dest.exists();data={k:[] for k in ['basis','posed','bow_vertices','arrow_world','arrow_visible']};extra={}
        for j,i in enumerate(task['indices']):
            env['pose'](aim,i,mode)
            for k,v in [('basis',[b.matrix_basis for b in rig.pose.bones]),('posed',[b.matrix for b in rig.pose.bones]),('bow_vertices',g['surface'](s['flex'].obj)[0]),('arrow_world',s['arrow'].matrix_world),('arrow_visible',not s['arrow'].hide_render)]:data[k].append(np.asarray(v))
            q,tr=g['surface'](s['flex'].string);extra['string_vertices_'+str(j)]=q;extra['string_triangles_'+str(j)]=np.array(tr,np.int32)
            if i%30==0:print('## source motion',ident,i,flush=True)
        np.savez_compressed(dest,indices=np.array(task['indices']),names=np.array(list(rig.pose.bones.keys())),**extra,**{k:np.array(v,dtype=bool if k=='arrow_visible' else np.float32) for k,v in data.items()});records.append({'id':ident,'mode':mode,'aim':aim,'cache':str(dest),'sha256':sha(dest),'samples':len(task['indices']),'source_fps':30,'duration_seconds':4});(H/'motion_receipt.json').write_text(json.dumps(records,indent=2)+'\n')
print('## original14 complete motion captures ready',flush=True)
