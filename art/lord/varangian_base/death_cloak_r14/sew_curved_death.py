"""Give the new connector an outward shoulder contour; base surfaces stay exact.

The straight65-face connector intersects the original torso in the fall.
Add one34-vertex middle row with a fixed30mm rearward chest-space camber.
This is a new connector's geometry, not projection/editing of native cloth,
body, original mantle, hands or weapons. No contact-triggered adjustments.
"""
import bpy,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).parent;source=Path(bpy.data.filepath)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((source.parent/'report.json').read_text());NATIVE_CANDIDATE_SHA=r['candidate_sha256']
assert sha(source)==NATIVE_CANDIDATE_SHA
assert r['source_sha256']=='f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9'
assert r['review_frames']==[120,444] and r['displayed_mantle']=='Broad shoulder drape and clasp fronts'
assert r['headwind']['strength']==0 and not r['wind_noise']
ACTIVE_MANTLE=r['displayed_mantle']
profile=json.loads((here/'mantle_profile.json').read_text())
SOURCE_MANTLE_HEM=next(p['indices'] for p in profile['paths'] if p['length']==34)
audit=json.loads((source.parent/'reopened_audit.json').read_text())
assert audit['all_display_samples_clear'] and audit['maximum_body_weapon_error_m']<1e-5
assert json.loads((source.parent/'floor_audit.json').read_text())['pass_floor']
recipe=here.parent/'seam_repair_r11/build_join.py'
assert sha(recipe)=='bc8cbcf506d9add14dae987126f240d7ea90b4b8ca4708d89aa82618172cdcc7'
code=recipe.read_text()
old="seam=list(range(nc,nc+33));bridge=[]"
new="""seam=list(range(nc,nc+33));bridge=[]
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
back_local=chest.inverted().to_3x3()@Vector((0,1,0))
back_local.normalize();camber=.030
"""
assert code.count(old)==1;code=code.replace(old,new)
start=code.index('ta=parameter(mv[hem]);tb=parameter(cv[:33]);i=j=0')
end=code.index('assert len(bridge)==65',start)+len('assert len(bridge)==65')
code=code[:start]+"""ta=parameter(mv[hem]);tb=parameter(cv[:33])
def curved_row(q):
    boundary=q[nc:nc+33]
    cap=np.column_stack([np.interp(ta,tb,boundary[:,axis]) for axis in range(3)])
    chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
    back=chest.to_3x3()@back_local;back.normalize()
    return (q[hem]+cap)/2+np.array(back)*camber
mid=list(range(len(allv),len(allv)+34))
allv=np.concatenate([allv,curved_row(allv)])
for left,right,tleft,tright in [(hem,mid,ta,ta),(mid,seam,ta,tb)]:
    i=j=0
    while i<len(left)-1 or j<len(right)-1:
        if j==len(right)-1 or (i<len(left)-1 and tleft[i+1]<=tright[j+1]):
            face=[left[i],left[i+1],right[j]];i+=1
        else:
            face=[left[i],right[j+1],right[j]];j+=1
        q=allv[face];normal=np.cross(q[1]-q[0],q[2]-q[0])
        assert np.linalg.norm(normal)>1e-9,(face,normal)
        bridge.append(face);faces.append(face);smooth.append(True);matids.append(len(mantle.data.materials))
        for vertex in face:
            if vertex<nc:uvs.append((float(ta[hem.index(vertex)]),1.05))
            elif vertex in mid:uvs.append((float(ta[mid.index(vertex)]),1.025))
            else:uvs.append(((vertex-nc)/32,1.0))
assert len(bridge)==131
"""+code[end:]
for old,new in [("assert sha(source)=='f6420041b06fcb0e221ae0dedd7a33a2b93a2f1666f62f3c52a324bc0a295670'",'assert sha(source)==NATIVE_CANDIDATE_SHA'),
 ("mantle=bpy.data.objects['Broad shoulder drape and clasp fronts']","mantle=bpy.data.objects[ACTIVE_MANTLE]"),
 ("assert len(hem)==34 and min(mv[hem,1])>.2","assert len(hem)==34 and hem==SOURCE_MANTLE_HEM"),
 ('list(range(nc,nc+1089))','list(range(nc,len(allv)))'),
 ('q=np.concatenate([m,c]);samples.append(q)','q=np.concatenate([m,c]);q=np.concatenate([q,curved_row(q)]);samples.append(q)'),
 ("candidate=out/'Lord_Right_Diagonal_Seam_R11.blend'","candidate=out/'Lord_Death_Cape_R14.blend'"),
 ('bridge_faces=65','bridge_faces=len(bridge)')]:
 assert code.count(old)==1,(old,code.count(old));code=code.replace(old,new)
EFFECTIVE_SEAM=code
exec(compile(code,str(recipe),'exec'),globals())
(out/'effective_seam.py').write_text(EFFECTIVE_SEAM)
record.update(action='Approved complete death; cloak only',original_death_source_sha256=r['source_sha256'],displayed_mantle=ACTIVE_MANTLE,
 approved_seam_recipe_sha256=sha(recipe),effective_seam_recipe_sha256=hashlib.sha256(EFFECTIVE_SEAM.encode()).hexdigest(),
 connector=dict(middle_vertices=34,camber_m=camber,direction='Fixed original rearward axis in chest coordinates',faces=131),
 scope='Only new curved connector and cloak display. Original mantle/native cape surfaces, body/equipment/materials/actions retained; no projection, smoothing, loop closure, sprites or install.')
(out/'report.json').write_text(json.dumps(record,indent=2))
print('## Curved death connector saved',candidate,'camber',camber,flush=True)
