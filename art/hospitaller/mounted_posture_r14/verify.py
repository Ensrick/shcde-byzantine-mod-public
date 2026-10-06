"""Fresh-open protected mesh/rig and selection regression checks, static only."""
import hashlib
import itertools
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here));sys.path.insert(1,str(here.parent/'cosmetics_r12'))
import fit
import gear
import selection

source,candidate,out=[Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:][:3]]
assert not out.exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def capture(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    meshes={}
    for obj in bpy.context.scene.objects:
        if obj.type=='MESH':
            m=obj.data
            data=dict(vertices=[list(v.co) for v in m.vertices],
                      groups=[g.name for g in obj.vertex_groups],
                      weights=[[(g.group,g.weight) for g in v.groups] for v in m.vertices],
                      faces=[(list(p.vertices),p.material_index,p.use_smooth) for p in m.polygons],
                      uv={l.name:[list(v.uv) for v in l.data] for l in m.uv_layers},
                      colors={l.name:[list(v.color) for v in l.data] for l in m.color_attributes})
            meshes[obj.name]=hashlib.sha256(json.dumps(data).encode()).hexdigest()
    rigs={o.name:{b.name:dict(rest=np.array(b.bone.matrix_local),basis=np.array(b.matrix_basis),scale=list(b.scale))
                  for b in o.pose.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
    horse={o.name:np.array(o.matrix_world) for o in bpy.context.scene.objects if o.type=='MESH'
           and any(m.type=='ARMATURE' and m.object and m.object.name=='AnimalArmature' for m in o.modifiers)}
    return meshes,rigs,horse


old,rigs,horse=capture(source)
new,current,horsenew=capture(candidate)
assert all(new[n]==v for n,v in old.items())
rest_error=max(float(abs(v['rest']-current[r][n]['rest']).max()) for r,bs in rigs.items() for n,v in bs.items())
assert rest_error==0
scale_error=max(abs(s-1) for r,bs in current.items() for n,v in bs.items() for s in v['scale'])
assert scale_error<1e-6
changed=[n for n,v in rigs['Templar'].items() if float(abs(v['basis']-current['Templar'][n]['basis']).max())>1e-6]
receipt=json.loads((candidate.parent/'build_receipt.json').read_text())
assert set(changed)==set(receipt['changed_pose_bones'])
assert all('Hand' not in n or n.endswith('Hand') for n in changed)
horse_error=max(float(abs(v-horsenew[n]).max()) for n,v in horse.items())
horse_rig_error=max(float(abs(v['basis']-current['AnimalArmature'][n]['basis']).max()) for n,v in rigs['AnimalArmature'].items())
assert horse_error==horse_rig_error==0
scene=bpy.context.scene;bank=json.loads(scene['r12_bank'])
hidden=json.loads(scene['r14_hidden_checkpoints'])
assert hidden and all(bpy.data.objects[n].hide_render for n in hidden)
straps=json.loads(scene['r14_straps'])
combinations=list(itertools.product(('hospitaller','templar','jerusalem'),
    ('white_on_team','team_on_white','quartered'),bank['shields'],('steel','gold'),(False,True)))
for cross,pattern,shield,finish,ornaments in combinations:
    selection.select(scene,cross,pattern,shield,finish,ornaments)
    assert all(bpy.data.objects[n].hide_render for n in hidden)
    assert [s for s,n in bank['shields'].items() if not bpy.data.objects[n].hide_render]==[shield]
    assert all(bpy.data.objects[n].hide_render==(shield!='heater') for n in straps)
assert len(combinations)==108
selection.select(scene,'hospitaller','white_on_team','heater','gold',True)
for obj in scene.objects:
    obj.hide_viewport=False;obj.hide_set(False)
fit.update()
stud=bpy.data.objects[bank['ornaments'][0]]
old_stud=bpy.data.objects[hidden[-2]]
parts=gear.components(stud.data)
assert len(parts)==4 and all(len(ids)==48 for ids in parts)
assert [g.name for g in stud.vertex_groups]==[g.name for g in old_stud.vertex_groups]
assert [[(g.group,g.weight) for g in v.groups] for v in stud.data.vertices]==[[(g.group,g.weight) for g in v.groups] for v in old_stud.data.vertices]
new_stud_points,_=fit.evaluated(stud);old_stud_points,_=fit.evaluated(old_stud)
stud_center_errors=[float(np.linalg.norm(np.array([tuple(new_stud_points[i]) for i in ids],dtype=np.float64).mean(0)-
                                       np.array([tuple(old_stud_points[i]) for i in ids],dtype=np.float64).mean(0))) for ids in parts]
assert max(stud_center_errors)<1e-6,stud_center_errors
body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
_,_,body_regions=fit.body_regions(body)
hands=body_regions['Right_hand']|body_regions['Left_hand']
guard=body.data.color_attributes['R14 gloves are not cloth']
hand_loops=[loop.index for loop in body.data.loops if loop.vertex_index in hands]
assert hand_loops and all(guard.data[i].color[0]==0 for i in hand_loops)
for slots in bank['patterns'].values():
    material=bpy.data.materials[slots[body.name]['0']]
    assert material.node_tree.nodes.get('R14 exclude actual glove regions')
    assert any(n.type=='ATTRIBUTE' and n.attribute_name==guard.name for n in material.node_tree.nodes)
board=fit.tree(*fit.evaluated(bpy.data.objects[bank['shields']['heater']]))
band=bpy.data.objects[next(n for n in straps if 'enarme' in n)]
bp,_=fit.evaluated(band)
mounts=[(bp[0]+bp[1])*.5,(bp[-2]+bp[-1])*.5]
mount_errors=[board.find_nearest(p)[3] for p in mounts]
assert max(mount_errors)<1e-5
frame_errors=[]
for entry in json.loads(scene['r14_attachment_frames']).values():
    frame=fit.world(bpy.data.objects['Templar'],bpy.data.objects['Templar'].pose.bones[entry['body_bone']]).inverted()@bpy.data.objects[entry['object']].matrix_world
    frame_errors.append(float(abs(np.array(frame)-np.array(entry['object_frame_in_bone'])).max()))
assert max(frame_errors)<1e-6
rig=bpy.data.objects['Templar'];hand=rig.pose.bones['mixamorig:RightHand']
palm=fit.world(rig,hand)@Vector((.0764,.2582,.0716))
lance=bpy.data.objects['Mounted lance shaft'];lp,_=fit.evaluated(lance)
assert len(lp)==32
a=sum(lp[:16],Vector())/16;b=sum(lp[16:],Vector())/16
axis=(b-a).normalized();drift=(palm-a-axis*(palm-a).dot(axis)).length
assert drift<.001
result=dict(state='PROPOSED',source_sha256=sha(source),candidate_sha256=sha(candidate),
    source_meshes_raw_exact=len(old),rest_matrix_error=rest_error,scale_error=scale_error,
    changed_native_pose_bones=changed,original_finger_bases_exact=True,
    horse_matrix_error=horse_error,horse_rig_error=horse_rig_error,
    round_fitting_center_errors_m=stud_center_errors,round_fitting_weights_exact=True,
    glove_mask_guard_loops=len(hand_loops),glove_mask_guard_minimum=0,guarded_body_materials=9,
    option_combinations=108,heater_attachments_selected_only_with_heater=True,
    strap_board_mount_errors_m=mount_errors,right_palm_to_actual_lance_axis_m=drift,
    saved_bone_local_attachment_frame_errors=frame_errors,
    unpacked_images=sum(im.source=='FILE' and not im.packed_file for im in bpy.data.images),
    limits='Static preservation and socket-axis checks only. No grip enclosure, cloth motion or riding gait certification.')
assert result['unpacked_images']==0
out.write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
