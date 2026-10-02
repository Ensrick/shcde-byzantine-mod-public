import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import beard_variant
def main():
    assert (HERE/'selection_donor.json').exists() and (HERE/'selection_before.json').exists()
    contract={'request':'Sentinel body matches the accepted Hoplite body; keep Sentinel helmet.', 'sentinel_source':str(SOURCE),'sentinel_sha256':sha(SOURCE),'hoplite_source':str(DONOR),'hoplite_sha256':sha(DONOR),'allowed':BODY+REMOVE,'protected':['rig/rest bones/actions/fingers/sockets','Sentinel Faolan helmet and leather lappets recipe','head/eyes/eyebrows','Sentinel bow/arrows/quiver/strap/shield/axe'],'method':'Exact donor mesh, UV, weights and modifier transfer; no remeshing, rest skeleton is identical. Same Hoplite final sleeve and garment shader recipe at render time.','review_state':'Candidate, pending author 3D review; no sprite export or installation.'}
    (HERE/'edit_contract.json').write_text(json.dumps(contract,indent=2))
    bpy.ops.wm.open_mainfile(filepath=str(DONOR));rig=bpy.data.objects[RIG]
    donor_bones={b.name:list(map(list,b.matrix_local)) for b in rig.data.bones}
    donor_states={n:mesh_state(bpy.data.objects[n]) for n in BODY}
    donor_targets={n:[getattr(getattr(m,'target',None),'name',None) for m in bpy.data.objects[n].modifiers] for n in BODY}
    donor_mats={n:[s.material.name for s in bpy.data.objects[n].material_slots] for n in BODY}
    donor_images={node.image.name for n in BODY for slot in bpy.data.objects[n].material_slots if slot.material.use_nodes for node in slot.material.node_tree.nodes if node.type=='TEX_IMAGE' and node.image}
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE));rig=bpy.data.objects[RIG]
    assert {b.name:list(map(list,b.matrix_local)) for b in rig.data.bones}==donor_bones
    protected=[o for o in bpy.data.objects if o.name not in BODY+REMOVE];before=beard_variant.protected_digest(protected);actions=action_digest()
    original_actions=set(bpy.data.actions);original_objects=set(bpy.data.objects)
    # Remove only the replaceable visible body assembly and obsolete collar/liner.
    for name in BODY+REMOVE:
        o=bpy.data.objects.get(name)
        if o:
            mesh=o.data;bpy.data.objects.remove(o,do_unlink=True)
            if mesh.users==0:bpy.data.meshes.remove(mesh)
    for m in list(bpy.data.materials):
        if m.users==0 and m.name in {x for v in donor_mats.values() for x in v}:bpy.data.materials.remove(m)
    with bpy.data.libraries.load(str(DONOR),link=False) as (src,dst):dst.objects=list(BODY)
    imported=dst.objects
    print('## imported',[(n,o.name) for n,o in zip(BODY,imported)],flush=True)
    # Library dependencies may reserve the unsuffixed names before requested objects.
    for name,o in zip(BODY,imported):
        if o.name!=name:
            conflict=bpy.data.objects.get(name)
            if conflict and conflict!=o and conflict not in original_objects:conflict.name='Unused_donor_dependency_'+name
            o.name=name
    for o in imported:
        assert o.name in BODY
        bpy.context.scene.collection.objects.link(o)
        basis=o.matrix_basis.copy();inverse=o.matrix_parent_inverse.copy();o.parent=rig;o.matrix_basis=basis;o.matrix_parent_inverse=inverse
        for i,m in enumerate(o.modifiers):
            if m.type=='ARMATURE':m.object=rig
            if m.type=='SHRINKWRAP':m.target=next(x for x in imported if x.name==donor_targets[o.name][i])
    # Dependency objects from the donor are not part of the Sentinel assembly.
    for o in list(bpy.data.objects):
        if o not in original_objects and o not in imported:bpy.data.objects.remove(o,do_unlink=True)
    for a in list(bpy.data.actions):
        if a not in original_actions:bpy.data.actions.remove(a,do_unlink=True)
    for name in donor_images:
        old=bpy.data.images.get(name)
        used=[node.image for o in imported for slot in o.material_slots if slot.material.use_nodes for node in slot.material.node_tree.nodes if node.type=='TEX_IMAGE' and node.image and node.image.name.rsplit('.',1)[0]==name]
        if used:
            image=used[0]
            if old and old!=image and old.users==0:bpy.data.images.remove(old)
            if not bpy.data.images.get(name):image.name=name
    bpy.context.view_layer.update()
    exact={n:digest(mesh_state(bpy.data.objects[n]))==digest(s) for n,s in donor_states.items()};assert all(exact.values()),exact
    assert beard_variant.protected_digest(protected)==before
    assert action_digest()==actions
    # Packed images retain the accepted source pixels; no donor images need redistributing.
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True)
    report={'candidate':str(CANDIDATE),'candidate_sha256':sha(CANDIDATE),'source_sha256':contract['sentinel_sha256'],'donor_sha256':contract['hoplite_sha256'],'rest_bones_identical':True,'exact_donor_body':exact,'protected_sha256':before,'source_actions_sha256':actions,'materials':{n:[s.material.name for s in bpy.data.objects[n].material_slots] for n in BODY},'selection_nonzero':True,'status':contract['review_state']}
    (HERE/'manifest.json').write_text(json.dumps(report,indent=2));print('## exact donor transfer, protected objects and source animation curves unchanged',flush=True)
if __name__=='__main__':main()
