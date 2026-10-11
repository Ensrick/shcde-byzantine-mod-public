"""Separate metal selection from metallic reflectance; restore pre-transfer shield tilt."""
from pathlib import Path
import bpy, json, sys, numpy as np
from mathutils import Matrix, Vector
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H.parent/'design_r93'),str(H.parent/'design_r89')]
import fit,palettes

SHIELD='Mameluke_Seljuk_Eagle_Shield_R28'


def rebuild_sets(source):
    registry=json.loads(json.dumps(source['registry']))
    changed=[];coverage=[]
    for key,entry in registry.items():
        replacements={}
        for row in entry['bindings']:
            old=bpy.data.materials[row['material']]
            if 'R88_Metal_Only_Original_Leather' not in old.node_tree.nodes:
                continue
            if old.name not in replacements:
                new=old.copy();new.name=old.name.replace('R89','R95');new.use_fake_user=True
                nt=new.node_tree;mix=nt.nodes['R88_Metal_Only_Original_Leather']
                assert mix.inputs[0].is_linked and mix.inputs[0].links[0].from_node.type=='TEX_IMAGE'
                metal=mix.inputs[0].links[0].from_socket
                selection=nt.nodes.new('ShaderNodeMapRange');selection.name='R95 metal region, not reflectance opacity'
                selection.data_type='FLOAT';selection.interpolation_type='SMOOTHSTEP';selection.clamp=True
                selection.inputs['From Min'].default_value=.08
                selection.inputs['From Max'].default_value=.28
                selection.inputs['To Min'].default_value=0
                selection.inputs['To Max'].default_value=1
                nt.links.new(metal,selection.inputs['Value']);nt.links.new(selection.outputs['Result'],mix.inputs[0])
                # Keep the original roughness, normals, metallic response and
                # leather albedo. Only the color selection becomes full coverage.
                replacements[old.name]=new.name
                changed.append(dict(source=old.name,candidate=new.name,metal_source_image=metal.node.image.name,
                    selection_interval=[.08,.28],normal_roughness_and_metallic_links_preserved=True))
                values=np.array([0.,.04,.08,.2,.28,.35,.5,.75,1.])
                t=np.clip((values-.08)/(.28-.08),0,1);mask=t*t*(3-2*t)
                coverage.append(dict(material=new.name,reflectance_values=values.tolist(),
                    rejected_original_source_color_fractions=(1-values).tolist(),
                    candidate_source_color_fractions=(1-mask).tolist(),
                    original_interior_palette_coverage_RED=bool(values[6]<.98),
                    candidate_interior_palette_coverage_GREEN=bool(mask[6]>.98),
                    zero_metal_leather_original_color_unchanged=bool(mask[0]==0)))
            row['material']=replacements[old.name]
        entry['material_signatures']={row['material']:fit.g.material(bpy.data.materials[row['material']]) for row in entry['bindings']}
    assert len(changed)==50
    return registry,dict(materials=changed,coverage=coverage,
        cause='Metallic reflectance was also used as palette opacity. Partially metallic plate texels therefore retained original blue/silver albedo.',
        scope='Only derived Base Color metal selection; original source maps and PBR response unchanged.')


def fix_shield():
    diagnosis=json.loads((H/'diagnosis.json').read_text())
    target=Vector(diagnosis['shields']['r89']['plane_normal'])
    current=Vector(diagnosis['shields']['r94']['plane_normal'])
    o=bpy.data.objects[SHIELD]
    actor=bpy.data.objects[fit.SOURCE['assembly']['actor_rig']]
    hand=actor.matrix_world@actor.pose.bones['hand_l'].matrix
    land=json.loads((H.parent/'design_r16/grip_landmarks.json').read_text())
    pivot=hand@Vector(land['channel_center_hand_local'])
    old=o.matrix_world.copy()
    delta=current.rotation_difference(target).to_matrix().to_4x4()
    o.matrix_world=Matrix.Translation(pivot)@delta@Matrix.Translation(-pivot)@old
    bpy.context.view_layer.update()
    after=np.array([tuple(p) for p in fit.face_points(o)])
    center=after.mean(0);values,vectors=np.linalg.eigh(np.cov((after-center).T));normal=vectors[:,0]
    if np.dot(normal,np.array(target))<0:normal=-normal
    assert np.max(np.abs(normal-np.array(target)))<2e-5
    # A point at the calibrated palm grip socket remains exactly fixed by the
    # rigid rotation; the actual fist/handle and all arm controls are untouched.
    assert ((Matrix.Translation(pivot)@delta@Matrix.Translation(-pivot))@pivot-pivot).length<1e-6
    return dict(pivot_actual_palm_socket=list(pivot),old_world=[list(x) for x in old],new_world=[list(x) for x in o.matrix_world],
        actual_normal_before=list(current),actual_normal_after=normal.tolist(),
        original_pre_transfer_normal=list(target),rotation_degrees=float(np.degrees(current.angle(target))),
        before_normal_elevation_deg=diagnosis['shields']['r94']['plane_normal_elevation_deg'],
        after_normal_elevation_deg=float(np.degrees(np.arcsin(normal[2]))),
        scope='Rigid shield-only attitude correction about current actual grip socket; arm, wrist, fist and retained center handle untouched.')
