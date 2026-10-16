"""Exact sampled native replay, never a baked/game bank."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).parent))
from build import source_action,structure
import belt
c=belt.c;np=c.np;H=Path(__file__).parent;O=Path(json.loads((H/'TASK.json').read_text())['output'])
def load(case):
 n=json.loads((H/(case+'_fast_native.json')).read_text());assert c.sha(n['scene'])==n['sha256'];assert c.sha(n['actions'])==n['actions_sha256'];style,mode=case.split('_');x,base=c.load(style,mode,n['scene']);assert x['protected']==n['appearance_fingerprints'];assert [structure(o) for o in x['support']]==n['support_structure'];return x,base,n
def action(x,base,aim):
 data,br,offset,src=source_action(x,base,x['mode'],aim);row=next(z for z in json.loads((H/(x['style']+'_'+x['mode']+'_fast_actions.json')).read_text()) if z['aim']==aim);assert c.sha(row['cache'])==row['sha256'];cache=c.npz(row['cache']);assert np.array_equal(data['indices'],cache['indices']);return data,br,offset,cache
def apply(x,data,br,offset,cache,i,weapon):
 check=c.apply(x,data,br,i,weapon,offset)
 for ob,role in zip(x['support'],['sling','cuffs']):ob.data.vertices.foreach_set('co',cache[role][i].astype(np.float32).ravel());ob.data.update();ob.hide_render=weapon!='lance'
 c.bpy.context.view_layer.update();return check
if __name__=='__main__':
 case,a,phase,weapon=sys.argv[sys.argv.index('--')+1:];x,base,n=load(case);data,br,offset,cache=action(x,base,int(a));check=apply(x,data,br,offset,cache,list(data['indices']).index(int(phase)),weapon);print(json.dumps({'case':case,'aim':int(a),'index':int(phase),'weapon':weapon,'pose':check,'installed':False}))
