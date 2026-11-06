"""Explicit CPU1 producer/GPU2 consumer interpretation of one effective RNA field.

Blender4.4 rna_RenderSettings_threads_get calls BKE_render_num_threads: a
positive CLI override wins saved RenderData.threads. No native RNA is written.
Original sealed archive fields/file remain producer witnesses, never rebased.
"""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import sys
import time


def need(value,message):
    if not value:raise RuntimeError(message)


def runtime_identity():
    argv=list(sys.argv)
    need('--' in argv,'Explicit supervised worker argument boundary required')
    head=argv[:argv.index('--')]
    positions=[i for i,v in enumerate(head) if v in ('-t','--threads')]
    need(len(positions)==1 and positions[0]+1<len(head) and head[positions[0]+1]=='2',
        'Exactly one explicit supervised CLI2 thread override required')
    need(not any(v.startswith('-t') and v!='-t' or v.startswith('--threads=') for v in head),
        'Unqualified alternate thread argument refused')
    return dict(pid=os.getpid(),parent_pid=os.getppid(),native_arguments=head)


def observe_start(path,*,max_job_bytes=None):
    if max_job_bytes is not None and (type(max_job_bytes) is not int or not 0 < max_job_bytes <= 6*2**30):
        raise ValueError('Explicit read-only sampler scope must be integer bytes within6GiB')
    # Only the explicit factory calls native read-only counters, after START.
    from hybrid_batch_probe import current_memory_sampler
    from material_probe import validate_start
    path=Path(path).resolve()
    need(path.is_file() and 0<path.stat().st_size<=4096,'Bounded existing supervisor START required')
    raw=path.read_bytes();token=json.loads(raw)
    identity=runtime_identity()
    sample,startup=(current_memory_sampler() if max_job_bytes is None
                    else current_memory_sampler(max_job_bytes=max_job_bytes))
    budget=validate_start(token,identity['pid'],identity['parent_pid'],startup['currentJob'],time.time())
    need(token.get('blenderThreads')==2 and type(token.get('blenderThreads')) is int,
        'START must explicitly declare two Blender threads')
    need(sample()['job_limit_bytes']==budget,'Actual Job differs from role START')
    return dict(identity=identity,job_limit_bytes=budget,token_sha256=hashlib.sha256(raw).hexdigest(),
        token_path=str(path),token_threads=2),sample


@dataclass(frozen=True,init=False)
class Cpu1ToGpu2Role:
    _proof_json: str
    _sample: object

    def __init__(self):
        raise TypeError('Use the supervised from_start_token factory')

    @classmethod
    def from_start_token(cls,path,*,max_job_bytes=None):
        if max_job_bytes is not None and (type(max_job_bytes) is not int or not 0 < max_job_bytes <= 6*2**30):
            raise ValueError('Explicit read-only sampler scope must be integer bytes within6GiB')
        proof,sample=(observe_start(path) if max_job_bytes is None
                      else observe_start(path,max_job_bytes=max_job_bytes))
        role=object.__new__(cls)
        object.__setattr__(role,'_proof_json',json.dumps(proof,sort_keys=True,separators=(',',':')))
        object.__setattr__(role,'_sample',sample)
        role.check_runtime()
        return role

    def check_runtime(self):
        proof=json.loads(self._proof_json)
        need(runtime_identity()==proof['identity'],'Qualified thread role moved to a different process/launch')
        need(self._sample()['job_limit_bytes']==proof['job_limit_bytes'],'Thread-role hard Job changed')
        path=Path(proof['token_path'])
        need(path.is_file() and path.stat().st_size<=4096
            and hashlib.sha256(path.read_bytes()).hexdigest()==proof['token_sha256'],
            'Thread-role START bytes changed')
        return proof

    def project(self,fields):
        self.check_runtime()
        source=fields['policy']['render']
        need(type(source['threads']) is int and source['threads']==1 and source['threads_mode']=='FIXED',
            'Explicit recorded CPU1/FIXED source policy required')
        projected=json.loads(json.dumps(fields,allow_nan=False))
        projected['policy']['render']['threads']=2
        return projected

    def receipt(self,actual_fields):
        render=actual_fields['policy']['render']
        need(type(render['threads']) is int and render['threads']==2 and render['threads_mode']=='FIXED',
            'Actual consumer policy must remain GPU2/FIXED')
        return dict(schema='cat-catalogue-thread-role/1',recorded_source_threads=1,actual_source_threads=2,
            projected_field='policy.render.threads',native_RNA_writes=0,
            original_manifest_rebased=False,launch=self.check_runtime())
