from pathlib import Path
import bpy,json,hashlib,numpy as np
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r112')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
paths={'bow':'D:/CodexArt/shcde-mameluke-design/design_r62/Mameluke_R62_Diagonal_Lance_Under_Shield.blend'}
for style,z in json.loads((H.parent/'design_r111/CURRENT_REVIEW.json').read_text())['native_banks'].items():paths[style]=z['scene']
rows={}
for key,path in paths.items():
    bpy.ops.wm.open_mainfile(filepath=path)
    rows[key]={'scene':path,'sha256':sha(path),'rigs':{},'visible':{o.name:{'parent':o.parent.name if o.parent else None,'bone':o.parent_bone,'mods':[(m.type,getattr(getattr(m,'object',None),'name',None)) for m in o.modifiers],'vertices':len(o.data.vertices) if o.type=='MESH' else None} for o in bpy.context.scene.objects if o.type in ['MESH','CURVE'] and not o.hide_render}}
    for r in bpy.context.scene.objects:
        if r.type!='ARMATURE':continue
        rows[key]['rigs'][r.name]={'world':np.array(r.matrix_world).tolist(),'rest':{b.name:np.array(b.matrix_local).tolist() for b in r.data.bones},'bones':{b.name:{'parent':b.parent.name if b.parent else None,'basis':np.array(b.matrix_basis).tolist(),'posed':np.array(b.matrix).tolist(),'rotation_mode':b.rotation_mode,'constraints':[(q.type,q.name,getattr(q,'subtarget',None)) for q in b.constraints]} for b in r.pose.bones}}
    print('## rigs',key,[(n,len(v['bones'])) for n,v in rows[key]['rigs'].items()],flush=True)
(H/'inventory.json').write_text(json.dumps(rows,indent=2)+'\n')
