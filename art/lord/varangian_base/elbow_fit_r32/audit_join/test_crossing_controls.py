"""Actual-source contact controls; no synthetic garment or native writes."""
import ast,hashlib,json,sys
from pathlib import Path
import numpy as np
from triangle_contact import crossings
BASE=Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
OUT=Path(sys.argv[1]);OUT.mkdir(parents=True,exist_ok=False)
m=json.loads((BASE/'baseline.json').read_text());r=json.loads((BASE/'receipt.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for p in ['baseline.json','motion.npz']:assert sha(BASE/p)==r['files'][p]
d=np.load(BASE/'motion.npz');fi=88 # exact actual phase284
def face(name,index):
    o=m['objects'][name];return d['world_'+str(o['index'])][fi,np.array(o['triangles'][index])][None]
A=face('Lord_R26_Original_Quaternius_Arms',16);B=face('Lord_R30_Scale_upper_l',129)
positive,_=crossings(A,B);assert positive=={(0,0)}
assert crossings(A[:,::-1],B[:,::-1])[0]==positive
assert crossings(B,A)[0]=={(0,0)}
angle=np.pi/6;R=np.array([[np.cos(angle),-np.sin(angle),0],[np.sin(angle),np.cos(angle),0],[0,0,1]])
assert crossings(A@R.T+[1.,-2.,3.],B@R.T+[1.,-2.,3.])[0]==positive
assert not crossings(A+[2.,0.,0.],B)[0]
nearA=face('Lord_R26_Original_Quaternius_Arms',36);nearB=face('Lord_R26_Rigid_Bracer_l',940)
near,broad=crossings(nearA,nearB);assert broad==1 and not near
assert not crossings(nearB,nearA)[0]
empty_rejected=False
try:crossings(np.empty((0,3,3)),B)
except AssertionError:empty_rejected=True
assert empty_rejected
# Pruning must preserve target incoming indices and agree with the older exact
# same predicate on these actual source triangle sets.
path=Path(__file__).with_name('contact_watch.py');tree=ast.parse(path.read_text())
env={'np':np};fn=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='crossings']
exec(compile(ast.Module(body=fn,type_ignores=[]),str(path),'exec'),env)
orig=env['crossings'];source=m['objects']['Lord_R26_Original_Quaternius_Arms']
plan=json.loads(Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/donor_fit/patch_plan_v2/patch_plan.json').read_text())
p=plan['patches']['Lord_R32_Elbow_Underlay_r'];raw_world=d['world_'+str(source['index'])][fi,p['source_vertex_ids']]
patch=raw_world[np.array(p['expected_faces'])];torso=m['objects']['Lord_R14_Lamellar_Torso']
body=d['world_'+str(torso['index'])][fi,np.array(torso['triangles'])]
assert crossings(patch,body)==orig(patch,body),'Pruning changed actual source pair IDs'
report={'status':'PASS ACTUAL SOURCE TRIANGLE CONTACT CONTROLS','source_sha256':m['source_sha256'],
    'phase':284,'positive':{'source_original_arm_triangle':16,'source_upper_l_triangle':129,'pairs':len(positive)},
    'near_miss':{'source_original_arm_triangle':36,'source_cuff_l_triangle':940,'broadphase_overlap':True,'contacts':0},
    'winding_swap_rigid_transform_invariant':True,'displaced_patch_contacts':0,'empty_selection_rejected':True,
    'source_whole_patch_torso_pair_ids_match_older_predicate':True,'helper_sha256':sha(Path(__file__).with_name('triangle_contact.py')),
    'limits':'Inclusive contacts with endpoints/tangency, not strict penetration or clearance. Coplanar/containment and unsampled times unmeasured.'}
(OUT/'controls.json').write_text(json.dumps(report,indent=2));print(report['status'],flush=True)
