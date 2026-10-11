"""Both approved shield shapes, exact paint shaders and preserved mask paths."""
import json,sys,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).parent));import review_common as c
R=c.ROOT;H=R/'art/vanguard'
sys.path.insert(0,str(R/'art/hoplite/sprites'));import render_sprites as rs
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
paint=c.load('yellow_vanguard_paint',H/'appearance_r132/pattern_adapter.py')
brightness=c.load('yellow_vanguard_depth',H/'team_review_r134/materials.py')
tri=c.load('yellow_vanguard_triangle',H/'game_ready_r138/triangle_patterns.py')
loader=c.load('yellow_vanguard_gear_loader',R/'art/cataphract/shields/load.py')
patterns=json.loads((H/'appearance_r127/artwork_manifest.json').read_text())
catalog=json.loads((R/'art/cataphract/shields/catalog.json').read_text())['entries']
source=json.loads((H/'game_ready_r122/plan.json').read_text())['groups'][0]
rows=[]

for shape in ('kite','triangular'):
 for pattern in c.artwork.POLICY['units']['Vanguard']['gold_patterns']:
    if shape=='kite':
        path=Path(source['scene']);assert c.sha(path)==source['sha256'].lower()
        bpy.ops.wm.open_mainfile(filepath=str(path))
        row=next(p for p in patterns if p['key']==pattern)
        paint.install(row);paint.set_team(None);brightness.apply()
        ob=bpy.data.objects[paint.TARGET];bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
        mesh=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()),preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
        frozen=bpy.data.objects.new('Heraldry_Kite_Review',mesh);bpy.context.scene.collection.objects.link(frozen)
        # Present the outside face toward the native sprite key light. The
        # carrier's local front is +Y; the renderer's camera/key face -Y.
        frozen.matrix_world=Matrix.Rotation(math.pi,4,'Z')
        for o in bpy.context.scene.objects:
            if o.type in ('MESH','CURVE') and o!=frozen:o.hide_render=True
        visible=[frozen];materials=list(mesh.materials)
        restore=paint.restore_mask;apply_mask=paint.apply_mask
        midpoint=Vector(tuple((min(v.co[i] for v in mesh.vertices)+max(v.co[i] for v in mesh.vertices))/2 for i in range(3)))
        center=tuple(frozen.matrix_world@midpoint)
        scale=1.40
    else:
        entry=next(e for e in catalog if e['key']=='long_kite/'+pattern)
        path=R/entry['library'];assert c.sha(path)==entry['library_sha256']
        bpy.ops.wm.open_mainfile(filepath=str(path))
        objects={k:bpy.data.objects[n] for k,n in entry['objects'].items()}
        for o in objects.values():
            assert not o.users_collection;bpy.context.scene.collection.objects.link(o)
        loader.tint_variant(objects,None);tri.base.material_gain(objects)
        objects['anchor'].matrix_basis=Matrix.Rotation(math.pi,4,'Z')@Matrix(tri.base.approved_fit()['carrier_local_matrix'])
        visible=[objects['board'],objects['paint']]
        materials=list(objects['paint'].data.materials)
        assert materials and not any(m.get('team_colour') for m in materials if m)
        apply_mask=tri.apply_mask
        restore=tri.base.module('yellow_tri_restore',H/'appearance_r125/material_adapter.py').restore_mask
        center=(0,.05,-.232865855);scale=1.40
    source_sha=c.sha(path)
    rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);sc=c.gpu(16)
    sc.camera=None
    edits,audit=c.audit_apply('Vanguard',pattern,materials,shape)
    c.artwork.restore(edits)
    renders=[];masks=[]
    for view,angle in [('close',0),('quarter',30)]:
        c.camera(center,angle,4,scale,(384,512))
        base=c.OUT/'Vanguard/raw'/shape/pattern/view
        renders.append(c.render(base/'gold.png'))
        edits,_=c.audit_apply('Vanguard',pattern,materials,shape)
        renders.append(c.render(base/'white.png'));c.artwork.restore(edits)
        slots=apply_mask(visible);sc.view_settings.view_transform='Raw'
        masks.append(c.render(base/'mask.png'));restore(slots);sc.view_settings.view_transform='Standard'
    assert c.sha(path)==source_sha
    rows.append({'shape':shape,'pattern':pattern,'source':str(path),'source_sha256':source_sha,
                 'exact_restore':True,'renders':renders,'masks':masks,**audit})
    print('VANGUARD GOLD / WHITE',shape,pattern,flush=True)
c.write_receipt('Vanguard',rows)
