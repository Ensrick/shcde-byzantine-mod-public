"""One GPU worker at a time; bounded native cache A/B with original guards."""
from pathlib import Path
import argparse,ctypes,hashlib,importlib.util,json,os,subprocess,time
H=Path(__file__).resolve().parent;R=H.parents[2];W=R/'_work/cataphract-full-variants-20261028/ram_investigation_20261029'
src=R/'art/cataphract/production/full_variants_20261028/run_production.py'
s=importlib.util.spec_from_file_location('frozen_driver',src);b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
p=argparse.ArgumentParser();p.add_argument('--attempt',required=True);p.add_argument('--probe',choices=['cache_probe','cache_probe_images'],default='cache_probe');p.add_argument('--compare-images',action='store_true');p.add_argument('--reuse-baseline');a=p.parse_args();assert a.attempt.isdigit()
assert not a.reuse_baseline or (a.reuse_baseline.isdigit() and a.compare_images)
out=W/('cache_ab_'+a.attempt);out.mkdir(exist_ok=False)
review=Path('C:/CodexArtReviews')/('byzantine-cataphract-cache-ab-20261029-'+a.attempt)
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2',DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
if a.compare_images:env['PYTHONHASHSEED']='0'
base=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(R.parent/'.storage-maintenance/Invoke-AIStorageMaintenance.ps1')]
retention=subprocess.run(base+['-Mode','Retention','-ProtectPath',str(review)],env=env,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(out/'retention_before.log').write_bytes(retention.stdout+retention.stderr);assert retention.returncode==0
storage=base+['-Mode','Check','-ProtectPath',str(review),'-RequiredGiB','0.5']
result=subprocess.run(storage,env=env,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(out/'storage.log').write_bytes(result.stdout+result.stderr);assert result.returncode==0
arms=[('baseline','cache_probe','on'),('released','cache_probe_images','on')] if a.compare_images else [(v,a.probe,v) for v in ['on','off']]
for policy,probe,persistent in arms:
    if policy=='baseline' and a.reuse_baseline:
        prior=W/('cache_ab_'+a.reuse_baseline);receipt=b.read(prior/'baseline/receipt.json');old=b.read(prior/'baseline.job.json')
        assert old['exit_code']==0 and old['python_hash_seed']=='0' and old['base_probe_sha256']==hashlib.sha256((H/'cache_probe.py').read_bytes()).hexdigest() and receipt['persistent']=='on'
        assert receipt['guard']['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged']
        for row in receipt['packets']:assert b.sha(Path(receipt['packet_directory'])/row['file'])==row['sha256']
        (out/policy).mkdir();(out/policy/'receipt.json').write_bytes((prior/'baseline/receipt.json').read_bytes());b.write(out/'baseline_reference.json',{'path':str(prior/'baseline/receipt.json'),'sha256':b.sha(prior/'baseline/receipt.json'),'all_packet_hashes_verified':True});continue
    physical,commit=b.available();assert physical>11.5*2**30 and commit>12*2**30 and not b.game_running(),'Resource/session admission'
    log=out/(policy+'.log');error=out/(policy+'.err');record=out/(policy+'.job.json')
    command=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--factory-startup','-t','2','--python-exit-code','1','--python',str(H/(probe+'.py')),'--','--persistent',persistent,'--out',str(review/policy),'--evidence',str(out/policy)]
    state={'command':command,'policy':policy,'persistent':persistent,'python_hash_seed':env.get('PYTHONHASHSEED'),'started':time.time(),'minimum_physical':physical,'minimum_commit':commit,'helper_sha256':hashlib.sha256((H/(probe+'.py')).read_bytes()).hexdigest(),'base_probe_sha256':hashlib.sha256((H/'cache_probe.py').read_bytes()).hexdigest()};start=time.monotonic();failure=None
    with log.open('wb') as stdout,error.open('wb') as stderr:
        child=subprocess.Popen(command,cwd=R,env=env,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS);state['pid']=child.pid;b.write(record,state)
        k=ctypes.windll.kernel32;handle=k.OpenProcess(0x0200|0x0400,False,child.pid)
        if handle:k.SetProcessAffinityMask(handle,ctypes.c_size_t(49152));k.CloseHandle(handle)
        try:
            while child.poll() is None:
                physical,commit=b.available();state['minimum_physical']=min(state['minimum_physical'],physical);state['minimum_commit']=min(state['minimum_commit'],commit)
                if physical<4*2**30 or commit<4*2**30 or b.game_running() or time.monotonic()-start>900:raise RuntimeError('Cache probe resource/session/time guard')
                time.sleep(1)
        except BaseException as exception:failure=repr(exception);raise
        finally:
            if child.poll() is None:child.terminate()
            state.update(finished=time.time(),exit_code=child.wait(timeout=30),failure=failure);b.write(record,state)
    assert state['exit_code']==0,('Probe failed; preserve logs',policy)
left=b.read(out/arms[0][0]/'receipt.json');right=b.read(out/arms[1][0]/'receipt.json');assert left['guard']['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'] and right['guard']['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged']
first={r['file']:r['sha256'] for r in left['packets']};second={r['file']:r['sha256'] for r in right['packets']};assert first.keys()==second.keys()
changed=[key for key in first if first[key]!=second[key]]
b.write(out/'comparison.json',{'arms':[v[0] for v in arms],'native_packets':len(first),'identical_packet_hashes':len(first)-len(changed),'different_packets':changed,'left_peak_private':max(v['private'] for v in left['stages']),'right_peak_private':max(v['private'] for v in right['stages']),'left_peak_pagefile':max(v['peak_pagefile'] for v in left['stages']),'right_peak_pagefile':max(v['peak_pagefile'] for v in right['stages']),'left_seconds':left['seconds'],'right_seconds':right['seconds'],'production_unchanged':True,'limits':'Finite diagnostic; hash differences require investigation and block treating cache policy as output-equivalent. Not full-source, shadow, game or author approval.'})
print('CACHE A/B CLOSED',len(first),'packets; differences',len(changed),'production unchanged',flush=True)
retention=subprocess.run(base+['-Mode','Retention','-ProtectPath',str(review)],env=env,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(out/'retention_after.log').write_bytes(retention.stdout+retention.stderr);assert retention.returncode==0
