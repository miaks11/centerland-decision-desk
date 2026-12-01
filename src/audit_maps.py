"""Independently compare the reviewed transcription with colours on the two source maps."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

import fitz
import numpy as np
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"outputs"
KEY=json.loads((ROOT/"data/map_key.json").read_text())

# Coordinates are native pixels in the 1,320 × 2,868 screenshot embedded in each PDF page.
SHEETS = {
    'land': (9, (0, 600, 1300, 1260)),
    'zone': (31, (239, 1530, 1090, 1970)),
}
LAND = {
    'Rural': (139, 139, 139), 'Forest': (111, 138, 99), 'River': (74, 134, 208),
    'City': (217, 205, 176), 'Industrial': (85, 80, 74), 'Capital': (201, 162, 39),
    'Airport': (180, 188, 203), 'Reservoir': (31, 79, 154), 'Mountain': (167, 179, 199),
    'Bridge': (217, 154, 78),
}
ZONE = {
    'Very low': (221, 228, 215), 'Low': (233, 218, 160), 'Medium': (230, 174, 109),
    'High': (215, 115, 71), 'Very high': (173, 48, 39), 'Water overlay': (74, 134, 208),
}
# Approximate country outline used only to isolate colour samples in partial squares.
OUTLINE = [(63,411),(110,299),(205,305),(275,272),(282,241),(323,227),(336,152),(385,137),
           (418,79),(480,79),(493,100),(579,53),(687,168),(812,100),(913,133),(1064,87),
           (1266,213),(1204,301),(1165,426),(1121,459),(890,362),(825,381),(774,458),
           (675,498),(652,476),(551,526),(464,535),(448,599),(271,637),(191,605),(84,523)]

def read_map(document, name):
    page_number, crop = SHEETS[name]
    page = document[page_number - 1]
    raw = document.extract_image(page.get_images(full=True)[0][0])['image']
    with Image.open(io.BytesIO(raw)) as image:
        if image.size != (1320, 2868):
            raise ValueError('Source image size does not match the registered screenshot.')
        return np.asarray(image.convert('RGB').crop(crop), dtype=np.int32)

def palette_evidence(pixels, palette, accepted):
    if len(pixels) == 0:
        return '', 0, 0
    names = list(palette)
    distance = ((pixels[:, None, :] - np.array(list(palette.values()))) ** 2).sum(axis=2)
    near = distance.min(axis=1) < 31**2
    counts = np.bincount(distance[near].argmin(axis=1), minlength=len(names))
    return (names[int(counts.argmax())] if counts.sum() else '',
            int(counts[names.index(accepted)]), int(counts.sum()))

def run(screenshot_pdf, out=OUT):
    from model import CELLS
    pdf = Path(screenshot_pdf)
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != KEY['screenshot_sha256']:
        raise ValueError('The crop coordinates apply to the original 31-page screenshot attachment. Its SHA-256 is in data/map_key.json.')
    with fitz.open(pdf) as document:
        land = read_map(document, 'land')
        threat = read_map(document, 'zone')
    mask_image = Image.new('1', (land.shape[1], land.shape[0]))
    ImageDraw.Draw(mask_image).polygon(OUTLINE, fill=1)
    mask = np.asarray(mask_image)
    rows = []
    for cell in CELLS:
        col = KEY['columns'].index(cell['column'])
        x0, y0 = 62.4 + col*37.62, 54.0 + (cell['row']-1)*36.47
        yy, xx = np.mgrid[round(y0):round(y0+36.47), round(x0):round(x0+37.62)]
        inside = mask[yy, xx]
        interior = inside & (xx>x0+2) & (xx<x0+35) & (yy>y0+2) & (yy<y0+34)
        yy, xx = (v[interior] if interior.sum() >= 8 else v[inside] for v in (yy, xx))
        ty = np.clip(np.rint(39 + (yy-54)*.658).astype(int), 0, threat.shape[0]-1)
        tx = np.clip(np.rint(39 + (xx-62.4)*.6574).astype(int), 0, threat.shape[1]-1)
        lmode, lmatch, lcount = palette_evidence(land[yy,xx], LAND, cell['land'])
        zmode, zmatch, zcount = palette_evidence(threat[ty,tx], ZONE, cell['zone'])
        rows.append(dict(cell=cell['cell'], review=cell['map_review'], land_reviewed=cell['land'],
            land_colour_mode=lmode, land_matching_samples=lmatch, land_classified_samples=lcount,
            zone_reviewed=cell['zone'], zone_colour_mode=zmode, zone_matching_samples=zmatch,
            zone_classified_samples=zcount))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with (out/'map_pixel_audit.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return dict(rows=len(rows), land_modal_agreements=sum(r['land_reviewed']==r['land_colour_mode'] for r in rows),
                zone_modal_agreements=sum(r['zone_reviewed']==r['zone_colour_mode'] for r in rows))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('screenshot_pdf', type=Path)
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    print(json.dumps(run(args.screenshot_pdf, args.out), indent=2))
