"""Independent camera rays and real sleeve/hand cross-sections, read-only."""
exec((__import__('pathlib').Path(__file__).resolve().parent/'intake.py').read_text().split('arrays={};report={}')[0])
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(H.parent/'design_r101'));from glove_profile import section,hull
z=np.load(H/'inventory.npz');r=json.loads((H/'intake.json').read_text())
bank={q['name']:q for q in json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text())['images']}
shot=bank['grip_detail'];cam=fit.setup_render(4);fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m']);bpy.context.view_layer.update()
origin=np.array(cam.matrix_world.translation);right=np.array(cam.matrix_world.to_3x3().col[0]);up=np.array(cam.matrix_world.to_3x3().col[1]);forward=-np.array(cam.matrix_world.to_3x3().col[2])
trees={key:BVHTree.FromPolygons(z[key+'_world'].tolist(),z[key+'_tri'].tolist(),all_triangles=True) for key in ['hand','bracer']};rays=[]
for x,y in [(242,254),(260,283),(287,291),(251,310),(289,336),(320,316),(340,340),(165,359),(230,270),(265,252)]:
 start=origin+right*(x/900-.5)*shot['ortho_m']+up*(.5-y/900)*shot['ortho_m'];hits=[]
 for key,tree in trees.items():
  p,n,face,distance=tree.ray_cast(Vector(start),Vector(forward))
  if p is not None:
   t,rad=c.inside(np.array([p[:] ]));hits.append({'part':key,'tri':face,'raw_ids':z[key+'_raw'][z[key+'_tri'][face]].tolist(),'world':list(p),'t':float(t[0]),'radial':float(rad[0]),'distance':distance})
 rays.append({'pixel':[x,y],'hits':sorted(hits,key=lambda q:q['distance'])})
rows=[]
for station in [-.075,-.06,-.045,-.03,-.015,0,.015,.03]:
 row={'station':station}
 for key in ['hand','bracer']:
  p=section(z[key+'_world'],z[key+'_tri'],w,d,station);local=(p-w)@basis
  row[key]={'points':len(p),'profile':hull(local[:,1:]).tolist()}
 rows.append(row)
(H/'edge_location.json').write_text(json.dumps({'rays':rays,'sections':rows},indent=2),encoding='utf-8')
print('## ray hits',[(q['pixel'],[(p['part'],p['raw_ids'],round(p['t'],5),round(p['radial'],5)) for p in q['hits']]) for q in rays],flush=True)
