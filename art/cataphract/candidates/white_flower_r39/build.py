"""Only replace the flower's packed paint image; preserve current mounted model."""
import bpy, hashlib, json, sys
from pathlib import Path
from mathutils import Vector
R = Path(__file__).resolve().parents[4]
OUT = R/'art/cataphract/review/white_flower_r39'; WORK = OUT/'_work'; WORK.mkdir(exist_ok=True)
sys.path[:0] = [str(R/'art/tools'), str(R/'art/hoplite/sprites'), str(R/'art/cataphract/candidates/rear_trim_r7'), str(R/'art/cataphract/shields')]
import common as c, gear_kit as gk, render_sprites as rs, team_mask
old = json.loads((R/'art/cataphract/review/hoplite_teardrop_r38/manifest.json').read_text())
v = next(v for v in old['variants'] if v['pattern']=='flower_border')
source = R/v['candidate']; assert c.sha(source)==v['candidate_sha256']
art = json.loads((OUT/'artwork_receipt.json').read_text())
assert all(c.sha(R/p)==h for p,h in art['sources'].items())
bpy.ops.wm.open_mainfile(filepath=str(source))
paint = bpy.data.objects['Cataphract_Variant_Paint']; board = bpy.data.objects['Cataphract_Variant_Board']
meshes = {o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
normals = {o.name:c.digest([list(n.vector) for n in o.data.corner_normals]) for o in bpy.context.scene.objects if o.type=='MESH'}
states = {o.name:c.state(o) for o in bpy.context.scene.objects if o.type in ['MESH','ARMATURE'] and o!=paint}
rigs = {o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
materials = {m.name:c.material_hash(m) for m in bpy.data.materials}
paint_basis = c.digest([list(row) for row in paint.matrix_basis])
replaced_material = paint.material_slots[0].material.name
mat = paint.material_slots[0].material.copy(); mat.name='Cataphract_Teardrop_White_Flower_Paint_R39'
paint.material_slots[0].material=mat
im = bpy.data.images.load(str(OUT/'artwork/flower_border_white.png'), check_existing=False)
im.name='Cataphract_White_Flower_Artwork_R39'; im.colorspace_settings.name='sRGB'; im.pack()
mat.node_tree.nodes['R38_Fixed_Hoplite_Artwork'].image=im
assert not mat.get('team_colour') and mat.get('team_mask_preserve_alpha')
assert all(c.material_hash(bpy.data.materials[n])==h for n,h in materials.items())
dest=WORK/'flower_border_white.blend'; bpy.ops.wm.save_as_mainfile(filepath=str(dest))
# Reload the saved candidate before verification/rendering.
bpy.ops.wm.open_mainfile(filepath=str(dest))
assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in meshes.items())
assert all(c.digest([list(v.vector) for v in bpy.data.objects[n].data.corner_normals])==h for n,h in normals.items())
assert all(c.state(bpy.data.objects[n])==h for n,h in states.items())
assert all(c.rig_hash(bpy.data.objects[n])==h for n,h in rigs.items())
assert all(c.material_hash(bpy.data.materials[n])==h for n,h in materials.items() if n!=replaced_material)
paint=bpy.data.objects['Cataphract_Variant_Paint']; board=bpy.data.objects['Cataphract_Variant_Board']
assert c.digest([list(row) for row in paint.matrix_basis])==paint_basis
mat=paint.material_slots[0].material
assert hashlib.sha256(mat.node_tree.nodes['R38_Fixed_Hoplite_Artwork'].image.packed_file.data).hexdigest()==art['artwork']['flower_border_white.png']
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2
cam=gk.ensure_camera('R39_White_Flower_Review'); views={}
def render(name, center, direction, scale, size):
    gk.aim_camera(cam,center,direction,scale);p=OUT/(name+'.png');gk.render_png(cam,p,size)
    views[name]={'path':str(p.relative_to(R)),'sha256':c.sha(p)}
    print('## rendered',name,flush=True)
render('mounted',Vector((0,-.02,1.28)),(-.72,.7,-.24),3.35,(600,680))
for o in bpy.context.scene.objects:
    if o.type=='MESH' and o not in [board,paint]:o.hide_render=True
center=bpy.data.objects['Cataphract_Shield'].matrix_world@Vector((.4332,-.0063,.11275342))
render('red',center,(-.94,.34,-.08),1.53,(480,640))
for slot in board.material_slots:
    m=slot.material
    if m and m.get('team_colour'):m.node_tree.nodes['tint'].inputs[7].default_value=(*(.56*(.24+.76*t)**2.2 for t in (.109,.29,.80)),1)
render('blue',center,(-.94,.34,-.08),1.53,(480,640))
mask=team_mask.TeamMask();mask.apply([board,paint]);bpy.context.scene.view_settings.view_transform='Raw';bpy.context.scene.world.color=(0,0,0)
render('team_mask',center,(-.94,.34,-.08),1.53,(480,640));mask.restore()
(OUT/'manifest.json').write_text(json.dumps({
    'source':str(source.relative_to(R)),'source_sha256':v['candidate_sha256'],
    'candidate':str(dest.relative_to(R)),'candidate_sha256':c.sha(dest),'views':views,
    'checks':{'all_meshes_uv_weights_normals_exact':True,'rigs_and_equipment_states_exact':True,'unaffected_materials_exact_after_reload':True,'source_paint_material_unchanged_before_save':True,'paint_basis_exact':True,'packed_white_art_checked':True},
    'replaced_material':replaced_material,
    'author_review':'White flower and border pending; crescent/star accepted; scalloped star and plain rejected',
    'installed':False,'scope':'Static material-only change. No sprites, deployment or full-action certification.'
},indent=2))
