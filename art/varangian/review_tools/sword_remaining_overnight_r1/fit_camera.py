"""Fit fixed review cameras to full-action evaluated visible bounds, including props."""
import bpy,hashlib,importlib.util,json,math,numpy as np
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import ROOT as R,OUT as O,ACTION
r=json.loads((O/'manifest.json').read_text(encoding='utf-8'));candidate=O/r['candidate']
assert hashlib.sha256(candidate.read_bytes()).hexdigest()==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py')
comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(400,6)
sc=bpy.context.scene;turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
sc.frame_set(0);bpy.context.view_layer.update();origin=np.array(turn.matrix_world.translation)
visible=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and not o.get('preview_only',False)]
assert any('Shield' in o.name for o in visible) and any('Weapon' in o.name for o in visible)
points=[]
for f in range(r['frames'][1]+1):
    sc.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
    for o in visible:
        e=o.evaluated_get(dg)
        if len(e.data.vertices)==0:continue
        corners=np.array(e.bound_box);m=np.array(e.matrix_world)
        assert corners.shape==(8,3) and np.all(np.isfinite(corners))
        points.extend(corners@m[:3,:3].T+m[:3,3])
    if f%30==0:print('CAMERA_BOUNDS',f,flush=True)
points=np.array(points);views={}
for name,facing,elev in [('quarter',2,15),('side',1,15),('game',2,30)]:
    a=math.radians((3-facing)*45);rot=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]])
    p=(points-origin)@rot.T+origin
    u=p[:,0];v=p[:,1]*math.sin(math.radians(elev))+p[:,2]*math.cos(math.radians(elev))
    ortho=max(float(np.ptp(u)),float(np.ptp(v)))+.35
    focus=[float((u.min()+u.max())/2),0,float((v.min()+v.max())/(2*math.cos(math.radians(elev))))]
    views[name]={'facing':facing,'elevation_deg':elev,'ortho_scale':ortho,'focus':focus,'horizontal_bounds':[float(u.min()),float(u.max())],'vertical_bounds':[float(v.min()),float(v.max())]}
rec={'candidate_sha256':r['candidate_sha256'],'frame_count':r['frames'][1]+1,'visible_meshes':[o.name for o in visible],'views':views,'margin_m':.35,'coverage':'All native frames, evaluated visible mesh bounding boxes transported with common actor turn root; actual final alpha bounds separately gated.'}
(O/'camera_fit.json').write_text(json.dumps(rec,indent=2));print('CAMERA_FIT_READY',views,flush=True)
