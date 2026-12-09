"""Compare the saved rest, motion, props, cloth, and selected contact surfaces."""
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *
sys.path[:0] = [str(REVIEWS/'danish_straight_legs_r5'), str(TOOLS.parent/'axe_ladder_climb_r2')]
import controls
from fast_surface import geom

manifest = read(WORK/'manifest.json')
source_record = read(BASE/'build_checks.json')
calibration = read(FALL/'calibration.json')
assert sha(FALL/'calibration.json') == manifest['calibration_sha256']
arms = {side: calibration['native']['arm_'+side]['setup'] for side in 'rl'}
moving = {name for setup in arms.values() for name in setup['originals'] + list(setup['controls'].values())}
release = manifest['release_frame']
cloth_names = source_record['cloth_objects']
equipment_names = [AXE,'Varangian_Core_danish_axe_Shield']
times = [i/2 for i in range(325)]
contact_times = set(range(JOIN_FRAME+1))
body_meshes = ['Varangian_Armour_BG','Varangian_Armour_Torso','Male_Peasant_Arms']


def step(scene, time):
    scene.frame_set(int(time),subframe=time%1)
    bpy.context.view_layer.update()


def setup_scene(path,digest):
    assert sha(path)==digest
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    bpy.data.objects[TURN].rotation_euler.z=0
    scene=bpy.context.scene
    rig=bpy.data.objects[RIG]
    step(scene,0)
    for setup in arms.values():
        controls.validate(rig,setup)
    return scene,rig


def geometry(name):
    return geom(bpy.data.objects[name])


def tree(surface, triangles=None):
    faces = surface['t'] if triangles is None else triangles
    return BVHTree.FromPolygons(surface['v'].tolist(),faces.tolist(),all_triangles=True)


def weight_indices(obj, names, threshold):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    try:
        groups = {g.index for g in obj.vertex_groups if g.name in names}
        return {v.index for v in mesh.vertices if sum(g.weight for g in v.groups if g.group in groups)>threshold}
    finally:
        ev.to_mesh_clear()


def capture(path,digest):
    scene,rig=setup_scene(path,digest)
    bones=list(rig.pose.bones)
    protected = [b.name for b in bones if b.name not in moving and not any(p.name in moving for p in b.parent_recursive)]
    digits = [b.name for b in bones if b.name.startswith(('index','middle','ring','pinky','thumb'))]
    assert len(digits)==40 and len(protected)>=24, (len(digits),len(protected),protected)
    assert {'pelvis','spine_03','Head','foot_r','foot_l'} <= set(protected)
    props = [obj for obj in scene.objects if obj.name in set(equipment_names[1:]+cloth_names) or obj.name.startswith('Melee death blood')]
    assert len(props)==8
    axe = bpy.data.objects[AXE]
    clothed = [bpy.data.objects[name] for name in cloth_names]
    selection = {}
    for side in 'rl':
        names = {f'upperarm_{side}',f'lowerarm_{side}',f'hand_{side}',f'VG_ANAT_ARM_{side.upper()}_Twist'}
        names.update(name for name in digits if name.endswith('_'+side))
        selection[side]={name:weight_indices(bpy.data.objects[name],names,.49) for name in body_meshes}
    chest_ids=weight_indices(bpy.data.objects[body_meshes[1]],{'pelvis','spine_01','spine_02','spine_03'},.60)
    assert all(sum(len(a) for a in meshes.values())>200 for meshes in selection.values()) and len(chest_ids)>100
    sampled={}
    protected_tracks=[]
    grip=[]
    posture=[]
    for time in times:
        step(scene,float(time))
        protected_tracks.append(np.concatenate([*(np.array(rig.pose.bones[n].matrix).flatten() for n in protected),
                        *(np.array(rig.pose.bones[n].matrix_basis).flatten() for n in digits),
                        *(np.array(o.matrix_world).flatten() for o in props),
                        *([k.value for k in o.data.shape_keys.key_blocks] for o in clothed)]))
        if time <= release:
            inverse = axe.matrix_world.inverted()
            grip.append(np.array([inverse @ rig.matrix_world @ rig.pose.bones[name].matrix for name in ('hand_r','hand_l')]))
        if time == 0 or time >= JOIN_FRAME:
            posture.append(np.array([axe.matrix_world, *(rig.pose.bones[name].matrix for name in moving)]))
        if time not in contact_times:
            continue
        surfaces = {name:geometry(name) for name in body_meshes}
        torso=surfaces[body_meshes[1]]
        torso_tri=torso['t'][[all(int(i) in chest_ids for i in tri) for tri in torso['t']]]
        chest=tree(torso,torso_tri)
        obstacles={name:tree(geometry(name)) for name in equipment_names+cloth_names}
        report={}
        for side, meshes in selection.items():
            shoulder=np.array(rig.matrix_world@rig.pose.bones['upperarm_'+side].head)
            scores={'floor_min_m':1.,'chest':0,'axe':0,'shield':0,'cloak':0}
            for name, ids in meshes.items():
                surface = surfaces[name]
                eligible = {i for i in ids if np.linalg.norm(surface['v'][i]-shoulder)>.085}
                faces=surface['t'][[all(int(i) in eligible for i in tri) for tri in surface['t']]]
                if not len(faces):
                    continue
                arm_tree=tree(surface,faces)
                scores['floor_min_m']=min(scores['floor_min_m'],float(surface['v'][np.unique(faces),2].min()))
                scores['chest']+=len(arm_tree.overlap(chest))
                scores['axe']+=len(arm_tree.overlap(obstacles[AXE]))
                scores['shield']+=len(arm_tree.overlap(obstacles[equipment_names[1]]))
                scores['cloak']+=sum(len(arm_tree.overlap(obstacles[n])) for n in cloth_names)
            report[side]=scores
        sampled[str(int(time))]=report
    return np.array(protected_tracks),np.array(grip),np.array(posture),sampled,len(protected),len(digits)


original = capture(SOURCE,SOURCE_HASH)
modified = capture(Path(manifest['candidate']),manifest['candidate_sha256'])
protected_error=float(np.abs(original[0]-modified[0]).max())
joint_delta = np.abs(original[1]-modified[1])
grip_error=float(np.linalg.norm(joint_delta[..., :3, 3],axis=-1).max())
grip_basis_error=float(joint_delta[..., :3,:3].max())
joined_error=float(np.abs(original[2]-modified[2]).max())
contacts={}
for side in 'rl':
    contacts[side]={}
    for region in ('floor_min_m','chest','axe','shield','cloak'):
        old=[frame[side][region] for frame in original[3].values()]
        new=[frame[side][region] for frame in modified[3].values()]
        contacts[side][region]={'before_min':min(old),'after_min':min(new),'before_max':max(old),'after_max':max(new),
                                'largest_increase':max(b-a for a,b in zip(old,new))}
write('checks.json',dict(candidate_sha256=manifest['candidate_sha256'],pose_samples=len(times),
      contact_samples=len(contact_times),protected_bones=original[4],preserved_fingers=original[5],
      protected_max_error=protected_error,grip_max_error=grip_error,grip_basis_error=grip_basis_error,
      joined_max_error=joined_error,
      contacts=contacts,baseline_contacts=original[3],candidate_contacts=modified[3],
      limits='Counts are sampled weighted surface triangle pairs, with no penetration depths. Grip compares both axe-relative hand transforms. Cloth shape values and source fall are reused.'))
print('RECOIL_READBACK',protected_error,grip_error,grip_basis_error,joined_error,contacts,flush=True)
assert protected_error<3e-6 and joined_error<3e-6
assert grip_error<.0015 and grip_basis_error<.006
assert all(contacts[side]['floor_min_m']['after_min'] > .02 for side in 'rl')
