"""Mount existing Sentinel round shield styles on the accepted R36 rider."""
import bpy, json, sys
from pathlib import Path
from mathutils import Matrix, Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/current_round_r40';OUT.mkdir(parents=True,exist_ok=True)
WORK=OUT/'_work';WORK.mkdir(exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c,gear_kit as gk,render_sprites as rs
base=json.loads((R/'art/cataphract/review/deeper_team_r36/receipt.json').read_text())
source=R/base['candidate'];assert c.sha(source)==base['candidate_sha256']
original=json.loads((R/'art/cataphract/review/shield_sentinel_round_r26/manifest.json').read_text())
white=json.loads((R/'art/cataphract/review/shield_white_round_r28/manifest.json').read_text())
donors={v['pattern']:v for v in original['variants']};donors.update({v['pattern']:v for v in white['variants']})
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());variants=[]
def normals(o):return c.digest([list(n.vector) for n in o.data.corner_normals])
def attributes(o):
    result={}
    for a in o.data.attributes:
        if a.name.startswith('.'):continue
        result[a.name]={'domain':a.domain,'type':a.data_type,'values':[]}
        for d in a.data:
            value=next((getattr(d,k) for k in ['value','vector','color'] if hasattr(d,k)),None)
            result[a.name]['values'].append(value if isinstance(value,(bool,int,float,str)) else list(value) if value is not None else None)
    return c.digest(result)
def set_team(objects,rgb):
    seen=set()
    for o in objects.values():
        for slot in o.material_slots:
            m=slot.material
            if m and m.name not in seen and m.use_nodes and 'SHCDE_Team_Color' in m.node_tree.nodes:
                m.node_tree.nodes['SHCDE_Team_Color'].outputs[0].default_value=(*(.56*.67*t for t in rgb),1)
                m['cataphract_team_depth_r40']=.56;seen.add(m.name)
    assert seen
    return sorted(seen)
def render_mask(objects):
    # Honor the donor's per-pixel team mask, not an opaque material flag.
    for o in objects.values():
        for slot in o.material_slots:
            old=slot.material;mat=bpy.data.materials.new('R40_Identity_'+(old.name if old else 'empty'));mat.use_nodes=True
            slot.material=mat
            if old and old.use_nodes:
                mat=old.copy();slot.material=mat
            nt=mat.node_tree;out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
            em=nt.nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=(0,0,0,1);em.inputs['Strength'].default_value=1
            mask=next((n for n in nt.nodes if n.name.startswith('Sprite_Team_Mask_')),None)
            if mask:
                combine=nt.nodes.new('ShaderNodeCombineColor');combine.mode='RGB';nt.links.new(mask.outputs[0],combine.inputs['Red']);nt.links.new(combine.outputs['Color'],em.inputs['Color'])
            nt.links.new(em.outputs[0],out.inputs['Surface'])
for pattern,v in donors.items():
    donor=R/v['scene'];assert c.sha(donor)==v['scene_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(donor))
    donor_checks={role:{'mesh':c.mesh_hash(bpy.data.objects[n]),'normals':normals(bpy.data.objects[n]),'attributes':attributes(bpy.data.objects[n]),'materials':[c.material_hash(s.material) for s in bpy.data.objects[n].material_slots]} for role,n in v['objects'].items()}
    bpy.ops.wm.open_mainfile(filepath=str(source))
    existing=set(bpy.data.objects);oldshield=['Cataphract_Variant_Board','Cataphract_Variant_Paint']
    protected={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
    states={o.name:c.state(o) for o in bpy.context.scene.objects if o.type in ['MESH','ARMATURE']}
    rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
    materials={m.name:c.material_hash(m) for m in bpy.data.materials}
    with bpy.data.libraries.load(str(donor),link=False) as (src,dst):dst.objects=list(v['objects'].values())
    objects=dict(zip(v['objects'],dst.objects));carrier=bpy.data.objects['Cataphract_Shield']
    for role,o in objects.items():
        assert c.mesh_hash(o)==donor_checks[role]['mesh'] and normals(o)==donor_checks[role]['normals'] and attributes(o)==donor_checks[role]['attributes']
        assert [c.material_hash(s.material) for s in o.material_slots]==donor_checks[role]['materials']
        bpy.context.scene.collection.objects.link(o);o.parent=carrier;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix(v['fit_matrix'])
        o.hide_render=False;o.hide_viewport=False
        if o.animation_data:o.animation_data_clear()
        o.name='Cataphract_Round_'+pattern+'_'+role+'_R40'
    for o in list(bpy.data.objects):
        if o not in existing and o not in objects.values():bpy.data.objects.remove(o,do_unlink=True)
    for name in oldshield:bpy.data.objects[name].hide_render=True;bpy.data.objects[name].hide_viewport=True
    bpy.context.view_layer.update();edited=set_team(objects,(.80,.109,.219))
    for n in oldshield:states[n]['hide_render']=states[n]['hide_viewport']=True
    def check():
        assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in protected.items())
        assert all(c.state(bpy.data.objects[n])==h for n,h in states.items())
        assert all(c.rig_hash(bpy.data.objects[n])==h for n,h in rigs.items())
        assert all(c.material_hash(bpy.data.materials[n])==h for n,h in materials.items())
        for role,o in objects.items():
            assert c.mesh_hash(o)==donor_checks[role]['mesh'] and normals(o)==donor_checks[role]['normals'] and attributes(o)==donor_checks[role]['attributes']
            assert list(map(list,o.matrix_basis))==v['fit_matrix']
            assert o.parent==bpy.data.objects['Cataphract_Shield']
    check();dest=WORK/(pattern+'.blend');bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    names={role:o.name for role,o in objects.items()}
    bpy.ops.wm.open_mainfile(filepath=str(dest));objects={role:bpy.data.objects[n] for role,n in names.items()};check()
    rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2
    cam=gk.ensure_camera('R40_Round_Review');views={}
    def render(label,center,direction,scale,size):
        gk.aim_camera(cam,center,direction,scale);p=OUT/(pattern+'_'+label+'.png');gk.render_png(cam,p,size)
        views[label]={'path':str(p.relative_to(R)),'sha256':c.sha(p)};print('## round rendered',pattern,label,flush=True)
    render('mounted',Vector((0,-.02,1.28)),(-.72,.7,-.24),3.35,(600,680))
    if pattern=='flower_border':
        render('front',Vector((0,-.02,1.28)),(0,1,-.18),3.35,(600,680))
        render('side',Vector((0,-.02,1.28)),(-1,0,-.18),3.35,(600,680))
        render('back',Vector((0,-.02,1.28)),(0,-1,-.18),3.35,(600,680))
    for o in bpy.context.scene.objects:
        if o.type=='MESH' and o not in objects.values():o.hide_render=True
    board=objects['board'];center=board.matrix_world@Vector((0,-.008082,.02));face=board.matrix_world.to_3x3()@Vector((0,0,1))
    render('red',center,-face,.67,(480,480));set_team(objects,(.109,.29,.80));render('blue',center,-face,.67,(480,480))
    render_mask(objects);bpy.context.scene.view_settings.view_transform='Raw';bpy.context.scene.world.color=(0,0,0)
    render('mask',center,-face,.67,(480,480))
    variants.append({'key':'sentinel_round/'+pattern,'scene':str(dest.relative_to(R)),'scene_sha256':c.sha(dest),'donor_scene':v['scene'],'donor_sha256':v['scene_sha256'],'objects':names,'fit_matrix':v['fit_matrix'],'diameter_m':.55,'team_field_linear_multiplier':.56*.67,'views':views,'checks':{'rider_horse_pose_rigs_materials_exact':True,'donor_geometry_uv_normals_attributes_exact':True,'saved_candidate_reloaded':True,'only_old_visible_shield_hidden':True},'review':'Current rider mount and team depth pending author review'})
    assert c.sha(source)==base['candidate_sha256'] and c.sha(donor)==v['scene_sha256']
(OUT/'manifest.json').write_text(json.dumps({'source':base['candidate'],'source_sha256':base['candidate_sha256'],'variants':variants,'scope':'Round shields only on accepted R36 rider; no anatomy or pose edits; static mask and fitting review only','installed':False},indent=2))
