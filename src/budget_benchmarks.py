"""Measure the value of later civilian starts against a fully optimised early-start menu."""
import json
import os

import numpy as np

os.environ['CENTERLAND_MAP_BASIS'] = 'planner'
import model


def evaluate(label, limits, forecast):
    early, early_cost = model.optimise(label, forecast, cap=limits, site_years=(0,))
    full, full_cost = model.optimise(label, forecast, cap=limits)
    result = dict(name=label, budgets=list(limits), probabilities=list(forecast), gain=early_cost-full_cost)
    for key, plan, score in (('early', early, early_cost), ('full', full, full_cost)):
        ledger = model.annual(plan, forecast)
        assert np.all(ledger['cash'] <= np.array(limits) + 1e-8)
        assert abs(sum(ledger['total']) - score) < 1e-8
        result[key] = dict(cost=score, cash=list(ledger['cash']),
                           starts=[sum(s['year']==y for s in plan.sites) for y in range(model.T)],
                           plan=plan.export())
    assert result['gain'] >= -1e-8
    return result


def run():
    reference = np.full(model.T, 1.5)
    forecast = model.CENTRAL
    cases = [
        ('Case budget', reference, forecast),
        ('Half risk', reference, forecast*.5),
        ('2027 cap falls by $100m', [1.4, 1.5, 1.5, 1.5, 1.5], forecast),
        ('2027 cap falls by $250m', [1.25, 1.5, 1.5, 1.5, 1.5], forecast),
        ('Flat $1.4bn annual cap', np.full(model.T, 1.4), forecast),
        ('Risk concentrated later', reference, np.sort(forecast)*np.array([.5,.75,1,1.25,1.5])),
    ]
    return [evaluate(*case) for case in cases]


if __name__ == '__main__':
    rows=run()
    (model.OUT/'budget_benchmarks.json').write_text(json.dumps(rows, indent=2)+'\n')
    for row in rows:
        print(row['name'],round(row['gain']*1000),row['early']['starts'],row['full']['starts'],
              *[round(row[key]['cost'],6) for key in ('early','full')])
