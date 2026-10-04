"""Matched black-coat material correction on Cataphract and current Border Rider."""
import bpy,sys,json,hashlib,types
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent;OUT=HERE/'review';OUT.mkdir(exist_ok=True);WORK=HERE/'_work'
sys.path[:0]=[str(HERE.parent),str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/border_rider/candidates/shared_mount')]
import apply_coat as coats,common as c,gear_kit as gk,render_sprites as rs
import shield_top_r71 as shield
import source_fist_r19 as fist_source
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rows=[]
textures={str(p.relative_to(R)):c.sha(p) for p in coats.TEXTURES.glob('*.png')}
old_namespace={'__file__':str(HERE.parent/'apply_coat.py')}
old_text=(WORK/'apply_coat_before.py').read_text()
exec(compile(old_text,str(WORK/'apply_coat_before.py'),'exec'),old_namespace)
old_apply=old_namespace['apply_coat']
def graph_signature(mat):
    # Reconnecting an equivalent shader changes link insertion order, not shading.
    def value(socket):
        v=getattr(socket,'default_value',None)
        if v is None or isinstance(v,(str,int,float,bool)):return v
        try:return list(v)
        except TypeError:return str(v)
    nt=mat.node_tree
    return c.digest({'diffuse':list(mat.diffuse_color),'nodes':sorted([
        {'name':n.name,'type':n.bl_idname,'image':n.image.name if n.type=='TEX_IMAGE' and n.image else None,
         'inputs':[value(s) for s in n.inputs],'outputs':[value(s) for s in n.outputs]}
        for n in nt.nodes],key=lambda n:n['name']),
        'links':sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in nt.links)})
cat=json.loads((R/'art/cataphract/review/horse_coats_r41/manifest.json').read_text());black=next(v for v in cat['variants'] if v['coat']=='Black')
for actor in ['Cataphract','Border_Rider']:
    if actor=='Cataphract':
        source=R/black['scene'];assert c.sha(source)==black['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source))
        provenance={'source':str(source.relative_to(R)),'sha256':black['scene_sha256']};center=Vector((0,-.02,1.28));scale=3.35
    else:
        # The source pose helper expects a clean factory session/reference file.
        # Never let the previously opened Cataphract path masquerade as that source.
        bpy.ops.wm.open_mainfile(filepath=str(fist_source.REFERENCE))
        s=shield.source.source.setup();probe=json.loads((shield.c.OUT/'fit_probe.json').read_text())
        frame,_=shield.source.source.apply(s,0,probe);frame,_=shield.source.apply(s,frame,0)
        shield.c.fit.apply_frame(s,frame);s['flex'].apply(frame);shield.apply(s,frame,4,.012)
        provenance={'pose':'R71 accepted stationary forward shooting cycle, phase 1; no action edits','adapter_sha256':c.sha(Path(shield.__file__))};center=Vector((0,0,1.45));scale=4.25
    body=bpy.data.objects[coats.BODY];baseline=body.material_slots[0].material
    # Keep every original material intact by editing a private copy.
    private=baseline.copy();private.name='KenchooCoat_R42_Private';body.material_slots[0].material=private
    mesh={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
    states={o.name:c.state(o) for o in bpy.context.scene.objects if o.type in ['MESH','ARMATURE'] and o!=body}
    body_state=c.state(body);body_state.pop('materials')
    rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
    mats={m.name:c.material_hash(m) for m in bpy.data.materials if m!=private}
    norms={o.name:c.digest([list(n.vector) for n in o.data.corner_normals]) for o in bpy.context.scene.objects if o.type=='MESH'}
    # Exercise a real coat switch: Black -> Bay must match the historical Bay graph.
    old_apply(body,'Bay');bay_hash=graph_signature(body.material_slots[0].material)
    coats.apply_coat(body,'Black');coats.apply_coat(body,'Bay')
    assert graph_signature(body.material_slots[0].material)==bay_hash
    rs.setup_render(cfg,20);rs.setup_lights(cfg,'hoplite-b');bpy.context.scene.render.threads=2
    cam=gk.ensure_camera('R42_Black_Coat_Review');gk.aim_camera(cam,center,(-.72,.7,-.24),scale)
    files={}
    for state,gain in [('before',1.),('after',coats.BLACK_COAT_GAIN)]:
        coats.apply_coat(body,'Black',black_gain=gain)
        p=OUT/(actor+'_'+state+'.png');gk.render_png(cam,p,(680,760));files[state]={'path':str(p.relative_to(R)),'sha256':c.sha(p)}
    mat=body.material_slots[0].material;first=graph_signature(mat)
    coats.apply_coat(body,'Black');assert graph_signature(mat)==first,'Repeated Black gain stacked'
    assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in mesh.items())
    assert all(c.digest([list(v.vector) for v in bpy.data.objects[n].data.corner_normals])==h for n,h in norms.items())
    assert all(c.state(bpy.data.objects[n])==h for n,h in states.items())
    actual=c.state(body);actual.pop('materials');assert actual==body_state
    assert all(c.rig_hash(bpy.data.objects[n])==h for n,h in rigs.items())
    assert all(c.material_hash(bpy.data.materials[n])==h for n,h in mats.items())
    candidate=WORK/(actor+'_Darker_Black_R42.blend');bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    rows.append({'actor':actor,'provenance':provenance,'files':files,'scene':str(candidate.relative_to(R)),'scene_sha256':c.sha(candidate),'gain_linear':coats.BLACK_COAT_GAIN,'checks':{'mesh_count':len(mesh),'rig_count':len(rigs),'protected_material_count':len(mats),'geometry_uv_weights_normals_exact':True,'body_and_equipment_pose_states_exact':True,'original_materials_exact':True,'bay_switch_matches_old_shader':True,'black_reapply_does_not_stack':True}})
    print('## darker black compared',actor,flush=True)
assert all(c.sha(R/p)==h for p,h in textures.items())
(HERE/'receipt.json').write_text(json.dumps({'actors':rows,'old_helper_sha256':hashlib.sha256(old_text.encode()).hexdigest(),'shared_helper_sha256':c.sha(HERE.parent/'apply_coat.py'),'all_coat_texture_hashes_unchanged':textures,'scope':'Only shared Black Base Color density multiplier; normal/specular/roughness unchanged, other five textures and R49 palette unchanged. Static comparisons only, no sprite export or deployment.','author_review':'Darker Black pending; five other Cataphract coats accepted 2026-10-04','installed':False},indent=2))
