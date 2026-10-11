"""Read-only native idle capture and current appearance inventory; no scene save."""
from pathlib import Path
import ast, hashlib, json, sys
import bpy, numpy as np

H=Path(__file__).resolve().parent; R=H.parents[3]; W=H/'_work'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
legacy=H.parent/'lift_lower_shake_r48/render.py'
tree=ast.parse(legacy.read_text())
# Execute the original verified initialization/functions, never its render/output loop.
nodes=[]
for node in tree.body:
    if isinstance(node,ast.For) and isinstance(node.target,ast.Name) and node.target.id=='MODE':break
    nodes.append(node)
assert any(isinstance(n,ast.FunctionDef) and n.name=='apply' for n in nodes)
ns={'__file__':str(legacy),'__name__':'r97_readonly_legacy'}
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(legacy),'exec'),ns)
rig=ns['rig']; horse=ns['horse']; cloth=ns['cloth']; c=ns['c']
orders={o.name:[b.name for b in o.pose.bones] for o in (rig,horse)}
original={o.name:[np.array(b.matrix_basis) for b in o.pose.bones] for o in (rig,horse)}
result={}
for mode in ('head_turn','head_shake'):
    ns['MODE']=mode; buffers={'rider_basis':[],'horse_basis':[],'rider_world':[], 'cloak_raw_world':[], 'head_world':[]}
    for i in range(145):
        ns['apply'](i/2)
        buffers['rider_basis'].append([np.array(b.matrix_basis) for b in rig.pose.bones])
        buffers['horse_basis'].append([np.array(b.matrix_basis) for b in horse.pose.bones])
        buffers['rider_world'].append(np.array(rig.matrix_world))
        buffers['cloak_raw_world'].append([list(cloth.matrix_world@v.co) for v in cloth.data.vertices])
        buffers['head_world'].append(np.array(horse.matrix_world@horse.pose.bones['Head'].matrix))
    out=W/(mode+'_native_motion.npz')
    np.savez_compressed(out,**{k:np.array(v) for k,v in buffers.items()},rider_names=orders[rig.name],horse_names=orders[horse.name],rider_base=original[rig.name],horse_base=original[horse.name])
    result[mode]={'capture':out.relative_to(R).as_posix(),'sha256':sha(out),'samples':145,'frame_step_seconds':.025,'duration_seconds':3.6,'checks':ns['checks'][-145:]}
    print('## R97 untouched native source captured',mode,flush=True)
rec=json.loads((H.parent/'horse_scale_r91/scene_receipt.json').read_text())
source=R/rec['scene']; assert sha(source)==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source)); s=bpy.context.scene; s.frame_set(0);bpy.context.view_layer.update()
rows=[]
for o in s.objects:
    if o.type not in ('MESH','ARMATURE'):continue
    row={'name':o.name,'type':o.type,'visible':not o.hide_render and not o.hide_get(),'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,'world':c.matrix(o.matrix_world),'modifiers':[{'name':m.name,'type':m.type,'view':m.show_viewport,'render':m.show_render} for m in o.modifiers],'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None}
    if o.type=='MESH':row.update(vertices=len(o.data.vertices),keys=[k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [],materials=[sl.material.name if sl.material else None for sl in o.material_slots])
    rows.append(row)
(H/'preflight.json').write_text(json.dumps({'status':'Read-only source capture/inventory, not an animation candidate','source_legacy_recipe':legacy.relative_to(R).as_posix(),'source_legacy_recipe_sha256':sha(legacy),'current_appearance':rec['scene'],'current_appearance_sha256':rec['scene_sha256'],'actions':result,'objects':rows},indent=2)+'\n')
print('## R97 current appearance inventoried',len(rows),flush=True)
