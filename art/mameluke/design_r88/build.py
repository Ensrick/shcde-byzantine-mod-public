"""Reuse the Cataphract's fitted scale body and matching horse shaders unchanged."""
from pathlib import Path
import bpy,json,sys,numpy as np
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(H),str(R/'art/cataphract/candidates/rear_trim_r7')]
import guard as g,common as c
I=json.loads((H/'intake.json').read_text(encoding='utf-8'))
D=json.loads((H/'source_probe.json').read_text(encoding='utf-8'))['cataphract']
assert g.sha(I['source_scene'])==I['source_sha256']
assert g.sha(I['cataphract_scene'])==I['cataphract_sha256']==D['sha256']
bpy.ops.wm.open_mainfile(filepath=I['source_scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
original={o.name:g.geo(o) for o in s.objects if o.type=='MESH'}
states={o.name:c.state(o) for o in s.objects};materials={m.name:c.material_hash(m) for m in bpy.data.materials}
actions=g.actions();rigs={o.name:c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'}
before=set(bpy.data.objects)
with bpy.data.libraries.load(I['cataphract_scene'],link=False) as (a,b):
    b.objects=list(I['body_objects']);b.materials=list(I['horse_materials'])
parts=list(b.objects);newmats=list(b.materials);rest=g.rest(rig);bind_errors={};rows=[]
for source_name,o in zip(I['body_objects'],parts):
    assert o and g.geo(o)==D['body'][source_name]['geometry']
    assert [g.material(sl.material) for sl in o.material_slots]==D['body'][source_name]['materials']
    source_row=next(z for z in D['visible'] if z['object']==source_name)
    assert [list(r) for r in o.matrix_basis]==source_row['basis']
    assert [list(r) for r in o.matrix_parent_inverse]==source_row['inverse']
    # The Mameluke has additional left-arm IK controls and a different control
    # hierarchy. Deformation uses the same absolute weighted-bone rest frames.
    weighted={o.vertex_groups[z.group].name for v in o.data.vertices for z in v.groups
              if o.vertex_groups[z.group].name in D['rest']}
    assert weighted and all(n in rest for n in weighted)
    err=max(float(np.max(np.abs(np.array(D['rest'][n]['matrix'])-np.array(rest[n]['matrix'])))) for n in weighted)
    assert err<2e-6,('Incompatible weighted bind frames; do not refit',source_name,err)
    bind_errors[source_name]=err
    s.collection.objects.link(o);o.name='Mameluke_R88_'+source_name
    o.parent=rig
    for mod in o.modifiers:
        if mod.type=='ARMATURE':mod.object=rig
    o.hide_render=False;o.hide_viewport=False;o.hide_set(False)
    o['fitted_source_scene']=I['cataphract_scene'];o['fitted_source_sha256']=I['cataphract_sha256']
    o['fitted_source_object']=source_name
    assert g.geo(o)==D['body'][source_name]['geometry']
    rows.append(dict(object=o.name,source_object=source_name,geometry=D['body'][source_name]['geometry'],
        vertices=len(o.data.vertices),faces=len(o.data.polygons),materials=[sl.material.name for sl in o.material_slots],
        source_material_signatures=D['body'][source_name]['materials'],weighted_rest_max_error=err))
for name,m in zip(I['horse_materials'],newmats):
    assert m and g.material(m)==D['horse_materials'][name]
keep=set(parts)
for o in list(bpy.data.objects):
    if o not in before and o not in keep:bpy.data.objects.remove(o,do_unlink=True)
hidden=['Mameluke_Dark_Metal_Lamellar_R8','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Byzantine_Mail_Front_Slit_Liner']
for n in hidden:bpy.data.objects[n].hide_render=True;bpy.data.objects[n].hide_set(True)
targets={'Cataphract_R6_Front_Quarter_Armor':'body','Cataphract_R7_Hind_Quarter_Armor':'body',
    'Cataphract_R8_Fitted_Throat_Neck_Armor':'neck','Cataphract_R9_Joined_Poll_Face_Armor':'head',
    'Cataphract_R13_Upper_Tail_Lamellar_Closure':'body','Mameluke_R56_Saddle_Rear_Coverage_Underlap':'body'}
changed=[]
for name,kind in targets.items():
    o=bpy.data.objects[name];assert not o.hide_render and len(o.material_slots)==1
    mat=next(m for n,m in zip(I['horse_materials'],newmats) if n.endswith('_'+kind))
    required={n.uv_map for n in mat.node_tree.nodes if n.type in ['UVMAP','NORMAL_MAP'] and n.uv_map}
    assert required and required.issubset({u.name for u in o.data.uv_layers})
    old=o.material_slots[0].material.name;o.material_slots[0].material=mat
    changed.append(dict(object=name,old=old,material=mat.name,source_signature=D['horse_materials'][next(n for n,m in zip(I['horse_materials'],newmats) if m==mat)]))
newnames=[o.name for o in parts]
def verify():
    assert {n:g.geo(bpy.data.objects[n]) for n in original}==original
    assert {n:c.material_hash(bpy.data.materials[n]) for n in materials}==materials
    assert {n:c.rig_hash(bpy.data.objects[n]) for n in rigs}==rigs
    current_actions=g.actions()
    assert all(current_actions[n]==v for n,v in actions.items())
    for n,st in states.items():
        expected=json.loads(json.dumps(st))
        if n in hidden:expected['hide_render']=True
        if n in targets:
            item=next(z for z in changed if z['object']==n)
            expected['materials']=[[link,item['material']] for link,_ in expected['materials']]
        assert json.loads(json.dumps(c.state(bpy.data.objects[n])))==expected,('Protected object changed',n)
    for row in rows:
        ob=bpy.data.objects[row['object']]
        assert g.geo(ob)==row['geometry']
        assert [g.material(sl.material) for sl in ob.material_slots]==row['source_material_signatures']
        assert all(m.object==bpy.data.objects['Shared_Humanoid_CC0_Rig'] for m in ob.modifiers if m.type=='ARMATURE')
    for item in changed:assert g.material(bpy.data.objects[item['object']].material_slots[0].material)==item['source_signature']
    return dict(original_meshes_exact=len(original),original_materials_exact=len(materials),original_actions_exact=len(actions),
        original_rigs_exact=len(rigs),original_object_states_scoped=True,donor_body_geometry_uv_weights_exact=True,
        donor_PBR_graphs_packed_texture_payloads_exact=True,weighted_rest_frame_errors=bind_errors,
        horse_base_geometry_identical_to_Cataphract=True,horse_shader_slots_changed=len(changed),scope='Static direct reuse only; current actions preserved, all-action garment fit not certified')
assert g.geo(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'])==next(z['geometry'] for z in D['visible'] if z['object']=='Kenchoo_Body_CC0_Gaits_PROOF')
bpy.context.view_layer.update();checks=verify();print('## R88 direct source reuse guards',checks,flush=True)
O=Path(I['output']);O.mkdir(parents=True,exist_ok=True);dest=O/'Mameluke_R88_Direct_Cataphract_Scale_Body_Horse.blend';assert not dest.exists()
for m in bpy.data.materials:m.use_fake_user=True
for a in bpy.data.actions:a.use_fake_user=True
bpy.context.preferences.filepaths.save_version=0;bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest));reopened=verify()
(H/'scene_receipt.json').write_text(json.dumps(dict(scene=str(dest),scene_sha256=g.sha(dest),source_scene=I['source_scene'],source_sha256=I['source_sha256'],
    donor_scene=I['cataphract_scene'],donor_sha256=I['cataphract_sha256'],parts=rows,horse_slots=changed,hidden=hidden,
    original_mesh_hashes=original,original_material_hashes=materials,original_rig_hashes=rigs,original_action_hashes=actions,
    reopened_checks=reopened,author_review='pending',installed=False),indent=2),encoding='utf-8')
print('## R88 saved and reopened exact fitted body reuse',flush=True)
