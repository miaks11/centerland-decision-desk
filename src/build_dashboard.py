import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def render():
    r=json.loads((ROOT/'outputs/analysis.json').read_text());s=json.loads((ROOT/'outputs/simulation.json').read_text())
    data={k:r[k] for k in ['years','map','official','rubric','source_prob','forecast','regions','frontier','envelope']}
    data['columns']=json.loads((ROOT/'data/map_key.json').read_text())['columns'];data['mc']=s
    (ROOT/'files').mkdir(exist_ok=True)
    out=ROOT/'files/Centerland_Dashboard.html'
    out.write_text((ROOT/'src/dashboard.html').read_text().replace('__DATA__',json.dumps(data,separators=(',',':'),allow_nan=False).replace('</','<\\/')),encoding='utf-8')
    return out
if __name__=='__main__':print(render())
