"""Probe one globally delayed back-slide law before constructing its sling."""
from pathlib import Path
O=Path(__file__).resolve().parent;ident='standing_aim_3'
s=(O/('build_'+ident+'_B.py')).read_text()
old="theta=theta0+settings['offset_deg']+settings['slide_gain']*yaw;theta=-180+75*math.tanh((theta+180)/75)"
assert s.count(old)==1
s=s.replace(old,"slide=float(np.clip((-yaw-90)/100,0,1));theta=-140-75*slide*slide*(3-2*slide)")
s=s.replace(ident+'_B.',ident+'_E.').replace(ident+'_B_',ident+'_E_').replace('R158B.blend','R158E.blend')
s=s.replace("settings={'offset_deg': -20, 'slide_gain': 0.75, 'height_offset_m': 0}","settings={'law':'delayed smooth slide across back','yaw_begin_deg':-90,'yaw_end_deg':-190,'contact_start_deg':-140,'contact_end_deg':-215,'height_offset_m':0}")
(O/('build_'+ident+'_E.py')).write_text(s,encoding='utf-8')
prefix=s[:s.index('guides=[];bands=[]')]
tail='''
guide=mesh('R158_Probe_Guide',np.array([[0.,0,0],[0.,0,1.]]),[],None)
guide.hide_render=True;guide.visible_camera=False
lib=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes())
library=R/lib['canonical_library'];assert read.sha(library)==lib['canonical_library_sha256']
with bpy.data.libraries.load(str(library),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
pole=b.objects[0];sc.collection.objects.link(pole);pole.name='R158_Probe_Lance';pole.hide_render=False;pole.visible_camera=True;rigid_lance.attach(pole,guide,raw['points'])
hard=('BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF','BR_R89_Display_Kenchoo_Sphere','BR_R89_Display_Kenchoo_Sphere.001','BR_R89_Display_Warrior_Part_Upper','BR_R89_Display_Warrior_Part_Skirt_L','BR_R89_Display_Warrior_Part_Skirt_R','BR_R89_Display_Warrior_Part_Leg_L','BR_R89_Display_Warrior_Part_Leg_R','BR_R89_Display_Male_Peasant_Arms')
rows=[]
for phase in (691,711,721,724,731,741,751,773,781,810):
 j=int((phase-691)*2);rot,off,bearing,lower_z,theta,yaw=states[j];read.frame(phase);axis=np.array([filtered_x[j],filtered_y[j],1.]);axis/=np.linalg.norm(axis);bottom=bearing-axis*((bearing[2]-lower_z)/axis[2]);guide.data.vertices.foreach_set('co',np.array([bottom,bottom+axis],np.float32).ravel());guide.data.update();bpy.context.view_layer.update();p,t=geo.world(pole);tree=BVHTree.FromPolygons(p,t,all_triangles=True);hits=[]
 for name in hard:
  bp,bt=geo.world(bpy.data.objects[name]);cross=tree.overlap(BVHTree.FromPolygons(bp,bt,all_triangles=True))
  if cross:hits.append({'mesh':name,'pairs':len(cross)})
 rows.append({'frame':phase,'hits':hits,'axis':axis.tolist(),'bottom':bottom.tolist(),'contact_deg':theta})
(O/'path_probe_E.json').write_text(json.dumps({'source':direction_row['candidate'],'source_sha256':direction_row['candidate_sha256'],'coverage':'Ten diagnostic phases using actual production rigid Geometry Nodes attachment; not complete saved-action clearance','settings':settings,'poses':rows},indent=2)+'\\n',encoding='utf-8')
print('## R158 PATH PROBE E',json.dumps(rows),flush=True)
'''
p=O/'probe_path_E.py';compile(prefix+tail,str(p),'exec');p.write_text(prefix+tail,encoding='utf-8')
for role in ('audit','render'):
 s=(O/(role+'_'+ident+'_B.py')).read_text().replace(ident+'_B.',ident+'_E.').replace(ident+'_B_',ident+'_E_').replace('render_'+ident+'_B','render_'+ident+'_E')
 (O/(role+'_'+ident+'_E.py')).write_text(s,encoding='utf-8')
print('Prepared one continuous delayed slide law and a ten-phase native-attachment probe.')
