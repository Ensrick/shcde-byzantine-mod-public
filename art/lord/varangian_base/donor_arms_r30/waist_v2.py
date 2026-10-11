"""Shared central waist skin from original skirt, protected shape/lower movement."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');own=Path(__file__).parent;out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/lord/varangian_base/skirt_restore_r29'),str(repo/'art/tools')]
from evidence import write_evidence
from protected_skirt import snapshot,check_skirt
from model_signature import signature,differences
import gear_kit as gk
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath);s=bpy.context.scene;s.frame_set(240);bpy.context.view_layer.update();before=signature()
original=json.loads(Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29/audit_attachment_v1/original_skirt_authority.json').read_text())['state']
central=['pelvis','spine_01','spine_02']
# A thin leather belt is one coherent band, not many independently weighted
# strips. Derive its field from the original torso surface it surrounds. Do
# not extrapolate a pelvis-heavy skirt field into the upper chest/padding.
torso=bpy.data.objects['Lord_R14_Lamellar_Torso'];torso_state=snapshot(torso)
raw=np.array(torso_state['co']);torso.data.calc_loop_triangles()
tri=np.array([tuple(t.vertices) for t in torso.data.loop_triangles])
belt=bpy.data.objects['Lord_R14_Belt'];pad=bpy.data.objects['Lord_R14_Waist_Cushion']
band=(min(v.co.z for v in belt.data.vertices),max(v.co.z for v in belt.data.vertices))
mean_z=raw[tri][:,:,2].mean(axis=1);selected=tri[(mean_z>=band[0])&(mean_z<=band[1])]
area=.5*np.linalg.norm(np.cross(raw[selected[:,1]]-raw[selected[:,0]],raw[selected[:,2]]-raw[selected[:,0]]),axis=1)
weights=np.array([[w.get(n,0) for n in central] for w in torso_state['weights']])
mean=(weights[selected].mean(axis=1)*area[:,None]).sum(axis=0)/area.sum();mean/=mean.sum()
knots=[(float(min(v.co.z for v in pad.data.vertices)),mean.tolist()),(float(band[1]),mean.tolist())]
upper_bins=[]
for lo,hi in [(1.05,1.08),(1.08,1.12)]:
    ids=np.where((raw[:,2]>=lo)&(raw[:,2]<hi))[0];assert len(ids)>0
    w=weights[ids].mean(axis=0);w/=w.sum();z=float(raw[ids,2].mean());knots.append((z,w.tolist()));upper_bins.append(dict(bounds=[lo,hi],vertices=len(ids),height_mean=z,weights=w.tolist()))
assert len(selected)>100 and area.sum()>.01
field_authority=dict(source='Unchanged original torso raw skin, original belt bounds and padding bottom',belt_bounds=list(band),selected_triangles=len(selected),triangle_area_sum_m2=float(area.sum()),area_weighted_normalized_mean=mean.tolist(),upper_bins=upper_bins)
def smooth(a,b,z):
    t=float(np.clip((z-a)/(b-a),0,1));return t*t*(3-2*t)
def field(z):
    for (a,x),(b,y) in zip(knots,knots[1:]):
        if z<=b:
            t=smooth(a,b,z);w=(1-t)*np.array(x)+t*np.array(y);return {n:float(x) for n,x in zip(central,w) if x>1e-9}
    return dict(zip(central,knots[-1][1]))
def blend(w,desired,t):return {n:(1-t)*w.get(n,0)+t*desired.get(n,0) for n in set(w)|set(desired) if (1-t)*w.get(n,0)+t*desired.get(n,0)>1e-9}
names=['Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R14_Lamellar_Torso','Lord_R12_Articulated_Lamellar_Skirt']
reports={}
for name in names:
    o=bpy.data.objects[name];prior=snapshot(o);o.data=o.data.copy();changes=0
    updates={}
    for i,v in enumerate(o.data.vertices):
        z=float(v.co.z);w=prior['weights'][i]
        if 'Skirt' in name:
            # Recover the source panel skin instead of retaining the failed rigid
            # lumbar mounting strip; lower vertices are exactly protected.
            w=original['weights'][i]
        elif 'Torso' in name:w=blend(w,field(z),1-smooth(1.08,1.12,z))
        else:w=field(z)
        if w==prior['weights'][i]:continue
        changes+=1;updates[i]=w
    # Clear affected memberships in batches; do not invoke every group once
    # per vertex or alter untouched protected vertices.
    ids=list(updates)
    if ids:
        for group in o.vertex_groups:group.remove(ids)
    for i,w in updates.items():
        for n,x in w.items():
            if o.vertex_groups.get(n) is None:o.vertex_groups.new(name=n)
            o.vertex_groups[n].add([i],x,'REPLACE')
    for m in o.modifiers:
        if m.type=='ARMATURE':m.use_deform_preserve_volume=False
    o.data.update();reports[name]=dict(changed_weights=changes,coordinate_topology_uv_materials_unchanged=True)
    now=snapshot(o)
    for k in ['co','faces','uv','materials']:assert now[k]==prior[k],(name,k)
    print('## R30 coherent waist fitted',name,changes,flush=True)
sk=bpy.data.objects[names[-1]];check_skirt(sk,original,[i for i,p in enumerate(original['co']) if p[2]>.80])
s.frame_set(240);bpy.context.view_layer.update();after=signature();delta=differences(after,before)
assert set(delta['meshes'])<=set(names),delta
assert not delta['actions'] and not delta['armatures'] and not delta['materials'],delta
candidate=out/'Lord_R30_Shared_Waist.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
write_evidence(out/'waist.json',dict(status='NATIVE WAIST PROTOTYPE; SAVED MOTION/SEAM/VISUAL QA REQUIRED',source=str(source),source_sha256=sha(source),candidate=str(candidate),candidate_sha256=sha(candidate),field_authority=field_authority,knots=knots,skin_mode='Shared linear coherent torso-derived belt/padding band; measured torso extension, fade to original chest1.08..1.12m; exact original skirt skin restored',changes=reports,delta=delta,limits='No hand/rig/action/raw geometry/material change. Original lower panel movement protected. Belt buckle mount held at source pending explicit connectivity review; waist fit and all saved cloth/actions remain unapproved.'))
print('## R30 shared waist prototype saved',candidate,flush=True)
