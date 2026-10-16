from pathlib import Path
import sys,json,re
H=Path(__file__).parent;sys.path.insert(0,str(H.parent/'design_r116'));import media
key=sys.argv[1];assert re.fullmatch('[0-9a-f]{20}',key);source=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r118/jobs');data=json.loads((source/(key+'_render.json')).read_text());request=json.loads((source/(key+'.json')).read_text());root=Path('C:/CodexArtReviews/shcde-mameluke-r118');out=root/'jobs'/key;deliver=[media.still(r['path'],out/(str(r['facing'])+'.webp')) for r in data['images']];deliver.append(media.sheet([{**r,'label':str(r['degrees'])+' degrees'} for r in data['images']],out/'all.webp',4,280));result={'key':key,'source_version':request['source_version'],'selection':data['selection'],'images':[f'/media/jobs/{key}/{i}.webp' for i in range(8)],'sheet':f'/media/jobs/{key}/all.webp','deliverables':deliver,'source_receipt':str(source/(key+'_render.json')),'status':'complete'};(source/(key+'_delivery.json')).write_text(json.dumps(result,indent=2)+'\n');media.cleanup(data['images'],root,source/(key+'_cleanup.json'));print('Verified eight native views',key)
# Also protects an already-running older server worker between jobs. This normal
# Python wait happens AFTER Blender exits, so it holds no native render resources.
sys.path.insert(0,str(H));from capacity import wait_for_room
wait_for_room()
