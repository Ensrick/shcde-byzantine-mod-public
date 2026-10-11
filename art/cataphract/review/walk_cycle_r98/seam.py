"""Read-only whole native walk and all four single-gait cloth seam audit."""
from pathlib import Path
import bpy,json,sys,hashlib,math
import numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
spec=json.loads((H/'recipe_sources.json').read_text())['source'];p=R/spec['scene'];assert sha(p)==spec['sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
cfg=json.loads((H/'sprite_config.json').read_text());cam=rs.Camera(cfg)
objects=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground'];assert len(objects)==37
secondary=['R50_Physics_Cataphract_Plume','R92_Cataphract_Native_Cloth_Cloak_R1'];assert all(n in {o.name for o in objects} for n in secondary)
samples={};rigs={}
for f in range(129):
    s.frame_set(f);bpy.context.view_layer.update()
    samples[f]={o.name:gk.world_mesh(o)[0] for o in objects}
    rigs[f]={o.name:{b.name:np.array(b.matrix_basis) for b in o.pose.bones} for o in s.objects if o.type=='ARMATURE'}
    if f%32==0:print('## R98 native seams sampled',f,'/128',flush=True)
def diff(a,b,n):return np.linalg.norm(samples[a][n]-samples[b][n],axis=1)
rows=[]
for start in [0,32,64,96]:
    ending=start+32;parts=[]
    for n in samples[0]:
        d=diff(start,ending,n);ordinary=[float(diff(f,f+1,n).max()) for f in range(start,ending)]
        pixels=[]
        for face in range(8):
            rot=np.array(Matrix.Rotation(math.radians((3-face)*45),3,'Z'))
            xy0=cam.to_px(samples[start][n]@rot.T);xy1=cam.to_px(samples[ending][n]@rot.T)
            pixels.append(float(np.linalg.norm(xy0-xy1,axis=1).max()))
        parts.append({'object':n,'endpoint_distance_m':float(d.max()),'endpoint_rms_m':float(np.sqrt(np.mean(d*d))),'ordinary_step_max_m':max(ordinary),'facing_projected_endpoint_px':pixels,'secondary':n in secondary})
    bone=max(float(np.abs(rigs[start][r][n]-rigs[ending][r][n]).max()) for r in rigs[start] for n in rigs[start][r])
    rows.append({'start':start,'end':ending,'native_seconds':0.8,'rig_basis_endpoint_max_error':bone,'objects':parts})
full=[{'object':n,'endpoint_distance_m':float(diff(0,128,n).max())} for n in samples[0]]
assert sha(p)==spec['sha256']
dest=H/'seam_receipt.json';assert not dest.exists()
dest.write_text(json.dumps({'source':spec,'native_phases':129,'visible_surfaces':37,'windows':rows,'full128_endpoint':full,'scope':'Read-only actual source surfaces and native bones. Does not alter/re-time physics, certify contact/anatomy, or assign game cadence. One-gait truncation cannot be promoted while secondary endpoints differ.'},indent=2)+'\n')
print('## R98 whole-native source seam audit complete',flush=True)
