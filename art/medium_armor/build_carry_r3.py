"""R3 carried prop: flatten depth, brighter steel and modestly sharper glints.

R2 is immutable. The carry assembly alone is changed, not any worn armor.
Run headlessly in Blender 4.4. Native worker pixels are composed separately.
"""
from pathlib import Path
import bpy, json, hashlib, math, struct
from mathutils import Matrix

HERE=Path(__file__).resolve().parent
SOURCE=HERE/'local_blends/medium_chest_shoulders_r2.blend'
OUT=HERE/'review/carry_r3';OUT.mkdir(parents=True,exist_ok=True)
SOURCE_HASH=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene;root=bpy.data.objects['Medium_Armour_Carry_Root']
parts=[o for o in bpy.data.objects if o.type=='MESH']
assert len(parts)==3 and sum(len(o.data.vertices) for o in parts)==994

def digest(obj):
    h=hashlib.sha256()
    for v in obj.data.vertices:h.update(struct.pack('<3f',*v.co))
    for p in obj.data.polygons:h.update(struct.pack('<'+'I'*len(p.vertices),*p.vertices))
    for layer in obj.data.uv_layers:
        for uv in layer.data:h.update(struct.pack('<2f',*uv.uv))
    return h.hexdigest()

before={o.name:digest(o) for o in parts}
original_materials={o.name:list(o.data.materials) for o in parts}
# Keep geometry and UVs intact; a carry-only transform compresses the empty
# garment front/back around the existing garment center. Width/length stay 1.
flatten=bpy.data.objects.new('Carry_Only_Depth_Flatten_070',None)
scene.collection.objects.link(flatten);flatten.parent=root;flatten.scale=(1,.70,1)
for obj in parts:obj.parent=flatten

cam=scene.camera
def render(name,px=400,scale=.76):
    scene.render.resolution_x=px;scene.render.resolution_y=px
    cam.data.ortho_scale=scale
    scene.render.filepath=str(OUT/(name+'.png'))
    bpy.ops.render.render(write_still=True)

carry=Matrix(((0,-1,0),(0,0,-1),(1,0,0)))
angles=[-135,-90,-45,0,45,90,135,180]
def facing(f):root.rotation_euler=(Matrix.Rotation(math.radians(-angles[f]),3,'Z')@carry).to_euler()

# Matched material-only comparison: identical compressed geometry, camera/light.
for f in (3,5):
    facing(f);render(f'flat_old_material_f{f}')
    render(f'flat_old_material_f{f}_native',64,64/57.37)

copies={}
for obj in parts:
    for i,material in enumerate(original_materials[obj.name]):
        if material.name not in copies:
            m=material.copy();m.name='Medium_Carry_R3_'+material.name
            nodes=m.node_tree.nodes;links=m.node_tree.links
            bsdf=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
            # Original metallic map still identifies plates vs leather edging.
            metal=nodes['Image Texture.001'].outputs['Color']
            nodes['Math'].inputs[1].default_value=.68
            nodes['Mix'].inputs[3].default_value=.34
            original=bsdf.inputs['Base Color'].links[0].from_socket
            gain=nodes.new('ShaderNodeMixRGB');gain.name='Steel reflectance 1.50'
            gain.blend_type='MULTIPLY';gain.inputs[0].default_value=1
            gain.inputs[2].default_value=(1.5,1.5,1.5,1)
            links.new(original,gain.inputs[1])
            choose=nodes.new('ShaderNodeMixRGB');choose.name='Steel only, preserve leather'
            choose.blend_type='MIX'
            links.new(metal,choose.inputs[0]);links.new(original,choose.inputs[1]);links.new(gain.outputs[0],choose.inputs[2])
            links.new(choose.outputs[0],bsdf.inputs['Base Color'])
            copies[material.name]=m
        obj.data.materials[i]=copies[material.name]

for f in range(8):
    facing(f);render(f'carry_f{f}_detail')
    render(f'carry_f{f}_native',64,64/57.37)
facing(3)
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'local_blends/medium_carry_r3.blend'))
assert {o.name:digest(o) for o in parts}==before
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==SOURCE_HASH
receipt={
    'baseline':str(SOURCE),'baseline_sha256':SOURCE_HASH,
    'status':'R3 static review candidate; not installed',
    'author_verdict_on_r2':'Generally good; requests shinier steel, slight flattening and front arm outside the garment',
    'operation':'Carry-only parent scale (1,0.70,1) in original garment coordinates; 30 percent less front/back depth',
    'protected_mesh_uv_digests':before,'vertices':994,'mesh_and_uvs_unchanged':True,
    'material_delta':{'steel_albedo_linear_gain':1.5,'metallic_map_multiplier':[.6,.68],'steel_roughness':[.45,.34],
                      'leather':'Same base color and roughness inputs; metallic map controls steel-only brightness'},
    'lighting_camera':'Exact R2 saved scene, native-v7; 30 degrees; fixed lights; 57.37 native px/m',
    'render_coverage':'8 detail + 8 native-size views; matched old-material flat f3/f5 comparison',
    'composite_scope':'Front fitting translation and foreground mask handled in preview_carry_r3.py',
    'limits':'No 3D worker/arm collision claim: worker is native 2D pixels. Static phase 0 only; full walk and shadow pending.'}
(HERE/'carry_r3_receipt.json').write_text(json.dumps(receipt,indent=2))
print('R3 saved',OUT,flush=True)
