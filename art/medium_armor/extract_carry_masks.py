"""Use UnityPy's exact sprite mesh/crop path with the native mask texture.

Only an in-memory decoded texture cache entry is substituted; no serialized
objects or game files are saved. Exported native masks stay git-ignored.
"""
from pathlib import Path
import sys,json,hashlib,re
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT.parent/'ranger-sprite-prototype/.deps'))
import UnityPy
from UnityPy.export import SpriteHelper,Texture2DConverter
meta=json.loads((HERE/'native_inventory.json').read_text())
env=UnityPy.load(meta['asset']);textures={}
for o in env.objects:
    if o.type.name=='Texture2D' and o.peek_name() in ('body2Sprites','body2Sprites_m'):textures[o.peek_name()]=o
mask=Texture2DConverter.get_image_from_texture2d(textures['body2Sprites_m'].read(),False)
out=HERE/'_native/carry_masks';out.mkdir(exist_ok=True)
entries=[];manifest=json.loads((HERE/'_native/manifest.json').read_text())
originals={r['name']:r for r in manifest['sprites']}
for o in env.objects:
    if o.type.name!='Sprite':continue
    name=o.peek_name();match=re.fullmatch(r'body_armourer-(\d+)(x?)',name)
    if not match or not 128<=int(match[1])<256:continue
    s=o.read();assert not s.m_SpriteAtlas and not s.m_AtlasTags
    assert s.m_RD.texture.path_id==textures['body2Sprites'].path_id
    assert not s.m_RD.alphaTexture
    cache=s.assets_file._cache;key=s.m_RD.texture.path_id;previous=cache.get(key)
    try:
        cache[key]=mask
        im=SpriteHelper.get_image_from_sprite(s).convert('RGBA')
    finally:
        if previous is None:cache.pop(key,None)
        else:cache[key]=previous
    assert list(im.size)==originals[name]['size']
    path=out/(name+'_m.png');im.save(path)
    entries.append({'name':name,'size':list(im.size),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
assert len(entries)==256,len(entries)
(out/'manifest.json').write_text(json.dumps({'source_atlas':'body2Sprites_m','asset_sha256':meta['asset_sha256'],
 'method':'Identical UnityPy SpriteHelper mesh, crop and flip path; in-memory cache only','count':len(entries),'frames':entries},indent=2))
print('Exported and size-verified 256 native finished-armor carry masks.')
