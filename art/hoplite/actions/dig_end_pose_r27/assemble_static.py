"""Arrange exact native PNGs into a static source/destination comparison."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
REVIEW = REPO / 'art/hoplite/review/dig_end_pose_r27'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    REVIEW.mkdir(parents=True, exist_ok=True)
    # Native images are placed without cropping, resizing or pose retouching.
    panel = 480
    margin = 18
    header = 66
    row_label = 30
    views = [('front34', 'Three-quarter - equipped'), ('right', 'Side - shield hidden for arm review'), ('front', 'Front - equipped')]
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
        for col, folder in enumerate(['start_review', 'end_review']):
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
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
