"""Read-only baseline sources: compare actual original sewn masks, not revision names."""
import bpy,json,sys,numpy as np,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import common_r57 as C
C.W.mkdir(parents=True,exist_ok=True)
report={};part={}
for gait in ['walk','canter']:
    G=C.GAITS[gait];bpy.ops.wm.open_mainfile(filepath=str(G['setup']))
    rows={}
    for n in C.ARMOR:
        ob=bpy.data.objects[C.PHYS[n]];vg=ob.vertex_groups['R50_Upper_Sewn_Attachment']
        mask=np.array([any(x.group==vg.index and x.weight>=.99 for x in v.groups) for v in ob.data.vertices])
        q=np.array([list(v.co) for v in ob.data.vertices])
        visible=np.zeros(len(q),bool)
        for face in ob.data.polygons:visible[list(face.vertices)]=True
        rows[n]={'vertices':len(q),'hard_pins':int(mask.sum()),'visible_pins':int((mask&visible).sum()),'pin_z_range':q[mask,2].min().item() if mask.any() else None,'mask':mask.tolist(),'cloth_settings':{k:getattr(next(m for m in ob.modifiers if m.type=='CLOTH').settings,k) for k in ['mass','bending_stiffness','air_damping','bending_damping']}}
        if gait=='canter':part['rigid_'+n.split('_')[1]]=mask
    report[gait]={'setup':str(G['setup']),'setup_sha256':C.sha(G['setup']),'armor':rows}
G=C.GAITS['canter'];assert C.sha(G['preview'])==G['preview_sha256']
loop=C.approved_dir('canter')/'native_physics_loop.npz';cloth=G['cloth_cache']
np.savez_compressed(C.W/'partition_canter.npz',**part)
shutil.copy2(loop,C.W/'native_physics_loop_canter.npz');shutil.copy2(cloth,C.W/'cloth_loop.npz')
(H/'attachment_inventory.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
(H/'build_canter.json').write_text(json.dumps({'scene':str(G['preview']),'sha256':G['preview_sha256'],'loop_sha256':C.sha(loop),'protected_changed':[],'protected_scope':'Read-only baseline; no edits, not a new preservation comparison','protected_frames_checked':0},indent=2),encoding='utf-8')
print('## attachment inventory',json.dumps({g:{n:{k:v for k,v in row.items() if k!='mask'} for n,row in r['armor'].items()} for g,r in report.items()}),flush=True)
