"""Read back copied native settings, including nested effector pointers."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import dump,sha,frame

source=Path(sys.argv[sys.argv.index('--source')+1])
out=Path(sys.argv[sys.argv.index('--out')+1])
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
seed=bpy.data.objects['R21 | native mantle']
new=bpy.data.objects['R23 | native mantle']
original=next(m for m in seed.modifiers if m.type=='CLOTH')
candidate=next(m for m in new.modifiers if m.type=='CLOTH')
diff=[]
for label,a,b,allowed in (
    ('settings',original.settings,candidate.settings,{'quality'}),
    ('collision',original.collision_settings,candidate.collision_settings,{'collection','collision_quality'}),
    ('effector_weights',original.settings.effector_weights,candidate.settings.effector_weights,set())):
    for prop in a.bl_rna.properties:
        name=prop.identifier
        if name=='rna_type' or prop.is_readonly or prop.type=='COLLECTION':
            continue
        x,y=getattr(a,name),getattr(b,name)
        if prop.type=='POINTER':
            x,y=x.name if x else None,y.name if y else None
        elif getattr(prop,'is_array',False):
            x,y=list(x),list(y)
        if x!=y:
            diff.append(dict(category=label,property=name,before=x,after=y,allowed=name in allowed))
def mesh_digest(obj):
    values=np.empty(len(obj.data.vertices)*3,dtype=np.float32)
    obj.data.vertices.foreach_get('co',values)
    return hashlib.sha256(values.tobytes()).hexdigest()

def immutable_seed_data(obj):
    correction=obj.vertex_groups.get('R23 | exclude fully sewn collar only')
    return dict(faces=[list(p.vertices) for p in obj.data.polygons],
        groups=[g.name for g in obj.vertex_groups if g!=correction],
        weights=[[(g.group,g.weight) for g in v.groups if correction is None or g.group!=correction.index] for v in obj.data.vertices],
        uv={layer.name:[list(d.uv) for d in layer.data] for layer in obj.data.uv_layers},
        materials=[m.name for m in obj.data.materials])

frame(1)
seed_identical=mesh_digest(seed)==mesh_digest(new)
metadata_identical=immutable_seed_data(seed)==immutable_seed_data(new)
shifts=[(new.matrix_world@b.co-seed.matrix_world@a.co).length for a,b in zip(seed.data.vertices,new.data.vertices)]
receipt=json.loads(source.with_name('bake.json').read_text())
initial_fit=receipt.get('mantle_correction',{}).get('initial_seed_fit')
exclusion=receipt.get('mantle_correction',{}).get('collision_exclusion')
exclusion_verified=False
if exclusion:
    pins=new.vertex_groups[candidate.settings.vertex_group_mass].index
    mask=new.vertex_groups[candidate.collision_settings.vertex_group_object_collisions].index
    hard={v.index for v in new.data.vertices if any(g.group==pins and g.weight>.99 for g in v.groups)}
    excluded={v.index for v in new.data.vertices if any(g.group==mask and g.weight>0 for g in v.groups)}
    exclusion_verified=excluded==hard and len(hard)==exclusion['after_vertices']==150 and candidate.collision_settings.vertex_group_object_collisions==exclusion['after_group']
    assert exclusion_verified
    for item in diff:
        if item['category']=='collision' and item['property']=='vertex_group_object_collisions':
            item['allowed']=True
bounded_fit=bool(initial_fit) and initial_fit['initial_fit_only'] and not initial_fit['postprojection']
if bounded_fit:
    bounded_fit=(max(shifts)<=initial_fit['displacement_guard'] and
        abs(max(shifts)-initial_fit['maximum_shift'])<2e-6 and
        sum(s>1e-6 for s in shifts)==initial_fit['moved_vertices'])
wind=candidate.settings.effector_weights.collection
effectors=[dict(name=o.name,type=o.field.type,strength=o.field.strength,noise=o.field.noise) for o in wind.objects] if wind else None
unexpected=[x for x in diff if not x['allowed']]
report=dict(source_sha256=sha(source),differences=diff,unexpected=unexpected,
    seed_raw_positions_identical=seed_identical,seed_nonposition_data_identical=metadata_identical,
    maximum_initial_seed_shift=max(shifts),bounded_initial_fit_verified=bounded_fit,
    collision_exclusion_matches_original_hard_seams=exclusion_verified,
    effector_collection=wind.name if wind else None,
    isolated_effectors=effectors,pass_scoped_settings=not unexpected and bool(wind) and metadata_identical and (seed_identical or bounded_fit))
report['collision_objects']=[dict(name=o.name,outer=o.collision.thickness_outer,friction=o.collision.cloth_friction,
    single_sided=o.collision.use_culling,normal_impulses=o.collision.use_normal,
    modifier_flags=[dict(viewport=m.show_viewport,render=m.show_render) for m in o.modifiers if m.type=='COLLISION'])
    for o in candidate.collision_settings.collection.objects]
report['pre_bake_stage_snapshot']=source.name=='inspection_native.blend'
dump(out,report)
print({k:v for k,v in report.items() if k!='collision_objects'},flush=True)
