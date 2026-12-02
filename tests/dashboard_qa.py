"""Real local Chromium tests for offline recalculation, map, downloads and the live Python optimiser."""
import argparse,csv,io,json,os,socket,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
def run(browser_path=None,capture=False,capture_exact=False):
    result=json.loads((ROOT/'outputs/planner_reference.json').read_text())['analysis'];checks=[];errors=[]
    def check(v,name):
        if not v:raise AssertionError(name)
        checks.append(name)
    with sync_playwright() as pw:
        opt={'headless':True,'args':['--no-sandbox']}
        if browser_path:opt['executable_path']=str(Path(browser_path).resolve())
        browser=pw.chromium.launch(**opt);pg=browser.new_page(viewport={'width':1340,'height':915},device_scale_factor=2 if capture or capture_exact else 1);pg.on('pageerror',lambda e:errors.append(str(e)))
        pg.goto((ROOT/'files/Centerland_Dashboard.html').as_uri());get=lambda:pg.evaluate('window.currentDecision')
        check(get()['n']==22 and abs(get()['total']-result['plans']['Central']['total'])<1e-8,'offline schedule and cost match exact central model')
        check(abs(pg.evaluate('window.livePatternMean')-get()['total'])<1e-8,'live 32-state loss distribution reconciles to the analytical mean')
        if capture:
            pg.screenshot(path=str(ROOT/'assets/dashboard-overview.png'))
            pg.locator('.dashboard .stack article').first.screenshot(path=str(ROOT/'assets/dashboard-central.png'),scale='device')
        pg.locator('#mult').fill('0.5');pg.locator('#run').click();check(get()['n']==8 and get()['total']<float(result['plans']['Half optimum']['regret']['Half'])+result['benchmarks']['Half']+1e-7,'live half-risk search selects eight and reconciles to full scenario optimum')
        if capture:pg.locator('.dashboard .stack article').first.screenshot(path=str(ROOT/'assets/dashboard-half.png'))
        pg.locator('[data-tab=stress]').click()
        check(pg.locator('#reportPrices tbody tr').last.locator('td').all_text_contents()==['100%','$205m','$114m'],'funded report and gross value are distinguished in the published scenario')
        check('$41m' in pg.locator('#stagedPlans').inner_text() and '22 already signed' in pg.locator('#stagedPlans').inner_text(),'decision-timing reference scenarios show the effect of signed contracts')
        pg.locator('[data-tab=decision]').click()
        pg.locator('#reset').click();pg.locator('[data-tab=evidence]').click();initial=pg.locator('#w4').inner_text()
        pg.locator('input[data-i="4"][data-j="2"]').fill('4');check(pg.locator('#w4').inner_text()!=initial,'changing a credibility grade recomputes source weight')
        pg.select_option('#pool','manual')
        for t in range(5):pg.locator('#p'+str(t)).fill('0')
        pg.locator('#applyEvidence').click();check(get()['n']==0 and abs(get()['total'])<1e-9,'manual zero conflict risk changes choice to no investment')
        pg.locator('#reset').click();pg.locator('[data-tab=evidence]').click();pg.select_option('#pool','log');pg.locator('#applyEvidence').click();check(abs(get()['year'][0]['war']-result['forecast'][0]['log'])<1e-9,'logarithmic pooling reconciles to Python')
        pg.locator('#reset').click();pg.locator('[data-tab=atlas]').click();pg.select_option('#layer','review');pg.select_option('#cell','J3')
        check(pg.locator('#map [data-cell]').count()==334 and '$200m' in pg.locator('#region').inner_text(),'map includes all regions and corrected rural overlap')
        pg.locator('#map [data-cell="D13"]').click();check('40.0%' in pg.locator('#region').inner_text(),'clicking the map shows the official D13 hazard')
        pg.locator('[data-tab=stress]').click();check('1,048,576' in pg.locator('#tailnote').inner_text() and '32 war/no-war' in pg.locator('#liveTail').inner_text(),'published and live distributions are labelled and displayed')
        pg.locator('[data-tab=decision]').click()
        with pg.expect_download() as event:pg.locator('#csv').click()
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'ledger.csv';event.value.save_as(path);rows=list(csv.DictReader(path.open()));check(len(rows)==5 and abs(sum(float(z['cash']) for z in rows)-7.26)<1e-6,'CSV export contains the five visible ledger rows')
        pg.set_viewport_size({'width':390,'height':844});check(pg.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),'mobile viewport has no horizontal page overflow')
        pg.set_viewport_size({'width':1340,'height':915})
        with socket.socket() as so:so.bind(('127.0.0.1',0));port=so.getsockname()[1]
        process=subprocess.Popen([sys.executable,str(ROOT/'serve.py'),'--port',str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            url=f'http://127.0.0.1:{port}'
            for _ in range(80):
                try:urllib.request.urlopen(url+'/api/status',timeout=.3).read();break
                except OSError:time.sleep(.10)
            # The browser sees a hosted origin. Forward only this origin to the live QA service.
            def forward(route):
                live_url=url+route.request.url.removeprefix('https://centerland.test')
                route.fulfill(response=route.fetch(url=live_url))
            pg.route('https://centerland.test/**',forward)
            pg.goto('https://centerland.test/');pg.locator('#exact:enabled').wait_for(timeout=10000);pg.locator('#exact').click();pg.get_by_text('Full annual Python solution',exact=True).wait_for(timeout=90000)
            check(get()['n']==22 and abs(get()['score']-result['plans']['Central']['total'])<1e-7,'local exact service reaches the independently reconciled baseline')
            if capture or capture_exact:
                pg.set_viewport_size({'width': 1560, 'height': 950})
                pg.evaluate('window.scrollTo(0, 0)')
                pg.screenshot(path=str(ROOT/'assets/dashboard-full-python.png'),
                              animations='disabled', full_page=True)
                pg.set_viewport_size({'width': 1340, 'height': 915})
            pg.locator('#first_year_cut').fill('.25')
            pg.locator('#run').click()
            check(abs(get()['total']-56.47604267773388)<1e-7,'optimised early-start control under a one-year budget cut')
            pg.locator('#exact').click()
            pg.get_by_text('Full annual Python solution',exact=True).wait_for(timeout=90000)
            check(get()['n']==21 and abs(get()['total']-56.07965300100777)<1e-7,'Python schedules later starts under the same one-year budget cut')
            pg.locator('#reset').click()
            pg.locator('#health').fill('.25');pg.locator('summary',has_text='Investment and risk').click();pg.locator('#risk').fill('.2');pg.locator('#shadow').fill('.4');pg.locator('#stable').fill('.3');pg.locator('#effect').fill('.55');pg.locator('#site').fill('.28');pg.locator('#scale').fill('1.1');pg.locator('#oil').check()
            pg.locator('#run').click();restricted=get()['score'];pg.locator('#exact').click();pg.get_by_text('Full annual Python solution',exact=True).wait_for(timeout=90000)
            check(get()['score']<=restricted+1e-7 and max(r['cash'] for r in get()['year'])<=2.100001,'custom prices, severity, risk preferences, oil and health solve within budget; full model bounds browser menu')
        finally:process.terminate();process.wait(timeout=8)
        check(not errors,'no JavaScript runtime errors');browser.close()
    return dict(status='passed',count=len(checks),checks=checks)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--browser');a.add_argument('--capture',action='store_true');a.add_argument('--capture-exact',action='store_true');a=a.parse_args()
    r=run(a.browser,a.capture,a.capture_exact);(ROOT/'outputs/browser_audit.json').write_text(json.dumps(r,indent=2));print(r['count'],'browser and service checks passed')
