"""Measure failed R4 shaft endpoints and bounded unapproved shaft trims."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector,Matrix
r=json.loads((OUT.parent/'r4/full_search.json').read_text());trial=r['trials'][0]
assert not r['clear'] and len(r['trials'])==1
bpy.ops.wm.open_mainfile(filepath=str(OLD),load_ui=False)
verts=[v.co.copy() for v in bpy.data.objects['Overnight arrow shaft'].data.vertices]
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];o=bpy.data.objects.new('Arrow probe bone frame',None);sc.collection.objects.link(o);o.parent=rig;o.parent_type='BONE';o.parent_bone='spine_03';o.matrix_parent_inverse=Matrix.Identity(4)
sc.frame_set(2);bpy.context.view_layer.update();parent=o.matrix_world@o.matrix_basis.inverted()
world=Matrix.Translation(Vector(trial['entry']))@Vector(trial['axis']).to_track_quat('Z','Y').to_matrix().to_4x4();basis=parent.inverted()@world
out=[]
for f in range(2,163):
    sc.frame_set(f);bpy.context.view_layer.update();mw=(o.matrix_world@o.matrix_basis.inverted())@basis
    low=min(((mw@p).z,p.z) for p in verts)
    trim=min((mw@Vector((p.x,p.y,max(-.055,min(.26,p.z))))).z for p in verts)
    out.append({'frame':f,'original_minimum_z':low[0],'lowest_local_z':low[1],'trimmed_minimum_z':trim})
record('floor_endpoint_probe.json',{'source_sha256':SOURCE_SHA,'r4_trial':trial,'rows':out,'trim_limits':[-.055,.26],'minimum_original_z':min(x['original_minimum_z'] for x in out),'minimum_trimmed_z':min(x['trimmed_minimum_z'] for x in out),'scope':'Memory-only native torso-parent transform and actual original shaft endpoints; no approved geometry or scene saved. New saved full-surface check remains mandatory.'})
print('FLOOR_PROBE',min(out,key=lambda x:x['original_minimum_z']),min(x['trimmed_minimum_z'] for x in out),flush=True)
