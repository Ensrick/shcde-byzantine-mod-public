from pathlib import Path
import bpy,json,sys,hashlib,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk, common as c
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows={}
for mode in ['head_turn','head_shake']:
    rec=read(H.parent/'current_rest_r97'/f'{mode}_scene_receipt.json');p=R/rec['scene'];assert sha(p)==rec['scene_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
    names=['R97_Cataphract_Native_Cloth_Cloak_R1','R97_Cataphract_Plume','R97_Cataphract_Helmet','R97_Cataphract_R83_Full_Original_Torso']
    details={}
    for name in names:
        o=bpy.data.objects[name];v,t=gk.world_mesh(o)
        mods=[]
        for m in o.modifiers:
            info={'name':m.name,'type':m.type,'on':m.show_viewport,'render':m.show_render}
            if m.type=='CLOTH':
                info['settings']={k:getattr(m.settings,k) for k in ['quality','mass','air_damping','tension_stiffness','compression_stiffness','shear_stiffness','bending_stiffness','pin_stiffness','goal_spring','goal_friction','vertex_group_mass','use_dynamic_mesh']}
                info['collision']={k:getattr(m.collision_settings,k) for k in ['use_collision','distance_min','collision_quality','use_self_collision','self_distance_min']}
            mods.append(info)
        details[name]={'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'evaluated_vertices':len(v),'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,'world':c.matrix(o.matrix_world),'materials':[m.name for m in o.data.materials],'modifiers':mods,'groups':{g.name:len([v for v in o.data.vertices if any(x.group==g.index for x in v.groups)]) for g in o.vertex_groups},'bounds':[v.min(0).tolist(),v.max(0).tolist()]}
        if 'Cloth_Cloak' in name or name.endswith('_Plume'):
            np.savez_compressed(W/f'{mode}_{"cape" if "Cloth_Cloak" in name else "plume"}_inventory.npz',raw=np.array([list(v.co) for v in o.data.vertices]),world=v,triangles=t)
    visible=[{'name':o.name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'collision':any(m.type=='COLLISION' for m in o.modifiers)} for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get()]
    rows[mode]={'source':rec['scene'],'sha256':rec['scene_sha256'],'details':details,'visible':visible,'actions':[a.name for a in bpy.data.actions],'period':144}
(H/'inventory.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
print('## R109 source inventory complete; no source write',flush=True)
