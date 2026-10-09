"""Reopened native shield attitude/settling observations; R2 baseline retained."""
import bpy,json,math,numpy as np,hashlib
from pathlib import Path
R=Path(__file__).absolute().parents[4];O=R/'art/varangian/review/sword_disease_r5'
def sample(folder):
    m=json.loads((folder/'manifest.json').read_text(encoding='utf-8'));p=folder/m['candidate'];assert hashlib.sha256(p.read_bytes()).hexdigest()==m['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);sc=bpy.context.scene;bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
    o=bpy.data.objects['Varangian_Core_sword_shield_Shield'];rows=[]
    for f in [0,12,18,24,30,45,60,75,90,105,120,132,162]:
        sc.frame_set(f);bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=e.to_mesh();pts=np.array([e.matrix_world@v.co for v in mesh.vertices]);e.to_mesh_clear()
        ev,vec=np.linalg.eigh(np.cov(pts.T));normal=vec[:,0];angle=math.degrees(math.acos(min(1,abs(normal[2]))))
        rows.append({'frame':f,'shield_plane_angle_from_floor_deg':angle,'shield_center':pts.mean(axis=0).tolist(),'shield_min_z':float(pts[:,2].min())})
    return {'candidate_sha256':m['candidate_sha256'],'rows':rows}
old=sample(R/'art/varangian/review/sword_disease_r2');new=sample(O)
record={'baseline':old,'candidate':new,'all_passed':False,'limits':'Actual fitted shield plane from PCA over native rendered mesh vertices, sampled settling positions only. Flatness is action-specific readability criterion, not universal anatomical proof.'}
(O/'settle_checks.json').write_text(json.dumps(record,indent=2));print('SHIELD_FINAL_ANGLES',old['rows'][-1]['shield_plane_angle_from_floor_deg'],new['rows'][-1]['shield_plane_angle_from_floor_deg'],flush=True)
assert old['rows'][-1]['shield_plane_angle_from_floor_deg']>45,'Baseline does not reproduce upright shield'
assert new['rows'][-1]['shield_plane_angle_from_floor_deg']<45,'Candidate shield still upright'
record['all_passed']=True;(O/'settle_checks.json').write_text(json.dumps(record,indent=2))
