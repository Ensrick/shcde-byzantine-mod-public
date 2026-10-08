"""Prove retention of the approved plume/dome geometry and contact identities."""
import bpy,numpy as np,json
from mathutils.bvhtree import BVHTree
from pathlib import Path
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/downward_lance_r67')
BASE=np.load(W/'plume_render_baseline.npz');FIT=np.load(W/'plume_transfer.npz')['anchor_translation'];PIN_FIT=np.load(W/'plume_transfer.npz')['anchor_vertex_fit']
META=json.loads((H/'plume_render_baseline.json').read_text())
def ev(ob):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);f=[list(p.vertices) for p in me.loop_triangles];e.to_mesh_clear();return q,f

def verify(phase,root):
 assert phase==int(phase),'Exact equivalence covers original integer samples only'
 phase=int(phase)%100;p,pf=ev(bpy.data.objects['Cataphract_Plume']);h,hf=ev(bpy.data.objects['Cataphract_Helmet'])
 assert pf==META['faces']['plume'] and hf==META['faces']['helmet'],'Rendered topology differs'
 a=BASE['helmet'][phase];ca=a.mean(0);ch=h.mean(0);u,s,v=np.linalg.svd((a-ca).T@(h-ch));r=v.T@np.diag([1,1,np.sign(np.linalg.det(v.T@u.T))])@u.T;t=ch-r@ca
 he=float(np.linalg.norm(a@r.T+t-h,axis=1).max());pe=float(np.linalg.norm(BASE['plume'][phase]@r.T+t+FIT[phase]+PIN_FIT[phase]-p,axis=1).max())
 assert he<2e-6 and pe<2e-6,(he,pe)
 pairs=BVHTree.FromPolygons(p.tolist(),pf,all_triangles=True).overlap(BVHTree.FromPolygons(h.tolist(),hf,all_triangles=True))
 beyond={tuple(pair) for pair in pairs if np.linalg.norm(p[np.array(pf[pair[0]])].mean(0)-np.array(root))>.04}
 baseline={tuple(pair) for pair in META['phases'][phase]['beyond_root_pairs']}
 assert beyond==baseline,('Plume/helmet contact identities changed',phase,sorted(beyond-baseline),sorted(baseline-beyond))
 return {'helmet_rigid_max_m':he,'plume_rigid_max_m':pe,'inherited_beyond_root_triangle_pairs':len(beyond),'same_contact_identities':True,'fractional_anchor_fit_max_m':pe,'status':'Inherited approved-source contact flag, not a clearance pass'}
