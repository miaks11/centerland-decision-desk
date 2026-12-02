"""One isolated, exact civil optimisation for a user-supplied dashboard scenario."""
import json,os,sys
if __name__ == '__main__':
    request = json.load(sys.stdin)
    os.environ['CENTERLAND_MAP_BASIS'] = request.get('map_basis', 'planner')
import numpy as np
import model as m
from forecast import weights,pool
from analysis import plain
def validate(x):
    def number(key,lo,hi,default):
        n=float(x.get(key,default))
        if not np.isfinite(n) or not lo<=n<=hi:raise ValueError(f'{key} must be in [{lo}, {hi}]')
        return n
    return dict(budget=number('budget',.3,3,1.5),health=number('health',0,1,0),oil=bool(x.get('oil',False)),
         site=number('site',.15,.6,.3),effect=number('effect',.2,.8,.5),scale=number('scale',.3,1.7,1),
         risk=number('risk',0,1,0),shadow=number('shadow',0,3,0),stable=number('stable',0,3,0))
def solve(x):
    a=validate(x);p=np.asarray(x.get('p',m.CENTRAL),float)
    if p.shape!=(5,) or not np.isfinite(p).all() or np.any((p<0)|(p>1)):raise ValueError('Five probabilities in [0,1] required.')
    budget=np.full(m.T,a['budget'])
    budget[0]-=float(x.get('first_year_cut',0))
    if not np.isfinite(budget[0]) or not .1 <= budget[0] <= a['budget']:
        raise ValueError('The 2027 cut must leave at least $0.1bn of core budget.')
    core=budget+.35*a['oil'];cap=core+a['health']
    # This function executes in a fresh process per HTTP or command-line request.
    m.K['hardening_unit_bn']=a['site'];m.K['hardening_loss_reduction']=a['effect']
    m.B*=a['scale']
    for c in m.CELLS:c['conditional_loss_m']*=a['scale']
    paths=(1-a['risk'])*p+a['risk']*m.P if a['risk']>0 else p
    plan,obj=m.optimise('Full annual solver',paths,cap=cap,benchmarks=([0]*5 if a['risk']>0 else None),
        health_price=a['shadow'],stability_price=a['stable'],core_budget=core)
    f=m.annual(plan,p,fiscal_budget=budget,oil=a['oil'])
    return dict(map_basis=m.MAP_BASIS,plan=plan.export(),cash=f['cash'],conditional=f['conditional_damage'],obj=obj,site_count=len(plan.sites))
if __name__=='__main__':
    print(json.dumps(solve(request),default=plain))
