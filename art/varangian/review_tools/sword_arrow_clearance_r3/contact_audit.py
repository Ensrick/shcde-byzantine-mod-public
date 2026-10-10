"""Bounded evaluated contact evidence: inherited death sleeve and climb preview ladder."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils.bvhtree import BVHTree
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
def mesh(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
 v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles]
 groups={g.index:g.name for g in o.vertex_groups}
 weights=[{groups[g.group]:g.weight for g in p.groups if g.group in groups} for p in m.vertices]
 e.to_mesh_clear();assert v and t
 return v,t,weights
def overlap(a,b):return BVHTree.FromPolygons(a[0],a[1],all_triangles=True).overlap(BVHTree.FromPolygons(b[0],b[1],all_triangles=True))
if ACTION=='climb':
 bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
 ladder=bpy.data.objects['Overnight ladder preview only'];issues=[]
 for f in range(r['frames'][1]+1):
  bpy.context.scene.frame_set(f);surface=mesh(ladder)
  for n in ('Varangian_Core_sword_shield_Weapon','Varangian_Core_sword_shield_Shield'):
   hit=overlap(mesh(bpy.data.objects[n]),surface)
   if hit:issues.append(dict(frame=f,prop=n,triangle_pairs=len(hit)))
 record('ladder_contact_audit.json',dict(candidate_sha256=r['candidate_sha256'],frames=r['frames'],issues=issues,clear=not issues,limits='Actual preview-only ladder triangles vs sword and shield at every integer native frame. Limbs intentionally grip rails/rungs; in-game ladder dimensions/centering unverified.'))
else:
 frames=sorted({i['frame'] for i in json.loads((OUT/'native_checks.json').read_text())['issues'] if i.get('body')=='Varangian_Armour_BG' and i['prop']=='Varangian_Core_sword_shield_Shield'})
 def audit(path):
  bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);rows=[]
  for f in frames:
   bpy.context.scene.frame_set(f);bg=mesh(bpy.data.objects['Varangian_Armour_BG']);shield=mesh(bpy.data.objects['Varangian_Core_sword_shield_Shield']);hit=overlap(shield,bg)
   names={}
   for _,j in hit:
    for vi in bg[1][j]:
     for name,w in bg[2][vi].items():names[name]=max(names.get(name,0),w)
   rows.append(dict(frame=f,triangle_pairs=sorted(hit),contact_vertex_groups=names))
  return rows
 assert sha(r['source'])==r['source_sha256'];source=audit(r['source']);candidate=audit(OUT/r['candidate'])
 record('source_contact_audit.json',dict(candidate_sha256=r['candidate_sha256'],source_sha256=r['source_sha256'],frames=frames,source=source,candidate=candidate,identical=source==candidate,limits='Actual shield/clothed-BG intersection pairs and weights at reported contact frames compared to frozen approved disease R5. Inherited contacts remain reported; comparison does not certify anatomy or remove them.'))
 assert source==candidate,'Death shield contact changed from approved source'
print('CONTACT_AUDIT_RECORDED',ACTION,flush=True)
