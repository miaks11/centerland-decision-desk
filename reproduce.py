"""Rebuild the entire numerical and documentary submission from the audited case data."""
import argparse,csv,json,os,shutil,subprocess,sys
from pathlib import Path
# A small fixed BLAS thread count avoids platform-dependent scheduling overhead.
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'tests')]
def write(path,data):path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--case-pdf',type=Path,help='Original 31-page screenshot attachment for the optional independent map audit.')
    ap.add_argument('--browser',type=Path,help='Path to a Chromium executable for browser and local-solver tests.')
    ap.add_argument('--test-browser',action='store_true',help='Use Playwright-installed Chromium.')
    ap.add_argument('--refresh-screenshot',action='store_true',help='Capture local browser screens for software verification. The judged slide uses its documented public-run capture.')
    ap.add_argument('--pptx',action='store_true',help='Rebuild the editable PowerPoint with Node and PptxGenJS.')
    a=ap.parse_args();out=ROOT/'outputs';files=ROOT/'files';files.mkdir(exist_ok=True);out.mkdir(exist_ok=True)
    if a.case_pdf:
        from review_map import review
        review(a.case_pdf)
    import model as m
    from analysis import generate
    from comparisons import run as compare
    from information import run as information
    from intelligence_budget import run as price_intelligence
    from catalogue_screen import screen
    from final_audit import audit as final_audit
    from simulation import run as simulate
    from build_dashboard import render
    from slides import mk
    from documents import appendix,oral,instructions
    from export_python import build
    if a.case_pdf:
        from audit_maps import run
        write(out/'pixel_audit_summary.json',run(a.case_pdf))
    print('Solving the investment, Pareto and regret problems.',flush=True)
    r=generate();compare(r);information()
    write(out/'intelligence_budget.json',price_intelligence())
    print('Simulating paired losses and testing recovery and joint shocks.',flush=True)
    simulate(r)
    from planner_research import rebuild as rebuild_planner
    rebuild_planner()
    subprocess.run([sys.executable,str(ROOT/'src/budget_benchmarks.py')],check=True)
    shutil.copyfile(ROOT/'data/planner_regions.csv',files/'Centerland_Planner_Regions.csv')
    render()
    shutil.copyfile(ROOT/'data/regions.csv',files/'Centerland_Regional_Data.csv')
    shutil.copyfile(out/'annual_finance.csv',files/'Centerland_Annual_Finance.csv');build()
    if a.test_browser or a.browser or a.refresh_screenshot:
        from dashboard_qa import run as test_browser
        write(out/'browser_audit.json',test_browser(a.browser,a.refresh_screenshot))
    write(out/'catalogue_screen.json',screen())
    write(out/'final_audit.json',final_audit())
    appendix();oral();instructions();mk()
    if a.pptx:
        subprocess.run(['node',str(ROOT/'src/powerpoint_portable.cjs'),str(files/'Centerland_Presentation.pptx')],check=True)
    if (files/'Centerland_Presentation.pptx').exists():
        from slides_qa import run as slide_audit
        write(out/'presentation_audit.json',slide_audit(files/'Centerland_Presentation.pptx'))
    from audit import run as audit
    subprocess.run([sys.executable,str(ROOT/'tests/review_qa.py')],check=True)
    subprocess.run([sys.executable,str(ROOT/'tests/planner_qa.py')],check=True)
    verify=audit();write(out/'audit_results.json',verify)
    print(f"{verify['count']} independent checks passed. See files/ and outputs/.")
if __name__=='__main__':main()
