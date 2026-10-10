"""Visibility-only equipped bank; original source files are never saved."""
import sys,json,hashlib,copy,time
from pathlib import Path
import bpy
O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work';W.mkdir(exist_ok=True)
sys.path[:0]=[str(O),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/stowed_lance_r144')]
import visibility as v,propagate as preserve,inspect_fitting as read
def dump(path,data):path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8',newline='\n')
def main():
    bank=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())
    final=copy.deepcopy(bank);final['schema']='border_rider_bow_invisible_sources/1';records=[];began=time.time()
    assert v.BOW_ACTIONS<=set(r['id'] for r in bank['actions'])
    for row,out in zip(bank['actions'],final['actions']):
        src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'],row['id']
        if row['id'] not in v.BOW_ACTIONS:
            assert out==row
            continue
        dest=W/('Border_Rider_'+row['id']+'_Bow_Invisible_R147.blend');assert not dest.exists(),dest
        bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;start,end=row['source_frame_range']
        read.frame(start)
        for a in bpy.data.actions:a.use_fake_user=True
        originals={o.name:preserve.mesh_digest(o) for o in sc.objects if o.type=='MESH'};actions=preserve.actions()
        targets=v.gear(sc);baseline=[]
        for f in sorted(set(row['source_phases']+[float(start),float(end)])):
            read.frame(f)
            visible=[o.name for o in targets if not o.hide_render and o.visible_camera]
            if visible:baseline.append({'frame':f,'visible_carried_gear':visible})
        assert baseline,'Failed baseline not reproduced: '+row['id']
        read.frame(start);changed=v.apply(sc,row['id'])
        assert all(preserve.mesh_digest(bpy.data.objects[n])==h for n,h in originals.items())
        after=preserve.actions();assert all(after[n]==h for n,h in actions.items())
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
        bpy.ops.wm.open_mainfile(filepath=str(dest));sc=bpy.context.scene
        assert all(preserve.mesh_digest(bpy.data.objects[n])==h for n,h in originals.items())
        after=preserve.actions();assert all(after[n]==h for n,h in actions.items())
        poses=0
        for half in range(start*2,end*2+1):
            read.frame(half/2);v.verify(sc,row['id']);poses+=1
        # Exercise the real export layer adapter after evaluation. Hidden gear
        # is excluded from its active mesh pool; layer restores cannot reveal it.
        sys.path.insert(0,str(R/'art/border_rider/game_ready_r138'))
        import layer_visibility as lv
        for f in row['source_phases']:
            read.frame(f);active=[o for o in sc.objects if o.type in ('MESH','CURVE') and not o.hide_render]
            assert not set(v.gear(sc))&set(active)
            flags=lv.camera_flags(active);upper={o for o in active if 'Warrior_Part_Upper' in o.name}
            for layer in ('lower','upper'):
                lv.set_layer(active,upper,layer,flags);lv.verify_after_render(active,upper,layer,flags)
            lv.restore(flags);v.verify(sc,row['id'])
        rec={'id':row['id'],'source':row['candidate'],'source_sha256':row['candidate_sha256'],
             'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':read.sha(dest),
             'hidden_objects':changed,'baseline_visible_samples':baseline,'saved_half_frame_checks':poses,
             'original_meshes_exact':len(originals),'original_actions_exact':len(actions),
             'export_layer_adapter_samples':len(row['source_phases']),'installed':False}
        dump(O/(row['id']+'_receipt.json'),rec);records.append(rec)
        out['candidate']=rec['candidate'];out['candidate_sha256']=rec['candidate_sha256']
        out['receipt']=(O/(row['id']+'_receipt.json')).relative_to(R).as_posix();out['receipt_sha256']=read.sha(R/out['receipt'])
        assert read.sha(src)==row['candidate_sha256']
        print('## R147 hidden',row['id'],poses,'saved half poses, original motion/data exact',round(time.time()-began,1),'s',flush=True)
        dump(O/'audit.json',{'schema':'r147-native-bow-visibility-audit/1','actions':records,'installed':False})
    final['visibility_rule']='Lance and carry support hidden in all19 bow states; ten non-bow sources unchanged.'
    final['source_inputs_sha256']=read.sha(R/'art/border_rider/game_ready_r138/inputs.json')
    final['author_review']='pending';final['installed']=False;final['sprites_exported']=False
    dump(O/'inputs.json',final)
    print('## R147 COMPLETE',len(records),'bow states;',sum(r['saved_half_frame_checks'] for r in records),'saved half poses;',len(bank['actions'])-len(records),'other actions unchanged',flush=True)
if __name__=='__main__':main()
