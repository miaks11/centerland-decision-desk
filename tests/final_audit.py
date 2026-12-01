"""Independently reconcile the published maps, treasury, and proposal hurdle."""
import csv
import json
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def audit():
    out = ROOT / 'outputs'
    files = ROOT / 'files'
    regions = list(csv.DictReader((ROOT / 'data' / 'regions.csv').open()))
    source = json.loads((out / 'analysis.json').read_text())
    schedules = list(csv.DictReader((out / 'site_schedule.csv').open()))
    chosen = [row for row in schedules if row['policy'] == 'Central']
    region_index = {r['cell']: r for r in regions}
    assert len(regions) == len(region_index) == 337
    assert (ROOT/'data/regions.csv').read_bytes() == (files/'Centerland_Regional_Data.csv').read_bytes()
    assert sum(D(r['value_m']) for r in regions) == D('169100')

    def exposure(r):
        return D(r['value_m']) * D(r['damage_probability_if_war'] or '0') / 1000

    gross = sum(map(exposure, regions))
    assert gross == D('64.5175')
    assert all(abs(exposure(r) * 1000 - D(r['conditional_loss_m'])) < D('.000001') for r in regions)
    assert len(chosen) == len({row['cell'] for row in chosen}) == 22
    avoided = sum(exposure(region_index[row['cell']]) for row in chosen) / 2
    assert avoided == D('16.48')
    probability = [D(str(row['linear'])) for row in source['forecast']]
    payment = D(22) * D('.300') * D('1.10') / 5
    assert payment == D('1.452') and D('1.5') - payment == D('.048')
    damage = (gross - avoided) * sum(probability)
    cost = damage + 5 * payment
    assert abs(cost - D(str(source['plans']['Central']['total']))) < D('.00000001')
    no_action = gross * sum(probability)
    scope = json.loads((out / 'catalogue_screen.json').read_text())
    for line in scope['thresholds']:
        s = D(str(line['spend']))
        assert abs(cost-s-D(str(line['residual_limit']))) < D('.00000001')
        assert abs(no_action-cost+s-D(str(line['avoidance_required']))) < D('.00000001')
    assert source['plans']['Central']['annual']['healthcare_retained'] == [1]*5
    return dict(cells=len(regions), stock_bn='169.100', conditional_loss_bn=str(gross),
                net_avoided_if_war_bn=str(avoided), annual_payment_bn=str(payment),
                annual_headroom_bn='.048', five_year_cost_bn=f'{cost:.8f}',
                five_year_expected_saving_bn=f'{no_action-cost:.8f}',
                checks=['regional identity and value','cell exposure recomputed from raw fields',
                        '22 distinct matches from published schedule','decimal treasury and losses',
                        'aggregate thresholds','hospital appropriation'])


if __name__ == '__main__':
    result = audit()
    (ROOT/'outputs/final_audit.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
