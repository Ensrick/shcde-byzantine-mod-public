from pathlib import Path
import json,hashlib,subprocess,shutil
H=Path(__file__).resolve().parent
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r115')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert not (H/'TASK.json').exists()
O.mkdir(parents=True,exist_ok=True)
assert shutil.disk_usage(O).free>8_000_000_000
request='Great! Can you make sure the belt is not over the shield?'
approval={'verbatim':request,'scope':'Shown R114 shooting directions accepted as seen, with belt-over-shield correction requested. Continuous banks/export/runtime and other previously listed gaps are not accepted by this statement.','review_manifest_sha256':sha(H.parent/'design_r114/CURRENT_REVIEW.json'),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=H.parents[2],text=True).strip(),'installed':False}
(H.parent/'design_r114/AUTHOR_APPROVAL_BELT_CORRECTION_2026-10-15.json').write_text(json.dumps(approval,indent=2)+'\n')
task={'request':request,'output':str(O),'source_commit':approval['source_commit'],'source_review':str(H.parent/'design_r114/CURRENT_REVIEW.json'),'source_review_sha256':approval['review_manifest_sha256'],'allowed':'Identify the belt/strap crossing the shield and correct its native route beneath the shield. Preserve approved source body/fists/poses/shield/lance/horse/materials and previous source files. Review before export.','installed':False,'author_review':'pending'}
(H/'TASK.json').write_text(json.dumps(task,indent=2)+'\n')
with (R/'WORK_LOG.md').open('a',encoding='utf8') as f:f.write('\n2026-10-15 Sol CLAIM Mameluke R115: R114 shown shooting accepted with belt-over-shield correction requested. Own private art/mameluke/design_r115 and CodexArt/design_r115; inspect actual equipped strap/shield and fit native attachment beneath shield. Preserve body/fists/poses/shield/lance/horse/materials and approved sources. Previews only; no sprites/runtime/install/game/desktop/Downloads writes.\n')
print('R115 inputs frozen; R114 scoped author verdict recorded.')
