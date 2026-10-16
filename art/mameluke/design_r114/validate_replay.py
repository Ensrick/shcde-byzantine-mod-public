"""Actual saved-bank replay plus missing-path/hash-refusal checks."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
records=[]
for style in ['scale','lamellar']:
    for mode in ['stationary','riding']:
        case=style+'_'+mode;record=json.loads((H/(case+'_native.json')).read_text());path=native_file(record);assert sha(path)==record['sha256'];fake=dict(record,scene='Z:/R114_missing_native/'+path.name);assert native_file(fake)==path;x,base=load(style,mode,path);p=json.loads(bpy.context.scene['Mameluke_R112_Setup']);authority=record['source']['current_source'];embedded=p['cache'];embedded_hash=embedded.get('cache_sha256',embedded.get('sha256'));assert embedded_hash==authority['cache_sha256'],('Embedded cache differs from selected authority',case,embedded,authority)
        aim=7;data,br,source=action(base,mode,aim);probe=dict(source['motion'],cache='Z:/R114_missing_motion/'+Path(source['motion']['cache']).name);fallback=cache(probe,'motion');assert np.array_equal(fallback['basis'],data['basis']);bad=dict(source['motion'],sha256='0'*64)
        try:cache(bad,'motion')
        except AssertionError:refused=True
        else:refused=False
        assert refused;fit=next(r for r in json.loads((H/(case+'_fit.json')).read_text()) if r['aim']==aim);offset=np.array(fit['offset_world_m']);checks=[]
        for phase in [0,55,72,119,120]:
            i=list(data['indices']).index(phase)
            for weapon in ['lance','saber']:
                check=apply(x,data,br,i,weapon,offset);assert x['new_lance'].hide_render==(weapon=='saber') and all(o.hide_render==(weapon=='saber') for o in x['support']) and x['old_lance'].hide_render;checks.append({'index':phase,'loadout':weapon,'checks':check})
        records.append({'case':case,'native_sha256':record['sha256'],'selected_base_cache_sha256':authority['cache_sha256'],'embedded_base_cache_matches_selected':True,'missing_native_and_motion_path_fallback':True,'wrong_cache_hash_refused':True,'replayed_samples':checks});(H/'native_replay_validation.json').write_text(json.dumps(records,indent=2)+'\n')
print('## four actual banks replayed; archive-path fallbacks and wrong-hash refusal pass',flush=True)
