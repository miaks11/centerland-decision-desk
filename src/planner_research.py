"""Re-run the published map's economic experiments in an isolated output directory."""
import csv
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs'


def calculate():
    import model as m
    from analysis import generate
    from catalogue_screen import screen
    from information import run as information
    from intelligence_budget import run as price_information
    from simulation import run as simulate
    assert m.MAP_BASIS == 'planner'
    source = generate()
    information()
    signal = json.loads((m.OUT / 'information.json').read_text())
    prices = price_information()
    simulation = simulate(source)
    analysis = json.loads((m.OUT / 'analysis.json').read_text())
    return dict(analysis=analysis, simulation=simulation, information=signal,
                intelligence_budget=prices, catalogue=screen(analysis))


def rebuild():
    with tempfile.TemporaryDirectory(prefix='centerland-planner-') as temporary:
        env = dict(os.environ, CENTERLAND_RESULTS_DIR=temporary, CENTERLAND_MAP_BASIS='planner',
                   OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
        subprocess.run([sys.executable, __file__, '--isolated'], check=True, env=env)
        result = json.loads((Path(temporary) / 'reference.json').read_text())
        output = OUT / 'planner_reference.json'
        output.write_text(json.dumps(result, separators=(',', ':'), allow_nan=False))
        (ROOT / 'files/Centerland_Planner_Finance.csv').write_bytes((Path(temporary)/'annual_finance.csv').read_bytes())
        return result


if __name__ == '__main__':
    if '--isolated' in sys.argv:
        from analysis import plain
        result = calculate()
        (Path(os.environ['CENTERLAND_RESULTS_DIR']) / 'reference.json').write_text(
            json.dumps(result, default=plain, allow_nan=False))
    else:
        result = rebuild()
        print('Official planner:',result['analysis']['map']['rows'],'regions;',
              result['analysis']['plans']['Central']['total'],'five-year cost ($bn).')
