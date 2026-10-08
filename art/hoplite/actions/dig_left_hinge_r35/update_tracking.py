"""Update only Hoplite-owned authority/delivery rows for this diagnostic review."""
import hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
REVIEW=ROOT/'art/hoplite/review/dig_left_hinge_r35'
def receipt(path):
    return {'path':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size}
def write(path,value):path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
def main():
    proof=json.loads((H/'out/left_hinge_refusal_proof.json').read_bytes())
    assert proof['physical_caps_unchanged']
    packet=json.loads((REVIEW/'manifest.json').read_bytes())
    assert packet['native_upper_body_passed'] and not packet['equipped_geometry_passed']
    case={'schema':'hoplite_r35_source_left_hinge_followup/1','parent_case':receipt(H/'case.json'),
          'author_request':json.loads((H/'case.json').read_bytes())['author_request'],
          'source_only_correction':'Actual original LEFT bent bind-plane replaces16.071degree erroneous world-Z hinge; same physical policy/caps. Initialize on untouched p14; never on trial.',
          'guard':receipt(H/'guard_left_bind_hinge.py'),'refusal_proof':receipt(H/'out/left_hinge_refusal_proof.json'),
          'scope':'ONE initial static pose only. Head/neck locals, original fingers/meshes/rests/lengths/scales, right tool contact, left underhand source-fist contact and original feet protected. Coupled body/arm fitting permitted; no candidate approval or motion.',
          'current_status':'DIAGNOSTIC_GEOMETRY_REFUSED','author_approved':False,'installed':False}
    case_path=H/'case_native_hinge.json';assert not case_path.exists();write(case_path,case)
    path=ROOT/'art/hoplite/actions/DIG_CURRENT.json';d=json.loads(path.read_bytes())
    d['dig_motion_status']='R34v4 author-rejected LEFT fold. R35 applied initial direction study lowers elbow13.25cm with true original bind hinge and unchanged caps/fists/head locals; reopened upper-body/contact/feet/containment checks pass their scope. Equipped geometry remains REFUSED:6 new LH arm/cuirass triangle identities,163 garment/arm crossing pairs, visible shoulder opening and sleeve patches. Static pose/author verdict/full dig/fill/sharing remain OPEN; B4 unchanged.'
    d['next_work']='Repair the remaining left shoulder/armpit/sleeve distortion without changing original fists, physical caps or the corrected native elbow direction. Use the actual R35 four-direction pixels and independently reopened guard/geometry evidence. ONE initial stance only; no endpoint or motion until clear and author reviewed.'
    d['previous_direction_review_r34']=d['current_direction_review']
    d['previous_direction_review_r34']['author_feedback']='Author identifies LEFT elbow/arm as impossible/mangled and requires the opposite bend; head may actually be fine.'
    d['current_direction_review']={**receipt(REVIEW/'manifest.json'),'source_scene_sha256':packet['source_sha256'],'scope':'Applied R35 initial left-elbow direction study: four equipped directions, four shield-hidden close directions plusthree-quarter and matched before/after. Equipped geometry REFUSED, not approved.','author_approved':False}
    previous=d['current_static_initial_pose'];previous['state']='AUTHOR_REJECTED_LEFT_ELBOW';previous['author_approved']=False
    d['previous_static_initial_r34_v4']=previous
    d['current_static_initial_pose']={'state':'DIAGNOSTIC_GEOMETRY_REFUSED','revision':'R35 LEFT elbow direction initial stance ONLY','candidate':receipt(H/'out/DIAGNOSTIC_TRUE_REST_LEFT.blend'),'recipe':receipt(H/'out/DIAGNOSTIC_TRUE_REST_LEFT.json'),'case':receipt(case_path),'verification':receipt(H/'out/true_rest_reopened.json'),'negative_guard_proof':receipt(H/'out/left_hinge_refusal_proof.json'),'manifest':receipt(REVIEW/'manifest.json'),'preview':receipt(REVIEW/'full_equipped_four_directions.png'),'grip_closeup':receipt(REVIEW/'arms_four_directions.png'),'scope':packet['scope'],'action':None,'author_approved':False,'installed':False,'notes':(H/'README.md').relative_to(ROOT).as_posix()}
    d['verification']=receipt(H/'out/true_rest_reopened.json');d['manifest']=receipt(REVIEW/'manifest.json')
    d['preview']=receipt(REVIEW/'full_equipped_four_directions.png');d['current_review_notes']=(REVIEW/'README.md').relative_to(ROOT).as_posix()
    d['author_feedback']['active_chunk']='R35 LEFT elbow initial direction study, equipped geometry REFUSED; author review pending'
    d['current_dig_candidate']=None;d['current_shared_dig_candidate']=None;d['author_approved']=False;d['installed']=False
    write(path,d)
    board=ROOT/'PROJECT_WORK_ITEMS.json';items=json.loads(board.read_bytes())
    # The existing parent/child topology is preserved exactly.
    def walk(value):
        if isinstance(value,dict):
            yield value
            for v in value.values():yield from walk(v)
        elif isinstance(value,list):
            for v in value:yield from walk(v)
    parent=[r for r in walk(items) if r.get('id')=='U-HOP'];child=[r for r in walk(items) if r.get('id')=='U-HOP-02']
    assert len(parent)==len(child)==1
    parent[0]['current_parts']='Installed melee accepted; prior look/rest/run and historical p14 primed-pose approvals retained. R34 initial left arm rejected; R35 elbow-direction diagnostic is reviewable but sleeve geometry REFUSED/open.'
    child[0]['status']='open';child[0]['evidence']='R35 ONE initial pose direction study shown from four production directions plusclose/three-quarter and matched before/after. LH elbow13.25cm lower/25.53degree flex; native LEFT bind-plane calibration corrected from untouched source, identical physical policy, negative reversal refusal proved. Original fists/meshes/rests/head locals/feet retained. Upper-body, contact, signed-knee/foot and containment scopes pass; SIX new LH arm/cuirass triangle identities and163 garment/arm crossings remain, with visible shoulder opening/red sleeve patches. Diagnostic geometry REFUSED; no author acceptance, motion, sharing/export/install; installed B4 unchanged. See art/hoplite/review/dig_left_hinge_r35/manifest.json and art/hoplite/actions/dig_left_hinge_r35/FAILURE_REVIEW.md.'
    write(board,items)
    log=ROOT/'WORK_LOG.md';raw=log.read_text(encoding='utf-8');lines=raw.splitlines(keepends=True)
    index=next(i for i,s in enumerate(lines) if s.startswith('2026-10-08 Sol Hoplite R35 left elbow correction CLAIM:'))
    lines[index]='2026-10-08 Sol Hoplite R35 left elbow correction DIAGNOSTIC DELIVERED / OPEN: own action/review and Hoplite authority/work-item rows. Actual4directions/close/three-quarter/before-after produced and opened. Left elbow13.25cm lower/25.53degree flex; source-only actual bind hinge corrects16.071degree world-Z error, identical physical caps; native reversal refusal proved. Original fists/assets/head-neck locals/feet retained with coupled native torso+arm accommodation and6cm lower-hand return. Independent saved-scene checks refuse SIX new LH arm/cuirass triangle identities;163 garment/arm pairs, visible sleeve/shoulder defects remain. No pose acceptance/motion/export/game write; U-HOP-02 open and B4 unchanged. Evidence: art/hoplite/review/dig_left_hinge_r35/manifest.json and action FAILURE_REVIEW.md.\n'
    log.write_text(''.join(lines),encoding='utf-8')
    design=ROOT/'DESIGN.md'
    with design.open('a',encoding='utf-8') as f:f.write('\n\n2026-10-08 Hoplite initial-dig correction: the author identifies LEFT arm/elbow as mangled and requires the opposite bend; head may be fine. Correct and review ONE initial pose from front/back/left/right minimum, preserving original fists and native human joint protection. R35 is a direction diagnostic with sleeve geometry REFUSED, not approved motion or game art. See art/hoplite/actions/dig_left_hinge_r35/README.md and review manifest.\n')
    print('Hoplite-owned tracking updated; issue remains open')
if __name__=='__main__':main()
