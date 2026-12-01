"""Audit overlaid land use with source-colour patches inside coordinate-registered cells."""
import csv, hashlib, io, json, sys
from pathlib import Path
import fitz
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import maximum_filter,minimum_filter
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'data'
from audit_maps import OUTLINE,read_map
def review(pdf):
    key=json.loads((DATA/'map_key.json').read_text())
    if hashlib.sha256(Path(pdf).read_bytes()).hexdigest()!=key['screenshot_sha256']:raise ValueError('Unrecognised screenshot registration')
    with fitz.open(pdf) as doc:im=read_map(doc,'land')
    margin=Image.new('1',(im.shape[1],im.shape[0]));ImageDraw.Draw(margin).polygon(OUTLINE,fill=1)
    inside=np.asarray(margin);neargray=(np.abs(im-np.array([139,139,139])).max(axis=2)<=7)&inside
    core=minimum_filter(neargray.astype('uint8'),size=5,mode='constant')>0
    with (DATA/'v1_regions.csv').open() as f:old=list(csv.DictReader(f))
    result=[]
    for a in old:
        j=key['columns'].index(a['column']);i=int(a['row'])-1
        x,y=62.4+37.62*j,54+36.47*i
        block=core[round(y+3):round(y+33),round(x+3):round(x+35)]
        count=int(block.sum());promote=a['land']=='Mountain' and count>=12
        result.append(dict(cell=a['cell'],previous_land=a['land'],reviewed_land='Rural' if promote else a['land'],
            rural_patch_centres=count,contour_overlap=int(a['land']=='Mountain'),
            valuation_rationale='rural fill plus contour; higher value' if promote else ('contour; no qualifying grey patch' if a['land']=='Mountain' else 'original visible category'),
            border_flag=a['map_review']))
    with (DATA/'map_review.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=result[0]);w.writeheader();w.writerows(result)
    return result
if __name__=='__main__': print(sum(r['previous_land']!=r['reviewed_land'] for r in review(sys.argv[1])))
