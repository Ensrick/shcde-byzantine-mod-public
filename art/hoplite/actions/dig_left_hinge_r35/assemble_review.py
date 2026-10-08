"""Exact production render pixels; labelled diagnostic static review only."""
import hashlib,importlib.util,json,shutil
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
spec=importlib.util.spec_from_file_location('directions',H.parent/'dig_reset_r34/assemble_author_directions.py')
layout=importlib.util.module_from_spec(spec);spec.loader.exec_module(layout)
RAW=H/'out/true_rest';REVIEW=ROOT/'art/hoplite/review/dig_left_hinge_r35'
SCENE=H/'out/DIAGNOSTIC_TRUE_REST_LEFT.blend'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    check=json.loads((H/'out/true_rest_reopened.json').read_bytes())
    digest=check['candidate']['sha256']
    assert sha(SCENE)==digest
    assert check['guard']['passed'] and check['errors']==['New actual skin/cuirass crossing l']
    REVIEW.mkdir(parents=True,exist_ok=True);records={}
    for kind in ('full_equipped','upper_unobstructed'):
        raw=RAW/kind;manifest=json.loads((raw/'render_manifest.json').read_bytes())
        assert manifest['source_sha256']==digest
        public=REVIEW/kind;public.mkdir(exist_ok=True)
        for view in manifest['views']:
            src=raw/view/'f00001.png';assert sha(src)==manifest['records'][0]['views'][view]['sha256']
            dst=public/view;dst.mkdir(exist_ok=True);shutil.copy2(src,dst/src.name)
        (public/'render_manifest.json').write_text(json.dumps(layout.portable(manifest),indent=2)+'\n',encoding='utf-8')
        records[kind]={'raw_manifest_sha256':sha(raw/'render_manifest.json'),'public_manifest_sha256':sha(public/'render_manifest.json'),'views':manifest['views']}
    layout.sheet(REVIEW/'full_equipped','Left elbow correction — static direction study',
                 'Initial pose only. Sleeve clearance remains unresolved.',REVIEW/'full_equipped_four_directions.png')
    layout.sheet(REVIEW/'upper_unobstructed','Left arm — four-direction inspection',
                 'Elbow lowered. Shield hidden here; sleeve clipping remains.',REVIEW/'arms_four_directions.png')
    # Matched old/new front render without scaling or image manipulation.
    board=Image.new('RGB',(1660,966),'#eeece6');draw=ImageDraw.Draw(board)
    draw.text((20,12),'Left elbow — matched before / after',fill='#222222',font=layout.font(35))
    draw.text((20,68),'Rejected upward fold',fill='#444444',font=layout.font(28))
    draw.text((840,68),'Downward fold; sleeve repair still needed',fill='#444444',font=layout.font(28))
    prior=ROOT/'art/hoplite/review/dig_reset_r34/author_four_directions_r1/upper_unobstructed/front/f00001.png'
    for x,p in ((20,prior),(840,REVIEW/'upper_unobstructed/front/f00001.png')):
        with Image.open(p) as img:assert img.size==(800,800);board.paste(img.convert('RGB'),(x,126))
    board.save(REVIEW/'left_elbow_before_after.png')
    manifest={'status':'DIAGNOSTIC_EQUIPPED_POSE_REFUSED_PENDING_SLEEVE_REPAIR_AND_AUTHOR_REVIEW',
              'scope':'ONE initial static pose. Native left elbow source-axis correction and lower bend direction. NOT complete dig, animation, export or game install.',
              'source_scene':SCENE.relative_to(ROOT).as_posix(),'source_sha256':digest,
              'independent_reopened_check':{'path':(H/'out/true_rest_reopened.json').relative_to(ROOT).as_posix(),'sha256':sha(H/'out/true_rest_reopened.json')},
              'guard_refusal_proof':{'path':(H/'out/left_hinge_refusal_proof.json').relative_to(ROOT).as_posix(),'sha256':sha(H/'out/left_hinge_refusal_proof.json')},
              'native_upper_body_passed':True,'equipped_geometry_passed':False,
              'remaining_failure':'6 new LH arm-mesh/cuirass triangle identities;163 combined LH sleeve+arm/cuirass crossing pairs. All other three arm equipment pairs and both forearm enclosure tests clear. Left shoulder opening and red sleeve patches remain visually actionable.',
              'head_neck_local_pose_preserved':True,'original_fingers_meshes_lengths_scales_preserved':True,
              'lower_hand_axial_return_toward_blade_m':.06,'whole_lower_hand_wood_contact_orbit_deg':-45,
              'pose_changes':'Whole native torso/pelvis translation(+.078876,+.053568,-.036472)m; feet replanted unchanged. Complete right source-tool grip preserved; dependent arm refit. Shaft45degree down angle unchanged.',
              'records':records,'boards':{n:sha(REVIEW/n) for n in ('full_equipped_four_directions.png','arms_four_directions.png','left_elbow_before_after.png')},
              'assembler_sha256':sha(__file__),'author_approved':False,'installed':False}
    (REVIEW/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    (REVIEW/'changes.md').write_text('One initial static pose; no motion or game changes.\nLeft elbow13.25cm lower; shallow25.53degree bend instead of63.43degree inward/upward fold.\nActual original left bind hinge replaces the16.071degree erroneous world-Z axis; identical physical caps.\nHead/neck locals and original fists/assets protected; lower hand returns6cm toward blade.\nFour directions and matched before/after; sleeve/armor clearance remains REFUSED, author review pending.\n',encoding='utf-8')
    (REVIEW/'README.md').write_text('# Left elbow direction review\n\nThe author rejects the impossible-looking upward/inward left-arm fold and says the head may be fine. This packet shows only the initial static pose. The lower elbow now points down and the native left elbow uses its actual immutable bent bind plane. No wrist/finger shape, asset/rest length or physical cap was changed. The complete right tool-relative grasp remains fixed; the intact left underhand fist uses a source-equivalent wood contact and returns6cm down the shaft. The head and neck local controls remain unchanged; their world location follows the coupled torso accommodation.\n\nThe saved-scene upper-body guard, original meshes/rest/fingers, source-signed knees, feet, head locals, actual contacts, shield mounting and forearm enclosure checks pass their stated scope. The source-only axis correction has a negative test refusing both the former world-Z fit and a deliberate180degree hinge reversal at unchanged joint positions. Original R34 files and calibration remain preserved.\n\n**This is still an equipped geometry failure.** Six new left arm-mesh/cuirass triangle identities and163 combined garment/arm crossing pairs remain. The actual pixels show a jagged left shoulder/armpit opening and red sleeve patches. These must be repaired before accepting the initial pose or animating it. Rear views also occlude parts of the left arm. No full digging approval, shared bank, sprite export or installation follows from this packet; installed B4 remains unchanged.\n\nThe labelled sheets preserve800px production Cycles render pixels,24CPU samples, actual equipment/materials/team tint and the same cameras as the prior four-direction packet. Only the diagnostic upper-body images hide the shield. Full camera/PNG provenance is in each render manifest.\n',encoding='utf-8')
    print(json.dumps({'review':str(REVIEW),'status':manifest['status'],'boards':list(manifest['boards'])}))
if __name__=='__main__':main()
