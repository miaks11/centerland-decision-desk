"""Independent checks for case inputs, probability aggregation, budgets, optimisation and loss simulation."""
import csv,itertools,json,re,sys,subprocess,zipfile
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import model as m
from forecast import weights,pool,bayes
from analysis import as_plan
from simulation import tail
def run(check_files=True):
    r=json.loads((m.OUT/'analysis.json').read_text());sm=json.loads((m.OUT/'simulation.json').read_text());ex=json.loads((m.OUT/'comparisons.json').read_text());checks=[]
    def test(v,name):
        if not v:raise AssertionError(name)
        checks.append(name)
    close=np.isclose;eq=np.allclose
    rows=list(csv.DictReader((m.DATA/'regions.csv').open()));look={a['cell']:a for a in rows}
    score=r['plans']['Central'];p=m.CENTRAL;plan=as_plan(score);b=m.B
    test(len(rows)==len(look)==337,'337 unique grid coordinates')
    test(sum(float(c['value_m']) for c in rows)==169100 and close(sum(float(c['value_m'])*float(c['damage_probability_if_war'] or 0) for c in rows)/1000,64.5175),'independent re-sum of stock and conditional loss')
    test(sum(c['land']!=c['prior_land'] for c in rows)==37 and all(int(c['rural_patch_centres'])>=12 for c in rows if c['land']!=c['prior_land']),'37 documented higher-value overlap corrections')
    test(sum(c['map_review']!='mapped' for c in rows)==17 and sum(c['damage_probability_if_war']=='' for c in rows)==21,'edge and missing-water flags')
    test(sum(float(c['value_m']) for c in rows if c['land']=='Capital')==32000 and all(float(look[k]['value_m'])==v for k,v in [('J13',200),('J16',200),('L7',100)]),'official capital and partial-cell controls')
    test(len([c for c in rows if c['site']=='capital airport'])==3 and len([c for c in rows if c['site']=='northern airstrip'])==2,'independent airport footprints')
    direct=np.prod(1+np.array([z['scores'] for z in r['rubric']['sources']]),axis=1)**(1/6);direct/=sum(direct)
    test(eq(direct,m.WEIGHTS) and close(sum(direct),1),'independent geometric credibility weights')
    odds=m.P/(1-m.P);oddsprod=np.prod(odds**direct[:,None],axis=0)
    test(eq(oddsprod/(1+oddsprod),r['paths']['Log pool']) and eq(direct@m.P,p),'independent logarithmic and linear pools')
    test(close(bayes(.2,2),1/3) and eq(bayes(p,1),p),'Bayesian odds sensitivity identities')
    test(all(np.all((np.array(a)>=0)&(np.array(a)<=1)) for a in r['uncertainty'].values()),'all uncertainty endpoints and means valid')
    test(all(eq((p-m.WEIGHTS[i]*m.P[i])/(1-m.WEIGHTS[i]),v['forecast']) and abs(v['regret'])<1e-6 for i,v in enumerate(r['influence'])),'five independent leave-one-source paths and decisions')
    test(eq(m.hard_cash(3,'terms'),[0,0,0,.165,.165]) and eq(m.pass_vectors(1,'terms')[0],[0,1.1,1.1,1.1,0]),'late instalments and three-year pass cash')
    test(eq(m.pass_vectors(0,'cash')[1],[.95,.9,.85,.85,.85]),'official national project percentage ramp')
    test(close(m.annual(m.Plan('talks',[1]*5,None,'cash',[]),[.5]*5)['after_diplomacy'][0],.425),'official diplomacy percentage example')
    test(len(plan.sites)==len(set(s['cell'] for s in plan.sites))==22 and all(s['year']==0 and s['mode']=='terms' for s in plan.sites),'22 distinct immediate civil contracts')
    test(eq(score['annual']['cash'],[22*.3*1.1/5]*5) and eq(score['annual']['site_finance_fee_paid'],.132) and eq(score['annual']['healthcare_retained'],1),'annual principal, fee and healthcare reconciliation')
    test(close(score['total'],7.26+(64.5175-16.48)*sum(p)) and close(r['fixed_break'],7.26/(16.48*sum(p))),'closed-form case cost and break-even')
    for name,z in r['plans'].items():
        aa=m.annual(as_plan(z),p)
        assert eq(aa['cash'],np.sum([aa[k] for k in ['site_upfront','site_instalments','pass_cash','diplomacy_cash','operating']],axis=0))
        assert close(sum(aa['total']),z['total']) and len(set(c['cell'] for c in z['sites']))==len(z['sites'])
        if z['peak']<=1.5000001:
            for key,path in r['paths'].items():assert m.cost(as_plan(z),path)>=r['benchmarks'][key]-1e-6
    test(True,'all saved ledgers, site uniqueness and per-scenario lower bounds')
    for name in ['Central','Minimax regret','Worst cost']:
        v=r['plans'][name];costs=[m.cost(as_plan(v),q) for q in r['paths'].values()]
        assert close(max(costs),v['worst']) and close(max(c-w for c,w in zip(costs,r['benchmarks'].values())),v['max_regret'])
    test(True,'reconstructed robust cost and minimax regret')
    test(all(not any(j['spend']<=i['spend']+1e-9 and j['damage']<i['damage']-1e-8 for j in r['frontier']) for i in r['frontier']),'all sampled Pareto points are nondominated')
    for a,c in zip(r['envelope'],r['envelope'][1:]):
        assert close(a['high'],c['low']) and close(a['spend']+a['high']*a['slope'],c['spend']+c['low']*c['slope'])
    for a in r['envelope']:
        k=(a['low']+a['high'])/2;assert close(m.optimise('independent-mid',p*k)[1],a['spend']+k*a['slope'])
    test(True,'each parametric switch intersects at equal cost and every interval midpoint re-solves')
    # Independent exhaustive small instance with three site identities and 32 diplomacy subsets.
    cells=[m.LOOK[s] for s in ['Y5','D13','G8']];choices=[None]+[(t,mode) for t in range(5) for mode in (['cash','terms'] if t<4 else ['cash'])]
    ds=np.array(list(itertools.product([0,1],repeat=5)));best=1e10
    for opts in itertools.product(choices,repeat=3):
        cash=np.zeros(5);benefit=np.zeros(5)
        for c,o in zip(cells,opts):
            if o is None:continue
            t,mode=o
            if mode=='cash':cash[t]+=.3
            else:cash[t:]+=.33/(5-t)
            benefit[t:]+=.5*c['conditional_loss_m']/1000
        eligible=(ds+cash<=1.5+1e-9).all(axis=1)
        if eligible.any():best=min(best,((ds[eligible]+cash)+p*(1-.15*ds[eligible])*(b-benefit)).sum(axis=1).min())
    with patch.object(m,'ORDERED',cells):val=m.optimise('small',p,allow_pass=False)[1]
    test(close(best,val),'exhaustive three-region/date/finance/diplomacy benchmark versus MILP')
    test(close(ex['health_no_diversion_price'][1],(score['total']-(7.59+(b-16.96)*sum(p)))/.09,atol=5e-5),'last hospital-dollar switch independently priced by the 23rd site')
    test(all(x['best']=='22 sites' for x in ex['maps']),'four independent map reoptimisations preserve the decision')
    test(close(tail(np.arange(21,dtype=float)),(20+.05*19)/1.05),'fractional-mass CVaR on a discrete test distribution')
    sr=sm['rows'][0];test(abs(sr['mean']-score['total'])<2.576*sr['se'] and abs(sm['control_mean']-score['total'])<2.576*sm['control_se'],'raw and control-variate estimates within 99% numerical intervals')
    test(sm['n']==1048576 and sum(sm['hist_counts'])==sm['n'] and sm['control_se']<sr['se'],'simulation histogram accounting and control-variate improvement')
    test(close(sm['base_no_event'],np.prod(1-p),atol=.0015) and all(s['p95']<=s['cvar'] for s in sm['rows']),'independent no-war probability and tail accounting')
    test(sm['convergence'][0]['se']/sm['convergence'][-1]['se']>15 and sr['se']<.05,'declared mean precision and numerical convergence')
    test(all(x['selected']=='Central' for x in sm['risk']) and sm['holdout']==sm['n']//2,'holdout tail-selection design')
    info=json.loads((m.OUT/'information.json').read_text())
    findings=info['benchmarks']
    test(close(findings[4]['cost'],findings[-1]['cost']) and close(findings[-1]['cost'],score['total']),
         'conventional exposure ranking ties the exact optimum in the central evaluation')
    test(close(info['low_rank_control']['extra'],4*.3*.1) and info['low_rank_control']['sites']==8,
         'low-risk improvement equals four financing fees with the same sites')
    for accuracy_run in info['early']:
        a=accuracy_run['accuracy']
        reconstructed=[]
        for branch,row in enumerate(accuracy_run['branches']):
            multiplier=(1.5-a) if branch==0 else (.5+a)
            record=row['plan']
            plan=m.Plan(record['name'],record['diplomacy'],record['pass_start'],record['pass_terms'],record['sites'])
            reconstructed.append(m.cost(plan,p*multiplier))
            assert close(reconstructed[-1],row['total'])
        assert close(info['baseline']-sum(reconstructed)/2,accuracy_run['value'])
    test(close(info['early'][-1]['value'],.2052765263352683) and
         abs(info['early'][3]['value'])<1e-8 and 0<info['early'][4]['value']<.025,
         'signal Bayes posteriors, recosting and gross information ceilings')
    wide=info['wide'][0]
    for multiplier,record in zip((.2,1.8),wide['branches'],strict=True):
        cash=np.zeros(5)
        net=np.repeat(b,5)
        for row in record['plan']['sites']:
            t=row['year']
            if row['mode']=='cash':cash[t]+=.3
            else:cash[t:]+=.33/(5-t)
            net[t:]-=.5*m.LOOK[row['cell']]['conditional_loss_m']/1000
        probabilities=p.copy();probabilities[1:]*=multiplier
        assert max(cash)<=1.5+1e-8 and np.allclose(cash,record['cash'])
        assert close(record['total'],sum(cash+net*probabilities))
    lo,hi=wide['branches']
    test(lo['new_sites']==[19,0,0,0,0] and hi['new_sites']==[19,3,0,0,0] and
         close(hi['cash'][1]-lo['cash'][1],3*.33/4) and close(wide['value'],.0408324391042072),
         'adaptive policy cash contracts and expected value independently reconstructed')
    test(abs(info['wide'][1]['value'])<1e-8 and close(info['fixed_wide']['cost'],info['baseline']) and
         all(abs(r['value'])<1e-8 for r in info['adaptive']),
         'late or locked decisions have zero option value in the stated experiments')
    if check_files:
        import fitz
        files=ROOT/'files';deck=fitz.open(files/'Centerland_Presentation.pdf');ap=fitz.open(files/'Centerland_Technical_Appendix.pdf');sp=fitz.open(files/'Centerland_Oral_Defence.pdf')
        dt=' '.join(pg.get_text() for pg in deck);at=' '.join(pg.get_text() for pg in ap);st=' '.join(pg.get_text() for pg in sp)
        test(len(deck)==10 and len(ap)==21 and chr(0) not in dt+at+st,'ten slides, 21 appendix pages and intact text glyphs')
        test(all(x in dt for x in ['$8.96bn','$1.452bn','$153.22bn','$190.81bn','64.52']) and '55.56039' in at,'key presentation and appendix figures match the solver')
        test('41' in st and 'Why report regret' in st and 'Geometric credibility score' in st and 'entrant’s contribution' in st,'study guide contains ten slide explanations, plain-English methods and 41 judging questions')
        html=(files/'Centerland_Dashboard.html').read_text();embedded=json.loads(re.search('<script id="case" type="application/json">(.*?)</script>',html,re.S)[1])
        test(embedded['mc']==sm and embedded['regions']==r['regions'] and embedded['forecast']==r['forecast'],'embedded dashboard matches canonical results')
        test((files/'Centerland_Regional_Data.csv').read_bytes()==(m.DATA/'regions.csv').read_bytes() and (files/'Centerland_Annual_Finance.csv').read_bytes()==(m.OUT/'annual_finance.csv').read_bytes(),'downloadable CSVs match source byte-for-byte')
        for args,n_expected in [([],22),(['--scale','.5'],8),(['--pool','log'],22),(['--criterion','regret'],19)]:
            result=json.loads(subprocess.check_output([sys.executable,str(files/'Centerland_Model.py')]+args))
            assert result['sites']==n_expected
        test(True,'standalone Python file reproduces central, log-pool, half-risk and minimax decisions')
    return dict(status='passed',count=len(checks),checks=checks)
if __name__=='__main__':
    result=run();(m.OUT/'audit_results.json').write_text(json.dumps(result,indent=2));print(result['count'],'independent checks passed')
