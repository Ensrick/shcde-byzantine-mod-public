"""Compare diagnostic arm/torso surface counts against the unmodified source."""
from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent; R=H.parents[3]
sys.path.insert(0,str(H.parent/'relaxed_idle_r109')); import native as n
rec=n.read(H/'scene_receipt.json'); checks=n.read(H/'saved_checks.json')
p=R/rec['source']; assert n.sha(p)==rec['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p)); s=bpy.context.scene; rows=[]
for row in checks['actual_phases']:
    f=row['phase']; s.frame_set(int(f),subframe=f%1); bpy.context.view_layer.update()
    trees=n.gk.FrameTrees()
    pairs={name:trees.overlap(bpy.data.objects[name],bpy.data.objects['R97_Cataphract_R83_Full_Original_Torso'])
           for name in row['visible_arm_torso_pairs']}
    assert pairs==row['visible_arm_torso_pairs'],('Changed diagnostic arm/torso contacts',f,pairs,row['visible_arm_torso_pairs'])
    rows.append({'phase':f,'source_and_candidate_pairs':pairs})
(H/'source_contact_baseline.json').write_text(json.dumps({
    'source_sha256':rec['source_sha256'],'candidate_sha256':rec['scene_sha256'],
    'native_half_phases':len(rows),'all_counts_identical_to_original':True,'actual_phases':rows,
    'limits':'Finite visible surface overlap counts are identical to the original equipped source; nested sleeve/glove/body regions remain. This is a contact regression comparison, not zero-contact or general anatomical certification.'
},indent=2)+'\n',encoding='utf8')
print('## R110 actual arm/torso diagnostics unchanged from original across289 half phases',flush=True)
