"""Read-only attachment/modifier inventory on the failed R8 close-up."""
import bpy,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[4]/'art/tools'));import anim_cookbook as ac
p=Path(bpy.data.filepath).parent;r=json.loads((p/'receipt.json').read_text())
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];ac.play(rig,bpy.data.actions[r['action']]);sc=bpy.context.scene
rows=[]
for o in bpy.data.objects:
    if not o.hide_render and ('Print' in o.name or 'Banner' in o.name or 'Side_Cloth' in o.name):
        d={'object':o.name,'parent':o.parent.name if o.parent else None,'modifiers':[{'name':m.name,'type':m.type,'viewport':m.show_viewport,'render':m.show_render,'target':getattr(m,'target',None).name if getattr(m,'target',None) else None} for m in o.modifiers],
           'shape_key_action':o.data.shape_keys.animation_data.action.name if o.type=='MESH' and o.data.shape_keys and o.data.shape_keys.animation_data and o.data.shape_keys.animation_data.action else None,'poses':[]}
        for f in (85,103,121,139,157,175,220):
            sc.frame_set(f);bpy.context.view_layer.update();ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();xyz=[ev.matrix_world@v.co for v in me.vertices]
            d['poses'].append({'frame':f,'eval_time':o.data.shape_keys.eval_time if o.data.shape_keys else None,'bounds':[[min(v[i] for v in xyz),max(v[i] for v in xyz)] for i in range(3)]});ev.to_mesh_clear()
        rows.append(d)
(p/'print_inventory.json').write_text(json.dumps(rows,indent=2));print('## print inventory',json.dumps(rows),flush=True)
