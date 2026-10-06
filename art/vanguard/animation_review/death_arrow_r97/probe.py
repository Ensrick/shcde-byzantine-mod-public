"""R97 intake: the approved R85 javelin-kit hold versus R95's sword-kit start, read from the saved scenes.

Records, for R85 frame 1 (the approved throw's ready hold) and R95 frames 0/1: rig rest and
pose, prop visibility/parenting/constraints, and each prop's matrix relative to its carrying
bone. Nothing is saved to either scene.
"""
import bpy,json,hashlib,math,gc
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;AR=HERE.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r85=json.loads((AR/'shield_wrist_r85/manifest.json').read_text())
r95=json.loads((AR/'death_arrow_r95/manifest.json').read_text())
PROPS=['Vanguard_Javelin_Throw','Vanguard_Javelin_Left_A','Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C',
       'Vanguard_Kite_Shield','Vanguard_Sword','Vanguard_Sword_Sheathed','Vanguard_Belt_Scabbard','R84_Right_Palm_Javelin_Socket']
BONES=['hand_r','hand_l','lowerarm_l','lowerarm_r','pelvis']
L=lambda M:[list(r) for r in M]
def read(path,expect,frames):
    bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=path)
    assert sha(path)==expect,path
    scene=bpy.context.scene;rig=next(o for o in bpy.data.objects if o.type=='ARMATURE' and o.name.startswith('Vanguard_R73'))
    out=dict(scene=path,sha256=expect,rig=rig.name,rest={b.name:L(b.matrix_local) for b in rig.data.bones},frames={})
    for f in frames:
        scene.frame_set(f);bpy.context.view_layer.update()
        bw={n:rig.matrix_world@rig.pose.bones[n].matrix for n in BONES}
        props={}
        for n in PROPS:
            o=bpy.data.objects.get(n)
            if o is None:props[n]=None;continue
            rel={b:L(bw[b].inverted()@o.matrix_world) for b in BONES}
            props[n]=dict(hide_render=o.hide_render,type=o.type,data=o.data.name if o.data else None,
                verts=len(o.data.vertices) if o.type=='MESH' else 0,parent=o.parent.name if o.parent else None,
                parent_type=o.parent_type,parent_bone=o.parent_bone,
                constraints=[dict(name=c.name,type=c.type,target=getattr(c,'target',None) and c.target.name,subtarget=getattr(c,'subtarget',''),influence=c.influence) for c in o.constraints],
                animated=bool(o.animation_data and o.animation_data.action),world=L(o.matrix_world),relative=rel)
        pose={p.name:dict(q=list(p.rotation_quaternion),loc=list(p.location),scale=list(p.scale),mode=p.rotation_mode) for p in rig.pose.bones}
        out['frames'][f]=dict(pose=pose,bones={n:L(bw[n]) for n in BONES},props=props,
            visible_meshes=sorted(o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render))
    return out
a=read(r85['scene'],r85['sha256'],[1])
b=read(r95['scene'],r95['sha256'],[0,1])
rest=max(abs(x-y) for n in a['rest'] for ra,rb in zip(a['rest'][n],b['rest'].get(n,a['rest'][n])) for x,y in zip(ra,rb))
missing=sorted(set(a['rest'])^set(b['rest']))
def ang(q1,q2):
    from mathutils import Quaternion
    d=Quaternion(q1).rotation_difference(Quaternion(q2)).angle;return math.degrees(min(d,math.tau-d))
pa=a['frames'][1]['pose'];pb=b['frames'][0]['pose']
diff={n:round(ang(pa[n]['q'],pb[n]['q']),3) for n in pa if n in pb}
big={n:d for n,d in sorted(diff.items(),key=lambda x:-x[1]) if d>.5}
sa=Matrix(a['frames'][1]['props']['Vanguard_Kite_Shield']['relative']['pelvis']);sb=Matrix(b['frames'][0]['props']['Vanguard_Kite_Shield']['relative']['pelvis'])
summary=dict(rest_max_difference=rest,bone_set_difference=missing,pose_angle_deg_r85f1_vs_r95f0_over_half_degree=big,
    shield_pelvis_relative_translation_diff_m=(sa.translation-sb.translation).length,
    shield_pelvis_relative_rotation_diff_deg=math.degrees(sa.to_quaternion().rotation_difference(sb.to_quaternion()).angle))
(HERE/'probe.json').write_text(json.dumps(dict(summary=summary,r85=a,r95=b),indent=1)+'\n',encoding='utf-8')
print('## R97 probe',json.dumps(summary)[:3000],flush=True)
