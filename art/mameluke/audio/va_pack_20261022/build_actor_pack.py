"""Build the bilingual actor pack from one logical-Unicode source."""
from pathlib import Path
import hashlib
import json
import sys
from xml.sax.saxutils import escape

H = Path(__file__).resolve().parent
REPO = H.parents[3]
sys.path.insert(0, str(REPO / '.tools/arabic-documents'))
import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit

DATA = json.loads((H / 'script.json').read_text(encoding='utf-8'))
OUT = H / 'deliverables'
OUT.mkdir(exist_ok=True)
PDF = OUT / 'Mameluk_Rider_VA_Script_EN_AR.pdf'
TXT = OUT / 'Mameluk_Rider_VA_Script_EN_AR.txt'
for name, file in [('AR', 'arial.ttf'), ('ARB', 'arialbd.ttf'), ('ARI', 'ariali.ttf')]:
    pdfmetrics.registerFont(TTFont(name, 'C:/Windows/Fonts/' + file))

W, HEIGHT = A4
LEFT, RIGHT = 45, W - 45
WIDTH = RIGHT - LEFT
INK, MUTED, RULE = HexColor('#111111'), HexColor('#505050'), HexColor('#D9D9D9')
C = canvas.Canvas(str(PDF), pagesize=A4, pageCompression=1)
C.setTitle(DATA['title'] + ' English and Arabic')
C.setAuthor('Community mod recording script')
C.setSubject('Twenty short Arabic voice cues for a generic medieval heavy cavalry unit')


def visual(text):
    return get_display(arabic_reshaper.reshape(text))


def en(text, y, size=10.5, font='AR', width=WIDTH, x=LEFT, leading=None):
    C.setFillColor(INK)
    C.setFont(font, size)
    leading = leading or size * 1.37
    for line in simpleSplit(text, font, size, width):
        C.drawString(x, y, line)
        y -= leading
    return y


def ar(text, y, size=14, width=WIDTH, right=RIGHT, leading=None):
    words = text.split()
    lines, current = [], ''
    for word in words:
        trial = (current + ' ' + word).strip()
        if current and pdfmetrics.stringWidth(visual(trial), 'AR', size) > width:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    C.setFillColor(INK)
    C.setFont('AR', size)
    for line in lines:
        logical = ('\ufeff' + line).encode('utf-16-be').hex().upper()
        C._code.append('/Span << /ActualText <' + logical + '> >> BDC')
        C.drawRightString(right, y, visual(line))
        C._code.append('EMC')
        y -= leading or size * 1.6
    return y


def heading(text, y):
    return en(text, y, 12.5, 'ARB') - 5


def footer(page):
    C.setFont('AR', 8)
    C.setFillColor(MUTED)
    C.drawString(LEFT, 30, 'Mameluk Rider | VA draft 1 | 22 October 2026')
    C.drawRightString(RIGHT, 30, f'{page} / 3')


def page_title(title, sub):
    en(title, HEIGHT - 54, 22, 'ARB')
    en(sub, HEIGHT - 77, 10, width=WIDTH)


page_title('Mameluk Rider Voice Script', '20 cues | Arabic dialogue | English reference')
y = ar('نص الأداء الصوتي للفارس المملوكي', HEIGHT - 111, 19) - 12
y = en('For a community modification of Stronghold Crusader Definitive Edition.', y, 10) - 12
y = heading('Character brief', y)
y = en(DATA['brief_en'], y) - 7
y = ar(DATA['brief_ar'], y, 12.8) - 12
y = heading('Voice and performance', y)
y = en(DATA['performance_en'], y) - 7
y = ar(DATA['performance_ar'], y, 12.8) - 12
y = heading('Recording and delivery', y)
recording = [
    'Record only the Arabic dialogue. English meanings, filenames and performance notes are not spoken.',
    'Supply clean, dry mono WAV, ideally 48 kHz / 24 bit. Leave mastering, effects and game conversion to us.',
    'Leave about 0.25 to 0.5 seconds of clean space at each end. Keep starts and word endings intact.',
    'If practical, give two takes per cue: a primary performance and a small natural variation. Example: MamelukRider_S1_take01.wav.',
    'For an initial voice check, S1, M1 and ATKM1 cover readiness, movement and battle delivery.',
    'Native wording suggestions are welcome as marked alternatives. Please preserve the cue IDs and intended meanings.'
]
for item in recording:
    y = en('- ' + item, y, 9.7) - 3
assert y > 45, ('Brief overflows page', y)
footer(1)
C.showPage()


def table_page(page, title, subtitle, rows):
    page_title(title, subtitle)
    top = HEIGHT - 110
    x0, x1, x2, x3 = LEFT, LEFT + 145, LEFT + 350, RIGHT
    header_h, row_h = 27, 53
    C.setFillColor(HexColor('#ECEFF1'))
    C.rect(x0, top - header_h, WIDTH, header_h, stroke=0, fill=1)
    for text, x in [('Clip and event', x0 + 9), ('English meaning and direction', x1 + 9)]:
        en(text, top - 17, 9.2, 'ARB', x=x)
    ar('النص العربي', top - 19, 12, width=x3 - x2 - 18, right=x3 - 9)
    ytop = top - header_h
    for i, row in enumerate(rows):
        if i % 2 == 1:
            C.setFillColor(HexColor('#F7F8F9'))
            C.rect(x0, ytop - row_h, WIDTH, row_h, stroke=0, fill=1)
        filename = 'MamelukRider_' + row['id'] + '.wav'
        en(filename, ytop - 16, 8.4, 'ARB', x=x0 + 8, width=129)
        en(row['event'], ytop - 35, 8.3, x=x0 + 8, width=129)
        ymeaning = en(row['english'], ytop - 16, 10.3, 'ARB', x=x1 + 8, width=189, leading=12)
        C.setFillColor(MUTED)
        note_lines = simpleSplit(row['direction'], 'AR', 9.2, 189)
        assert len(note_lines) <= 2, (row['id'], note_lines)
        C.setFont('AR', 9.2)
        for j, line in enumerate(note_lines):
            C.drawString(x1 + 8, ymeaning - 4 - j * 11, line)
        v = visual(row['arabic'])
        assert pdfmetrics.stringWidth(v, 'AR', 17) <= x3 - x2 - 20
        ar(row['arabic'], ytop - 32, 17, width=x3 - x2 - 20, right=x3 - 10)
        ytop -= row_h
    C.setStrokeColor(RULE)
    C.setLineWidth(.5)
    for x in [x0, x1, x2, x3]:
        C.line(x, top, x, ytop)
    for y in [top, top - header_h] + [top - header_h - row_h * n for n in range(1, len(rows) + 1)]:
        C.line(x0, y, x3, y)
    assert ytop >= 65
    en('Arabic dialogue only. Keep each cue short; vary delivery without adding words.', ytop - 21, 8.7)
    footer(page)
    C.showPage()


table_page(2, 'Selection and movement', 'Readiness replies, ordinary orders, an inaccessible route and a long journey.', DATA['lines'][:11])
table_page(3, 'Attack and other commands', 'Attack lines answer orders. Recruitment, dismissal and work refusal have separate moods.', DATA['lines'][11:])
C.save()

text = [DATA['title'], DATA['revision'] + ' | ' + DATA['date'],
        '20 cues. Record Arabic only. English gives the intended meaning.', '',
        'CHARACTER BRIEF', DATA['brief_en'], '', DATA['brief_ar'], '',
        'PERFORMANCE', DATA['performance_en'], '', DATA['performance_ar'], '',
        'RECORDING', *recording, '', 'SCRIPT', '']
for row in DATA['lines']:
    text += ['MamelukRider_' + row['id'] + '.wav',
             'Event: ' + row['event'], 'Direction (not spoken): ' + row['direction'],
             'English: ' + row['english'], 'Arabic: ' + row['arabic'], '']
TXT.write_text('\n'.join(text), encoding='utf-8-sig')

# Exact existing native coverage; no invented voice commands.
inventory = Path('C:/Users/danjo/source/repos/ranger-sprite-prototype/output/voice-carrier-audit/native_inventory.json')
native = json.loads(inventory.read_text(encoding='utf-8'))
rows = native['carriers']['Horse Archer']['rows']
table_targets = {row['nativeFile'].lower() for row in rows if row.get('nativeFile')}
expected = {row['file'].lower() for row in native['carriers']['Horse Archer']['installedFiles']}
actual = {row['native_file'].lower() for row in DATA['lines'] if row['native_file']}
assert actual == expected and len(actual) == 19 and len(DATA['lines']) == 20
assert expected <= table_targets and table_targets - expected == {'null.wav'}
assert len({r['id'] for r in DATA['lines']}) == 20
assert all(1 <= len(r['arabic'].split()) <= 3 for r in DATA['lines'])
assert sum(r['native_file'] is None for r in DATA['lines']) == 1
(H / 'BUILD_RECEIPT.json').write_text(json.dumps({
    'script_sha256': hashlib.sha256((H / 'script.json').read_bytes()).hexdigest(),
    'cue_count':20, 'native_slots':19, 'custom_recruitment':1,
    'native_inventory':str(inventory), 'native_slot_set_matches':True,
    'max_arabic_words_per_cue':max(len(r['arabic'].split()) for r in DATA['lines']),
    'files':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [PDF, TXT]],
    'actor_or_author_recording_approval':'pending', 'audio_or_game_changes':False
}, indent=2) + '\n')
print('Actor pack created:20 cues, exact19 native slots plus recruitment')
