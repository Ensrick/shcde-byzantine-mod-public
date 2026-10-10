"""Reuse the established private-index commit protocol with R48 field ownership."""
from pathlib import Path
H=Path(__file__).resolve().parent
t=(H.parent/'dig_smooth_dump_r47/commit_review.py').read_text(encoding='utf-8').replace('R47','R48').replace('r47','r48')
def replace(old,new):
 global t
 assert old in t,old;t=t.replace(old,new)
replace("shared = [authority_path, 'PROJECT_WORK_ITEMS.json', 'WORK_LOG.md', 'ISSUES.md', 'DESIGN.md']", "shared = [authority_path, 'PROJECT_WORK_ITEMS.json', 'WORK_LOG.md', 'ISSUES.md', 'DESIGN.md', 'art/shared_motions/catalog.json', 'art/shared_motions/HUMAN_MOTION_HANDOFF.md', 'art/shared_motions/README.md']\nextras = ['art/shared_motions/apply_dense_human_dig.py','art/shared_motions/banks/dig_r47_approved.json']\ncatalog = json.loads((ROOT/'art/shared_motions/catalog.json').read_bytes())\nMARK_START=b'<!-- HOPLITE_R48_APPROVED_DIG_BEGIN -->'; MARK_END=b'<!-- HOPLITE_R48_APPROVED_DIG_END -->'\nhand = (ROOT/'art/shared_motions/HUMAN_MOTION_HANDOFF.md').read_bytes()\nsection = hand[hand.index(MARK_START):hand.index(MARK_END)+len(MARK_END)].replace(b'\\r\\n',b'\\n')")
replace("'accepted_r46_motion'}", "'accepted_r46_motion','accepted_r47_motion'}")
replace('    if path == authority_path:', "    if path == 'art/shared_motions/catalog.json':\n        value=json.loads(base);value['motions']['dig_r47_approved']=copy.deepcopy(catalog['motions']['dig_r47_approved'])\n        for k in ('current_approved_dig_source','current_dig_review_candidate','active_dig_correction'):value[k]=copy.deepcopy(catalog[k])\n        return (json.dumps(value,ensure_ascii=False,indent=2)+'\\n').encode('utf-8')\n    if path in ('art/shared_motions/HUMAN_MOTION_HANDOFF.md','art/shared_motions/README.md'):\n        if MARK_START in base:base=base[:base.index(MARK_START)]+base[base.index(MARK_END)+len(MARK_END):].lstrip(b'\\n')\n        first,rest=base.split(b'\\n',1)\n        return first+b'\\n\\n'+section+b'\\n\\n'+rest.lstrip(b'\\n')\n    if path == authority_path:")
replace("('level_start.blend','hoplite_tgrip_motion.blend','failed_dirt_drop.blend')", "('hoplite_equipped_dig.blend','vanguard_dig_trial2.blend','sentinel_dig_trial3.blend')")
replace('paths = sorted(paths)', 'paths = sorted(paths + extras)')
replace("len(paths) < 800 and all(p.startswith(H.relative_to(ROOT).as_posix() + '/') for p in paths)", "len(paths) < 1200 and all(p.startswith(H.relative_to(ROOT).as_posix() + '/') or p in extras for p in paths)")
replace('Smooth and speed approved Hoplite digging with carried dirt and side dump', 'Approve and share Hoplite digging with back-mounted shields and equipped receivers')
replace("H.relative_to(ROOT).as_posix()).split(b'\\0')", "H.relative_to(ROOT).as_posix(),*extras).split(b'\\0')")
(H/'commit_review.py').write_text(t,encoding='utf-8');compile(t,str(H/'commit_review.py'),'exec');print('R48_COMMIT_HELPER_PREPARED')
