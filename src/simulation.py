"""Paired loss simulation with common random numbers and an independent holdout for tail selection."""
import json, csv
import numpy as np
from scipy.special import ndtr,expit,logit
import model as m
from analysis import as_plan,dump

def shortlist(data):
    names=['Central','Minimax regret','Worst cost','No action','Diplomacy','Pass','National mix','Cash only','Half optimum','Log pool optimum']
    names+=list(data['plans'])
    keys=set();result={}
    for name in names:
        a=data['plans'][name]
        if a['peak']>1.50000001:continue
        key=(tuple(a['diplomacy']),a['pass_start'],tuple(a['annual']['conditional_damage']),tuple(np.round(a['annual']['cash'],8)))
        if key not in keys:result[name]=as_plan(a);keys.add(key)
    return result

def simulate(plans,n,seed,geo=0.,econ=0.,common=.25,timing='repeat',recovery=1.0,forecast_noise=0.):
    """Damage-wide shock mixture preserves each cell's q. Recovery restocks a fraction of impaired capacity annually."""
    rng=np.random.default_rng(seed);names=list(plans);pol=list(plans.values());k=len(pol)
    p=m.CENTRAL
    # Cells with identical calendar protection, value and zone have exchangeable counts.
    groups={}
    sites=[{s['cell']:s['year'] for s in a.sites} for a in pol]
    for cell in m.CELLS:
        if cell['value_m']==0:continue
        key=(cell['value_m']/1000,float(cell['damage_probability_if_war']),tuple(s.get(cell['cell'],5) for s in sites))
        groups[key]=groups.get(key,0)+1
    v=np.array([g[0] for g in groups]);q=np.array([g[1] for g in groups]);starts=np.array([g[2] for g in groups])
    counts=np.array(list(groups.values()));factors=np.array([m.pass_vectors(a.pass_start,a.pass_terms)[1] for a in pol])
    d=np.array([a.diplomacy for a in pol]);spend=np.array([m.annual(a,p)['cash'].sum() for a in pol])
    res=np.zeros((n,k));nevents=np.zeros((n,k),dtype='uint8');batch=4096
    for off in range(0,n,batch):
        size=min(batch,n-off);z=rng.normal(size=size);events=np.zeros((size,k),dtype='uint8')
        loss=np.zeros((size,k));stock=np.ones((size,k));sev=np.exp(econ*z-econ*econ/2)
        pcase=expit(logit(p)[None,:]+forecast_noise*rng.normal(size=(size,1))) if forecast_noise else np.broadcast_to(p,(size,5))
        for t in range(5):
            u=ndtr(-(np.sqrt(geo)*z+np.sqrt(1-geo)*rng.normal(size=size)))
            event=u[:,None]<(pcase[:,t,None]*(1-.15*d[:,t]))
            if timing=='single':event&=events==0
            events+=event
            common_year=rng.random(size)<common;zone_u=rng.random(size)
            value=v[:,None]*(1-.5*(starts<=t));cond=np.zeros((size,k))
            scale_sorted=sorted(set(np.round(factors[:,t],4)),reverse=True)
            prev=1.;hits=rng.binomial(counts,q,size=(size,len(q)))
            for fac in scale_sorted:
                if fac<prev:hits=rng.binomial(hits,fac/prev)
                prev=fac
                h=np.where(common_year[:,None],counts*(zone_u[:,None]<q[None,:]*fac),hits)
                mask=np.isclose(factors[:,t],fac);cond[:,mask]=h@value[:,mask]
            physical=event*cond*stock
            loss+=physical*sev[:,None]
            if recovery<1:
                # Aggregate physical inventory: damage as share of undamaged national value.
                stock=1-(1-recovery)*(1-np.maximum(0,stock-physical/m.V))
        res[off:off+size]=loss+spend;nevents[off:off+size]=events
    return res,nevents
def tail(a):
    n=len(a);mass=.05*n;n_tail=int(np.ceil(mass))
    top=np.partition(a,n-n_tail,axis=0)[-n_tail:]
    return (top.sum(axis=0)-(n_tail-mass)*top.min(axis=0))/mass
def summary(a,base):
    return dict(mean=float(a.mean()),se=float(a.std(ddof=1)/np.sqrt(len(a))),lo=float(a.mean()-1.96*a.std(ddof=1)/np.sqrt(len(a))),
        hi=float(a.mean()+1.96*a.std(ddof=1)/np.sqrt(len(a))),p05=float(np.quantile(a,.05)),median=float(np.median(a)),
        p95=float(np.quantile(a,.95)),cvar=float(tail(a)),win=float(np.mean(a<base)),paired_saving=float(np.mean(base-a)))
def run(data):
    plans=shortlist(data);names=list(plans);ci=names.index('Central');ni=names.index('No action')
    n=1048576;seed=20261128
    raw,ev=simulate(plans,n,seed);half=n//2
    scores=[summary(raw[:,i],raw[:,ni]) for i in range(len(names))]
    risk_rows=[];train_mean=raw[:half].mean(axis=0);train_tail=tail(raw[:half]);test_mean=raw[half:].mean(axis=0);test_tail=tail(raw[half:])
    for lam in [0,.025,.05,.1,.25,.5,1]:
        i=int(np.argmin((1-lam)*train_mean+lam*train_tail))
        risk_rows.append(dict(lambda_tail=lam,selected=names[i],held_mean=test_mean[i],held_cvar=test_tail[i],
              held_objective=(1-lam)*test_mean[i]+lam*test_tail[i]))
    sizes=[4096,16384,65536,262144,n];conv=[]
    for length in sizes:
        a=raw[:length,ci];chunks=np.array_split(a,16)
        conv.append(dict(n=length,mean=a.mean(),se=a.std(ddof=1)/np.sqrt(length),cvar=tail(a),
                         tail_se_batches=np.std([tail(x) for x in chunks],ddof=1)/4))
    stress=[];simple={k:plans[k] for k in ['Central','No action','National mix'] if k in plans}
    if 'National mix' not in simple:simple['National mix']=as_plan(data['plans']['National mix'])
    variants=[('Independent cells',dict(common=0)),('Common regional shock',dict(common=1)),
         ('Persistent tensions',dict(geo=.45)),('Tensions and repair prices',dict(geo=.45,econ=.25)),
         ('Single onset',dict(timing='single')),('Half recovery',dict(recovery=.5)),
         ('No recovery',dict(recovery=0)),('Uncertain odds',dict(forecast_noise=.35))]
    for idx,(tag,kw) in enumerate(variants):
        a,e=simulate(simple,65536,seed+70+idx,**kw);dn=list(simple).index('No action')
        for i,name in enumerate(simple):
            stat=summary(a[:,i],a[:,dn]);stress.append(dict(scenario=tag,policy=name,**stat,
                p_no_event=(e[:,i]==0).mean()))
    # The number of war years has known expectation. For this fixed portfolio conditional
    # national damage is constant over time. Its coefficient is the analytic conditional mean.
    conditional=m.annual(plans['Central'])['conditional_damage']
    if np.ptp(conditional)>1e-8:raise ValueError('The count control requires constant conditional loss.')
    adjusted=raw[:,ci]-conditional[0]*(ev[:,ci]-sum(m.CENTRAL))
    cvmean=float(adjusted.mean());cvse=float(adjusted.std(ddof=1)/np.sqrt(n))
    h,b=np.histogram(raw[:,ci],bins=np.r_[np.arange(0,351,5),10000])
    main=dict(names=names,rows=[dict(policy=x,**r) for x,r in zip(names,scores)],risk=risk_rows,convergence=conv,stress=stress,
              hist_counts=h,hist_edges=b,n=n,seed=seed,stress_n=65536,holdout=half,base_no_event=(ev[:,ci]==0).mean(),
              control_mean=cvmean,control_se=cvse,exact_mean=m.cost(plans['Central']),
              parameters={'regional_common':.25,'geo_copula_corr':.45,'repair_price_log_sd':.25,'shared_logodds_sd':.35})
    m.write_csv(m.OUT/'mc_policies.csv',main['rows']);m.write_csv(m.OUT/'mc_convergence.csv',conv)
    m.write_csv(m.OUT/'mc_stress.csv',stress);m.write_csv(m.OUT/'cvar_decisions.csv',risk_rows);dump(m.OUT/'simulation.json',main);return main
if __name__=='__main__':
    data=json.loads((m.OUT/'analysis.json').read_text());r=run(data);print(len(r['names']),'feasible policies; base',r['rows'][0]);print('held out',r['risk'][-1])
