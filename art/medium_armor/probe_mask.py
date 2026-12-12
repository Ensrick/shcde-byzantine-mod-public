from pathlib import Path
import sys,json,inspect
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT.parent/'ranger-sprite-prototype/.deps'))
import UnityPy
print('UnityPy',UnityPy.__file__)
path=json.loads((HERE/'native_inventory.json').read_text())['asset']
env=UnityPy.load(path)
for o in env.objects:
    if o.type.name=='Sprite' and o.peek_name()=='body_armourer-131':
        t=o.read_typetree();(HERE/'_native/sprite_example.json').write_text(json.dumps(t,indent=2,default=lambda x:x.hex() if isinstance(x,bytes) else str(x)))
        s=o.read();tex=s.m_RD.texture.read();print('texture',tex.m_Name,'size',tex.m_Width,tex.m_Height)
        print(inspect.getsource(type(s).image.fget))
        print('renderdata',t['m_RD']['textureRect'],t['m_RD']['settingsRaw'],'atlas',t.get('m_SpriteAtlas'))
for o in env.objects:
    if o.type.name=='Texture2D' and ('body2' in o.peek_name().lower()):
        tex=o.read();print('texture_inventory',tex.m_Name,tex.m_Width,tex.m_Height)
        if tex.m_Name.endswith('_m'):tex.image.save(HERE/'_native/body2_mask.png')
