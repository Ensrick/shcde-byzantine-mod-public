"""Actual red motion geometry for offline right-arm fit; no scene save/render."""
from pathlib import Path
import bpy,json,math,hashlib
import numpy as np
from mathutils.bvhtree import BVHTree

def capture(root,gk,build_info):
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    body=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
    scene=bpy.context.scene
    mesh_names=['Lord_R30_Scale_shoulder_r','Lord_R30_Scale_upper_r','Lord_R30_Scale_lower_r',
                'Lord_R26_Rigid_Bracer_r','Lord_R30_Original_Closed_Hands','Lord_Mace',
                'Lord_R14_Lamellar_Torso','Lord_R14_Waist_Cushion','Lord_R12_Articulated_Lamellar_Skirt','Male_Peasant_Legs',
                'Lord_R30_Scale_upper_l','Lord_R30_Scale_lower_l','Lord_R26_Rigid_Bracer_l']
    targets=mesh_names[6:10];affected=mesh_names[:6]
    scene.frame_set(0);bpy.context.view_layer.update()
    topology={};raw={};buffers={};poses=[];contacts=[]
    for name in mesh_names:
        obj=bpy.data.objects[name];vertices,triangles=gk.world_mesh(obj)
        assert len(vertices)>0 and len(triangles)>0,('Empty actual observer mesh',name)
        topology[name]=triangles
        buffers[name]=np.empty((565,len(vertices),3),dtype=np.float64)
        groups={g.index:g.name for g in obj.vertex_groups}
        raw[name]=dict(vertices=[list(v.co) for v in obj.data.vertices],
                       weights=[{groups[g.group]:g.weight for g in v.groups} for v in obj.data.vertices],
                       raw_triangles=[list(p.vertices) for p in obj.data.polygons],
                       parent=obj.parent.name if obj.parent else None,parent_type=obj.parent_type,parent_bone=obj.parent_bone,
                       matrix_basis=[list(row) for row in obj.matrix_basis],parent_inverse=[list(row) for row in obj.matrix_parent_inverse],
                       modifiers=[dict(name=m.name,type=m.type,rig=m.object.name if m.type=='ARMATURE' and m.object else None,
                                       preserve_volume=m.use_deform_preserve_volume if m.type=='ARMATURE' else None) for m in obj.modifiers])
    (root/'RAW.json').write_text(json.dumps(raw,indent=2),encoding='utf-8')
    rest={b.name:dict(matrix=[list(row) for row in b.matrix_local],parent=b.parent.name if b.parent else None) for b in rig.data.bones}
    (root/'ARM_REST.json').write_text(json.dumps(rest,indent=2),encoding='utf-8')
    for index in range(565):
        frame=index/2;scene.frame_set(math.floor(frame),subframe=frame%1);bpy.context.view_layer.update()
        trees={}
        for name in mesh_names:
            vertices,triangles=gk.world_mesh(bpy.data.objects[name])
            assert np.array_equal(triangles,topology[name]),('Actual topology changed',name,frame)
            buffers[name][index]=vertices
            trees[name]=BVHTree.FromPolygons(vertices.tolist(),triangles.tolist(),all_triangles=True)
        pairs={left+'/'+right:trees[left].overlap(trees[right]) for left in affected for right in targets if left!=right}
        contacts.append(dict(frame=frame,triangle_pairs={name:[list(pair) for pair in values] for name,values in pairs.items()}))
        poses.append(dict(frame=frame,rig_world=[list(row) for row in rig.matrix_world],
                          arm_basis={p.name:[list(row) for row in p.matrix_basis] for p in rig.pose.bones},
                          arm_pose={p.name:[list(row) for row in p.matrix] for p in rig.pose.bones},
                          mace_world=[list(row) for row in bpy.data.objects['Lord_Mace'].evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world]))
        if index%120==0:print('R39 actual red motion capture',index,'/564',flush=True)
    files={}
    for name in mesh_names:
        path=root/(name+'.npz');np.savez_compressed(path,world=buffers[name],triangles=topology[name])
        files[path.name]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size,vertices=buffers[name].shape[1],triangles=len(topology[name]))
    (root/'POSES.json').write_text(json.dumps(poses),encoding='utf-8')
    (root/'CONTACTS.json').write_text(json.dumps(contacts),encoding='utf-8')
    report=dict(status='RED GEOMETRY OBSERVER ONLY; unchanged V5 gesture with actual intersections retained',
                input=build_info,frames=565,range=[0,282],step=.5,files=files,total_geometry_bytes=sum(row['bytes'] for row in files.values()),
                source_saved=False,candidate_saved=False,rendered=False,
                limits='Actual evaluated geometry at565 half phases; opaque triangle-overlap diagnostics. No containment/coplanar/continuous clearance or author approval. Temporary in-memory actions evaluate dense pose interpolation; no actor native written.')
    (root/'CAPTURE.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('R39 red full-action capture complete',root,report['total_geometry_bytes'],flush=True)
