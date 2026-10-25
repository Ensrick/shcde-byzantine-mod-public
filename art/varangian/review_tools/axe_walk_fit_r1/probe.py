import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
def mat(m):return [list(r) for r in m]
def digit(n):return n.startswith(('index','middle','ring','pinky','thumb'))
out={}
for label,p in [('guard',GUARD),('walk',WALK)]:
    assert p.is_file(),str(p)
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
    bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
    sc=bpy.context.scene;sc.frame_set(0);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    arm=bpy.data.objects['Male_Peasant_Arms'];shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];weapon=bpy.data.objects['Varangian_Core_one_hand_axe_Weapon']
    entry=dict(path=str(p),sha256=sha(p),frame_range=[sc.frame_start,sc.frame_end],fps=sc.render.fps,
        rig_action=rig.animation_data.action.name,bone_count=len(rig.pose.bones),left_hand_basis=mat(rig.pose.bones['hand_l'].matrix_basis),
        finger_basis={b.name:mat(b.matrix_basis) for b in rig.pose.bones if digit(b.name)},
        left_chain={n:dict(basis=mat(rig.pose.bones[n].matrix_basis),head=list(rig.pose.bones[n].head),tail=list(rig.pose.bones[n].tail)) for n in ['clavicle_l','upperarm_l','lowerarm_l','hand_l']},
        shield_forearm_mount=mat((rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@shield.matrix_world),
        axe_hand_mount=mat((rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@weapon.matrix_world),
        arms_vertices=len(arm.data.vertices),mask={str(v.index):g.weight for v in arm.data.vertices for g in v.groups if g.group==arm.vertex_groups['Varangian_Armour_Shown'].index},objects=[])
    for o in bpy.data.objects:
        if o.type=='MESH' and (not o.hide_render or o.name.startswith('Left shield')):
            entry['objects'].append(dict(name=o.name,parent=o.parent.name if o.parent else None,bone=o.parent_bone,matrix=mat(o.matrix_world),hidden=o.hide_render,vertices=len(o.data.vertices),modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render) for m in o.modifiers],shape_keys=len(o.data.shape_keys.key_blocks) if o.data.shape_keys else 0,action=o.animation_data.action.name if o.animation_data and o.animation_data.action else None))
    out[label]=entry
record('source_probe.json',out)
print('SOURCES_PROBED',json.dumps({k:dict(hash=v['sha256'],action=v['rig_action'],visible=[o['name'] for o in v['objects']]) for k,v in out.items()}),flush=True)
