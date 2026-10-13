"""Focused assembler/provenance refusal controls with manufactured tiny DDSs.

Only private test files are produced. No captured full page is assembled.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import struct
from types import SimpleNamespace


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def controls(r, b, codec, scratch, root):
    np, Image = b.np, b.Image
    checks = []
    def check(value, label):
        if not value:
            raise AssertionError(label)
        checks.append(label)
    def refuses(call, label):
        try:
            call()
        except (ValueError, KeyError, FileNotFoundError, TypeError):
            checks.append(label)
        else:
            raise AssertionError(label)
    header = bytearray(148)
    header[:4] = b'DDS '
    for offset, value in ((4,124),(8,0xA1007),(12,8),(16,12),(20,96),(24,1),(28,1),(76,32),(80,4),(108,0x1000)):
        struct.pack_into('<I', header, offset, value)
    header[84:88] = b'DX10'
    struct.pack_into('<IIIII', header, 128, 98, 3, 0, 1, 1)
    def payload(i):
        v = np.array([[4+i*7, 8+i*6, 16+i*5], [99-i*3, 110-i*4, 119-i*5]])
        s = np.array([[20+i*7], [241-i*8]])
        vi = np.array([(j + j//4+i) % 4 for j in range(16)])
        si = np.array([(j*3+j//3+i) % 4 for j in range(16)])
        return codec.pack(5, 0, 0, v, s, vi, si)
    old_payloads = [payload(i) for i in range(6)]
    check(len(set(old_payloads)) == 6, 'distinct valid blocks at all native offsets')
    base = bytes(header) + b''.join(old_payloads)
    # Replace bottom-left and top-right native positions in an asymmetric3x2 grid.
    rows = []
    for index, new_number in ((0, 6), (5, 7)):
        bx, by = index % 3, 1 - index//3
        value = payload(new_number)
        rows.append({'nativeByteOffset':148+index*16,'blockTopDown':{'x':bx,'y':by},
                     'payloadHex':value.hex(),'payloadSHA256':r.digest(value),
                     'oldPayloadSHA256':r.digest(old_payloads[index])})
    candidate = r.assemble(base, rows)
    check(candidate[:148] == base[:148], 'all148 header bytes preserved')
    check(candidate[164:228] == base[164:228], 'every unlisted native block preserved')
    check(candidate[148:164] == payload(6) and candidate[228:244] == payload(7), 'exact sorted native replacements')
    tiny = scratch/'manufactured.dds'
    tiny.write_bytes(candidate)
    b.dds_header(tiny)
    decoded = b.decode(tiny)
    expected = np.empty((8,12,4),dtype=np.uint8)
    final_payloads = [payload(6), *old_payloads[1:5], payload(7)]
    for index, value in enumerate(final_payloads):
        bx, by = index%3, 1-index//3
        expected[by*4:by*4+4,bx*4:bx*4+4] = codec.decode(value)[::-1]
    check(np.array_equal(decoded,expected), 'asymmetric multi-row independent native orientation')
    for i in (0,1,2,3,4,5):
        block = r.native_block(header, final_payloads[i], Image, np)
        check(np.array_equal(block,codec.decode(final_payloads[i])), 'same native byte-offset independent Pillow block '+str(i))
    refuses(lambda:r.assemble(base,rows[::-1]),'unsorted offsets refused')
    refuses(lambda:r.assemble(base,[rows[0],rows[0]]),'duplicate offsets refused')
    mutations = [('nativeByteOffset',149),('nativeByteOffset',148.0),('nativeByteOffset',True),
                 ('nativeByteOffset',244),('payloadHex','00'),('payloadSHA256','0'*64),('oldPayloadSHA256','0'*64)]
    for key, value in mutations:
        changed = copy.deepcopy(rows);changed[0][key]=value
        refuses(lambda c=changed:r.assemble(base,c),'replacement field mutation '+key+'/'+str(value))
    changed = copy.deepcopy(rows);changed[0]['blockTopDown']['y']=0
    refuses(lambda:r.assemble(base,changed),'wrong native row orientation refused')
    changed = copy.deepcopy(rows);changed[0]['payloadHex']=old_payloads[0].hex();changed[0]['payloadSHA256']=r.digest(old_payloads[0])
    refuses(lambda:r.assemble(base,changed),'redundant listed block refused')
    for offset in (4,12,24,128,148+16):
        changed = bytearray(candidate);changed[offset]^=1
        refuses(lambda c=changed:r.verify_assembly(base,bytes(c),rows),'header/unlisted mutation '+str(offset))
    refuses(lambda:r.verify_assembly(base,candidate[:-1],rows),'payload truncation refused')
    for offset, value in ((24,2),(8,0x8A1007),(112,0x200000),(132,4),(140,2),(144,4)):
        changed=bytearray(candidate);struct.pack_into('<I',changed,offset,value)
        bad=scratch/('header-'+str(offset)+'.dds');bad.write_bytes(changed)
        refuses(lambda p=bad:b.dds_header(p),'strict loader header mutation '+str(offset))
    source = np.arange(64,dtype=np.uint8).reshape(4,4,4)
    alpha = np.array([[0,255,32,128],[64,0,255,192],[255,32,0,96],[16,224,64,0]],dtype=np.uint8)
    context={'maskRGBANativeRows':source[::-1].tolist(),'pairedColourAlphaNativeRows':alpha[::-1].tolist()}
    row={'sourceNativePixelSHA256':r.digest(source[::-1].tobytes()),'pairedAlphaNativeSHA256':r.digest(alpha[::-1].tobytes())}
    r.check_source_pixels(row,context,source,alpha,np)
    checks.append('exact original mask and nonuniform paired native alpha bound')
    changed=source.copy();changed[0,0,0]^=1
    refuses(lambda:r.check_source_pixels(row,context,changed,alpha,np),'source pixel mutation refused')
    changed=alpha.copy();changed[0,0]^=1
    refuses(lambda:r.check_source_pixels(row,context,source,changed,np),'paired original alpha mutation refused')
    refuses(lambda:r.check_source_pixels(row,context,source[::-1],alpha,np),'source native row inversion refused')
    missing=dict(row);missing.pop('pairedAlphaNativeSHA256')
    refuses(lambda:r.check_source_pixels(missing,context,source,alpha,np),'missing paired alpha context refused')
    a=np.zeros((4,4,4),dtype=np.uint8); c1=a.copy();c2=a.copy()
    c1[0,0,0]=100;c2[0,1,0]=10
    weights=np.zeros((4,4),dtype=np.uint8);weights[0,0]=1;weights[0,1]=255
    check(r.score_native(a,c1,weights,np)<r.score_native(a,c2,weights,np),'nonuniform original alpha reverses unweighted objective order')
    mask=np.zeros((5,9,4),dtype=np.uint8);mask[:]=np.array([1,2,3,255],dtype=np.uint8)
    prepared, paired, pad, w, h=b.prepared_layout(mask,mask)
    check((pad,w,h)==(3,12,8) and np.array_equal(prepared[3:,:9],mask)
          and not np.any(prepared[:3]) and not np.any(prepared[:,9:]),'right/top transparent padding preserves bottom-left logical crop')
    refuses(lambda:r.output_path(root,root/'conversion/candidate/bad',[]),'canonical output refused')
    refuses(lambda:r.output_path(root,root/'baseline/bad',[]),'baseline output refused')
    refuses(lambda:r.output_path(root,scratch,[]),'existing output refused')
    refuses(lambda:r.output_path(root,root/'conversion/block-proofs/fresh', [root/'conversion/block-proofs/fresh/input']), 'output contains input refused')
    refuses(lambda:r.contained(scratch,'../outside'),'parent traversal refused')
    refuses(lambda:r.contained(scratch,str(tiny.absolute())),'absolute input refused')
    refuses(lambda:r.contained(scratch,'missing'),'missing input refused')
    malformed=scratch/'duplicate.json';malformed.write_text('{"x":1,"x":2}',encoding='utf8')
    refuses(lambda:r.read_json(malformed),'duplicate JSON keys refused')
    probe=scratch/'hash-bound.txt';probe.write_text('before',encoding='utf8');pin=r.sha(probe);probe.write_text('after',encoding='utf8')
    refuses(lambda:r.matched(probe,pin),'changed file hash refused')
    # Actual run/preflight entry point must refuse malformed/missing context before output.
    recipe={'schema':r.SCHEMA,'role':'mask','source':r.SOURCE,'namedInputs':{},'replacements':[]}
    recipe_path=scratch/'invalid-recipe.json';recipe_path.write_text(json.dumps(recipe),encoding='utf8')
    args=SimpleNamespace(root=root,recipe=recipe_path,out=root/'conversion/block-proofs/never-created',
                         source_commit='1'*40,selector_source=Path(b.__file__),quality_source=scratch/'unused',validate_only=False)
    refuses(lambda:r.run(args),'actual main rejects missing context before writes')
    check(not args.out.exists(),'actual refusal creates no output')
    for key,value in (('schema','invalid'),('role','colour'),('source','another-page')):
        altered=dict(recipe);altered[key]=value
        refuses(lambda c=altered:r.recipe_contract(c),'wrong recipe scope '+key)
    # Windows junctions exercise actual reparse ancestry without the symlink
    # privilege unavailable to this process. Other platforms use a symlink.
    link=scratch/'link'
    target=scratch/'junction-target';target.mkdir()
    if os.name=='nt':
        import _winapi
        _winapi.CreateJunction(str(target),str(link))
    else:
        os.symlink(target,link,target_is_directory=True)
    refuses(lambda:r.lexical(link),'actual lexical reparse/symlink refused before resolve')
    refuses(lambda:r.lexical(link/'manufactured.dds'),'actual reparse ancestry refused before resolve')
    check(sys.dont_write_bytecode,'bytecode disabled before decoder imports')
    return {'schema':'troop_dds_owned_repair_controls/1','passed':True,'checks':len(checks),'contracts':checks,
            'limitations':'Manufactured12x8 DDS and preflight refusal paths only; no actual captured fullpage repair proof.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selector-source',type=Path,required=True)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    r=load(Path(__file__).with_name('block_repair.py'),'controlled_repair')
    r.matched(args.selector_source,r.SELECTOR_SHA)
    paths=[r.lexical(__file__),r.lexical(r.__file__),r.lexical(args.selector_source),
           r.lexical(Path(__file__).with_name('block_codec.py'))]
    out=r.output_path(args.root,args.out,paths)
    before={str(p):r.sha(p)for p in paths}
    b=load(paths[2],'controlled_selector')
    dependencies=b.dependency_inventory()
    codec=load(paths[3],'controlled_codec')
    out.mkdir(parents=True,exist_ok=False)
    report=controls(r,b,codec,out,args.root)
    for path,value in before.items():r.matched(path,value)
    r.require(b.dependency_inventory()==dependencies,'Control dependency inventory changed')
    report.update({'bindingsBefore':before,'bindingsAfter':{p:r.sha(p)for p in before},
                   'sourceInputsBeforeAfterStable':True,'dependenciesBefore':dependencies,'dependenciesAfter':dependencies})
    (out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k]for k in('passed','checks')}))


if __name__=='__main__':
    main()
