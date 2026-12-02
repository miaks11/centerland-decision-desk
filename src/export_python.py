"""Produce a human-readable one-file version of the exact annual civil case model."""
import json,csv,io
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def build():
    source=(ROOT/'src/model.py').read_text()
    funcs=source[source.index('@dataclass'):]
    rubric=json.loads((ROOT/'data/rubric.json').read_text());rows=list(csv.DictReader((ROOT/'data/stakeholders.csv').open()))
    official=json.loads((ROOT/'data/assumptions.json').read_text())['official'];regions=(ROOT/'data/regions.csv').read_text()
    planner_regions=(ROOT/'data/planner_regions.csv').read_text()
    header='''"""Centerland Economics World Cup Finals: exact civil investment and elicited conflict forecast.
Run: python Centerland_Model.py
Examples: python Centerland_Model.py --pool log
          python Centerland_Model.py --scale 0.5
          python Centerland_Model.py --criterion regret
Dependencies: Python 3.12, numpy, scipy. This file has its own data and runs independently.
The complete archive also contains the simulations, map verification, dashboard and tests.
All monetary calculations use billions of US dollars, unless a variable ends in _m.
"""
import argparse, csv, io, json
from dataclasses import dataclass
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.special import expit,logit
YEARS=[2027,2028,2029,2030,2031]
T=len(YEARS)
'''
    backend="""
# Six equal-weight case-evidence dimensions. Higher grades imply stronger credibility.
reliability=np.exp(np.mean(np.log1p(GRADES),axis=1))
WEIGHTS=reliability/reliability.sum()
CENTRAL=WEIGHTS@P
map_parser=argparse.ArgumentParser(add_help=False)
map_parser.add_argument('--map', choices=['planner','printed'], default='planner')
map_basis=map_parser.parse_known_args()[0].map
CELLS=list(csv.DictReader(io.StringIO(PLANNER_CSV if map_basis=='planner' else REGIONAL_CSV)))
for c in CELLS:
    c['row']=int(c['row']);c['value_m']=float(c['value_m']);c['conditional_loss_m']=float(c['conditional_loss_m'])
LOOK={r['cell']:r for r in CELLS}
columns=[chr(i) for i in range(65,91)]+['A'+chr(i) for i in range(65,71)]
ORDERED=sorted(CELLS,key=lambda c:(-c['conditional_loss_m'],c['row'],columns.index(c['column'])))
B=sum(c['conditional_loss_m'] for c in CELLS)/1000
V=sum(c['value_m'] for c in CELLS)/1000
"""
    cli="""
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--map',choices=['planner','printed'],default='planner',help='EWC planner or independent printed-map transcription.')
    ap.add_argument('--pool',choices=['linear','log','equal'],default='linear')
    ap.add_argument('--scale',type=float,default=1.)
    ap.add_argument('--budget',type=float,default=1.5,help='Annual core budget in billions.')
    ap.add_argument('--health-room',type=float,default=0.,help='Additional annual healthcare room, 0 to 1 billion.')
    ap.add_argument('--oil',action='store_true')
    ap.add_argument('--criterion',choices=['expected','worst','regret'],default='expected')
    a=ap.parse_args()
    if not np.isfinite([a.scale,a.budget,a.health_room]).all() or not 0<=a.scale<=2 or not .3<=a.budget<=3 or not 0<=a.health_room<=1:ap.error('Unsupported parameter range')
    methods={'linear':CENTRAL,'log':expit(WEIGHTS@logit(P)),'equal':P.mean(axis=0)}
    p=np.clip(methods[a.pool]*a.scale,0,1)
    cap=a.budget+a.health_room+.35*a.oil
    paths=[p,methods['log'],p*.5,np.minimum(p*1.5,1)]+list(P)
    if a.criterion=='expected':plan,objective=optimise('Expected cost',p,cap=cap)
    else:
        references=[0]*len(paths) if a.criterion=='worst' else [optimise('scenario',path,cap=cap)[1] for path in paths]
        plan,objective=optimise(a.criterion,paths,cap=cap,benchmarks=references)
    fin=annual(plan,p,fiscal_budget=a.budget,oil=a.oil)
    result=dict(map_basis=a.map,stakeholder_weights=dict(zip(SOURCES,WEIGHTS)),annual_probabilities=p,criterion=a.criterion,
                objective_bn=objective,case_cost_bn=sum(fin['total']),baseline_bn=B*sum(p),
                expected_saving_bn=B*sum(p)-sum(fin['total']),annual_payments_bn=fin['cash'],
                remaining_hospital_funds_bn=fin['healthcare_retained'],sites=len(plan.sites),
                selected_regions=[s['cell'] for s in plan.sites],diplomacy_years=[y for y,d in zip(YEARS,plan.diplomacy) if d],
                pass_start=None if plan.pass_start is None else YEARS[plan.pass_start])
    print(json.dumps(result,indent=2,default=lambda x:x.tolist() if isinstance(x,np.ndarray) else x.item()))
if __name__=='__main__':main()
"""
    s=header+'K='+repr(official)+'\nSOURCES='+repr([x['source'] for x in rubric['sources']])+'\nGRADES=np.array('+repr([x['scores'] for x in rubric['sources']])+',float)\nP=np.array('+repr([[float(row[str(y)]) for y in range(2027,2032)] for row in rows])+',float)\nREGIONAL_CSV="""'+regions+'"""\nPLANNER_CSV="""'+planner_regions+'"""\n'+backend+'\n'+funcs+'\n'+cli
    (ROOT/'files/Centerland_Model.py').write_text(s,encoding='utf-8')
if __name__=='__main__':build()
