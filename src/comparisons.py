"""Extra Pareto objectives, map reinterpretations and decision thresholds."""
import json,numpy as np
from analysis import as_plan,label,dump
import model as m
def run(r):
    p=m.CENTRAL;c=as_plan(r['plans']['Central'])
    health=[]
    def opt(g,s=0):
        a,v=m.optimise('Welfare',p,cap=2.5,health_price=g,stability_price=s)
        f=m.annual(a,p);return dict(price=g,smooth=s,transfer=f['healthcare_transfer'].sum(),cost=m.cost(a,p),range=np.ptp(f['cash']),objective=v,best=label(a))
    for g in [0,.25,.50,.60,.75,1,1.5,2]:health.append(opt(g))
    for s in [.25,.75,1.5]:health.append(opt(.5,s))
    lo,hi=0.,2.
    for _ in range(22):
        mid=(lo+hi)/2
        if opt(mid)['transfer']>1e-8:lo=mid
        else:hi=mid
    maps=[]
    originals=[i['conditional_loss_m'] for i in m.CELLS];start=m.B;order=m.ORDERED
    for name in ['Revised','Original contour reading','All remaining mountains as rural','Exclude 17 flagged edges']:
        for a,initial in zip(m.CELLS,originals):
            x=initial;q=float(a['damage_probability_if_war'] or 0)
            if name=='Original contour reading' and a['land']!=a['prior_land']:x-=150*q
            if name=='All remaining mountains as rural' and a['land']=='Mountain':x+=150*q
            if name=='Exclude 17 flagged edges' and a['map_review']!='mapped':x=0
            a['conditional_loss_m']=x
        m.B=sum(a['conditional_loss_m'] for a in m.CELLS)/1000
        m.ORDERED=sorted(order,key=lambda x:-x['conditional_loss_m'])
        z,val=m.optimise('Map stress',p)
        maps.append(dict(name=name,conditional=m.B,best=label(z),cost=val,no_action=m.B*sum(p),fixed_cost=m.cost(c,p)))
    for a,x in zip(m.CELLS,originals):a['conditional_loss_m']=x
    m.B=start;m.ORDERED=order
    data=dict(health_welfare=health,health_no_diversion_price=[lo,hi],maps=maps)
    dump(m.OUT/'comparisons.json',data);m.write_csv(m.OUT/'health_welfare.csv',health);m.write_csv(m.OUT/'map_sensitivity.csv',maps);return data
if __name__=='__main__':print(run(json.loads((m.OUT/'analysis.json').read_text()))['health_no_diversion_price'])
