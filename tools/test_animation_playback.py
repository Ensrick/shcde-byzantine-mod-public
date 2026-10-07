import copy, importlib.util, json, unittest, tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('gate',HERE/'check_animation_playback.py')
gate=importlib.util.module_from_spec(sp);sp.loader.exec_module(gate)
contract=json.loads((HERE.parent/'art/sentinel/game_ready_r70/playback_contract.json').read_text())
def complete():
    samples=[]; tick=0
    for cycle,name in enumerate(contract['order']*2):
        spec=contract['actions'][name]
        for phase in range(spec['phases']):
            start,end=spec.get('source_u_start',0),spec.get('source_u_end',1)
            samples.append(dict(tick=tick,cycle=cycle,action=name,phase=phase,
                source_u=start+(end-start)*phase/(spec['phases']-1),slot=spec['first']+phase*8+3));tick+=1
    return dict(tick_hz=40,selector='compiled fixture',samples=samples,
        contracts=[dict(action=name,source_sha256=spec['source_sha256']) for name,spec in contract['actions'].items()])
class Regression(unittest.TestCase):
    def test_complete(self): self.assertEqual(gate.validate(contract,complete()),[])
    def reject(self,trace,text): self.assertTrue(any(text in e for e in gate.validate(contract,trace)))
    def test_r67_primary_pingpong(self):
        t=complete(); phases=[0,1,2,3,4,5,5,5,4,3,2,1]
        rows=[]
        for p in phases:
            for _ in range(4): rows.append(dict(tick=len(rows),cycle=0,action='chop',phase=p,source_u=[0,.20,.38,.48,.59,1][p],slot=14336+p*8+3))
        t['samples']=rows;self.reject(t,'reversed');self.reject(t,'reverses');self.reject(t,'too few')
    def test_r67_six_sweep_poses(self):
        t=complete(); t['samples']=[r for r in t['samples'] if r['action']!='sweep' or r['phase'] in (0,18,28,32,38,87)]
        self.reject(t,'missing');self.reject(t,'duration')
    def test_missing_recovery(self):
        t=complete();t['samples']=t['samples'][:32];self.reject(t,'incomplete entry/recovery')
    def test_reverse_without_sparse_frames(self):
        t=complete();t['samples'][40]['source_u']=.1;self.reject(t,'reverses')
    def test_wrong_source(self):
        t=complete();t['contracts'][0]['source_sha256']='wrong';self.reject(t,'source mismatch')
    def test_speedup(self):
        t=complete();t['tick_hz']=80;self.reject(t,'frequency')
    def test_wrong_slot(self):
        t=complete();t['samples'][10]['slot']=800;self.reject(t,'slot mismatch')
    def test_no_trace(self):
        t=complete();t['samples']=[];self.reject(t,'missing complete')
    def test_release_missing_author_verdict(self):
        self.assertTrue(gate.approval_errors(HERE,'unused'))
    def test_missing_explicit_in_game_request(self):
        self.assertTrue(gate.requested_review_errors(HERE,'unused'))
    def test_in_game_request_needs_complete_agent_review_and_trace(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);trace=root/'trace.json';trace.write_text('{}')
            request={'status':'author_requested_in_game_review','author_words':'I want to see in-game I think if that is all'}
            (root/'in_game_review_authorization.json').write_text(json.dumps(request))
            errors=gate.requested_review_errors(root,trace)
            self.assertTrue(any('stale trace' in e for e in errors))
            self.assertTrue(any('outputs missing' in e for e in errors))
            self.assertTrue(any('pixel review missing' in e for e in errors))
    def fixture(self,root):
        trace=root/'trace.json';trace.write_text('{}')
        outputs=[]
        for name in ('melee_chop_40fps.gif','melee_sweep_40fps.gif','melee_pair_40fps.gif'):
            p=root/name;p.write_bytes(b'reviewed fixture');outputs.append(dict(file=name,sha256=gate.sha(p)))
        verdict=dict(status='author_approved_playback',author_words='Displayed paired playback approved',trace_sha256=gate.sha(trace),review_outputs=outputs)
        (root/'playback_approval.json').write_text(json.dumps(verdict))
        (root/'review_receipt.json').write_text(json.dumps(dict(trace_sha256=gate.sha(trace),
            agent_pixel_review='complete_decoded_motion_and_multiview_inspected',guard_join_checks=[dict(passed=True),dict(passed=True)])))
        return trace,verdict
    def test_release_accepts_bound_author_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);trace,_=self.fixture(root);self.assertEqual(gate.approval_errors(root,trace),[])
    def test_explicit_live_review_request_accepts_complete_bound_agent_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);trace,v=self.fixture(root);v['status']='author_requested_in_game_review'
            (root/'in_game_review_authorization.json').write_text(json.dumps(v))
            self.assertEqual(gate.requested_review_errors(root,trace),[])
            self.assertTrue(gate.approval_errors(root,trace)==[]) # distinct existing author-verdict fixture
            (root/'playback_approval.json').unlink()
            self.assertTrue(gate.approval_errors(root,trace)) # request is not a fabricated approval
    def test_live_review_request_rejects_changed_media(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);trace,v=self.fixture(root);v['status']='author_requested_in_game_review'
            (root/'in_game_review_authorization.json').write_text(json.dumps(v))
            (root/'melee_pair_40fps.gif').write_bytes(b'changed pair')
            self.assertTrue(any('media changed' in e for e in gate.requested_review_errors(root,trace)))
    def test_source_approval_does_not_replace_playback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);trace,v=self.fixture(root);v['status']='author_approved_source'
            (root/'playback_approval.json').write_text(json.dumps(v));self.assertTrue(gate.approval_errors(root,trace))
    def test_stale_trace_or_media(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);trace,_=self.fixture(root);trace.write_text('changed')
            self.assertTrue(any('different playback' in e for e in gate.approval_errors(root,trace)))
            trace.write_text('{}');(root/'melee_sweep_40fps.gif').write_bytes(b'new export')
            self.assertTrue(any('media changed' in e for e in gate.approval_errors(root,trace)))
    def test_release_requires_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);trace,v=self.fixture(root);v['review_outputs']=v['review_outputs'][:2]
            (root/'playback_approval.json').write_text(json.dumps(v));self.assertTrue(any('paired transitions' in e for e in gate.approval_errors(root,trace)))
    def test_frozen_inputs_reject_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'scene.blend';source.write_bytes(b'frozen')
            (root/'review_inputs.json').write_text(json.dumps(dict(inputs={source.as_posix():dict(sha256=gate.sha(source))})))
            self.assertEqual(gate.input_errors(root),[]);source.write_bytes(b'changed')
            self.assertTrue(gate.input_errors(root))
if __name__=='__main__':unittest.main()
