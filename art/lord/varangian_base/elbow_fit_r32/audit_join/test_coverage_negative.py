"""Real-source destructive negative checks for the annular ray diagnostic.

Array-only tests; no model edits. Load the exact production ray function via
its AST, rather than reimplementing intersection math in the test.
"""
import ast,hashlib,json,sys
from pathlib import Path
import numpy as np

own=Path(__file__).parent;out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
path=own/'probe_annular.py';tree=ast.parse(path.read_text());functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='raycast']
assert len(functions)==1
env={'np':np};exec(compile(ast.Module(body=functions,type_ignores=[]),str(path),'exec'),env);raycast=env['raycast']
capture=Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1')
m=json.loads((capture/'baseline.json').read_text());data=np.load(capture/'motion.npz')
assert m['source_sha256']=='6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
S,E,W=data['chain_landmarks'][0,0];u=(E-S)/np.linalg.norm(E-S);l=(W-E)/np.linalg.norm(W-E)
t=(u+l)/np.linalg.norm(u+l);h=np.cross(u,l);h/=np.linalg.norm(h);a=np.cross(h,t);a/=np.linalg.norm(a);b=np.cross(t,a)
angles=np.arange(32)*2*np.pi/32;D=np.cos(angles)[:,None]*a+np.sin(angles)[:,None]*b;O=np.tile(E,(32,1))
names=['Lord_R30_Scale_upper_l','Lord_R30_Scale_lower_l','Lord_R26_Rigid_Bracer_l'];points=[];triangles=[];start=0
for name in names:
    obj=m['objects'][name];q=data['world_'+str(obj['index'])][0];tri=np.array(obj['triangles'])
    points.append(q);triangles.append(tri+start);start+=len(q)
V=np.vstack(points);T=np.vstack(triangles)
good,ids=raycast(O,D,V,T)
# Model topology/counts/finiteness remain identical but coverage must detect a
# displaced armor assembly. This reproduces the old check's coverage hole.
bad,badids=raycast(O,D,V+np.array([2.,0.,0.]),T)
assert np.isfinite(V).all() and np.isfinite(V+np.array([2.,0.,0.])).all()
assert np.isfinite(good).sum()==31,'Expected actual known source elbow pattern changed'
assert not np.isfinite(good[8]),'Expected actual 90-degree source warning disappeared'
assert not np.isfinite(bad).any(),'Dislocated armor was incorrectly counted as elbow coverage'
empty_rejected=False
try:raycast(O,D,V,np.empty((0,3),dtype=int))
except (ValueError,AssertionError):empty_rejected=True
assert empty_rejected,'Empty anatomical surface selection silently passed'
report={'status':'PASS REAL-SOURCE DIAGNOSTIC NEGATIVE CASES; NOT GARMENT ACCEPTANCE','source_sha256':m['source_sha256'],
    'production_probe_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'phase':240,'side':'l',
    'actual_source_rays':32,'actual_source_hits':int(np.isfinite(good).sum()),
    'dislocated_finite_same_topology_hits':int(np.isfinite(bad).sum()),'empty_selection_rejected':empty_rejected,
    'scope':'Actual captured source geometry, array-only displacement, exact production ray function. No .blend mutation, save, desktop/game or model acceptance.'}
(out/'negative.json').write_text(json.dumps(report,indent=2));print('## annular negative coverage',report,flush=True)
