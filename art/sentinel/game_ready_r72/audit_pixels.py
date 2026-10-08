"""Audit actual equipped pixels; distinguish exact masks from edge differences."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);args=ap.parse_args();root=args.root
    base=root/'pattern_1/finished/sweep';reference=read(base/'frames.json')['frames'];rows=[]
    for bank in range(1,8):
        folder=root/f'pattern_{bank}/finished/sweep';manifest=read(folder/'frames.json')
        assert len(manifest['frames'])==512
        differences=solid_loss=changed_bounds=threshold_changes=maximum=0
        for original,current in zip(reference,manifest['frames']):
            assert (original['phase'],original['facing'])==(current['phase'],current['facing'])
            colour=np.array(Image.open(folder/current['image']));mask=np.array(Image.open(folder/current['mask']))
            assert np.array_equal(colour[:,:,3],mask[:,:,3]),current['key']
            assert mask[:,:,0].any(),current['key']
            x=np.array(Image.open(base/original['image']))[:,:,3].astype(int);y=colour[:,:,3].astype(int)
            delta=abs(x-y);differences+=int(np.count_nonzero(delta));maximum=max(maximum,int(delta.max()))
            solid_loss+=int(np.count_nonzero((x==255)&(y<250)))
            threshold_changes+=int(np.count_nonzero((x>127)!=(y>127)))
            changed_bounds+=int(Image.fromarray(x.astype('uint8')).getbbox()!=Image.fromarray(y.astype('uint8')).getbbox())
            assert current['render_evaluated_pose_error']<2e-5
        assert solid_loss==0 and changed_bounds==0,(bank,solid_loss,changed_bounds)
        rows.append({'pattern':bank,'frames':512,'mask_alpha_exact':True,'bounds_changed_frames':changed_bounds,
            'solid_alpha_loss_pixels':solid_loss,'fractional_edge_alpha_differences':differences,
            'maximum_fractional_alpha_difference':maximum,'half_alpha_threshold_edge_changes':threshold_changes})
    report={'patterns':rows,'coverage':'All 3584 horizontal equipped frames; alpha/mask alignment, unchanged bounds and solid silhouette. Fractional edge differences are measured, not claimed byte-identical. Geometry/body pose checks and decoded pixel review are separate; continuous anatomy/live gameplay are not certified.'}
    (root/'pixel_audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
