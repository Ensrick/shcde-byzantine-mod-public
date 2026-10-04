"""Shared six horse materials on one approved mounted Cataphract; no pose edits."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/horse_coats_r41';OUT.mkdir(parents=True,exist_ok=True)
WORK=OUT/'_work';WORK.mkdir(exist_ok=True)
sys.path[:0]=[str(R/'art/horse/kenchoo_coats/six_coats_r49'),str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import material_coats as coats,common as c,gear_kit as gk,render_sprites as rs
rounds=json.loads((R/'art/cataphract/review/current_round_r40/manifest.json').read_text())
base=next(v for v in rounds['variants'] if v['key']=='sentinel_round/flower_border')
source=R/base['scene'];assert c.sha(source)==base['scene_sha256']
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());variants=[]
inputs=[R/'art/horse/kenchoo_coats/six_coats_r49/material_coats.py',R/'art/horse/kenchoo_coats/apply_coat.py',*coats.original.TEXTURES.glob('*.png'),coats.original.TEXTURES/'manifest.json']
input_hashes={str(p.relative_to(R)):c.sha(p) for p in inputs}
def finish_links(mat):
    bs=mat.node_tree.nodes['Principled BSDF']
    return {name:[(l.from_node.name,l.from_socket.identifier) for l in bs.inputs[name].links] for name in ['Normal','Specular Tint','Metallic','Roughness']}
for coat in coats.COATS:
    bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
    body=bpy.data.objects[coats.original.BODY];baseline=body.material_slots[0].material;old_material=baseline.name
    meshes={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
    normals={o.name:c.digest([list(n.vector) for n in o.data.corner_normals]) for o in bpy.context.scene.objects if o.type=='MESH'}
    states={o.name:c.state(o) for o in bpy.context.scene.objects if o.type in ['MESH','ARMATURE']}
    rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
    materials={m.name:c.material_hash(m) for m in bpy.data.materials}
    material_users={m.name:m.users for m in bpy.data.materials}
    finish=finish_links(baseline)
    packed={n.name:hashlib.sha256(n.image.packed_file.data).hexdigest() for n in baseline.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and n.image.packed_file}
    report=coats.apply_coat(body,coat,baseline)
    im=body.material_slots[0].material.node_tree.nodes['Image Texture'].image
    if not im.packed_file:im.pack()
    states[body.name]['materials']=c.state(body)['materials']
    def check(reloaded=False):
        assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in meshes.items())
        assert all(c.digest([list(v.vector) for v in bpy.data.objects[n].data.corner_normals])==h for n,h in normals.items())
        assert all(c.state(bpy.data.objects[n])==h for n,h in states.items())
        assert all(c.rig_hash(bpy.data.objects[n])==h for n,h in rigs.items())
        for n,h in materials.items():
            if reloaded and n==old_material:continue
            if reloaded and n not in bpy.data.materials:
                assert material_users[n]==0,('Missing live material',n)
            else:assert c.material_hash(bpy.data.materials[n])==h,n
        assert finish_links(body.material_slots[0].material)==finish
        for name,h in packed.items():
            if name=='Image Texture' and coat in coats.original.COATS:continue
            assert hashlib.sha256(body.material_slots[0].material.node_tree.nodes[name].image.packed_file.data).hexdigest()==h
    check();dest=WORK/(coat+'.blend');bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(dest));body=bpy.data.objects[coats.original.BODY];check(True)
    rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2
    cam=gk.ensure_camera('R41_Cataphract_Horse_Coats');views={}
    for label,direction in [('quarter',(-.72,.7,-.24)),('side',(-1,0,-.18))]:
        gk.aim_camera(cam,Vector((0,-.02,1.28)),direction,3.35);p=OUT/(coat+'_'+label+'.png');gk.render_png(cam,p,(660,720))
        views[label]={'path':str(p.relative_to(R)),'sha256':c.sha(p)}
    variants.append({'coat':coat,'scene':str(dest.relative_to(R)),'scene_sha256':c.sha(dest),'views':views,'material_recipe':report,'removed_unused_source_materials':[n for n in materials if n not in bpy.data.materials and n!=old_material],'checks':{'all_geometry_uv_weights_normals_exact':True,'all_rigs_poses_equipment_states_exact':True,'unaffected_live_materials_exact_after_reload':True,'horse_normal_specular_metallic_roughness_links_exact':True,'candidate_reloaded':True}})
    assert all(c.sha(R/p)==h for p,h in input_hashes.items()) and c.sha(source)==base['scene_sha256']
    print('## coat rendered and verified',coat,flush=True)
(OUT/'manifest.json').write_text(json.dumps({'source':base['scene'],'source_sha256':base['scene_sha256'],'input_hashes':input_hashes,'variants':variants,'installed':False,'author_review':'Current Cataphract horse colors awaiting appearance review','scope':'Only horse body materials and R49 semantic hair/muzzle/hoof attributes; all rider/barding/tack/shield pose and materials preserved. Four existing coats plus two shared-horse options; runtime pool unchanged.'},indent=2))
