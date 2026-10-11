"""Matched current Sentinel geometry, gold/white paint, neutral native masks."""
import json,math,sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
import review_common as c

UNIT=c.ROOT/'art/sentinel'
path=Path('D:/CodexArtReviews/sentinel_team_depth_r65/Sentinel_Team_Depth_R65_v4.blend')
source_sha=c.sha(path)
bpy.ops.wm.open_mainfile(filepath=str(path));sc=c.gpu(24)
board=next(o for o in sc.objects if 'VikingShieldWood_Circle.000' in o.name)
tt=bpy.data.objects['Review_Turntable'];cam=bpy.data.objects['Sentinel_Body_Review_Camera'];sc.camera=cam
items=json.loads((UNIT/'review/team_palette_r64/APPROVED_PATTERNS.json').read_text())['patterns']
depth=c.load('heraldry_sentinel_depth',UNIT/'review/team_depth_r65/materials.py')
sys.path.insert(0,str(c.ROOT/'art/hoplite/sprites'));import render_sprites as rs
cfg=json.loads((c.ROOT/'art/hoplite/sprites/sprite_config.json').read_text())
rows=[]

def mask(objects):
    slots={o.data:tuple(o.data.materials) for o in objects if o.type=='MESH'}
    clones={}
    for mesh,mats in slots.items():
        for i,mat in enumerate(mats):
            if mat not in clones:
                copy=mat.copy();copy.use_nodes=True;nt=copy.node_tree
                out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
                emit=nt.nodes.new('ShaderNodeEmission');emit.inputs['Color'].default_value=(0,0,0,1)
                signals=[n for n in nt.nodes if n.name.startswith('Sprite_Team_Mask_R')]
                if signals:
                    assert len(signals)==1;nt.links.new(signals[0].outputs[0],emit.inputs['Color'])
                elif any(n.get('team_preview') for n in nt.nodes):
                    attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_name='sprite_team'
                    nt.links.new(attr.outputs['Fac'],emit.inputs['Color'])
                nt.links.new(emit.outputs[0],out.inputs['Surface']);clones[mat]=copy
            mesh.materials[i]=clones[mat]
    return slots,clones

for item in items:
    pattern=item['key']
    if pattern not in c.artwork.POLICY['units']['Sentinel']['gold_patterns']:continue
    donor=UNIT/item['candidate'];assert c.sha(donor)==item['candidate_sha256']
    with bpy.data.libraries.load(str(donor),link=False) as (a,b):
        b.objects=[n for n in a.objects if 'VikingShieldWood_Circle.000' in n]
        assert len(b.objects)==1
    board.data=b.objects[0].data
    for mat in board.data.materials:
        if not mat.use_nodes:continue
        for n in mat.node_tree.nodes:
            if n.name=='SHCDE_Team_Color':n.outputs[0].default_value=(.67,.67,.67,1)
    depth.apply(board.data.materials)
    edits,audit=c.audit_apply('Sentinel',pattern,board.data.materials)
    c.artwork.restore(edits)
    masks=[];renders=[]
    # This idle carries the shield on the back. Rear/rear-quarter native
    # directions actually expose the artwork, unlike front native3.
    for view in ('close','native6','native7'):
        sc.camera=cam
        if view=='close':
            tt.rotation_euler.z=math.pi;cam.data.ortho_scale=.72;cam.location=(0,-8,2.2)
            cam.rotation_euler=(Vector((0,0,1.13))-cam.location).to_track_quat('-Z','Y').to_euler()
            sc.render.resolution_x=sc.render.resolution_y=360
        else:
            native=rs.Camera(cfg);sc.camera=bpy.context.scene.camera
            tt.rotation_euler.z=math.radians((3-int(view[-1]))*45)
        bpy.context.view_layer.update()
        base=c.OUT/'Sentinel/raw'/pattern/view
        renders.append(c.render(base/'gold.png'))
        edits,_=c.audit_apply('Sentinel',pattern,board.data.materials)
        renders.append(c.render(base/'white.png'))
        c.artwork.restore(edits)
        saved,clones=mask([o for o in sc.objects if not o.hide_render])
        sc.view_settings.view_transform='Raw';masks.append(c.render(base/'mask.png'))
        for mesh,mats in saved.items():
            for i,mat in enumerate(mats):mesh.materials[i]=mat
        for mat in clones.values():bpy.data.materials.remove(mat)
        sc.view_settings.view_transform='Standard'
    rows.append({'pattern':pattern,'source':str(donor),'source_sha256':c.sha(donor),
                 'assembly':str(path),'assembly_sha256':source_sha,'exact_restore':True,
                 'renders':renders,'masks':masks,**audit})
    print('SENTINEL GOLD / WHITE',pattern,flush=True)
assert c.sha(path)==source_sha
c.write_receipt('Sentinel',rows)
