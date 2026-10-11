"""Reject incomplete/stale exported inputs before packing or promotion."""
import argparse,hashlib,json,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;REPO=H.parents[2]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--commit',required=True);a=p.parse_args();out=a.out.resolve();base=read(out/'baseline/baseline.json');inputs=read(H/'pipeline_inputs.json');commit=a.commit;contracts=[]
for file,value in inputs['files'].items():
 assert sha(REPO/file)==value['sha256'];assert subprocess.check_output(['git','-C',REPO,'rev-parse',commit+':'+file],text=True).strip()==value['git_blob']
assert subprocess.check_output(['git','-C',REPO,'show',commit+':art/sentinel/game_ready_r82/render.py']).replace(b'\r\n',b'\n')==(H/'render.py').read_bytes().replace(b'\r\n',b'\n')
assert sha(REPO/base['approved_scene']['path'])==base['approved_scene']['sha256']
recipes=read(H/'render_recipes.json');assert sha(H/'render.py')==recipes['default']['renderer_sha256']
for pattern in range(1,8):
 folder=out/f'pattern_{pattern}';raw=read(folder/'raw/dig/frames.json');finished=read(folder/'finished/dig/frames.json');item=base['patterns'][pattern-1]
 recipe=recipes['pattern_1'] if pattern==1 else recipes['default'];assert raw['renderer_sha256']==recipe['renderer_sha256'];render_commit=recipe.get('source_commit',commit);render_source=subprocess.check_output(['git','-C',REPO,'show',render_commit+':art/sentinel/game_ready_r82/render.py']);render_source=render_source.replace(b'\r\n',b'\n');render_source=render_source.replace(b'\n',b'\r\n') if recipe['line_endings']=='CRLF' else render_source;assert hashlib.sha256(render_source).hexdigest()==recipe['renderer_sha256'];assert raw.get('render_backend','GPU')==recipe['device'];assert raw.get('render_region_margin')==recipe.get('render_region_margin')
 assert raw['renderer_sha256']==recipe['renderer_sha256'] and not raw['smoke'];assert len(raw['frames'])==len(finished['frames'])==512;assert finished['render']['samples']==64;assert read(folder/'finished/dig/clipping.json')==[]
 for i,(r,f) in enumerate(zip(raw['frames'],finished['frames'])):
  assert r['facing']==f['facing']==i%8 and r['phase']==f['phase']==i//8+1
  assert int(r['slot'].split('-')[1])==29952+(pattern-1)*2048+i
  assert r['source']['sha256']==base['approved_scene']['sha256'] and r['source']['pattern_sha256']==item['candidate_sha256']
  assert abs(r['native_source_frame']-(1+384*(i//8)/63))<1e-8
  assert f['team_on_shadow_only']==0 and f['team_pixels']>0
 attachment=read(folder/'attachment_checks.json');assert attachment['samples']==1536 and attachment['maximum_pivot_error_m']<1e-5
 contracts.append({'pattern':pattern,'frames':512,'raw_manifest_sha256':sha(folder/'raw/dig/frames.json'),'finished_manifest_sha256':sha(folder/'finished/dig/frames.json'),'pattern_sha256':item['candidate_sha256']})
(out/'export_provenance.json').write_text(json.dumps({'passed':True,'source_commit':commit,'source_sha256':base['approved_scene']['sha256'],'renderer_sha256':sha(H/'render.py'),'frames':3584,'clipping':0,'native_cycle_updates':64,'source_motion_full_cycle':True,'banks':contracts},indent=2)+'\n');print('R82 EXPORT PROVENANCE PASS')
