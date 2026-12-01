"""Verify the standalone text, page count, and actual application images."""
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DRAWING_TEXT = '{http://schemas.openxmlformats.org/drawingml/2006/main}t'

def run(path):
    scene = json.loads((ROOT / 'outputs/slide_scene.json').read_text())
    visible = []
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        names = archive.namelist()
        assert len([n for n in names if re.fullmatch(r'ppt/slides/slide\d+\.xml', n)]) == len(scene) == 10
        for n in names:
            if re.fullmatch(r'ppt/notesSlides/notesSlide\d+\.xml', n):
                notes = ET.fromstring(archive.read(n))
                # PptxGenJS automatically creates a page-number field on the empty notes master.
                page_numbers = {t for field in notes.iter('{http://schemas.openxmlformats.org/drawingml/2006/main}fld')
                                if field.get('type') == 'slidenum' for t in field.iter(DRAWING_TEXT)}
                assert not any((e.text or '').strip() for e in notes.iter(DRAWING_TEXT) if e not in page_numbers)
        for index, page in enumerate(scene, 1):
            root = ET.fromstring(archive.read(f'ppt/slides/slide{index}.xml'))
            labels = [element.text or '' for element in root.iter(DRAWING_TEXT)]
            expected = [v for v in page if v['kind'] == 'text']
            assert labels == [v['text'] for v in expected], index
            assert all(v['x'] >= 0 and v['x'] + v['w'] < 937 and 0 < v['y'] < 531 for v in expected), index
            visible.append(' '.join(labels))
        first_slide = ET.fromstring(archive.read('ppt/slides/slide1.xml'))
        assert sum(e.tag.endswith('}pic') for e in first_slide.iter()) == 1
        media = {hashlib.sha256(archive.read(n)).digest() for n in names if n.startswith('ppt/media/')}
        capture = ROOT / 'assets/dashboard-public.png'
        assert hashlib.sha256(capture.read_bytes()).digest() in media
        for n in names:
            if re.fullmatch(r'ppt/slides/_rels/slide\d+\.xml.rels', n):
                assert b'TargetMode="External"' not in archive.read(n)
    required = {
        1: ('Centerland Decision Desk', 'built for this case', '337', 'Python also tests later starts',
            '$120m', '$23.63bn', '$411m', '$30.89bn', '$30.60bn', 'Entrant directed', 'ChatGPT substantially'),
        2: ('spending ceiling', '$2.23', '$0.59', '$66m', '16 spending ceilings'),
        3: ('sixth root', '65,536', '13.2–30.5%', '12.88%', '6.75 percentage point'),
        4: ('D13', '$169.10bn', 'Four plausible map readings', '$1.28bn'),
        5: ('January 2027', '$8.96bn', '$49.53bn', '$48.77bn', 'proof covers civil options'),
        6: ('$1.452bn', '$48m', 'Operations', '$90m', '$1.58'),
        7: ('13.88%', '83% voted', '$0.84bn', '83.3%'),
        8: ('$23m', '$205m', '$114m', '69.9%', '80%', 'Each branch pays the fee up front'),
        9: ('finance 18', '$41m', '$1.436bn', 'all 22 already'),
        10: ('worst 5%', '1,048,576', '69.9%', '$17.06bn', '$8.96bn', '$23m', '$41m', 'decline the oil offer'),
    }
    for page, phrases in required.items():
        for phrase in phrases:
            assert phrase.casefold() in visible[page - 1].casefold(), (page, phrase)
    return dict(status='passed', slides=len(visible), notes=0, dashboard_image_matches=1,
                editable_texts=sum(sum(v['kind']=='text' for v in page) for page in scene))

if __name__ == '__main__':
    result = run(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'files/Centerland_Presentation.pptx')
    (ROOT / 'outputs/presentation_audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print(result)
