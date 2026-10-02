import sys,json
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import paint_common as c
def material_state(mat):
    return {'diffuse':list(mat.diffuse_color),'nodes':[(n.name,n.type,[(i.name,list(i.default_value) if hasattr(i.default_value,'__len__') else i.default_value) for i in n.inputs if hasattr(i,'default_value')],n.image.name if n.type=='TEX_IMAGE' and n.image else None) for n in mat.node_tree.nodes] if mat.use_nodes else [],'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links] if mat.use_nodes else []}
def snapshot():
    rig=bpy.data.objects[c.h.base.RIG];c.h.carry.b1.ac.play(rig,bpy.data.actions[c.r8.r6.ACTION]);bpy.context.scene.frame_set(1)
    meshes={}
    for o in bpy.data.objects:
        if o.type!='MESH':continue
        state=c.h.base.mesh_state(o)
        if o.name==c.WOOD:
            for f in state['faces']:f[1]=0
        meshes[o.name]=c.h.base.digest(state)
    return {'meshes':meshes,'actions':c.h.base.action_digest(),'rest':{b.name:[list(map(list,b.matrix_local)),b.parent.name if b.parent else None] for b in rig.data.bones},'pose':{p.name:list(map(list,p.matrix_basis)) for p in rig.pose.bones},'materials':{m.name:material_state(m) for m in bpy.data.materials if m.name!=c.PAINT},'slots':{o.name:[m.name if m else None for m in o.data.materials] for o in bpy.data.objects if o.type=='MESH' and o.name!=c.WOOD}}
bpy.ops.wm.open_mainfile(filepath=str(c.r8.CANDIDATE));before=snapshot()
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE));after=snapshot()
checks={k:before[k]==after[k] for k in before}
o=bpy.data.objects[c.WOOD];faces=set(c.selected_faces(o));team=o.data.attributes['sprite_team'];paint_index=o.data.materials.find(c.PAINT)
checks['exact_front_face_assignment']=all(p.material_index==(paint_index if p.index in faces else 0) for p in o.data.polygons)
checks['exact_team_face_attribute']=all(abs(v.value-(1 if i in faces else 0))<1e-6 for i,v in enumerate(team.data))
checks['paint_has_no_wood_albedo_or_normal']=not any(n.type in ['TEX_IMAGE','NORMAL_MAP'] for n in bpy.data.materials[c.PAINT].node_tree.nodes)
checks['neutral_paint_ready_for_team_tint']=list(bpy.data.materials[c.PAINT].node_tree.nodes['SHCDE_Team_Color'].outputs[0].default_value)[:3]==list(bpy.data.materials[c.PAINT].diffuse_color)[:3]
manifest=json.loads((c.HERE/'manifest.json').read_text());checks['candidate_hash']=c.h.base.sha(c.CANDIDATE)==manifest['candidate_sha256'];checks['baseline_hash']=c.h.base.sha(c.r8.CANDIDATE)==manifest['baseline_sha256']
report={'checks':checks,'painted_faces':len(faces),'protected_rear_faces':len(o.data.polygons)-len(faces),'coverage':'Fresh-saved static material delta only. Geometry/UV/weights/mounts, pose/fingers, rest rig, original action keys and all original materials exact. Only 114 front board-face material indices, one new shader and sprite_team face mask added. Original steel boss/rim and rear wood/grip unchanged. R8 standing contact evidence retained by geometry/pose identity; motion not re-certified. R8 shape/back fit accepted, R9 finish author review pending.'}
(c.HERE/'audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True);assert all(checks.values())
