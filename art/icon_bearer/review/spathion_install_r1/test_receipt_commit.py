"""Real isolated Git fixture: keep different foreign HEAD/index/live receipt rows."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

def main():
    repo = Path(tempfile.mkdtemp(prefix='ib-spathion-receipt-test-'))
    def git(*cmd):
        return subprocess.check_output(['git','-C',str(repo),*cmd],stderr=subprocess.STDOUT)
    git('init');git('config','user.name','Receipt fixture');git('config','user.email','fixture@localhost')
    owner=repo/'runtime/units/installed.json';owner.parent.mkdir(parents=True)
    controller=repo/'runtime/icon-bearer/installed.json';controller.parent.mkdir(parents=True)
    proof=repo/'art/icon_bearer/review/spathion_install_r1/INSTALL_VERIFICATION.json';proof.parent.mkdir(parents=True)
    def record(mark,sha):
        return dict(schema='byzantine_units_installed/1',foreign=mark,
            files=[dict(path='Other/unit.png',sha256=mark),dict(path='units/IconBearer/body_bedouin_healer/page0.png',sha256=sha)],
            units=[dict(unit='Hoplite',note=mark),dict(unit='IconBearer',frames=1)],otherRoot=[mark])
    owner.write_text(json.dumps(record('head','old-head'),indent=2));controller.write_text('{}');proof.write_text('{}')
    git('add','.');git('commit','-m','Fixture baseline')
    owner.write_text(json.dumps(record('index','old-index'),indent=2));git('add','runtime/units/installed.json')
    owner.write_text(json.dumps(record('live','old-live'),indent=2)+'\n')
    unrelated=repo/'foreign-staged.txt';unrelated.write_text('foreign work');git('add','foreign-staged.txt')
    staged=repo/'new-controller.json';staged.write_text('{"version":"0.1.7"}')
    new_entries=[dict(path='units/IconBearer/body_bedouin_healer/page0.png',sha256='new'),
                 dict(path='units/IconBearer/body_bedouin_healer/manifest.json',sha256='new-manifest')]
    parts=repo/'parts.json';parts.write_text(json.dumps(dict(entries=new_entries,summary=dict(unit='IconBearer',frames=1600),
        metadata=dict(version='0.1.7'),controller=str(staged))))
    subprocess.run([sys.executable,str(HERE/'commit_receipts.py'),str(parts),'--repo',str(repo)],check=True)
    for marker,raw in [('head',git('show','HEAD:runtime/units/installed.json')),
                       ('index',git('show',':runtime/units/installed.json')),('live',owner.read_bytes())]:
        doc=json.loads(raw)
        assert doc['foreign']==marker and doc['files'][0]['sha256']==marker and doc['units'][0]['note']==marker
        assert doc['files'][1:]==new_entries and doc['units'][1]['frames']==1600 and doc['iconBearerSpathionArt']['version']=='0.1.7'
    assert git('show',':foreign-staged.txt')==b'foreign work'
    assert subprocess.run(['git','-C',str(repo),'cat-file','-e','HEAD:foreign-staged.txt'],capture_output=True).returncode!=0
    assert json.loads(controller.read_bytes())['version']=='0.1.7'
    # Failure case: duplicated owned object must refuse without advancing HEAD.
    before=git('rev-parse','HEAD');bad=json.loads(owner.read_text());bad['units'].append(dict(unit='IconBearer',frames=1600))
    owner.write_text(json.dumps(bad,indent=2))
    failed=subprocess.run([sys.executable,str(HERE/'commit_receipts.py'),str(parts),'--repo',str(repo)],capture_output=True)
    assert failed.returncode!=0 and git('rev-parse','HEAD')==before
    result=dict(passed=True,scenarios=['foreign HEAD/index/live independently preserved','foreign staged file excluded from commit',
        'owned atlas/summary/version promoted in all3 views','duplicate selector refused before HEAD mutation'],gameTouched=False)
    (HERE/'receipt_commit_checks.json').write_text(json.dumps(result,indent=2)+'\n')
    print('RECEIPT COMMIT CHECKS PASS: actual isolated Git, four scenarios; game untouched.')

if __name__=='__main__':
    main()
