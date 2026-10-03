import bpy,sys,json,numpy as np,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_chevrons_r14'
sys.path[:0]=[str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools')]
import common as c,gear_kit as gk
rec=json.loads((OUT/'manifest.json').read_text());assert c.sha(R/rec['scene'])==rec['sha256'];p=rec['protected']
for n,h in p['meshes'].items():assert c.mesh_hash(bpy.data.objects[n])==h,n
for n,h in p['materials'].items():assert c.material_hash(bpy.data.materials[n])==h,n
for n,h in p['rigs'].items():assert c.rig_hash(bpy.data.objects[n])==h,n
for n,s in p['states'].items():assert c.digest(c.state(bpy.data.objects[n]))==c.digest(s),n
ob=bpy.data.objects[rec['new_object']];board=bpy.data.objects['Cataphract_Shield'];assert ob.parent==board and not ob.data.materials[0].get('team_colour');assert board.data.materials[0].get('team_colour')
co,tr=gk.world_mesh(ob);base=np.array([list(board.matrix_world.inverted()@Vector(x)) for x in co]);drifts=[]
for f in range(8):
 bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians(f*45);bpy.context.view_layer.update();co,tr=gk.world_mesh(ob);q=np.array([list(board.matrix_world.inverted()@Vector(x)) for x in co]);drifts.append(float(np.linalg.norm(q-base,axis=1).max()))
assert max(drifts)<.000002
checks={'scene_sha256':rec['sha256'],'preserved_counts':{k:len(v) for k,v in p.items()},'white_material_team_mask':False,'board_material_team_mask':True,'eight_facing_board_local_drift_m':drifts,'paint_triangles':len(tr),'coverage':'All original meshes, material fingerprints, states and rigs exact; new paint follows rigid board in eight views. No gait/attack/physics certification.','author_review':'pending','installed':False}
(OUT/'saved_checks.json').write_text(json.dumps(checks,indent=2));print('## shield checks',json.dumps(checks),flush=True)
