"""Aggregate fiscal tests for omitted options. Amounts are in $bn."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs'


def screen(study=None):
    if study is None:
        study = json.loads((OUT / 'analysis.json').read_text())
    reference = study['plans']['Central']
    baseline = study['plans']['No action']['damage']
    # Case pp. 23–27 and 31–32. Price and annual O&M, before support or accessories.
    prices = [
        ('Air-defence battery', .400, .050),
        ('Fighter squadron', 1.500, .300),
        ('Tank company', .300, .020),
        ('Interceptor drone', .020, 0),
        ('Radar network', .300, .050),
        ('Drone factory', .600, 0),
        ('Runway construction, ordinary terrain', 1.000, 0),
        ('Runway construction, mountain terrain', 1.400, 0),
    ]
    rows = []
    for label, purchase, operating in prices:
        cash_now = purchase + operating
        terms_year = purchase * 1.1 / 5 + operating
        rows.append(dict(option=label, upfront=cash_now, terms_per_year=terms_year,
                         five_year_cash=purchase+5*operating,
                         feasible_cash_now=cash_now<=1.5, fits_current_headroom=terms_year<=.048))
    saved = baseline-reference['total']
    thresholds = [
        dict(spend=spend, residual_limit=reference['total']-spend,
             avoidance_required=saved+spend, share_of_unprotected_loss=(saved+spend)/baseline)
        for spend in (3.,5.,7.5)
    ]
    # A fixed portfolio with central damage D costs S + kD at risk scale k.
    # The best civil bill is a minimum of such lines and is concave in k.
    # The difference is convex, so its maximum is attained at an endpoint.
    low, high = .5, 1.5
    for row in thresholds:
        limits = [(study['benchmarks'][case] - row['spend']) / k
                  for case, k in [('Half', low), ('High', high)]]
        row['loss_limit_at_half'], row['loss_limit_at_high'] = limits
        row['central_loss_limit_entire_band'] = min(limits)
        row['binding_multiplier'] = (low, high)[limits.index(min(limits))]
    assert sum(not row['feasible_cash_now'] for row in rows) == 1
    assert thresholds[-1]['residual_limit'] < reference['damage']
    return dict(reference_total=reference['total'], unprotected_damage=baseline, rows=rows,
                thresholds=thresholds, current_headroom=.048, annual_budget=1.5)


if __name__ == '__main__':
    report = screen()
    (OUT / 'catalogue_screen.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Aggregate catalogue price and break-even screen written.')
