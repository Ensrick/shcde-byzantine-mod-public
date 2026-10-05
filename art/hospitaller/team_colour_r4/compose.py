"""Native palette proofs of unified cloth, with untouched original as the last row."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TEAMS = [("Red",1),("Blue",2),("Orange",3),("Yellow",4),("Purple",5),("Black",6),("Cyan",7),("Green",8)]
BACKGROUND = (45,53,49)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return np.array(Image.open(path).convert("RGBA"))


def tint(beauty, mask, rgb):
    result = beauty.copy()
    coverage = mask[:, :, 0:1].astype(float)/255
    result[:, :, :3] = np.rint(beauty[:, :, :3]*(1+coverage*(np.array(rgb)-1))).astype(np.uint8)
    assert np.array_equal(result[:, :, 3],beauty[:, :, 3])
    assert np.array_equal(result[:, :, :3][coverage[:, :, 0]==0],beauty[:, :, :3][coverage[:, :, 0]==0])
    return result


def place(sheet, sprite, cell, crop=None, maximum=None):
    image = Image.fromarray(sprite)
    box = crop or image.getchannel("A").getbbox()
    image = image.crop(box)
    if maximum: image.thumbnail(maximum, Image.Resampling.LANCZOS)
    x,y,w,h = cell
    sheet.paste(image,(x+(w-image.width)//2,y+(h-image.height)//2),image)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("coloured",type=Path)
    p.add_argument("black",type=Path)
    p.add_argument("original",type=Path)
    p.add_argument("palette",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--installed",type=Path)
    args=p.parse_args()
    palette={c["index"]:c["rgb"] for c in json.loads(args.palette.read_text())["colours"]}
    colour_receipt=json.loads((args.coloured/"receipt.json").read_text())
    black_receipt=json.loads((args.black/"receipt.json").read_text())
    assert colour_receipt["sourceSha256"]==black_receipt["sourceSha256"]
    assert colour_receipt["frame"]==black_receipt["frame"]==241
    assert colour_receipt["materialRecipe"]["clothSpecular"]==black_receipt["materialRecipe"]["clothSpecular"]
    assert colour_receipt["poseWithinTolerance"] and black_receipt["poseWithinTolerance"]
    output_art=args.coloured.parent/"composed"
    output_art.mkdir(parents=True,exist_ok=True)
    font=ImageFont.truetype("C:/Windows/Fonts/arial.ttf",14)
    label_width=112; width,height=128,164
    sheet=Image.new("RGB",(label_width+8*width,50+9*height),BACKGROUND)
    d=ImageDraw.Draw(sheet)
    d.text((12,9),"Hospitaller: Unified Cloth / Native Team RGB / Untouched Original Below (Candidate)",font=font,fill="white")
    checks=[]; originals={}; medians=[]
    for facing in range(8):
        path=args.original/f"p000-f{facing}.png"
        record=json.loads(path.with_suffix(".json").read_text())
        assert record["source_sha256"]==colour_receipt["sourceSha256"] and record["frame"]==241
        assert sha(path)==record["sha256"]
        originals[facing]=read(path)
    for row,(label,colour) in enumerate(TEAMS+[("Original",None)]):
        y=50+row*height
        d.text((6,y+50),label,font=font,fill="white")
        if colour is None: d.line((0,y-3,sheet.width,y-3),fill=(128,139,131))
        for facing in range(8):
            original=originals[facing]
            if colour is None:
                result=original
            else:
                folder=args.black if colour==6 else args.coloured
                neutral=read(folder/f"neutral-f{facing}.png")
                mask=read(folder/f"mask-f{facing}.png")
                assert np.array_equal(original[:, :, 3],neutral[:, :, 3]),"Native silhouette changed"
                result=tint(neutral,mask,palette[colour])
                path=output_art/f"team-{colour}-f{facing}.png"
                Image.fromarray(result).save(path)
                cloth=(mask[:, :, 0]>250)&(original[:, :, 3]>250)
                if colour==6:
                    medians.append({"facing":facing,"old":float(np.median(original[:, :, :3][cloth])),
                                    "new":float(np.median(result[:, :, :3][cloth]))})
                checks.append({"team":colour,"facing":facing,"alphaExact":True,"untintedRGBExact":True,"sha256":sha(path)})
            place(sheet,result,(label_width+facing*width,y,width,height-24),Image.fromarray(original[:, :, 3]).getbbox())
            d.text((label_width+facing*width+45,y+height-18),f"F{facing}",font=font,fill=(190,199,193))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    sheet.save(args.output)

    # Close renders retain exactly the same frame, camera and lighting for each comparison.
    faces=(3,4,0)
    close=Image.new("RGB",(100+3*310,28+3*375),BACKGROUND); dc=ImageDraw.Draw(close)
    dc.text((8,5),"Unified Cloth: Red / Black / Untouched Original - Matched Cycles Views",font=font,fill="white")
    for row,(label,colour) in enumerate([("Red",1),("Black",6),("Original",None)]):
        dc.text((6,28+row*375+140),label,font=font,fill="white")
        for column,facing in enumerate(faces):
            before=read(args.coloured/f"close-before-f{facing}.png")
            if colour is None: result=before
            else:
                folder=args.black if colour==6 else args.coloured
                neutral=read(folder/f"close-neutral-f{facing}.png")
                assert np.array_equal(before[:, :, 3],neutral[:, :, 3])
                result=tint(neutral,read(folder/f"close-mask-f{facing}.png"),palette[colour])
            place(close,result,(100+column*310,28+row*375,310,350),Image.fromarray(before[:, :, 3]).getbbox(),(290,340))
            dc.text((100+column*310+110,28+row*375+351),f"Facing {facing}",font=font,fill=(190,199,193))
    close_path=args.output.with_name(args.output.stem+"_Close.png"); close.save(close_path)

    installed_check=None
    if args.installed:
        path=args.installed/"atlas.json"; atlas=json.loads(path.read_text())
        clip=next(c for c in atlas["clips"] if c["key"]=="ready")
        page=atlas["pages"][0]; image_path=args.installed/page["image"]; mask_path=args.installed/page["mask"]
        assert sha(image_path)==page["imageSha"] and sha(mask_path)==page["maskSha"]
        im=Image.open(image_path).convert("RGBA"); mk=Image.open(mask_path).convert("RGBA")
        for facing,cell in enumerate(clip["cells"][:8]):
            assert cell["page"]==0
            crop=(cell["x"],im.height-cell["y"]-cell["h"],cell["x"]+cell["w"],im.height-cell["y"])
            bounds=json.loads((args.original.parent.parent/"finished/ready"/f"p000-f{facing}.json").read_text())["bounds"]
            source=Image.open(args.original.parent.parent/"finished/ready"/f"p000-f{facing}.png").convert("RGBA")
            assert np.array_equal(np.array(im.crop(crop)),np.array(source.crop(bounds)))
            assert np.count_nonzero(np.array(mk.crop(crop))[:, :, 0])==0
        installed_check={"atlasSha256":sha(path),"firstEightReadyCellsExact":True,"originalTeamMaskRedZero":True}
    receipt={"state":"PROPOSED","nativePaletteSha256":sha(args.palette),"checks":checks,
             "blackMedians":medians,"originalBottomRow":"Untouched original raw ready renders; not a screenshot",
             "colouredClothBaseSRGB":colour_receipt["materialRecipe"]["neutralClothSRGB"],
             "blackClothBaseSRGB":black_receipt["materialRecipe"]["neutralClothSRGB"],
             "nativePaletteUnmodified":True,"nativeRGB":palette,"installedOriginalAudit":installed_check,
             "coverage":"One ready frame, eight native facings, three matched close views; no motion or live game tested",
             "installed":False,"sheetSha256":sha(args.output),"closeSha256":sha(close_path)}
    (output_art/"verification.json").write_text(json.dumps(receipt,indent=2))
    print(json.dumps({"views":len(checks),"blackMedians":medians,"installedOriginalAudit":installed_check,"output":str(args.output)},indent=2))


if __name__=="__main__": main()
