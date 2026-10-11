"""Keep the existing sprite matte/table/mask when adding white artwork pages.

RGB must come from the reviewed white 3D material render. This tool does no
color guessing or recoloring. It refuses large/dense alpha differences rather
than hiding a changed model behind the old matte. No game deployment here.
"""
import argparse,copy,hashlib,json,shutil
from pathlib import Path
import numpy as np
from PIL import Image

def freeze_matte(normal,white):
    assert normal.dtype==white.dtype==np.uint8
    assert normal.shape==white.shape and normal.ndim==3 and normal.shape[2]==4
    diff=np.abs(normal[:,:,3].astype(int)-white[:,:,3].astype(int))
    changed=diff>0
    partial=((normal[:,:,3]>0)&(normal[:,:,3]<255))|((white[:,:,3]>0)&(white[:,:,3]<255))
    assert not np.any(changed&~partial),'Dense silhouette changed'
    assert int(diff.max())<=32,'Alpha change exceeds thin-edge rounding allowance'
    coverage=int(np.sum(normal[:,:,3]>0))
    assert int(changed.sum())<=max(1,int(coverage*.001)),'Too many changed edge pixels'
    result=white.copy();result[:,:,3]=normal[:,:,3]
    assert np.array_equal(result[:,:,:3],white[:,:,:3])
    assert np.array_equal(result[:,:,3],normal[:,:,3])
    return result,{'raw_alpha_exact':not bool(changed.any()),'changed_edge_pixels':int(changed.sum()),
                   'maximum_raw_alpha_delta':int(diff.max()),'paired_alpha_exact':True}

sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()

def pair(normal_dir,white_dir,out):
    normal_dir=normal_dir.resolve();white_dir=white_dir.resolve();out=out.resolve()
    assert not out.exists(),'Use a new review/package output directory'
    assert not any(x.lower() in ('bepinex','plugins','streamingassets') for x in out.parts),'No direct game write'
    n=json.loads((normal_dir/'manifest.json').read_text());w=json.loads((white_dir/'manifest.json').read_text())
    for field in ('schema','unit','file','frames','normal','alternate','spriteScale'):
        assert n.get(field)==w.get(field),('Different frame contract',field)
    for source,manifest in ((normal_dir,n),(white_dir,w)):
        assert sha(source/'frames.tsv')==manifest['framesSha256'].upper()
        for p in manifest['pages']:
            assert sha(source/p['name'])==p['sha256'].upper()
            assert sha(source/p['mask'])==p['maskSha256'].upper()
    assert (normal_dir/'frames.tsv').read_bytes()==(white_dir/'frames.tsv').read_bytes()
    assert len(n['pages'])==len(w['pages'])
    prepared=[];checks=[]
    for npg,wpg in zip(n['pages'],w['pages']):
        for field in ('name','mask','width','height'):
            assert npg[field]==wpg[field],('Page layout differs',field)
        assert (normal_dir/npg['mask']).read_bytes()==(white_dir/wpg['mask']).read_bytes(),'Mask changed'
        a=np.array(Image.open(normal_dir/npg['name']).convert('RGBA'))
        b=np.array(Image.open(white_dir/wpg['name']).convert('RGBA'))
        assert a.shape[:2]==(npg['height'],npg['width'])
        fixed,check=freeze_matte(a,b);prepared.append((npg,fixed));checks.append({'page':npg['name'],**check})
    out.mkdir(parents=True)
    manifest=copy.deepcopy(w)
    shutil.copy2(normal_dir/'frames.tsv',out/'frames.tsv')
    for index,(npg,pixels) in enumerate(prepared):
        Image.fromarray(pixels).save(out/npg['name'])
        shutil.copy2(normal_dir/npg['mask'],out/npg['mask'])
        manifest['pages'][index]['sha256']=sha(out/npg['name'])
        manifest['pages'][index]['maskSha256']=sha(out/npg['mask'])
    manifest['heraldryAppearance']={'name':'yellow_white','matteFromNormal':True,
        'normalManifestSha256':sha(normal_dir/'manifest.json'),'whiteRenderManifestSha256':sha(white_dir/'manifest.json'),
        'pairedPages':checks}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=1)+'\n')
    return checks

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--normal',type=Path,required=True)
    ap.add_argument('--white-render',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args();print(json.dumps(pair(args.normal,args.white_render,args.out),indent=2))
