"""Independently reopen R142 files and compare to hash-pinned approved native input."""
import sys,json,hashlib,math
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(O));import prepare_native as n
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    inputs=json.loads((O/'inputs.json').read_text(encoding='utf-8'))
    for row in inputs['sources'].values():assert sha(R/row['candidate'])==row['candidate_sha256']
    source=R/inputs['sources']['relaxed']['candidate'];bpy.ops.wm.open_mainfile(filepath=str(source));n.frame(1)
    rig=bpy.data.objects[n.RIG];horse=bpy.data.objects[n.HORSE]
    model=n.protection.inventory();actions=n.geometry.actions()
    fingers={b.name:np.array(b.matrix_basis) for b in rig.pose.bones if b.name.startswith(('thumb_','index_','middle_','ring_','pinky_'))}
    mount=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@bpy.data.objects['BR_Spear'].matrix_world
    lengths={(a,b):(rig.pose.bones[a].head-rig.pose.bones[b].head).length for a,b in [('upperarm_r','lowerarm_r'),('lowerarm_r','hand_r'),('upperarm_l','lowerarm_l'),('lowerarm_l','hand_l')]}
    results=[]
    for kind in ('attentive','entry_gallop_stop'):
        rec=json.loads((O/(kind+'_native_receipt.json')).read_text(encoding='utf-8'));p=R/rec['candidate'];assert sha(p)==rec['candidate_sha256']
        bpy.ops.wm.open_mainfile(filepath=str(p));rig=bpy.data.objects[n.RIG];horse=bpy.data.objects[n.HORSE]
        assert model==n.protection.inventory()
        now=n.geometry.actions();assert all(now.get(k)==v for k,v in actions.items())
        assert len(rig.pose.bones)==69 and len(horse.pose.bones)==50
        guard=n.fitting.Arm(rig,n.reference.SETUP,n.reference.SOCKET,n.reference.CAL)
        worst={'finger':0.,'palm_mount':0.,'limb_length_m':0.};count=0
        for f in np.arange(1,rec['frame_range'][1]+.01,.5):
            n.frame(float(f));n.jab.r.controls.validate_structure(rig,n.reference.SETUP)
            x=n.jab.controls_vector(rig,n.reference.SETUP);assert np.all(x>=guard.lo-1e-4) and np.all(x<=guard.hi+1e-4)
            errors={'finger':max(float(np.abs(np.array(rig.pose.bones[k].matrix_basis)-v).max()) for k,v in fingers.items()),
                'palm_mount':float(np.abs(np.array(bpy.data.objects['BR_Spear'].matrix_world)-np.array((rig.matrix_world@rig.pose.bones['hand_r'].matrix)@mount)).max()),
                'limb_length_m':max(abs((rig.pose.bones[a].head-rig.pose.bones[b].head).length-v) for (a,b),v in lengths.items())}
            assert max(errors.values())<5e-6,(kind,f,errors)
            for k,v in errors.items():worst[k]=max(worst[k],v)
            tree=n.geometry.tree(bpy.data.objects['BR_Spear'])
            assert not any(tree.overlap(n.geometry.tree(bpy.data.objects[k])) for k in ('Warrior_Part_Upper_R44_Live','Kenchoo_Body_CC0_Gaits_PROOF','R133_VikingShieldWood','BR_Quiver'))
            axis=bpy.data.objects['BR_Spear'].matrix_world.to_3x3().col[2].normalized()
            if kind=='attentive' or kind=='entry_gallop_stop' and (f<=19 or f>=115):assert axis.z>.94,(kind,f,tuple(axis))
            count+=1
        assert sha(p)==rec['candidate_sha256']
        results.append({'kind':kind,'candidate_sha256':rec['candidate_sha256'],'whole_and_half_phases':count,'maximum_errors':worst,'native_source_actions_preserved':len(actions),'native_rider_bones':69,'native_horse_bones':50,'original_finger_bones':len(fingers),'surface_crossings':0})
        print('## R142 REOPEN VERIFIED',kind,count,'whole/half phases',flush=True)
    result={'schema':'r142-independent-native-reopen/1','date':'2026-10-10','actions':results,
        'sources_unchanged':all(sha(R/r['candidate'])==r['candidate_sha256'] for r in inputs['sources'].values()),
        'scope':'File reopen, anatomy, whole/half grip and spear geometry checks. Visual review and runtime routing are separate.', 'installed':False}
    (O/'independent_native_verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
