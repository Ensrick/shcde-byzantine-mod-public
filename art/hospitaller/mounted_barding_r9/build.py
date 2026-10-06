"""Turn stirrup irons at their seats and project new prints on the fitted cloth."""
import hashlib
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'mounted_barding_r8'))
from tack import parts

cfg=json.loads((here/'settings.json').read_text())
source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
style=sys.argv[sys.argv.index('--')+3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
expected={'templar':'8623acd8a4d8190c7f87ba77a0e9bc2944ab65df922c9c0d9e0fab14e91bae88',
          'jerusalem':'c2bc146e1b8f9caa45951819f5f5af0ce47e1ae6355797ee92420131859c30d1'}
assert sha(source)==expected[style]
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source))
for o in bpy.context.scene.objects:
    if not o.hide_render:
        o.hide_viewport=False
        o.hide_set(False)
bpy.context.view_layer.update()

def copy(name,new_name):
    old=bpy.data.objects[name]
    new=old.copy()
    new.data=old.data.copy()
    new.name=new_name
    bpy.context.scene.collection.objects.link(new)
    new.hide_render=new.hide_viewport=False
    new.hide_set(False)
    old.hide_render=old.hide_viewport=True
    return old,new

old,tack=copy(cfg['tack_source'],cfg['tack_candidate'])
found={p['id']:p for p in parts(old)}
used={i for f in old.data.polygons for i in f.vertices}
iron_receipts=[]
for spec in cfg['stirrups']:
    p=found[spec['id']]
    assert p['vertices']==spec['vertices'] and set(p['indices'])<=used
    points=[old.matrix_world@old.data.vertices[i].co for i in p['indices']]
    top=max(p.z for p in points)
    seat=[p for p in points if p.z>=top-cfg['upper_attachment_band_m']]
    pivot=sum(seat,Vector())/len(seat)
    rotation=Matrix.Rotation(math.radians(spec['rotation_z_degrees']),3,'Z')
    inv=tack.matrix_world.inverted()
    for i,p in zip(p['indices'],points):
        tack.data.vertices[i].co=inv@(pivot+rotation@(p-pivot))
    iron_receipts.append(dict(spec,pivot_world=list(pivot),indices=found[spec['id']]['indices'],seat_points=len(seat)))
tack.data.update()
tack['correction']='Irons only: mirrored 90-degree vertical rotations at upper seats; leathers and weights unchanged'

def reference_points(obj):
    disabled=[m for m in obj.modifiers if m.type=='SOLIDIFY' and m.show_viewport]
    for m in disabled:
        m.show_viewport=False
    bpy.context.view_layer.update()
    e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=e.to_mesh()
    assert len(me.vertices)==len(obj.data.vertices), 'Evaluate bind surface without shell duplication'
    result=[e.matrix_world@v.co for v in me.vertices]
    e.to_mesh_clear()
    for m in disabled:
        m.show_viewport=True
    bpy.context.view_layer.update()
    return result

panel_receipts=[]
for spec in cfg['panels']:
    old,obj=copy(spec['source'],spec['candidate'])
    points=reference_points(obj)
    emblem=obj.data.uv_layers['Emblem UV']
    quarter=obj.data.uv_layers['Jerusalem quarter UV']
    excluded=0
    for f in obj.data.polygons:
        is_back='flank_source_vertex_limit' in spec and any(i>=spec['flank_source_vertex_limit'] for i in f.vertices)
        excluded+=is_back
        for j in f.loop_indices:
            p=points[obj.data.loops[j].vertex_index]
            emblem.data[j].uv=(-2,-2) if is_back else (
                .5+(p.y-spec['center_y_m'])/spec['emblem_size_m'],
                .5+(p.z-spec['center_z_m'])/spec['emblem_size_m'])
            quarter.data[j].uv=(.5+(p.y-spec['center_y_m'])/spec['quarter_width_m'],
                                .5+(p.z-spec['center_z_m'])/spec['quarter_height_m'])
    obj.data.update()
    obj['print_method']='Standing evaluated cloth Y/Z projection at equal physical axes; Fabric UV and pigment unchanged'
    obj['print_size_m']=spec['emblem_size_m']
    panel_receipts.append(dict(spec,points=len(points),excluded_back_faces=excluded,
                               footprint_y=[spec['center_y_m']-spec['emblem_size_m']/2,spec['center_y_m']+spec['emblem_size_m']/2],
                               footprint_z=[spec['center_z_m']-spec['emblem_size_m']/2,spec['center_z_m']+spec['emblem_size_m']/2]))
bpy.context.view_layer.update()
path=out/(style+'_stirrups_prints_r9.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(path))
receipt={'state':'PROPOSED','style':style,'source_sha256':sha(source),'candidate_sha256':sha(path),
         'stirrups':iron_receipts,'panels':panel_receipts,
         'scope':'Two iron islands and cloth Emblem/Jerusalem-quarter UV only; no pose, cloth shape or pigment edits'}
(out/'build_receipt.json').write_text(json.dumps(receipt,indent=2))
assert sha(source)==expected[style]
print('R9 BUILT',style,flush=True)
