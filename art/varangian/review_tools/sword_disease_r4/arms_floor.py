"""Actual whole skinned arm/torso/BG floor audit after shield-arm fitting."""
import bpy,json,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_disease_r4';sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
r=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'));p=OUT/r['candidate'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);sc=bpy.context.scene;bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;rows=[];coverage={}
for t in range(163):
    sc.frame_set(t);bpy.context.view_layer.update();mins={}
    for n in ('Male_Peasant_Arms','Varangian_Armour_Torso','Varangian_Armour_BG'):
        v=ac.world_mesh(bpy.data.objects[n])[0];assert len(v)>0,n;coverage[n]=len(v);mins[n]=float(v[:,2].min())
    rows.append({'frame':t,'min_z':mins})
rec={'candidate_sha256':r['candidate_sha256'],'sample_count':163,'coverage':coverage,'rows':rows,'all_passed':min(v for row in rows for v in row['min_z'].values())>-.009,'limits':'Actual complete current skinned arms/torso/BG floor samples after authored arm fit. No continuous or clinical joint certificate.'}
(OUT/'arms_floor_checks.json').write_text(json.dumps(rec,indent=2));assert rec['all_passed'],('Actual fitted arm/body below ground',[(x['frame'],x['min_z']) for x in rows if min(x['min_z'].values())<=-.009]);print('ARMS_FLOOR_PASS',flush=True)
