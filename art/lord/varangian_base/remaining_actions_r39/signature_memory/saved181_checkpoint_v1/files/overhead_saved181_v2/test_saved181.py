"""Actual pure-contract functions with synthetic receipts, plus archived-domain check.

No native APIs/processes or cloth/anatomy equivalence claim. Each failure changes
the production receipt or expected contract, rather than reproducing its code.
"""
import copy
import ast
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import common_eevee as c
import phase_receipts as pr
import saved181_contract as s

OWN=Path(__file__).resolve().parent
GRANT='SYNTHETIC_ROOT_TEST_ONLY';FREEZE='f'*64;CANDIDATE='c'*64;SOURCE='s'*64


def overwrite(path,value):
    Path(path).write_text(json.dumps(value),encoding='utf-8')


def phase(folder,binding,frame):
    expected=dict(frame=frame,source_phase=(frame-240)*.5,meshes={n:{'world_sha256':'w'*64} for n in binding['physical38']},
        arm_pose={str(i):[] for i in range(73)},arm_raw_basis={str(i):[] for i in range(73)},
        body_pose={str(i):[] for i in range(83)},finger_angles={str(i):[] for i in range(40)},
        all_object_context_sha256='o'*64,source_context={'fps':60,'world':'synthetic'},visible_names=[str(i) for i in range(41)])
    raw={**copy.deepcopy(expected),'binding':binding,'r26':{'status':'PASS R26 source arm/rig/fist guard'},
         'r28':{'status':'PASS sealed source clavicle hinges'},'guard_error':None,'actor_and_rig_fingerprint':'a'*64}
    observed=folder/'observed'/f'{frame}.test.json';c.write_new(observed,raw)
    value=dict(status=pr.STATUS,binding=binding,frame=frame,observation=str(observed),observation_sha256=c.sha(observed),
        actor_and_rig_fingerprint=raw['actor_and_rig_fingerprint'],resource_qualified=False,
        checks=dict(exact_geometry_pose=True,full38_geometry=True,r26=raw['r26'],r28=raw['r28']))
    path=folder/'valid'/f'{frame}.json';c.write_new(path,value)
    return expected,path,value,observed,raw


class Contracts(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='offline_fixture_',dir=OWN)
        self.bank=Path(self.temp.name);self.folder=self.bank/'saved_audit'
        (self.folder/'observed').mkdir(parents=True);(self.folder/'valid').mkdir()
        self.binding=dict(source_sha256=SOURCE,candidate_sha256=CANDIDATE,freeze_sha256=FREEZE,
            validator_sha256=c.sha(OWN/'audit_saved.py'),physical38=[str(i) for i in range(38)])

    def tearDown(self):
        c.require(self.bank.resolve().parent==OWN.resolve(),'Test cleanup outside owned scope');self.temp.cleanup()

    def refuses(self,function,*args):
        with self.assertRaises((RuntimeError,KeyError,FileNotFoundError)):function(*args)

    def test_actual_phase_receipt_and_wrong_observations(self):
        expected,path,value,observed,raw=phase(self.folder,self.binding,240)
        self.assertEqual(pr.valid_observation(path,self.binding,expected),value)
        mutations=[('binding',dict(self.binding,candidate_sha256='x'*64)),('resource_qualified',True),('frame',241),
                   ('actor_and_rig_fingerprint','bad'),('status','PASS')]
        for key,replacement in mutations:
            with self.subTest(key=key):
                wrong=copy.deepcopy(value);wrong[key]=replacement;overwrite(path,wrong)
                self.refuses(pr.valid_observation,path,self.binding,expected)
        overwrite(path,value)
        for key,replacement in [('guard_error','refused'),('r26',{'status':'FAIL'}),('r28',{'status':'FAIL'}),
            ('body_pose',{}),('arm_raw_basis',{}),('finger_angles',{}),('meshes',{}),('source_context',{'fps':30}),
            ('all_object_context_sha256','x'*64),('visible_names',[]),('fingerprint_error','actual callback refused')]:
            with self.subTest(raw=key):
                wrong=copy.deepcopy(raw);wrong[key]=replacement;overwrite(observed,wrong)
                wrong_valid=copy.deepcopy(value);wrong_valid['observation_sha256']=c.sha(observed);overwrite(path,wrong_valid)
                self.refuses(pr.valid_observation,path,self.binding,expected)
        overwrite(observed,raw);overwrite(path,value)
        overwrite(observed,{**raw,'unreceipted_change':True});self.refuses(pr.valid_observation,path,self.binding,expected)

    def test_actual_callback_failure_snapshot_precedes_validation(self):
        tree=ast.parse((OWN/'audit_saved.py').read_text(encoding='utf-8-sig'))
        nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='actor_snapshot'];self.assertEqual(len(nodes),1)
        env={};exec(compile(ast.Module(body=nodes,type_ignores=[]),'actual production actor_snapshot','exec'),env)
        def refuse(_):raise RuntimeError('actual synthetic nonfinite callback refusal')
        actor,error=env['actor_snapshot'](refuse)
        raw=dict(actor_and_rig_fingerprint=actor['actual_geometry_and_rigs_sha256'],fingerprint_error=error)
        observed=self.folder/'observed/callback_refusal.json';c.write_new(observed,raw)
        self.assertIn('nonfinite callback refusal',c.read(observed)['fingerprint_error'])
        self.refuses(pr.compare_expected,c.read(observed),{})
        self.assertEqual(list((self.folder/'valid').iterdir()),[])

    def test_exact181_domain_and_observed_without_valid(self):
        expected=[]
        for frame in range(240,421):expected.append(phase(self.folder,self.binding,frame)[0])
        self.assertEqual(len(pr.complete_domain(self.folder,self.binding,expected)),181)
        final=self.folder/'valid/420.json';value=final.read_bytes();final.unlink()
        self.refuses(pr.complete_domain,self.folder,self.binding,expected)
        final.write_bytes(value);c.write_new(self.folder/'valid/421.json',{})
        self.refuses(pr.complete_domain,self.folder,self.binding,expected)
        (self.folder/'valid/421.json').unlink();self.refuses(pr.complete_domain,self.folder,self.binding,list(reversed(expected)))

    def test_real_archived_source_domain_and_hard_fact_negatives(self):
        base=Path('__R39_BIND_WORK_ROOT_FWD__/mapping_review/native_overhead_preview_v20_popen_r1')
        pre=c.read(base/'output/PREKEY.json');matrices=c.read(base/'output/ACTUAL_PREKEY_MATRICES.json')
        verified=c.read(base/'COMPLETE_PREKEY_VERIFIED.json')
        hashes={'prekey':c.sha(base/'output/PREKEY.json'),'matrices':c.sha(base/'output/ACTUAL_PREKEY_MATRICES.json'),
                'surfaces':c.sha(base/'output/ACTUAL_PREKEY_SURFACES.npz')}
        self.assertTrue(pr.source_domain(pre,matrices,verified,hashes))
        for key,replacement in [('source_body_error',.1),('grasp_axis_deg',1),('neutral_wrist_guard',{'status':'FAIL'}),
                                ('actual_palm_shaft_rays',{'l':{'hits':48,'median_radius_m':.01}}),('frame',241)]:
            with self.subTest(key=key):
                wrong=dict(pre,rows=list(pre['rows']));wrong['rows'][0]=dict(pre['rows'][0],**{key:replacement})
                self.refuses(pr.source_domain,wrong,matrices,verified,hashes)
        self.refuses(pr.source_domain,pre,matrices,{**verified,'quality_RED_count':0},hashes)
        self.refuses(pr.source_domain,pre,matrices,verified,{**hashes,'surfaces':'x'*64})

    def test_prior_original_owned_closure(self):
        lock=dict(pid=42,freeze_sha256=FREEZE,candidate_sha256=CANDIDATE,resource_grant=GRANT)
        record=dict(native_launches=1,exit_code=1,handle_authority='Original subprocess.Popen._handle from this CreateProcess launch; no PID reacquisition',
            owned_pid=42,actual_native_identity={'pid':42,'exe':'synthetic','creation_filetime':10},freeze_sha256=FREEZE,
            source_sha256=CANDIDATE,resource_grant=GRANT,caller_exit_code=1,status='REFUSED/INCOMPLETE')
        self.assertTrue(s.prior_owned_closure(lock,record,record,FREEZE,CANDIDATE))
        for key,value in [('exit_code',None),('owned_pid',43),('source_sha256','x'*64),('freeze_sha256','x'*64),
                          ('native_launches',0),('handle_authority','PID lookup'),('status','RUNNING')]:
            with self.subTest(key=key):self.refuses(s.prior_owned_closure,lock,{**record,key:value},record,FREEZE,CANDIDATE)

    def test_clean_resource_requires_actual_complete_finite_observations(self):
        record=dict(exit_code=0,memory_samples=10,minimum_available_ram_gib_observed=2.)
        s.clean_resource(record)
        for key,value in [('exit_code',1),('termination','wall'),('monitor_failure','query'),('exception_cleanup_owned_child_stopped',True),
            ('memory_samples',0),('minimum_available_ram_gib_observed',1.999),('minimum_available_ram_gib_observed',float('nan')),
            ('minimum_available_ram_gib_observed',float('inf')),('minimum_available_ram_gib_observed',None)]:
            with self.subTest(key=key):self.refuses(s.clean_resource,{**record,key:value})

    def test_full_native_completion_receipts(self):
        spec=dict(scene=dict(path=str(self.bank/'candidate.blend'),sha256=CANDIDATE),protected_source_sha256=SOURCE)
        self.binding['input_digest']=hashlib.sha256(json.dumps(c.input_hashes(spec),sort_keys=True,default=str).encode()).hexdigest()
        original={str(i):'d'*64 for i in range(188)}
        model=dict(original188_actions=original,current191_actions={**original,**{name:'e'*64 for name in s.DECLARED}})
        c.write_new(self.folder/'MODEL_PROOF.json',model)
        expected=[]
        # Freeze immutable model+expected binding before writing valid observations.
        self.binding['model_proof_sha256']=c.sha(self.folder/'MODEL_PROOF.json')
        placeholder=[phase(self.folder,self.binding,f)[0] for f in range(240,421)]
        c.write_new(self.folder/'EXPECTED181.json',{'rows':placeholder})
        self.binding['expected181_sha256']=c.sha(self.folder/'EXPECTED181.json')
        for frame in range(240,421):
            path=self.folder/'valid'/f'{frame}.json';raw_path=self.folder/'observed'/f'{frame}.test.json'
            value=c.read(path);raw=c.read(raw_path);value['binding']=self.binding;raw['binding']=self.binding
            overwrite(raw_path,raw);value['observation_sha256']=c.sha(raw_path);overwrite(path,value)
        actual=pr.complete_domain(self.folder,self.binding,placeholder)
        fingerprint=[dict(frame=r['frame'],actor_and_rig_fingerprint=r['actor_and_rig_fingerprint']) for r in actual]
        summary=[dict(frame=r['frame'],valid_receipt_sha256=c.sha(self.folder/'valid'/f"{r['frame']}.json"),actor_and_rig_fingerprint=r['actor_and_rig_fingerprint']) for r in actual]
        (self.bank/'SAVED_PHASES.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in summary),encoding='utf-8')
        c.write_new(self.bank/'SPEC.json',{});run=s.tag(GRANT)
        entry_path=self.bank/('AUDIT_ENTRY.'+run+'.json');c.write_new(entry_path,dict(opened_file=str(self.bank/'candidate.blend'),
            candidate_sha256=CANDIDATE,freeze_sha256=FREEZE,resource_grant=GRANT,native_saves=0,native_solves=0))
        receipt_path=self.bank/('SAVED_AUDIT.'+run+'.json')
        receipt=dict(status=s.STATUS,source_sha256=SOURCE,candidate_sha256=CANDIDATE,freeze_sha256=FREEZE,resource_grant=GRANT,
            samples=181,exact_geometry_pose_samples=181,canonical_original_actions=188,native_saves=0,native_solves=0,
            phase_binding=self.binding,model_proof_sha256=c.sha(self.folder/'MODEL_PROOF.json'),expected181_sha256=c.sha(self.folder/'EXPECTED181.json'),
            phase_fingerprints=fingerprint,phases_sha256=c.sha(self.bank/'SAVED_PHASES.jsonl'))
        c.write_new(receipt_path,receipt)
        done_path=self.bank/('AUDIT_ONLY.'+run+'.json')
        done=dict(freeze_sha256=FREEZE,candidate_sha256=CANDIDATE,resource_grant=GRANT,
            native_entry_sha256=c.sha(entry_path),spec_sha256=c.sha(self.bank/'SPEC.json'),completion_receipt=str(receipt_path),
            completion_sha256=c.sha(receipt_path),source_context_exact=True,native_saves=0,native_solves=0)
        c.write_new(done_path,done)
        self.assertTrue(s.completed(self.bank,spec,FREEZE,GRANT)['saved181'])
        for key,replacement in [('freeze_sha256','x'*64),('source_context_exact',False),('native_saves',1),('completion_receipt',str(self.bank/'SAVED_AUDIT.json')),
                                ('native_entry_sha256','x'*64),('completion_sha256','x'*64)]:
            with self.subTest(key=key):overwrite(done_path,{**done,key:replacement});self.refuses(s.completed,self.bank,spec,FREEZE,GRANT)
        overwrite(done_path,done);c.write_new(self.bank/'AUDIT_LOCK.json',{});self.refuses(s.completed,self.bank,spec,FREEZE,GRANT)
        (self.bank/'AUDIT_LOCK.json').unlink();c.write_new(self.bank/('AUDIT_REFUSAL.'+run+'.json'),{})
        self.refuses(s.completed,self.bank,spec,FREEZE,GRANT)


if __name__=='__main__':unittest.main()
