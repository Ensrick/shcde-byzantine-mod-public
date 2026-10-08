"""Arrange exact native PNGs into a static source/destination comparison."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
REVIEW = REPO / 'art/hoplite/review/dig_end_pose_r28'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    REVIEW.mkdir(parents=True, exist_ok=True)
    # Native images are placed without cropping, resizing or pose retouching.
    panel = 480
    margin = 18
    header = 66
    row_label = 30
    views = [('right', 'Side - shield hidden for arm review'), ('front34', 'Three-quarter - equipped'), ('front', 'Front - equipped')]
    board = Image.new('RGB', (panel * 2 + margin * 3, header + len(views) * (panel + row_label + margin)), '#eeede8')
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 23)
    small = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 17)
    draw.text((margin, 18), 'Approved starting stance', font=font, fill='#222b2c')
    draw.text((margin * 2 + panel, 18), 'Proposed end pose', font=font, fill='#222b2c')
    inputs = []
    for row, (view, label) in enumerate(views):
        y = header + row * (panel + row_label + margin)
        draw.text((margin, y + 3), label, font=small, fill='#4b5353')
        for col, folder in enumerate(['start_review_c', 'end_review_c']):
            source = HERE / 'out' / folder / view / 'f00001.png'
            with Image.open(source) as im:
                if im.size != (panel, panel):
                    raise ValueError('Expected original native 480px renders')
                board.paste(im.convert('RGB'), (margin + col * (panel + margin), y + row_label))
            inputs.append({'path': source.relative_to(REPO).as_posix(), 'sha256': sha(source)})
    output = REVIEW / 'start_and_end.png'
    board.save(output)
    receipt = {
        'scope': 'Static comparison only. No animation, pose retouching or interpolation.',
        'native_inputs': inputs, 'output': output.relative_to(REPO).as_posix(), 'output_sha256': sha(output),
        'assembler_sha256': sha(Path(__file__)), 'author_approved': False,
    }
    (REVIEW / 'comparison_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8', newline='\n')
    side_board = Image.new('RGB', (panel*2+margin*3, header+panel+margin), '#eeede8')
    side_draw = ImageDraw.Draw(side_board)
    side_inputs = []
    for col, (path, label) in enumerate([
        (REPO/'art/hoplite/review/dig_end_pose_r27/end/right/f00001.png', 'Previous elbow - rejected'),
        (HERE/'out/end_review_c/right/f00001.png', 'Revised elbow - proposed'),
    ]):
        x=margin+col*(panel+margin)
        side_draw.text((x,18),label,font=font,fill='#222b2c')
        with Image.open(path) as im:
            if im.size != (panel,panel): raise ValueError('Expected native side image')
            side_board.paste(im.convert('RGB'),(x,header))
        side_inputs.append({'path':path.relative_to(REPO).as_posix(),'sha256':sha(path)})
    side_output=REVIEW/'elbow_before_after.png'
    side_board.save(side_output)
    (REVIEW/'elbow_comparison_receipt.json').write_text(json.dumps({
        'native_inputs':side_inputs,'output':side_output.relative_to(REPO).as_posix(),
        'output_sha256':sha(side_output),'assembler_sha256':sha(Path(__file__)),
        'scope':'Two static saved destinations; native pixels only, no pose retouching.',
        'author_approved':False},indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
