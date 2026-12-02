import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def render():
    r=json.loads((ROOT/'outputs/analysis.json').read_text());s=json.loads((ROOT/'outputs/simulation.json').read_text())
    data={k:r[k] for k in ['years','map','official','rubric','source_prob','forecast','regions','frontier','envelope']}
    data['columns']=json.loads((ROOT/'data/map_key.json').read_text())['columns'];data['mc']=s
    prices=json.loads((ROOT/'outputs/intelligence_budget.json').read_text())
    adaptive=json.loads((ROOT/'outputs/information.json').read_text())
    data['intelligence_prices']=[{key:row[key] for key in ('accuracy','gross','ceiling')}
                                 for row in prices['results']]
    data['adaptive_reference']=[
        {'scenario':'2028, half or 1.5 times risk','gain':adaptive['site_baseline']-next(row['cost'] for row in adaptive['adaptive'] if row['year']==2028 and row['accuracy']==1.)},
        {'scenario':'2028, wide spread and flexible contracts','gain':adaptive['wide'][0]['value']},
        {'scenario':'2028, wide spread and 22 already signed','gain':adaptive['site_baseline']-adaptive['fixed_wide']['cost']},
        {'scenario':'2029, same wide spread','gain':adaptive['wide'][1]['value']}]
    planner=json.loads((ROOT/'outputs/planner_reference.json').read_text())
    study=planner['analysis']
    data['planner']={k:study[k] for k in ('map','regions','frontier','envelope')}
    data['planner']['mc']=planner['simulation']
    data['planner']['intelligence_prices']=[{key:row[key] for key in ('accuracy','gross','ceiling')}
                                            for row in planner['intelligence_budget']['results']]
    adap=planner['information']
    data['planner']['adaptive_reference']=[
        dict(scenario=row['scenario'],gain=gain) for row,gain in zip(data['adaptive_reference'], [
            adap['site_baseline']-next(row['cost'] for row in adap['adaptive'] if row['year']==2028 and row['accuracy']==1.),
            adap['wide'][0]['value'],adap['site_baseline']-adap['fixed_wide']['cost'],adap['wide'][1]['value']])]
    (ROOT/'files').mkdir(exist_ok=True)
    out=ROOT/'files/Centerland_Dashboard.html'
    out.write_text((ROOT/'src/dashboard.html').read_text().replace('__DATA__',json.dumps(data,separators=(',',':'),allow_nan=False).replace('</','<\\/')),encoding='utf-8')
    return out
if __name__=='__main__':print(render())
