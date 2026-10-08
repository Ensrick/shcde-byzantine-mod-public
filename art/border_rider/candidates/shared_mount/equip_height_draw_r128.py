"""Scoped high/low cape-equipped case audit and complete native render adapters."""
import sys,json,shutil,inspect
from pathlib import Path
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import bow_case_r122 as case
R=case.R

def main():
    args=sys.argv[sys.argv.index('--')+1:];mode,name=args[:2];ident=name+'_r128'
    out=R/f'art/border_rider/review/height_{name}_r128'
    out.mkdir(parents=True,exist_ok=True);(out/'_work').mkdir(exist_ok=True)
    (out/'.gitignore').write_text('_work/\n',newline='\n');(out/'.gitattributes').write_text('*.json -text\n',newline='\n')
    if mode=='case':
        receipt=R/f'art/border_rider/review/cape_height_{name}_r128/rear_loop_receipt.json'
        r=json.loads(receipt.read_text());source=Path(r['candidate']);source=source if source.is_absolute() else R/source
        assert case.sha(source)==r['candidate_sha256']
        inputs=[dict(id=ident,source=source.relative_to(R).as_posix(),sha256=r['candidate_sha256'],
            receipt=receipt.relative_to(R).as_posix(),start=r['start'],end=r['end'],samples=r['cycle_samples'],one_shot=False)]
        (out/'inputs.json').write_text(json.dumps(inputs,indent=2)+'\n',newline='\n')
        case.OUT=out;case.WORK=out/'_work';sys.argv=[sys.argv[0],'--',args[2],ident];case.main()
    elif mode=='check':
        import check_bow_case_r122 as check
        check.OUT=out/'_work/case-audit';check.OUT.mkdir(parents=True,exist_ok=True)
        receipt=out/f'{ident}_receipt.json';r=json.loads(receipt.read_text())
        assert r['id']==ident and r['samples']==90
        shutil.copyfile(receipt,check.OUT/receipt.name)
        assert [p.name for p in check.OUT.glob('*_receipt.json')]==[receipt.name]
        sys.argv=[sys.argv[0],'--',ident];check.main()
        path=check.OUT/f'{ident}_contacts.json';c=json.loads(path.read_text())
        assert c['tested_frames']==91 and c['tested_visible_targets'] and c['tested_new_parts']
        assert not c['maximum_crossing_triangle_pairs'],c['maximum_crossing_triangle_pairs']
        shutil.copyfile(path,out/path.name)
    elif mode=='render':
        import render_shoulder_draw_r127 as render
        render.OUT=out
        code=inspect.getsource(render.main).replace('shoulder_draw_r127_receipt.json',f'{ident}_receipt.json')
        ns=dict(render.__dict__);ns['VIEWS']=dict(render.VIEWS)
        # Keep full horse feet and extended spear tip within the side camera.
        ns['VIEWS']['side']=((1,0,-.06),(-.15,-.38,1.5),3.5)
        exec(compile(code,'R128_complete_equipped_render','exec'),ns);ns['main']()
    else:raise ValueError(mode)

if __name__=='__main__':main()
