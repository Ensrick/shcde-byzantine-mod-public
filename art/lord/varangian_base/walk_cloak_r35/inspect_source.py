"""Read-only current R34 state, actual cloak, rig clocks and collider inventory."""
import bpy, hashlib, json, sys
from pathlib import Path
import numpy as np
OWN=Path(__file__).resolve().parent
REPO=OWN.parents[3]
sys.path.insert(0,str(REPO/'art/lord/varangian_base/purple_r33'))
import native_check as nc
source=Path(bpy.data.filepath)
assert nc.sha(source)=='5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
nc.write(out/'state.json',nc.state())
rows=[]
for o in bpy.data.objects:
    interesting=any(w in o.name.lower() for w in ('cape','cloak','mantle','clasp','wind','collider'))
    visible=o.type=='MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get()
    if interesting or visible or o.type=='ARMATURE' or o.name=='Lord_Mace':
        row={'name':o.name,'type':o.type,'visible':visible,'hide_render':o.hide_render,'hide_viewport':o.hide_viewport,'hide_get':o.hide_get(),'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,'matrix':np.asarray(o.matrix_world).tolist(),'dimensions':list(o.dimensions),'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None,'slot':o.animation_data.action_slot.identifier if o.animation_data and o.animation_data.action_slot else None,'properties':{k:str(o[k]) for k in o.keys()},'modifiers':[{'name':m.name,'type':m.type,'viewport':m.show_viewport,'render':m.show_render} for m in o.modifiers]}
        if o.type=='MESH':
            row.update(mesh=o.data.name,vertices=len(o.data.vertices),faces=len(o.data.polygons),shape_keys=len(o.data.shape_keys.key_blocks) if o.data.shape_keys else 0,materials=[{'name':m.name,'properties':{k:str(m[k]) for k in m.keys()}} for m in o.data.materials if m],groups=[{'name':g.name,'nonzero':sum(any(q.group==g.index and q.weight>0 for q in v.groups) for v in o.data.vertices)} for g in o.vertex_groups] if interesting else [])
            ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();coords=np.asarray([ev.matrix_world@v.co for v in me.vertices])
            row['evaluated_count']=[len(me.vertices),len(me.polygons)]
            if len(coords):row['world_bounds']=[coords.min(axis=0).tolist(),coords.max(axis=0).tolist()]
            ev.to_mesh_clear()
        rows.append(row)
nc.write(out/'inventory.json',{'source':str(source),'source_sha256':nc.sha(source),'frame':240,'objects':rows})
for row in rows:
    if any(w in row['name'].lower() for w in ('cape','cloak','mantle')) or row['type']=='ARMATURE':
        print('## R35 inventory',row['name'],row.get('vertices'),row['visible'],row['action'],row.get('materials'),flush=True)
nc.write(out/'receipt.json',{'source_sha256':nc.sha(source),'state_sha256':nc.sha(out/'state.json'),'inventory_sha256':nc.sha(out/'inventory.json')})
