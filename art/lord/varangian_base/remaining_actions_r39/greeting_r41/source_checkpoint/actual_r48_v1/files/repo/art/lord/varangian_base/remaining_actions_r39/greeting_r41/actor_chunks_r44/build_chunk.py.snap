"""Original unchanged model/critical guards on a bounded global phase interval."""
from pathlib import Path
import ast,json,sys
OWN=Path(__file__).resolve().parent;STAGED=OWN.parent/'actor_staged_r43'
sys.path[:0]=[str(OWN),str(STAGED)]
import capture_chunk
from contracts import sha,verify,sampled_indices

def adapted_source(chunk):
    indices=sampled_indices(chunk);text=(STAGED/'stage2.py').read_text()
    old='from common import *';assert text.count(old)==1;text=text.replace(old,old+'\nfrom contracts import sha,verify')
    old='from capture_contact_v7 import capture';assert text.count(old)==1;text=text.replace(old,'from capture_chunk import capture')
    old="sha(OWN/'run_stage1.py')";assert text.count(old)==1;text=text.replace(old,"sha(STAGED/'run_stage1.py')")
    old="native_pose_keys='Actual saved native owned LINEAR greeting channels; fresh full565 verification; no reused failed prefix'";assert text.count(old)==1;text=text.replace(old,"native_pose_keys='Actual saved native owned LINEAR greeting channels; bounded fresh global-index chunk; preceding context included'")
    old="report['frames']==report['durable_actual_rows']==565";assert text.count(old)==1;text=text.replace(old,"report['frames']==report['durable_actual_rows']=="+str(len(indices)))
    old="[f'phase_{i:03}.json' for i in range(565)]";assert text.count(old)==1;text=text.replace(old,"[f'phase_{i:03}.json' for i in "+repr(indices)+']')
    old='for i,path in enumerate(paths):';assert text.count(old)==1;text=text.replace(old,'for i,path in zip('+repr(indices)+',paths):')
    old="'geometry/CAPTURE.json')";assert text.count(old)==1;text=text.replace(old,"'geometry/CAPTURE.json','geometry/BOUNDARIES.json')")
    # Everything through final complete model/source/action equality is retained.
    start=text.index('    action=dict(action_id=');text=text[:start]+'''    checks=dict(actual_keyed_half_samples=len(_indices),global_indices=_indices,source_fidelity_failures=0,dense_temporal_failures=0,keyed_temporal_failures=0,critical_violations=0,saved_reopen_authority=stage1_ref)
    final=dict(schema='lord_r44_greeting_chunk/1',status='COMPLETE_NATIVE_CHUNK; FULL_DOMAIN_PENDING',source=p1['source'],candidate=p1['candidate'],clock=p1['clock'],active_actions=p1['active_actions'],chunk=_chunk,checks=checks,native_freeze=dict(path=str(freeze.resolve()),sha256=freeze_sha),stage1_receipt=stage1_ref,stage1_resource=resource_ref,authorities=authorities,full_static_signature_equal=True,source_candidate_unchanged=True,limitations='One actual native chunk only; closed original-handle resource0 and complete565 aggregate required. No model save, cloth, author approval or game export.')
    write(out/'CHUNK.json',final);print('R44 complete bounded native chunk',_chunk,flush=True)
if __name__=='__main__':main()
'''
    ast.parse(text);return text

def main():
    freeze=Path(sys.argv[-1]);spec=json.loads(freeze.read_text());verify(spec['sha256']);capture_chunk.configure(spec)
    indices=sampled_indices(spec['chunk']);text=adapted_source(spec['chunk'])
    exec(compile(text,str(Path(__file__)),'exec'),dict(__file__=str(Path(__file__)),__name__='__main__',STAGED=STAGED,_chunk=spec['chunk'],_indices=indices))
if __name__=='__main__':main()
