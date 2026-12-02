"""Generate the evidence, expected-cost solutions, Pareto points and policy-switch certificates."""
from __future__ import annotations
import csv, json, itertools
from collections import Counter
import numpy as np
from scipy.special import logit, expit
import model as m
from forecast import RUBRIC, GRADES, weights, pool, uncertainty, bayes
OUT=m.OUT
def plain(x):
    if isinstance(x,np.ndarray):return x.tolist()
    if isinstance(x,np.generic):return x.item()
    raise TypeError(type(x).__name__)
def dump(path,obj):path.write_text(json.dumps(obj,default=plain,separators=(',',':'),allow_nan=False),encoding='utf-8')
def as_plan(data):return m.Plan(**{k:data[k] for k in ['name','diplomacy','pass_start','pass_terms','sites']})
def label(plan):
    parts=[]
    if plan.sites:parts.append(f'{len(plan.sites)} sites')
    if plan.pass_start is not None:parts.append('pass')
    if any(plan.diplomacy):parts.append(f'{sum(plan.diplomacy)} talks')
    return ' + '.join(parts) or 'No action'
def switch_envelope(p):
    """Exact lower envelope of affine costs. An optimal line at the endpoint intersection certifies adjacent lines."""
    def line(k):
        a,c=m.optimise('Switch',p*k)
        cash=m.annual(a,p)['cash'].sum();slope=m.annual(a,p)['damage'].sum()
        return (cash,slope,a)
    transitions=[]
    def visit(left,right,lo,hi,depth=0):
        a,b,x=left;u,v,y=right
        if abs(b-v)<1e-8:return
        k=(u-a)/(b-v)
        if k<lo-1e-6 or k>hi+1e-6:raise ArithmeticError((lo,k,hi))
        k=np.clip(k,lo,hi);candidate=line(k)
        if candidate[0]+k*candidate[1]>=a+k*b-2e-7:
            transitions.append((float(k),left,right));return
        if depth>80:raise ArithmeticError('Envelope did not converge')
        visit(left,candidate,lo,k,depth+1);visit(candidate,right,k,hi,depth+1)
    first,last=line(0),line(2);visit(first,last,0,2)
    segments=[];previous=0
    for k,left,right in transitions:
        if k>previous+1e-8:segments.append(dict(low=previous,high=k,spend=left[0],slope=left[1],label=label(left[2]),plan=left[2].export()))
        previous=k
    if previous<2:segments.append(dict(low=previous,high=2,spend=last[0],slope=last[1],label=label(last[2]),plan=last[2].export()))
    return segments
def generate():
    p=m.CENTRAL;out=OUT;out.mkdir(exist_ok=True)
    paths={'Central':p,'Log pool':pool(m.P,m.WEIGHTS,'log'),'Half':p*.5,'High':p*1.5}
    paths.update({s['stakeholder']:m.P[i] for i,s in enumerate(m.STAKE)})
    opts={k:m.optimise(k,v) for k,v in paths.items()};central=opts['Central'][0]
    menus={}
    def add(name,a):
        a=m.Plan(name,a.diplomacy,a.pass_start,a.pass_terms,a.sites);menus[name]=a;return a
    add('Central',central)
    add('No action',m.no_action());add('Diplomacy',m.Plan('',[1]*5,None,'cash',[]));add('Pass',m.Plan('',[0]*5,0,'terms',[]))
    add('National mix',m.optimise('N',p,allow_sites=False)[0])
    add('Cash only',m.optimise('C',p,allow_terms=False,allow_pass=False)[0])
    add('Minimax regret',m.optimise('M',list(paths.values()),benchmarks=[val for _,val in opts.values()])[0])
    add('Worst cost',m.optimise('R',list(paths.values()),benchmarks=[0]*len(paths))[0])
    for k,(a,v) in opts.items():
        if k!='Central':add(k+' optimum',a)
    influence=[]
    for i,s in enumerate(m.STAKE):
        w=m.WEIGHTS.copy();w[i]=0;w/=w.sum();q=w@m.P;a,v=m.optimise('Without '+s['stakeholder'],q)
        en=dict(source=s['stakeholder'],forecast=q,log_forecast=pool(m.P,w,'log'),max_shift_pp=max(abs(q-p))*100,
                best=label(a),cost=v,regret=m.cost(central,q)-v,plan=a.export())
        influence.append(en);add('Omit '+s['stakeholder'],a)
    health=[]
    for room in [0,.10,.25,.35,.5,.75,1]:
        a,val=m.optimise('room',p,cap=1.5+room);fin=m.annual(a,p)
        health.append(dict(room=room,transfer=float(fin['healthcare_transfer'].sum()),cost=val,saving=opts['Central'][1]-val,
            sites=len(a.sites),budget_range=float(np.ptp(fin['cash'])),plan=label(a)))
        if room:add('Room '+str(room),a)
    frontier=[]
    for cap in [0,.5,1,1.5,2,2.5,3,3.5,4,4.5,5,5.5,6,6.5,7,7.5]:
        a,c=m.optimise('Budget',p,max_spend=cap);f=m.annual(a,p);name=f'Cash limit {cap:g}';add(name,a)
        frontier.append(dict(cap=cap,spend=f['cash'].sum(),damage=f['damage'].sum(),cost=c,plan=label(a)))
    env=switch_envelope(p)
    for i,row in enumerate(env):add('Risk band '+str(i+1),as_plan(row['plan']))
    unc=uncertainty(m.P)
    forecasts=[dict(year=y,linear=p[t],log=paths['Log pool'][t],equal=m.P[:,t].mean(),
        rating_low=unc['credibility'][0,t],rating_high=unc['credibility'][1,t],joint_low=unc['joint'][0,t],joint_high=unc['joint'][1,t],
        lr_half=bayes(p[t],.5),lr_double=bayes(p[t],2)) for t,y in enumerate(m.YEARS)]
    records={}
    for k,a in menus.items():
        f=m.annual(a,p);reg={j:m.cost(a,q)-opts[j][1] for j,q in paths.items()}
        eligible=max(f['cash'])<=1.5000001
        records[k]=dict(**a.export(),label=label(a),annual=f,spend=f['cash'].sum(),damage=f['damage'].sum(),total=f['total'].sum(),
            healthcare=f['healthcare_transfer'].sum(),peak=max(f['cash']),swing=np.ptp(f['cash']),
            max_regret=max(reg.values()) if eligible else None,worst=max(m.cost(a,q) for q in paths.values()),regret=reg if eligible else {j:None for j in reg},core_budget_feasible=bool(eligible))
    rec=records['Central'];z=m.annual(central,p)
    stress=[]
    # Present value pays contracted instalments at face. Inflation applies to future damage valuations only.
    macro={'Case prices':(0,0,0,1,1),'3% discount':(.03,0,0,1,1),'7% discount':(.07,0,0,1,1),
        '4% damage inflation':(0,.04,0,1,1),'5% asset depreciation':(0,0,.05,1,1),
        '25% recovery premium':(0,0,0,1.25,1),'15% future procurement inflation':(0,0,0,1,1.15)}
    for name,(rate,inf,dep,prem,construction) in macro.items():
        scores={}
        for k,a in menus.items():
            if records[k]['peak']>1.5000001:continue
            f=m.annual(a,p);cash=f['cash'].copy()
            if construction!=1:
                for s in a.sites:
                    if s['year']>0:cash+=m.hard_cash(s['year'],s['mode'])*(construction**s['year']-1)
                if a.pass_start is not None:cash+=m.pass_vectors(a.pass_start,a.pass_terms)[0]*(construction**a.pass_start-1)
            if max(cash)>1.5000001:continue
            scores[k]=sum((cash+f['damage']*(((1+inf)*(1-dep))**np.arange(5))*prem)/(1+rate)**np.arange(5))
        winner=min(scores,key=scores.get);stress.append(dict(scenario=name,central=scores['Central'],no_action=scores['No action'],best_saved=winner,best_cost=scores[winner]))
    old=json.loads((m.DATA/'v1_control.json').read_text());mapstats=dict(rows=len(m.CELLS),stock=m.V,conditional=m.B,
        changes=sum(a['land']!=a['prior_land'] for a in m.CELLS),edges=sum(a['map_review']!='mapped' for a in m.CELLS),
        low=m.B-sum(x['conditional_loss_m']/1000 for x in m.CELLS if x['map_review']!='mapped'),
        all_gray=m.B+sum(.15*float(x['damage_probability_if_war']) for x in m.CELLS if x['land']=='Mountain'),prior=old)
    fin=m.annual(central,p)
    if m.MAP_BASIS == 'printed':
        m.write_csv(m.DATA/'regions.csv',m.CELLS)
    m.write_csv(out/'forecast.csv',forecasts)
    m.write_csv(out/'annual_finance.csv',({k:(int(v[t]) if k=='year' else round(float(v[t]),12)) for k,v in fin.items()} for t in range(5)))
    m.write_csv(out/'spend_frontier.csv',frontier);m.write_csv(out/'health_frontier.csv',health);m.write_csv(out/'macro_sensitivity.csv',stress)
    m.write_csv(out/'switches.csv',({k:v for k,v in e.items() if k!='plan'} for e in env))
    m.write_csv(out/'policy_comparison.csv',(dict(name=k,**{j:r[j] for j in ['label','spend','damage','total','peak','swing','healthcare','max_regret','worst']}) for k,r in records.items()))
    m.write_csv(out/'influence.csv',(dict(source=e['source'],**{str(y):v for y,v in zip(m.YEARS,e['forecast'])},best=e['best'],regret=e['regret'],max_shift_pp=e['max_shift_pp']) for e in influence))
    m.write_csv(out/'regret.csv',(dict(policy=k,scenario=j,regret=v,benchmark=opts[j][1]) for k,r in records.items() if r['peak']<1.5000001 for j,v in r['regret'].items()))
    m.write_csv(out/'site_schedule.csv',(dict(policy=k,cell=s['cell'],site=m.LOOK[s['cell']]['site'],year=m.YEARS[s['year']],payment=s['mode']) for k,r in records.items() for s in r['sites']))
    result=dict(years=m.YEARS,rubric=RUBRIC,source_prob=m.P,weights=m.WEIGHTS,uncertainty=unc,forecast=forecasts,paths=paths,benchmarks={k:v for k,(a,v) in opts.items()},
      plans=records,influence=influence,health=health,frontier=frontier,envelope=env,macro=stress,map=mapstats,regions=m.CELLS,official=m.K,
      fixed_break=rec['spend']/(m.B*sum(p)-rec['damage']),funding='1.5bn defence + 1bn hospitals annually; oil declined.')
    dump(out/'analysis.json',result);return result
if __name__=='__main__':
    r=generate();print([[k,r['plans'][k]['label'],r['plans'][k]['total']] for k in ['Central','Minimax regret','Worst cost','No action']]);print('Risk bands',len(r['envelope']))
