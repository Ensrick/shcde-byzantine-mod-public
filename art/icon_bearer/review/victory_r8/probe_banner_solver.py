"""Isolated native main-cloth probes; no source/cache/render/animation writes.

Separate unbaked modifiers on copies retain actual moving targets and colliders.
This separates wind response from material instability before a full render.
"""
import bpy,json,sys,struct,math
from pathlib import Path
import numpy as np
out=Path(next(a.split('=',1)[1] for a in sys.argv if a.startswith('--out=')));out.mkdir(parents=True,exist_ok=True)
r=json.loads((Path(bpy.data.filepath).parent/'receipt.json').read_text())
sc=bpy.context.scene;src=bpy.data.objects[r['native_cloths'][1]['object']];sm=next(m for m in src.modifiers if m.type=='CLOTH')
std=bpy.data.objects['IB_Icon_Standard']
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=m.show_render=False
def copy(a,b):
    for p in a.bl_rna.properties:
        if p.is_readonly or p.identifier=='rna_type':continue
        try:setattr(b,p.identifier,getattr(a,p.identifier))
        except (TypeError,ValueError,AttributeError):pass
tests=[]
for label,mass,wind in [('zero_wind',.002,0),('mass06',.06,1),('mass30',.3,1)]:
    o=src.copy();o.data=src.data.copy();o.name='Probe_'+label;sc.collection.objects.link(o)
    o.hide_viewport=False;o.hide_set(False);o.hide_render=True
    for m in list(o.modifiers):o.modifiers.remove(m)
    m=o.modifiers.new('Fresh isolated native material probe','CLOTH');copy(sm.settings,m.settings);copy(sm.collision_settings,m.collision_settings)
    m.settings.rest_shape_key=o.data.shape_keys.key_blocks['Basis'];m.settings.mass=mass
    copy(sm.settings.effector_weights,m.settings.effector_weights);m.settings.effector_weights.wind=wind
    m.point_cache.frame_start=1;m.point_cache.frame_end=265;m.point_cache.use_disk_cache=True;m.point_cache.name=o.name
    m.show_viewport=m.show_render=False
    tests.append((o,m,label,mass,wind))
for o in sm.collision_settings.collection.objects:
    o.hide_viewport=False;o.hide_set(False)
    for m in o.modifiers:
        if m.type=='COLLISION':m.show_viewport=True
sc.frame_start=1;sc.frame_end=265;sc.frame_set(1);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'solver_probes.blend'),compress=True)
rows=[]
for o,m,label,mass,wind in tests:
    sc.frame_set(1);m.show_viewport=True;bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
    with bpy.context.temp_override(point_cache=m.point_cache,object=o,active_object=o):bpy.ops.ptcache.bake(bake=True)
    assert m.point_cache.is_baked
    group=o.vertex_groups[m.settings.vertex_group_mass];pins=[v.index for v in o.data.vertices if any(w.group==group.index and w.weight>.99999 for w in v.groups)]
    samples=[]
    for f in list(range(191,221,2))+[85,101,119,133,175]:
        sc.frame_set(f);bpy.context.view_layer.update();ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
        M=std.matrix_world.inverted();co=np.array([tuple(M@ev.matrix_world@v.co) for v in me.vertices])[:1533];ev.to_mesh_clear()
        samples.append({'frame':f,'drop_m':float(co[pins,2].mean()-co[:,2].min()),'width_m':float(np.ptp(co[:,0]))})
    row={'label':label,'mass':mass,'wind_weight':wind,'samples':samples};rows.append(row)
    (out/'probe_report.json').write_text(json.dumps({'source_sha256':r['candidate_sha256'],'complete':False,'rows':rows},indent=2))
    print('## isolated probe',label,[(s['frame'],round(s['drop_m'],3)) for s in samples],flush=True)
    m.show_viewport=False
(out/'probe_report.json').write_text(json.dumps({'source_sha256':r['candidate_sha256'],'method':'Native solver, copied actual target keys/colliders. No output modification. Single main banner only.','rows':rows},indent=2))
