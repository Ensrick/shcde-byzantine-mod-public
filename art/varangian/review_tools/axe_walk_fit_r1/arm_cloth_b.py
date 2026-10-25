"""Check changed arm surfaces against the retained cloth and refusal bounds."""
import bpy,sys,json,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from geometry import surface,overlap
from arm_fit import outward
x=json.loads((S/'manifest_b.json').read_text());banks={}
for label,path in [('source',WALK),('candidate',Path(x['candidate']))]:
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rows=[]
    if label=='candidate':
        before=np.array([b.matrix_basis for b in rig.pose.bones]);refusal=[]
        for value in [-.01,18.01,float('nan')]:
            try:outward(rig,value)
            except AssertionError:refusal.append(str(value))
            else:raise AssertionError('Out-of-scope arm fit was accepted')
        assert len(refusal)==3 and np.array_equal(before,np.array([b.matrix_basis for b in rig.pose.bones]))
    for i in range(121):
        f=i/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();cloth={n:surface(bpy.data.objects[n]) for n in x['cloth']};counts={}
        for n in ['Male_Peasant_Arms','Varangian_Armour_BG','Varangian_Armour_Torso']:
            g=surface(bpy.data.objects[n],True)
            allowed={j for j,w in enumerate(g['w']) if sum(v for key,v in w.items() if key.endswith('_l') and key.startswith(('upperarm','lowerarm','hand')))>.85}
            t=np.array([tri for tri in g['t'] if all(int(j) in allowed for j in tri)],dtype=np.int32)
            if not len(t):continue
            part=dict(g,t=t,tree=None);counts[n]={target:overlap(part,v) for target,v in cloth.items()}
        rows.append(dict(frame=f,counts=counts))
    banks[label]=rows
increases=[]
for a,b in zip(banks['source'],banks['candidate']):
    for n,v in b['counts'].items():
        for target,value in v.items():
            previous=a['counts'].get(n,{}).get(target,0)
            if value>previous:increases.append(dict(frame=b['frame'],part=n,cloth=target,before=previous,after=value))
record('arm_cloth_checks_b.json',dict(candidate_sha256=x['candidate_sha256'],samples=121,rows=banks,new_surface_increases=increases,refused_out_of_scope_fits=refusal,refusal_changes_pose=False,limits='Actual dominant upperarm/lowerarm/hand skin and garment triangles against source-frozen cloth. Mixed shoulder seam triangles excluded by85percent regional weight; numeric intersections are not a global cloth/anatomy certificate.'))
print('ARM_CLOTH',len(increases),'increased samples',flush=True)
