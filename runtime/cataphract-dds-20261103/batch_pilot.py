"""Four same-input BC7 textures: isolated singles versus one file-list process.

Only Root launches this finite GPU control. Production conversion and all codec,
padding, native mask, independent decode/frame gates and benchmarks stay intact.
"""
from copy import deepcopy
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from bank import SourceBank,read_json,require,sha

SELECTION=(('downward_lance',0),('lance_rest',0))
COMMON=('-nologo','-m','1','-f','BC7_UNORM','-dx10','-vflip','--ignore-srgb')
GPU=('--single-proc','-gpu','0','-aw','32')


def command(encoder,output,*,source=None,file_list=None):
    require((source is None)!=(file_list is None),'Exactly one single input or file-list required')
    return [str(encoder),*COMMON,'-o',str(output),*GPU,
        *([str(source)] if source is not None else ['--file-list',str(file_list)])]


def write_file_list(path,inputs):
    require(len(inputs)==4 and len({p.stem.casefold() for p in inputs})==4,'Four unique input stems required')
    lines=[]
    for source in inputs:
        text=str(source.resolve())
        require(source.is_file() and source.suffix=='.png' and not any(c in text for c in '\r\n"*?#'),
            'Existing unquoted non-wildcard native PNG input required')
        text.encode('ascii');lines.append(text)
    with path.open('xb') as stream:stream.write(('\n'.join(lines)+'\n').encode('ascii'))


def prepare(bank,core,policy,out):
    """Bounded copy of the unchanged production padding/derived-mask algorithm."""
    import numpy as np
    from PIL import Image
    core.require_policy(policy)
    out.mkdir();rows=[]
    for pair,(action,number) in enumerate(SELECTION):
        page=bank.pages[action,number]
        require(page.width%4==page.height%4==0 and page.width<=2048 and page.height<=2048,
            'Existing accepted aligned at-most2048-square pages required')
        for mask in (False,True):
            relative=page.relative(mask);source=bank.directory/relative
            digest=page.mask_sha if mask else page.colour_sha
            require(sha(source)==digest,'Original accepted PNG changed')
            name=f'p{pair}_{action}_{number}_{"mask" if mask else "colour"}.png'
            target=out/name;proof=None
            with Image.open(source) as image:
                original=image.convert('RGBA');pixels=np.asarray(original)
                require(original.size==(page.width,page.height),'Accepted dimensions changed')
                padded=Image.new('RGBA',original.size,(0,0,0,0));padded.paste(original,(0,0))
                require(core.pixel_sha(np.asarray(padded))==core.pixel_sha(pixels),'Logical pixels changed during padding')
                logical=core.pixel_sha(pixels)
                if mask:
                    derived=core.canonical_mask(np.asarray(padded))
                    proof=dict(schema='troop_dds_canonical_mask_encoding/1',policy=core.MASK_POLICY,
                        shaderProof=policy['shaderProof'],policySource=policy['policySource'],
                        originalSourceSHA256=digest,originalLogicalRGBA_SHA256=logical,
                        originalPaddedRGBA_SHA256=logical,originalLogicalRG_SHA256=core.pixel_sha(pixels[:,:,:2]),
                        derivedLogicalRGBA_SHA256=core.pixel_sha(derived),derivedLogicalRG_SHA256=core.pixel_sha(derived[:,:,:2]),
                        derivedPhysicalRGBA_SHA256=core.pixel_sha(derived),derivedBlue=0,derivedAlpha=255,
                        originalPaddingPreservesLogicalRGBA=True,paddingTop=0,paddingRight=0,
                        encoderInputPreservesAllLogicalRGBA=False,sourceArtChanged=False)
                    padded.close();padded=Image.fromarray(derived)
                padded.save(target,compress_level=1);padded.close();original.close()
            if proof is not None:proof['derivedInputPNG_SHA256']=sha(target)
            rows.append(dict(pair=pair,input=str(target),input_sha256=sha(target),source=relative,oldSHA256=digest,
                width=page.width,height=page.height,logicalWidth=page.width,logicalHeight=page.height,
                role='mask' if mask else 'colour',format='BC7_UNORM',logicalPixelSHA256=logical,
                paddingPreservesAllLogicalPixels=not mask,maskEncoding=proof))
    require(len(rows)==4,'Exact two-pair preparation required')
    return rows


class EncoderProcesses:
    """One owned child at a time; no parent/global environment or driver edits."""
    def __init__(self,core,guard):self.core,self.guard,self.records=core,guard,[]
    def run(self,argv,output):
        output.mkdir();record=dict(argv=argv,complete=False,peak={},log=str(output/'encoder.log'))
        self.records.append(record);child=None;began=time.perf_counter()
        with (output/'argv.json').open('x',encoding='utf-8') as f:json.dump(argv,f)
        try:
            with (output/'encoder.log').open('x',encoding='utf-8') as log:
                child=subprocess.Popen(argv,stdout=log,stderr=subprocess.STDOUT,
                    env=dict(os.environ,OMP_NUM_THREADS='1',OMP_THREAD_LIMIT='1'),
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0))
                record['pid']=child.pid
                while child.poll() is None:
                    self.guard()
                    for key,value in (self.core.process_memory(child) or {}).items():record['peak'][key]=max(record['peak'].get(key,0),value)
                    require(record['peak'].get('observedOsPeakCommitBytes',0)<=2**30,'Owned encoder exceeded1GiB commit')
                    require(time.perf_counter()-began<=120,'Owned encoder exceeded120seconds')
                    time.sleep(.1)
                record['exit_code']=child.returncode
                require(child.returncode==0,'Pinned texconv failed; preserve owned encoder.log')
            require((output/'encoder.log').stat().st_size<=256*1024,'Bounded encoder log exceeded256KiB')
            text=(output/'encoder.log').read_text(errors='replace')
            record['gpu_device_banners']=text.count('Using DirectCompute 5.0 on "NVIDIA GeForce RTX 3080 Ti"')
            require(record['gpu_device_banners']>0 and 'WARNING' not in text and 'Failed' not in text,
                'Exact GPU device with no encoder fallback/warning required')
            record['complete']=True
        finally:
            if child is not None and child.poll() is None:
                child.terminate()
                try:child.wait(timeout=5)
                except subprocess.TimeoutExpired:child.kill();child.wait(timeout=5)
            record['owned_child_alive_after_cleanup']=child is not None and child.poll() is None
            record['final_returncode']=child.poll() if child is not None else None
            record['seconds']=time.perf_counter()-began
            (output/'PROCESS.json').write_text(json.dumps(record,indent=2)+'\n')
        return record


class BatchPilot:
    def __init__(self,bank,core,policy,out,encoder,sample):
        self.bank,self.core,self.policy,self.out,self.encoder,self.sample=bank,core,policy,out,encoder,sample
        self.events=[];self.runner=EncoderProcesses(core,self.guard);self.result=dict(complete=False,errors=[],stages=self.events,
            selection=[list(p) for p in SELECTION],texture_pages=4,production_converter_changed=False,
            quality_settings_changed=False,full_bank=False,installed=False)
    def guard(self):
        value=self.sample()
        require(all(value[k]>=4*2**30 for k in ('available_physical_bytes','caller_available_commit_bytes','system_available_commit_bytes')),
            'FourGiB physical/commit reserve reached')
        return value
    def stage(self,name,**fields):
        self.events.append(dict(stage=name,seconds=time.perf_counter()-self.began,memory=self.guard(),**fields))
        self.publish()
    def publish(self):
        value=dict(self.result,encoder_processes=self.runner.records)
        raw=json.dumps(value,indent=2,allow_nan=False).encode('utf-8')
        require(len(raw)<=4*2**20,'Bounded batch proof exceeded4MiB')
        temporary=self.out/'RESULT.pending';temporary.write_bytes(raw+b'\n');temporary.replace(self.out/'RESULT.json')
    def validate(self,rows,cohort):
        records=[];started=time.perf_counter()
        for row in rows:
            source=self.bank.directory/row['source'];candidate=Path(row['dds_path']);before=sha(candidate)
            info=self.core.dds_info(candidate)
            require((info['width'],info['height'],info['format'],info['mipLevels'])==
                (row['width'],row['height'],'BC7_UNORM',1),'DDS header/dimensions differ')
            record=dict(deepcopy(row),target=candidate.relative_to(self.out).as_posix(),dds=info,newSHA256=before,
                payloadBytes=info['payloadBytes'],quality=self.core.validate_page(source,candidate,row['role']),
                benchmark=self.core.benchmark(source,candidate)) # Same forced observational repeats, in BOTH cohorts.
            if record['maskEncoding'] is not None:
                record['maskEncoding']['ddsHeaderPayloadUnmodified']=True
                self.core.require_encoding(record,self.policy)
            require(sha(candidate)==before,'Page validation changed DDS bytes');records.append(record)
        self.stage(cohort+'_page_validation',elapsed=time.perf_counter()-started)
        all_reports=[];started=time.perf_counter()
        for pair,(action,number) in enumerate(SELECTION):
            colour,mask=[r for r in records if r['pair']==pair]
            sizes={p.number:(p.width,p.height) for p in self.bank.pages.values() if p.action==action}
            entries=[r for r in self.core.validate_frames(self.bank.directory/action/'frames.tsv',sizes) if r['page']==number]
            reports=self.core.gated_page(self.bank.directory,self.out,colour,mask,entries,self.out,self.encoder,'gpu',32)
            require(reports and all(r['passed'] for r in reports),'Unchanged all-frame gates failed')
            proof=self.out/(cohort+'_'+action+'_frames.json');proof.write_text(json.dumps(reports,allow_nan=False))
            all_reports.append(dict(action=action,page=number,frames=len(reports),proof=proof.name,sha256=sha(proof)))
        self.stage(cohort+'_all_frame_gates',elapsed=time.perf_counter()-started)
        return dict(records=records,all_frame_gates=all_reports)
    def run(self):
        self.began=time.perf_counter();self.stage('before_prepare')
        rows=prepare(self.bank,self.core,self.policy,self.out/'prepared');self.stage('after_prepare')
        singles=[];began=time.perf_counter()
        for index,row in enumerate(rows):
            output=self.out/('single_'+str(index));source=Path(row['input'])
            process=self.runner.run(command(self.encoder,output,source=source),output)
            require(process['gpu_device_banners']==1,'Each isolated single must initialize one GPU device')
            require({p.name for p in output.glob('*.dds')}=={source.stem+'.dds'},'Single output inventory differs')
            singles.append(dict(row,dds_path=str(output/(source.stem+'.dds'))))
        self.stage('after_single_encoding',elapsed=time.perf_counter()-began)
        listing=self.out/'inputs.txt';write_file_list(listing,[Path(r['input']) for r in rows])
        output=self.out/'batch';began=time.perf_counter()
        process=self.runner.run(command(self.encoder,output,file_list=listing),output)
        require(process['gpu_device_banners']==1,'Batch must initialize one retained GPU device')
        require({p.name for p in output.glob('*.dds')}=={Path(r['input']).stem+'.dds' for r in rows},'Batch output inventory differs')
        self.stage('after_batch_encoding',elapsed=time.perf_counter()-began)
        batch=[dict(r,dds_path=str(output/(Path(r['input']).stem+'.dds'))) for r in rows]
        for a,b in zip(singles,batch):
            left,right=Path(a['dds_path']),Path(b['dds_path'])
            require(left.is_file() and right.is_file() and 148<left.stat().st_size==right.stat().st_size<=2048*2048+148,
                'Bounded exact-size4MiB BC7 texture outputs required')
            require(left.is_file() and right.is_file() and left.read_bytes()==right.read_bytes(),
                'Complete DDS bytes differ; no payload-only/header normalization allowance')
        self.result['all_four_dds_bytes_exact']=True
        self.result['single']=self.validate(singles,'single');self.result['batch']=self.validate(batch,'batch')
        for cohort in ('single','batch'):
            for record in self.result[cohort]['records']:
                path=self.out/record['target']
                require(sha(path)==record['newSHA256'] and self.core.dds_info(path)==record['dds'],
                    'Final frame validation changed DDS bytes/header')
        for row in rows:require(sha(Path(row['input']))==row['input_sha256'],'Shared prepared input changed')
        self.result.update(complete=True,total_seconds=time.perf_counter()-self.began,
            scope='Two accepted whole-appearance pairs only; encoder loop/device lifetime differs, not quality settings. Fixed singles-then-batch order is not A/B/A cache-independent throughput evidence. No raw HDR/depth component or whole-export claim.')
        self.stage('complete');return self.result


def main():
    parser=argparse.ArgumentParser()
    for name in ('out','start-token','encoder'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--source-ref',required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    import convert
    fast=HERE.parent/'cataphract-fast-export-20261102';sys.path.insert(0,str(fast))
    from hybrid_batch_probe import pin_sources,current_memory_sampler
    from assembly_probe import await_budget
    paths=[Path(__file__),HERE/'test_batch_pilot.py',HERE/'bank.py',fast/'assembly_probe.py',fast/'material_probe.py',
        fast/'hybrid_batch_probe.py',HERE.parent/'cataphract-export-speed-20261029/system_probe.py',
        HERE.parent/'cataphract-low-memory-pilot-20261029/supervise.py']
    pins=convert.source_pins(args.source_ref);pins.update(pin_sources(args.source_ref,paths=paths))
    budget=await_budget(args.start_token);require(type(budget) is int and 0<budget<=3*2**30,'Pilot requires<=3GiB hard Job')
    sample,startup=current_memory_sampler();require(sample()['job_limit_bytes']==budget,'Actual hard Job differs')
    out=convert.output_path(args.out);convert.free_space(out);out.mkdir(parents=True)
    bank=pilot=None;before=shader=None
    result=dict(schema='cat-four-texture-batch-control/1',source_ref=args.source_ref,complete=False,errors=[],
        source_before=pins,hard_job_bytes=budget,memory_startup=startup)
    try:
        bank=SourceBank(ROOT,read_json(HERE/'baseline.json'));before=bank.verify();shader=convert.shader_bookend(bank)
        core,policy=convert.load_core(bank);encoder=args.encoder.resolve()
        require(sha(encoder)==read_json(bank.pinned(bank.baseline['core']['encoder-pin.json']))['sha256'],'Pinned encoder differs')
        pilot=BatchPilot(bank,core,policy,out,encoder,sample);result=pilot.result
        result.update(source_ref=args.source_ref,source_before=pins,source_bank_before=before,
            native_shader_before=shader,encoder_sha256=sha(encoder),hard_job_bytes=budget,memory_startup=startup)
        pilot.run()
    except BaseException as error:
        result['complete']=False;result['errors'].append(dict(error=repr(error),traceback=traceback.format_exc()[-12000:]))
    finally:
        try:
            if bank is not None:
                require(before is not None and shader is not None,'Initial source/shader qualification did not complete')
                require(bank.verify()==before and convert.shader_bookend(bank)==shader,'Original source/shader bookend changed')
            current=convert.source_pins(args.source_ref);current.update(pin_sources(args.source_ref,paths=paths))
            require(current==pins,'Executed source bookend changed');result['source_bookends_exact']=True
            if pilot is not None:require(sha(args.encoder.resolve())==result['encoder_sha256'],'Encoder changed')
        except BaseException as error:result['complete']=False;result['errors'].append('bookend: '+repr(error))
        if pilot is not None:pilot.publish()
        else:(out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
    require(result['complete'],'Finite batch control incomplete; inspect preserved evidence')


if __name__=='__main__':main()
