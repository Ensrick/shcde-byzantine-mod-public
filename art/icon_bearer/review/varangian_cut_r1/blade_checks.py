"""Measure actual Icon blade face against delivered tip motion, not donor weapon."""
import bpy,hashlib,json,math,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'art/tools'))
import anim_cookbook as ac
OUT=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_r6');HERE=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath='D:/CodexArtReviews/icon_bearer_varangian_cut_r4/icon_bearer_varangian_cut_r4_BODY_ONLY.blend',load_ui=False)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];ac.play(rig,bpy.data.actions['IB_Varangian_Cut_R4_Horizontal_Drive'])
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
sword=bpy.data.objects['IB_Spathion'];ids={i for i,m in enumerate(sword.data.materials) if m and 'Steel_Blade' in m.name}
v_ids={i for p in sword.data.polygons if p.material_index in ids for i in p.vertices};assert v_ids
co=np.array([sword.data.vertices[i].co[:] for i in sorted(v_ids)]);center=co.mean(0)
values,axes=np.linalg.eigh((co-center).T @ (co-center));normal=Vector(axes[:,0]);long=axes[:,2]
extents=[np.ptp(co @ axes[:,i]) for i in range(3)]
assert extents[2]>.5 and extents[0]<extents[1]*.5,('Blade PCA does not resolve its face',extents)
tip=Vector(co[np.argmax(np.abs(co @ long))])
def sample(f):
    bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();M=sword.matrix_world.copy()
    return M @ tip,(M.to_3x3().inverted().transposed() @ normal).normalized()
rows=[];start,end=101.47424265979264,105.74708892950251
for i in range(65):
    f=start+(end-start)*i/64;a,_=sample(f-.01);b,_=sample(f+.01);p,n=sample(f);v=(b-a)/.02
    error=math.degrees(math.asin(min(1,abs(n.dot(v.normalized())))))
    rows.append({'frame':f,'blade_face_vs_velocity_error_deg':error,'tip_speed_mps':v.length*30,'tip_height_m':p.z})
r={'body_sha256':'3d1a3636d7c65a558505535a50d8b300a2e535f23f12b64dc7d2f39bb69b54de','samples':65,
   'blade_local_principal_spans_m':[float(v) for v in extents],'actual_blade_vertices':len(v_ids),
   'mean_edge_plane_error_deg':sum(r['blade_face_vs_velocity_error_deg'] for r in rows)/len(rows),
   'max_edge_plane_error_deg':max(r['blade_face_vs_velocity_error_deg'] for r in rows),'rows':rows,
   'limits':'PCA identifies the actual thin blade face; velocity-plane agreement is a kinematic cutting cue, not force/damage or whole-technique proof.'}
(OUT/'blade_checks.json').write_text(json.dumps(r,indent=1));(HERE/'blade_checks.json').write_text(json.dumps(r,indent=1))
print('## actual Icon blade',r['mean_edge_plane_error_deg'],r['max_edge_plane_error_deg'],extents,flush=True)
