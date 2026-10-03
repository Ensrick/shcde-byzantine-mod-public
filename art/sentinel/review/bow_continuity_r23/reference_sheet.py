"""Full sampled original source audition, no retarget or modified donor."""
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]/'reference_workflow/cases/sentinel-bow-continuity-r23/reference_kaykit'
def main():
    for action in ('2H_Ranged_Shooting','1H_Ranged_Shooting'):
        files=sorted((ROOT/'labelled'/action).glob('*.png'));assert files
        sheet=Image.new('RGB',(256*7,450*((len(files)+6)//7)),(35,38,44))
        for i,path in enumerate(files):
            im=Image.open(path).convert('RGB');im.thumbnail((256,450));sheet.paste(im,((i%7)*256,(i//7)*450))
        sheet.save(ROOT/(action+'_complete_samples.jpg'))
if __name__=='__main__':main()
