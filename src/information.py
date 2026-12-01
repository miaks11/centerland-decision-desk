"""Value of intelligence and commitment-aware procurement in the fictional case.

All scenario probabilities and signal reliability are experimental inputs. The
stochastic integer search covers civilian site purchases. Static and early
information comparisons also use the full civilian menu as a separate control.
"""
from __future__ import annotations

import json
from collections import defaultdict

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from model import (B, CENTRAL, K, ORDERED, OUT, P, T, YEARS, Plan, annual,
                   cost, hard_cash, no_action, optimise, write_csv)

LOW, HIGH = .5 * CENTRAL, 1.5 * CENTRAL
ACCURACIES = (.5, .6, .7, .8, .9, 1.)
REVIEW_YEARS = (2027, 2028, 2029, 2030, 2031)


def posterior(accuracy, low=LOW, high=HIGH):
    if not .5 <= accuracy <= 1:
        raise ValueError("A symmetric signal must have accuracy between 50% and 100%.")
    return np.array([accuracy * low + (1 - accuracy) * high,
                     (1 - accuracy) * low + accuracy * high])


def records(plan, p):
    a = annual(plan, p)
    return dict(total=float(a['total'].sum()), spend=float(a['cash'].sum()),
                damage=float(a['damage'].sum()), sites=len(plan.sites),
                cash=a['cash'].tolist(), damage_year=a['damage'].tolist(),
                new_sites=[sum(s['year'] == t for s in plan.sites) for t in range(T)],
                financed=[sum(s['year'] == t and s['mode']=='terms' for s in plan.sites)
                          for t in range(T)],
                pass_year=None if plan.pass_start is None else YEARS[plan.pass_start],
                talks=[YEARS[t] for t, flag in enumerate(plan.diplomacy) if flag],
                plan=plan.export())


def adaptive_sites(reveal, accuracy, locked=None, low=LOW, high=HIGH):
    """Both signal branches must agree on every decision before reveal.

    Contracts pay through 2031 in both branches. Equal-exposure sites can be
    grouped because each site has the same cost, there are no spatial
    interactions, and all cohorts are counted separately in each branch.
    """
    if reveal not in REVIEW_YEARS:
        raise ValueError("Select a review year in 2027–31.")
    boundary = reveal - YEARS[0]
    likelihood = posterior(accuracy, low, high)
    groups = defaultdict(list)
    for cell in ORDERED:
        exposure = cell['conditional_loss_m'] / 1000
        if exposure * K['hardening_loss_reduction'] * max(low.sum(), high.sum()) >= K['hardening_unit_bn'] - 1e-10:
            groups[exposure].append(cell['cell'])
    actions = [(e, t, mode, branch)
               for e in groups
               for t in range(T)
               for mode in (('cash', 'terms') if t < T - 1 else ('cash',))
               for branch in ((-1,) if t < boundary else (0, 1))]
    caps = np.array([len(groups[e]) for e, _, _, _ in actions], dtype=float)
    minimums = np.zeros(len(actions))
    if locked is not None:
        for e in groups:
            j = actions.index((e, 0, 'terms', -1))
            minimums[j] = sum(c in groups[e] for c in locked)
            caps[j] = minimums[j]
            caps[actions.index((e, 0, 'cash', -1))] = 0
    payments = np.array([hard_cash(t, mode) for _, t, mode, _ in actions]).T
    rows, limits = [], []
    objective = np.zeros(len(actions))
    for branch, forecast in enumerate(likelihood):
        present = np.array([b in (-1, branch) for _, _, _, b in actions])
        rows.extend(payments * present)
        limits.extend([K['annual_budget_bn']] * T)
        for e in groups:
            rows.append(present * np.array([q == e for q, _, _, _ in actions]))
            limits.append(len(groups[e]))
        benefit = [K['hardening_loss_reduction'] * e * forecast[t:].sum()
                   for e, t, _, _ in actions]
        objective += .5 * present * (payments.sum(axis=0) - benefit)
    answer = milp(objective, integrality=np.ones(len(actions)),
                  bounds=Bounds(minimums, caps), options={'mip_rel_gap': 0.},
                  constraints=LinearConstraint(np.asarray(rows), -np.inf, limits))
    if not answer.success:
        raise RuntimeError(answer.message)
    cases = []
    for branch, forecast in enumerate(likelihood):
        used = defaultdict(int)
        plan = no_action(('Low', 'High')[branch] + ' signal')
        for count, (e, t, mode, owner) in zip(np.rint(answer.x).astype(int), actions):
            if owner in (-1, branch):
                for cell in groups[e][used[e]:used[e] + count]:
                    plan.sites.append(dict(cell=cell, year=t, mode=mode))
                used[e] += count
        cases.append(records(plan, forecast))
    average = float(np.mean([x['total'] for x in cases]))
    assert abs(average - (B * CENTRAL.sum() + answer.fun)) < 1e-7
    assert max(max(x['cash']) for x in cases) <= K['annual_budget_bn'] + 1e-8
    for t in range(boundary):
        a, b = ([(x['cell'], x['mode']) for x in r['plan']['sites'] if x['year']==t]
                for r in cases)
        assert a == b
    return dict(year=reveal, accuracy=accuracy, cost=average, branches=cases)


def run():
    central, baseline = optimise('Evidence-weighted system', CENTRAL)
    site_only, site_cost = optimise('Civil sites only', CENTRAL, allow_pass=False, allow_dip=False)
    equal, _ = optimise('Equal-source forecast', P.mean(axis=0))
    single, _ = optimise('Intelligence director alone', P[3])
    ranked = [c['cell'] for c in ORDERED]
    n = int(K['annual_budget_bn'] / hard_cash(0, 'terms')[0])
    ranked_terms = Plan('Rank sites and finance to cap', [0]*T, None, 'cash',
                        [dict(cell=c, year=0, mode='terms') for c in ranked[:n]])
    cash = no_action('Rank sites and pay cash')
    units = int(K['annual_budget_bn'] / K['hardening_unit_bn'])
    for t in range(T):
        for cell in ORDERED[t*units:(t+1)*units]:
            if K['hardening_loss_reduction'] * cell['conditional_loss_m'] / 1000 * CENTRAL[t:].sum() >= K['hardening_unit_bn']:
                cash.sites.append(dict(cell=cell['cell'],year=t,mode='cash'))
    benchmarks = []
    for p in (no_action(), cash, single, equal, ranked_terms, central):
        r = records(p, CENTRAL)
        benchmarks.append(dict(name=p.name, sites=r['sites'], spend=r['spend'],
                               damage=r['damage'], cost=r['total'], extra=r['total'] - baseline))
    early = []
    for a in ACCURACIES:
        cases = []
        for lab, p in zip(('Low', 'High'), posterior(a)):
            plan, _ = optimise(lab, p)
            cases.append(records(plan, p))
        value = baseline - np.mean([x['total'] for x in cases])
        early.append(dict(year=2027, accuracy=a, value=float(value),
                          cost=float(baseline-value), branches=cases))
    adaptive = []
    for y in REVIEW_YEARS[1:]:
        for a in ACCURACIES:
            r = adaptive_sites(y, a)
            adaptive.append(dict(r, value=site_cost-r['cost']))
    committed = [r['cell'] for r in central.sites]
    fixed = adaptive_sites(2028, 1., locked=committed)
    # A wider regime spread from 2028 onward keeps the original forecast mean.
    severe_low, severe_high = .2 * CENTRAL.copy(), 1.8 * CENTRAL.copy()
    severe_low[0] = severe_high[0] = CENTRAL[0]
    wide = []
    for year in (2028, 2029):
        r = adaptive_sites(year, 1., low=severe_low, high=severe_high)
        wide.append(dict(r, value=site_cost-r['cost']))
    lock_wide = adaptive_sites(2028, 1., locked=committed, low=severe_low, high=severe_high)
    assert abs(lock_wide['cost'] - baseline) < 1e-8
    assert abs(adaptive_sites(2027, 1.)['cost'] - early[-1]['cost']) < 1e-8
    assert wide[0]['value'] > 0 and abs(wide[1]['value']) < 1e-8
    # A risk-aware version of the same finance-first rule gets the same low signal.
    low_rank = no_action('Risk-aware rank and finance')
    for cell in ORDERED[:n]:
        if K['hardening_loss_reduction'] * cell['conditional_loss_m'] / 1000 * LOW.sum() >= hard_cash(0, 'terms').sum():
            low_rank.sites.append(dict(cell=cell['cell'], year=0, mode='terms'))
    low_control = records(low_rank, LOW)
    low_control['extra'] = low_control['total'] - early[-1]['branches'][0]['total']
    assert low_control['extra'] >= -1e-8
    for a in adaptive:
        assert a['cost'] >= early[ACCURACIES.index(a['accuracy'])]['cost'] - 1e-7
        assert a['cost'] <= site_cost + 1e-7
    assert abs(site_cost - baseline) < 1e-8
    assert all(abs(x['value']) < 1e-8 for x in [early[0]] + [a for a in adaptive if a['accuracy']==.5])
    assert abs(fixed['cost'] - baseline) < 1e-8
    for a in ACCURACIES:
        values = [x['value'] for x in early+adaptive if x['accuracy']==a]
        assert all(x >= y - 1e-7 for x, y in zip(values, values[1:]))
    for y in REVIEW_YEARS:
        values = [x['value'] for x in early+adaptive if x['year']==y]
        assert all(x <= z + 1e-7 for x, z in zip(values, values[1:]))
    output = dict(benchmarks=benchmarks, baseline=baseline, site_baseline=site_cost,
                  early=early, adaptive=adaptive, fixed_perfect_2028=fixed,
                  multipliers=[.5,1.5], regime_prior=[.5,.5], wide=wide,
                  wide_multipliers=[.2,1.8], fixed_wide=lock_wide,
                  low_rank_control=low_control,
                  hurdles=[dict(spend=c, residual=baseline-c,
                                avoided=cost(no_action())-baseline+c)
                           for c in (0, 3.0, 5.0, 7.5)])
    (OUT/'information.json').write_text(json.dumps(output, indent=2)+'\n')
    write_csv(OUT/'benchmarks.csv', benchmarks)
    write_csv(OUT/'information_value.csv',
              (dict(year=r['year'], accuracy=r['accuracy'], value=r['value'], cost=r['cost'],
                    low_sites=r['branches'][0]['sites'],high_sites=r['branches'][1]['sites'])
               for r in early + adaptive))
    return output


if __name__ == '__main__':
    r = run()
    for row in r['benchmarks']:
        print(row['name'], round(row['cost'],4))
    for row in r['early'] + r['adaptive']:
        if row['accuracy'] in (.8,1.):
            print(row['year'], row['accuracy'], round(row['value'],5),
                  [(x['new_sites'], x['financed']) for x in row['branches']])
