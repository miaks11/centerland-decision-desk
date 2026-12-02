"""Independent but parallel accounting for the planner and the earlier image transcription."""
import csv
import json
import subprocess
import sys
import unittest
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs'


def read_csv(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


class PlannerEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((OUT/'planner_reference.json').read_text())
        cls.a=cls.data['analysis']
        cls.index={r['cell']:r for r in read_csv(ROOT/'data/planner_regions.csv')}

    def test_map_reconciliation(self):
        images={r['cell']:r for r in read_csv(ROOT/'data/regions.csv')}
        self.assertEqual(len(self.index),334)
        self.assertEqual(set(images)-set(self.index),{'AB12','M14','W2'})
        self.assertFalse(set(self.index)-set(images))
        different=[k for k in self.index if D(images[k]['value_m'])!=D(self.index[k]['value_m'])]
        self.assertEqual(len(different),22)
        self.assertTrue(all(images[k]['land']=='Mountain' and self.index[k]['land']=='Rural' for k in different))
        self.assertTrue(all(r['damage_probability_if_war']==images[k]['damage_probability_if_war'] for k,r in self.index.items()))
        stock=sum(D(r['value_m']) for r in self.index.values())
        conditional=sum(D(r['value_m'])*D(r['damage_probability_if_war'] or '0') for r in self.index.values())
        self.assertEqual((stock,conditional),(D('172100'),D('65567.5')))

    def test_treasury_and_cost(self):
        choice=self.a['plans']['Central']
        selected=[s['cell'] for s in choice['sites']]
        self.assertEqual(len(set(selected)),22)
        old=json.loads((OUT/'analysis.json').read_text())['plans']['Central']['sites']
        self.assertEqual(choice['sites'],old)
        removed=sum(D(self.index[k]['conditional_loss_m']) for k in selected)/D(2000)
        self.assertEqual(removed,D('16.48'))
        raw=read_csv(ROOT/'files/Centerland_Planner_Finance.csv')
        self.assertEqual(len(raw),5)
        for t,year in enumerate(raw):
            self.assertEqual(D(year['site_instalments']),D('1.452'))
            self.assertEqual(D(year['healthcare_retained']),1)
            self.assertAlmostEqual(float(year['damage']),float((D('65.5675')-removed)*D(str(self.a['forecast'][t]['linear']))),places=9)
        self.assertAlmostEqual(choice['total'],55.56039250614441,places=9)
        self.assertAlmostEqual(self.a['plans']['No action']['total']-choice['total'],8.95574674817948,places=9)

    def test_decision_values_and_monte_carlo(self):
        data=self.data
        low=data['information']['early'][-1]['branches'][0]['total']
        self.assertAlmostEqual(low,30.99964320040168,places=9)
        self.assertAlmostEqual(data['information']['low_rank_control']['total']-low,.120,places=9)
        self.assertAlmostEqual(data['intelligence_budget']['results'][-1]['ceiling'],.114,places=9)
        self.assertAlmostEqual(data['information']['wide'][0]['value'],.0408324391042,places=9)
        limits=data['catalogue']['thresholds'][1]
        self.assertAlmostEqual(limits['central_loss_limit_entire_band'],49.8070591728,places=9)
        simulated=data['simulation'];primary=simulated['rows'][0]
        self.assertEqual(simulated['n'],1048576)
        self.assertLess(primary['lo'],self.a['plans']['Central']['total'])
        self.assertGreater(primary['hi'],self.a['plans']['Central']['total'])

    def test_standalone_on_both_maps(self):
        for basis,cost in [('planner',55.56039250614441),('printed',54.527229030077166)]:
            cmd=[sys.executable,str(ROOT/'files/Centerland_Model.py'),'--map',basis]
            result=json.loads(subprocess.check_output(cmd))
            self.assertEqual(result['map_basis'],basis)
            self.assertAlmostEqual(result['objective_bn'],cost,places=9)


if __name__=='__main__':
    unittest.main(verbosity=2)
