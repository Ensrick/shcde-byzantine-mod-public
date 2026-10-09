"""Unwaived position and discrete velocity seams on reopened display garment."""
import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
setup=json.loads((OUT/'climb_setup.json').read_text());rows=[]
for entry in setup['source_cloth']:
 o=bpy.data.objects[entry['name']];pins=set(entry['pins']);samples=[];root=[]
 for f in (0,1,143,144):
  sc.frame_set(f);bpy.context.view_layer.update();samples.append([o.matrix_world@p.co for p in o.data.shape_keys.key_blocks[f'Native cloth {f:03}'].data]);root.append((rig.matrix_world@rig.pose.bones['root'].matrix).translation.copy())
 travel=root[-1]-root[0];position=[(d-a-travel).length for a,d in zip(samples[0],samples[-1])];velocity=[((d-c)-(b-a)).length for a,b,c,d in zip(*samples)]
 rows.append(dict(garment=o.name,maximum_position_error_m=max(position),maximum_velocity_error_m_per_frame=max(velocity),pinned_velocity_error_m_per_frame=max(velocity[i] for i in pins),free_velocity_error_m_per_frame=max(velocity[i] for i in range(len(velocity)) if i not in pins)))
record('loop_checks.json',dict(candidate_sha256=r['candidate_sha256'],rows=rows,position_within_2mm=all(x['maximum_position_error_m']<.002 for x in rows),velocity_within_2mm=all(x['maximum_velocity_error_m_per_frame']<.002 for x in rows),limits='All base vertices at four endpoint samples, after root travel. Actual rendered-thickness positions are also checked by cloth_checks. Numeric continuity is separate from visual acceptance.'))
print('CLOTH_LOOP',rows,flush=True)
