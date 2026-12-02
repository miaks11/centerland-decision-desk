"""Technical appendix, speaking handbook and official submission instructions."""
from pathlib import Path
from xml.sax.saxutils import escape
import csv,json,math
from collections import Counter,defaultdict
import numpy as np
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,KeepTogether,Image
from reportlab.pdfgen import canvas
from graphics import INK,TEAL,MUTED,GOLD,LIGHT,LINE,PAPER
from model import ROOT,OUT,DATA
from slides import load,num,cash,pct
from defence_content import SPEECH,GLOSS,QUESTIONS
FILES=ROOT/'files';n=0
def hx(c):return colors.HexColor(c)
def style(name,font,size,lead,color=INK,**kwargs):
    return ParagraphStyle(name,fontName=font,fontSize=size,leading=lead,textColor=hx(color),**kwargs)
styles={'title':style('title','Times-Roman',25,29,spaceAfter=8),'intro':style('intro','Body',11.4,16,MUTED,spaceAfter=9),
'body':style('body','Body',10.1,14.15,spaceAfter=6),'head':style('head','Bold',12.5,16,TEAL,spaceBefore=6,spaceAfter=4),
'small':style('small','Body',8.8,12.1,MUTED,spaceAfter=5),'label':style('label','Bold',8.7,12,TEAL,spaceAfter=6),
'box':style('box','Bold',11.1,15.3,INK),'td':style('td','Body',9,11.7),'th':style('th','Bold',8.7,11.6,'#FFFFFF'),
'qa':style('qa','Bold',11,14,TEAL,spaceBefore=5,spaceAfter=4)}
def para(t,k='body'):return Paragraph(escape(str(t)).replace('\n','<br/>'),styles[k])
class Book:
    def __init__(self,name,title):self.path=FILES/name;self.title=title;self.story=[];self.pages=0
    def page(self,tag,title,sub=''):
        if self.pages:self.story.append(PageBreak())
        self.pages+=1
        if self.title=='Technical appendix' and 2 <= self.pages <= 17:
            tag += ' / PRINTED-MAP REPLICATION'
        self.story.extend([para(tag.upper(),'label'),para(title,'title')])
        if sub:self.story.append(para(sub,'intro'))
    def p(self,t,k='body'):self.story.append(para(t,k))
    def h(self,t):self.p(t,'head')
    def box(self,t):
        table=Table([[para(t,'box')]],colWidths=[496],hAlign='LEFT')
        table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),hx(LIGHT)),('LEFTPADDING',(0,0),(-1,-1),11),('RIGHTPADDING',(0,0),(-1,-1),11),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8)]));self.story.extend([table,Spacer(1,8)])
    def table(self,headers,rows,ws):
        table=Table([[para(t,'th') for t in headers]]+[[para(t,'td') for t in row] for row in rows],colWidths=ws,hAlign='LEFT',repeatRows=1)
        table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),hx(INK)),('ROWBACKGROUNDS',(0,1),(-1,-1),[hx('#F3F5EE'),colors.white]),('LINEBELOW',(0,0),(-1,-1),.3,hx(LINE)),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]));self.story.extend([table,Spacer(1,7)])
    def save(self):
        def frame(c,d):
            w,h=A4;c.setFillColor(hx(PAPER));c.rect(0,0,w,h,fill=1,stroke=0);c.setFillColor(hx(TEAL));c.setFont('Bold',8.5);c.drawString(43,h-29,'BARTLEY & ASSOCIATES     /     CENTERLAND');c.drawRightString(w-45,h-29,self.title.upper());c.setStrokeColor(hx(LINE));c.line(43,h-39,w-44,h-39);c.line(43,38,w-44,38);c.setFillColor(hx(MUTED));c.setFont('Body',8);c.drawString(43,23,'Economics World Cup 2026 Finals   /   2027–31');c.drawRightString(w-45,23,f'{d.page:02d}');c.setTitle(self.title);c.setAuthor('Bartley & Associates | Centerland case analysis')
        doc=SimpleDocTemplate(str(self.path),pagesize=A4,rightMargin=43,leftMargin=43,topMargin=50,bottomMargin=46,title=self.title)
        def deterministic(*a,**kw):kw['invariant']=1;return canvas.Canvas(*a,**kw)
        doc.build(self.story,onFirstPage=frame,onLaterPages=frame,canvasmaker=deterministic)
def appendix():
    r,mc,x=load();ps=r['plans'];p=ps['Central'];a=p['annual'];f=r['forecast'];h=r['health'];m=r['map'];s=mc['rows'][0];u=r['uncertainty']
    book=Book('Centerland_Technical_Appendix.pdf','Technical appendix');b=book
    official=json.loads((OUT/'planner_reference.json').read_text())
    oa=official['analysis'];oc=oa['plans']['Central'];oz=oa['plans']['No action']
    b.page('A1 / Judged figures','What the 22-site plan buys','Primary results use the organiser’s 334-region Centerland Defence Planner. The independent reading of the printed maps remains available for replication.')
    b.box('Finance 22 civilian sites in 2027, preserve the annual $1bn hospital budget and decline the refinery contract. The five-year expected net saving is $8.95575bn.')
    b.table(['Five-year account ($bn)','No investment','22 sites'],[['Opening asset stock','172.100','172.100'],['Loss conditional on war','65.5675','49.0875'],['Expected physical damage',num(oz['damage'],5),num(oc['damage'],5)],['Government spending','0.00000','7.26000'],['Cash plus expected damage',num(oz['total'],5),num(oc['total'],5)],['Largest annual payment','0.000','1.452']],[248,124,124])
    b.h('Why two sets of figures appear in this appendix')
    b.p('The organiser released a working planner after the original maps. It classifies 22 more mountainous cells as rural land and omits three thin border cells counted in our independent transcription. Both sources have identical hazards for all 334 common cells. All 22 selected locations and their instalments agree.')
    b.p('Slides 1–10, the public app default, standalone Python default, and A19–A21 use the official planner. A2–A17 preserve the separately labelled 337-region printed-map replication, including its simulations, benchmark and diagnostic tests. Use the map selector to reproduce either account. A18 contains the permitted supplementary links.')
    b.h('Where to verify the primary run')
    b.p('The regional register and annual ledger are Centerland_Planner_Regions.csv and Centerland_Planner_Finance.csv. The complete official solve, frontier, risk experiments and simulated distribution are in outputs/planner_reference.json. Page A21 summarises the source reconciliation, alternatives and fiscal ledger.')
    b.page('A2  /  Q1','Credibility without a forecasting history','Case pp. 10–13 provide five forecasts and the arguments behind them. All grades and weighting rules below are analytical judgements.')
    b.table(['Source','Access','Expertise','Indep.','Evidence','Bias checks','Relevance','Weight'],[[s['source']]+s['scores']+[pct(r['weights'][j],2)] for j,s in enumerate(r['rubric']['sources'])],[83,50,61,48,66,65,67,56])
    b.p('Give each criterion equal importance. Grade 0 means no affirmative support or a direct conflict, 1 weak or indirect, 2 mixed, 3 substantial with qualifications and 4 strong and direct. An independence grade measures distance from financial or institutional incentives. Bias checks measure whether a source acknowledges evidence pointing the other way.')
    b.box('For source s, take g[s] = exp(∑ a[j] log(1 + grade[s,j])). The dimension weights a sum to one. Set w[s] = g[s] / ∑ g. Adding one lets a conflicted source contribute information. Equal dimension weights and the 0–4 mapping can be challenged.')
    for name,why in [
        ('Public','Long peace and 72% opposition among neighbouring citizens are observable. A poll of preferences offers little access to leadership decisions.'),
        ('General','The 45,000-person exercise is direct near-term evidence. Command expertise is strong, but an institutional readiness mandate can bias interpretation.'),
        ('Finance','The minister knows that 58% of trade is with neighbours and heard private doubts from the prime minister. Economic deterrence is plausible but imperfect.'),
        ('Intelligence','A reported 2029 capability change and little immediate preparation give dated, relevant information. The underlying intelligence cannot be independently inspected.'),
        ('Industry','A supplier sees suspended talks and a 35% increase in spending. Replacement orders explain part of it, and a larger budget directly serves its commercial interest.')]:
        b.h(name);b.p(why)
    b.p('The six individual rationales for every source are in data/rubric.json and the dashboard’s forecast-evidence tab.','small')
    b.page('A3  /  Q1','Pooling, uncertainty and new evidence','Each year is a separate war-onset estimate. The case supplies no labelled outcomes, base-rate sample or independently measured signal likelihoods.')
    b.table(['Year','Linear','Log odds','Equal','Grades only, 90%','Grades + odds, 90%'],[[q['year'],pct(q['linear']),pct(q['log']),pct(q['equal']),pct(q['rating_low'],1)+'–'+pct(q['rating_high'],1),pct(q['joint_low'],1)+'–'+pct(q['joint_high'],1)] for q in f],[50,62,68,62,114,140])
    b.p('The linear pool is ∑w[s]p[s,t]. The logarithmic pool is logistic(∑w[s]logit(p[s,t])), equivalent to normalising the weighted geometric probabilities of war and peace. Its lower probabilities flow from the small source estimates on an odds scale. Both paths select 22 sites. The decision uses the linear pool because it preserves the weighted mean of the directly solicited event probabilities.')
    b.p('In 65,536 seeded draws, each grade moves −1, 0 or +1 with probabilities 0.25, 0.50 and 0.25, clipped at 0 and 4. Criterion weights are drawn from Dirichlet(6,6,6,6,6,6), common to all sources in a draw. The broader range adds a shared N(0,0.35²) and a source N(0,0.20²) error to all five annual log odds. These are modelling distributions. Clipping at grade boundaries and the logit transform can shift their means. The central forecast remains the declared point estimate.')
    b.table(['Omit source','Largest shift, pp','2027','2031','Best decision','Fixed-plan regret'],[[v['source'],num(v['max_shift_pp']),pct(v['forecast'][0],1),pct(v['forecast'][-1],1),v['best'],cash(max(0,v['regret']),3)] for v in r['influence']],[84,83,64,64,95,106])
    b.h('A transparent Bayesian sensitivity')
    b.p(f"Odds after new evidence = prior odds × likelihood ratio (LR). For 2027 the {pct(f[0]['linear'])} prior becomes {pct(f[0]['lr_half'])} at LR 0.5 or {pct(f[0]['lr_double'])} at LR 2. A credible independent LR would justify an update. The case offers none, and the existing signals already inform the sources. No hypothetical LR enters the central cost.")
    b.page('A4  /  Q5','Auditing the regional economic map','Case pp. 1, 15–19 and 25. The reviewed A–AF by 1–16 grids are the primary source transcription. The separate pixel audit can be repeated on the supplied screenshot attachment.')
    groups=defaultdict(list)
    for cell in r['regions']:groups[cell['land']].append(cell)
    b.table(['Land type','Cells','Asset stock ($bn)','Loss if war ($bn)'],[[k,len(v),num(sum(c['value_m'] for c in v)/1000,3),num(sum(c['conditional_loss_m'] for c in v)/1000,3)] for k,v in sorted(groups.items())]+[['Total',337,'169.100','64.5175']],[137,67,132,160])
    b.p('Use the highest visible economic category once. For the 95 former mountain readings, isolate the interior of each source cell. A neutral patch lies within seven digital levels per RGB channel of (139,139,139). A centre must lie inside a complete 5×5 patch. Twelve or more qualifying centres provide affirmative rural-fill evidence. Thirty-seven cells meet the test. Retain $50m where the evidence is weaker; all 95 prior readings and per-cell counts remain available. The contour-overlap field in the audit describes the former mountain subset only.')
    b.p('The 337 records include 17 thin-edge cells and 21 zero-value rivers with no official numeric hazard. Only the latter have blank probabilities. Independent source controls are the ten capital cells ($32bn), L7 forest ($100m), J13 and J16 rural ($200m each), and runway footprints of three and two cells. Visible colour mode agrees with 283 economic and 324 threat readings. All six bridges use a river-coloured background.')
    b.table(['Interpretation','Conditional loss','Optimal civil policy','Five-year cost'],[[v['name'],num(v['conditional'],4),v['best'],num(v['cost'],3)] for v in x['maps']],[212,93,111,80])
    b.p('Boundary exclusion is an audit stress. The official base grants partial cells full value. The civil optimiser is solved again under all four interpretations.','small')
    b.page('A5  /  Q2–Q5','What the optimiser proves','Case pp. 13, 20, 27 and 29–34. SciPy’s mixed-integer solver uses HiGHS. The objective is programme cash plus expected damage within five annual constraints.')
    b.h('Exposure and the unit of account')
    b.p('Set e[i] = asset value × its damage probability given war. National exposure B = ∑e[i] = $64.5175bn. For year t let d be diplomacy (0/1), f the pass residual factor, h[i] the installed hardening indicator. Expected physical loss is p[t](1−0.15d[t]) f[t] ∑e[i](1−0.50h[i,t]). Summing this loss and actual cash over five years gives case cost. A $3.2bn capital cell at q=40% contributes $1.28bn conditional exposure, or $251.30m of expected 2027 loss before hardening.')
    b.h('The search space')
    b.p('Choose an integer count of reinforcements in each equal-exposure group, year and payment mode. Counts across years cannot exceed the number of unique eligible positive-value cells. Choose five annual diplomacy indicators. Enumerate no pass or a pass beginning in 2027–29 with cash or three-year financing. The base requires the full project completed and all instalments recognised by 2031. Starting in 2030 or 2031 yields at most two years of benefits. At the central path even a 2030 start saves only B × (0.05p2030 + 0.10p2031), below $2bn and below its $3bn principal.')
    b.p('For each pass choice set H[t] equal to total conditional avoided loss from active sites. To combine it with diplomacy use z=dH. Bound it with 0 ≤ z ≤ H, z ≤ Ud and z ≥ H−U(1−d), where U is an upper bound on H. The remaining economic loss is linear in H,d,z. A site can be screened out when even its best possible benefit is below its price. The spending-swing objective disables that screen so a smoothing benefit can enter.')
    b.h('Scope of the numerical certificate')
    b.p('Annual cash constraints apply to purchase payments, operating costs and talks. Identical sites use row then column order for ties. Central, worst-case and minimax-regret solves request a zero relative MIP gap. Each reconstructed schedule must match its solver objective within 0.000001bn. Independent enumeration checks a smaller instance. The proof is conditional on the civil decision set, horizon, map and assumptions. Whole-catalogue military optimality remains unproven.')
    b.box('Central calculation: $7.26bn + $48.0375bn × 0.9839652153 = $54.52723bn. No action: $64.5175bn × 0.9839652153 = $63.48298bn.')
    b.page('A6  /  Q2','The investment catalogue and site register','Case pp. 20 and 23–32. The fiscal audit covers every catalogue family, including the national pass. All military unit counts in the recommended appropriation are zero.')
    b.table(['Decision','Upfront / operating per year ($bn)','Economic evaluation available'],[
        ['Site hardening','0.300 / 0','Each civil contract and payment date in the optimiser.'],
        ['Fixed pass','3.000 / none specified','National benefit ramps 5%, 10%, 15%. Three financed payments of 1.100.'],
        ['Diplomacy','1.000 per active year','Any subset of the five years; 15% relative onset reduction.'],
        ['Air-defence battery','0.400 / 0.050','Five-year cash benchmark 0.650 per unit.'],
        ['Fighter squadron','1.500 / 0.300','Five-year cash benchmark 3.000 before supporting works.'],
        ['Tank company','0.300 / 0.020','Five-year cash benchmark 0.400 per unit.'],
        ['Interceptor drone','0.020 / 0','Factory prerequisite makes the standalone return incomplete.'],
        ['Drone factory','0.600 / 0','Two-year delay; infrastructure alone has no direct saving.'],
        ['Radar network','0.300 / 0.050','Five-year cash benchmark 0.550; complementary benefit.'],
        ['Runway capacity','1.000 per new region','Mountain surcharge 40%. Converted regions take airport value of 1.200; even a higher-value site is reclassified.']],[104,141,251])
    b.p('Five-year per-unit costs assume upfront acquisition in 2027 and include all five years of stated operation. The official catalogue supplies spatial and coordination rules, so a complete joint military comparison is in principle model-dependent and economically meaningful. This analysis audits their fiscal costs; it does not calculate operational placements or count overlapping coverage as a saving. To beat the central policy at $7.50bn of spending, any competing offer must leave less than $47.02723bn of five-year expected damage.')
    lookup={v['cell']:v for v in r['regions']};cats=defaultdict(list)
    for z in p['sites']:cats[lookup[z['cell']]['site']].append(z['cell'])
    b.table(['Civilian facility','Reinforced map cells, January 2027'],[[k.title(),', '.join(v)] for k,v in cats.items()],[135,361])
    b.page('A7  /  Q3–Q4','Funding commitments, diplomacy and oil','Dollar figures in this ledger are billions. All 22 works enter service in 2027 and use the one-time 10% instalment surcharge.')
    b.table(['Year','Principal','Fee','Operating','Core budget','Spare','Hospital kept','Expected damage'],[[y,num(a['site_principal_paid'][t],3),num(a['site_finance_fee_paid'][t],3),'0', '1.500','0.048','1.000',num(a['damage'][t],3)] for t,y in enumerate(r['years'])]+[['Five years','6.600','0.660','0','7.500','0.240','5.000',num(p['damage'],3)]],[56,61,53,61,69,54,75,67])
    b.p('No debt remains after 2031, no annual budget rollover is used and no external finance is required. A cash-only site costs $0.30bn at purchase. A site bought in year t on terms pays $0.33bn divided by the remaining years. Operations, when specified for a catalogue item, start on purchase and are paid separately. The chosen sites have zero operating cost.')
    b.h('A good investment can still lose a constrained budget comparison')
    D=a['conditional_damage'][0];b.p(f"Talks cost $1bn for a 15% relative reduction in annual onset probability. Add-on gross benefit after hardening is 0.15 × p × {num(D,4)}. It exceeds cost at p > {pct(1/(.15*D))}. Each year clears the threshold. The existing plan has only $48m annual spare cash, and the optimiser has already tested replacing works to pay for talks.")
    b.table(['Year','2027','2028','2029','2030','2031'],[['Gross gains if fresh $1bn is available']+[num(.15*z['linear']*D,3) for z in f],['Net after $1bn payment']+[num(.15*z['linear']*D-1,3) for z in f]],[175,64,64,64,64,65])
    b.h('Refinery contract, consent and externalities')
    oil=ps['Room 0.35'];b.p(f"The 2025 referendum gave 83% support for ending production. Reject the fixed five-year contract while that mandate stands. With fresh consent the $350m annual receipts would fund a portfolio costing {cash(oil['total'],3)} gross, saving a further {cash(p['total']-oil['total'],3)} on the case metric. Its spending is {cash(oil['spend'])}. The offer supplies $1.75bn of government revenue. Counting that receipt as equivalent national welfare would ignore production and start-up costs and environmental externalities.")
    b.p('The refinery building remains industrial property on the published map. D9 and E9 are economically tied. If both retain less than 0.80/0.96 = 83.33% of mapped value, another high-zone bridge with $0.80bn conditional exposure overtakes either one. If only D9 is impaired, check E9 before substituting a bridge.','small')
    b.page('A8  /  Q4','Pareto frontiers and healthcare value','The government cares about damage, expenditure, the hospital allocation, annual volatility and financially extreme outcomes. These goals can select different policies.')
    b.p('For spending versus physical damage, cap five-year cash at 16 levels from $0 to $7.5bn while maintaining the $1.5bn annual ceiling. Each solve minimises cash plus damage. Any feasible policy strictly dominating one of these solutions would lower the same objective, a contradiction. The sampled points are Pareto-efficient for these two outputs. The frontier does not assert that every possible efficient policy was sampled.')
    b.table(['5-year ceiling','Actual cash','Physical damage','5-year ceiling','Actual cash','Physical damage'],[[num(r['frontier'][i]['cap'],1),num(r['frontier'][i]['spend']),num(r['frontier'][i]['damage']),num(r['frontier'][i+8]['cap'],1),num(r['frontier'][i+8]['spend']),num(r['frontier'][i+8]['damage'])] for i in range(8)],[84,80,84,84,80,84])
    b.h('Hospital use as a welfare choice')
    b.table(['Extra room per year','Actual hospital diversion','Case-cost improvement','Improvement / $ diverted'],[[num(z['room'],2),num(z['transfer'],2),num(z['saving'],3),num(z['saving']/z['transfer'],3) if z['transfer'] else '—'] for z in h],[112,129,125,130])
    b.p('For a fuller welfare score add g × total healthcare diversion and v × (largest annual payment − smallest). Total spending is already in the case score. The additional health term prices patient benefits forgone beyond that resource cost. With up to $1bn/year extra room and zero swing penalty, the full civil solver first preserves every hospital dollar near g = $1.58115. The 23rd site needs just $18m extra per year, explaining why the last health dollar matters more than the average. With zero diversion permitted the 22-site schedule is perfectly even.')
    b.page('A9  /  Q6','Robust decisions, regret and exact switches','Nine scenarios use the five original forecasts, the linear and log pools, and half and 1.5 times the central annual path. Their probabilities are left unspecified.')
    b.table(['Forecast','Best cost','22-site cost','22-site regret','19-site cost','19-site regret'],[[k,num(v),num(v+p['regret'][k]),num(max(0,p['regret'][k])),num(v+ps['Minimax regret']['regret'][k]),num(max(0,ps['Minimax regret']['regret'][k]))] for k,v in r['benchmarks'].items()],[100,75,80,78,84,79])
    b.p('The robust solver minimises the largest total cost. The industry path has the highest risk in every year, making it worst for every policy with nonnegative exposure. It also selects the 22 sites. The minimax-regret solver minimises the largest gap to each scenario’s own feasible optimum. It chooses 19 sites, pays $1.488bn initially and $1.188bn in each later year. The worst-regret path for both is the public forecast. Minimax regret sacrifices $0.712bn at central risk to reduce the worst shortfall by $0.738bn.')
    b.table(['From risk scale','To risk scale','Policy','Five-year cash','Damage slope'],[[num(z['low'],5),num(z['high'],5),z['label'],num(z['spend'],3),num(z['slope'],4)] for z in r['envelope']],[94,94,105,98,105])
    b.p('For fixed x, C(k,x) = cash(x) + k × damage(x). Solve at k=0 and 2. At the intersection of two incumbent lines, solve again. A cheaper line splits the interval; equal cost certifies adjacency because all competitors are affine and the endpoint policies are optimal. Ties at a boundary permit either adjacent plan. This proof assumes proportional scaling of all five probabilities and an unchanged feasible set.')
    b.p(f"The fixed portfolio first beats no action at k = 7.26 / {num(ps['No action']['total']-p['damage'],5)} = {num(r['fixed_break'],5)}. It first wins against the entire civil menu at k = {num(r['envelope'][-1]['low'],5)}. The actual change might affect one year rather than all five; re-run the five-input solver in that case.",'small')
    b.page('A10  /  Q6','Monte Carlo, precision and tail choice','Base experiment uses 1,048,576 joint five-year paths. Every compared policy experiences the same underlying random draws. Seed 20261128 is fixed.')
    b.p('Draw war independently each year using the central probabilities. Conditional on war, group equivalent assets by value, zone and hardening dates. In 75% of years draw independent binomial hit counts. In the other 25%, a shared uniform determines hits for all groups; each still has its official marginal damage probability. Use nested thinning for the pass and common uniforms for diplomacy. Add cash to the resulting losses. The nominal central result counts annual repair/replacement against a fully restored asset base.')
    b.table(['Paths','Mean cost','Mean SE','Worst 5% mean','Tail SE¹'],[[f"{v['n']:,}",num(v['mean'],4),num(v['se'],4),num(v['cvar'],3),num(v['tail_se_batches'],3)] for v in mc['convergence']],[93,107,87,115,94])
    b.p(f"¹ 16 non-overlapping batches per checkpoint. Final raw mean {num(s['mean'],5)} with 95% Monte Carlo interval [{num(s['lo'],5)}, {num(s['hi'],5)}]. The exact {num(p['total'],5)} lies just outside the 95% interval and inside the 99% interval. The discrepancy is {num(abs(p['total']-s['mean'])/s['se'],2)} standard errors. The analytic result determines expected-cost decisions. Removing the known contribution of excess war-year counts gives {num(mc['control_mean'],5)} (SE {num(mc['control_se'],5)}). Those intervals describe numerical sampling error, not credibility or prediction accuracy.")
    b.p(f"No-war paths make up {pct(mc['base_no_event'],2)} of runs. The recommended 22 sites beat no action on {pct(s['win'],2)} of paired paths. Median cash plus damage is {cash(s['median'])}, 95th percentile {cash(s['p95'])}, mean of the upper 5% {cash(s['cvar'])}. A positive expected saving can coexist with many realised paths on which the purchases cost more than they save.")
    b.h('Tail-sensitive selection with a holdout')
    b.p(f"Compute CVaR at 95% using the worst 5% of sampled losses. For tail preference w, minimise (1−w) mean + w CVaR among {len(mc['names'])} distinct, core-budget-feasible candidates. Use the first {mc['holdout']:,} paths to choose, the remainder to estimate the selected policy’s performance. All seven tested weights from zero to one selected the 22 sites. At w=1 the held-out tail mean is {cash(mc['risk'][-1]['held_cvar'])}. A better untested CVaR schedule is possible.")
    b.page('A11  /  Q6','Correlated shocks, recovery and prices','Alternative experiments use 65,536 paths per setting. Treat these as structural sensitivities. The published case gives neither dependence estimates nor recovery schedules.')
    b.table(['Shock / recovery model','Central mean','Central tail','No-action mean','Saving on average'],[[v['scenario'],num(v['mean']),num(v['cvar']),num(next(a['mean'] for a in mc['stress'] if a['scenario']==v['scenario'] and a['policy']=='No action')),num(v['paired_saving'])] for v in mc['stress'] if v['policy']=='Central'],[162,78,80,88,88])
    b.p('Persistent tensions use normal latent correlation 0.45 across annual onset draws. A common high-tension draw raises the likelihood of several conflict years while preserving each annual marginal p. The joint price experiment multiplies losses by exp(0.25Z−0.25²/2), so unit repair costs are high in the same tails. The economic multiplier has mean one in isolation but is positively associated with conflict. The single-onset experiment stops counting new onsets after the first one.')
    b.p('With partial recovery, each policy tracks a national asset availability fraction. A war loss reduces it by physical damage divided by opening stock. A chosen fraction of impairment is restored before the next year. The approximation suppresses repeat losses on impaired stock proportionately across the map. It omits unavailable services, rebuilding delays by industry and network spillovers. Lower recorded physical damage under slow recovery can coincide with lower public welfare.')
    b.table(['Repricing of fixed candidates','22-site present cost','No action','Best saved'],[[z['scenario'],num(z['central']),num(z['no_action']),z['best_saved']] for z in r['macro']],[201,109,83,103])
    b.p('Discount year 2027 at t=0. Inflation raises subsequent loss valuations, depreciation lowers them, and the recovery premium changes repair cost. The procurement stress raises future-start site/pass capital prices 15% per year; contracted instalments retain their nominal price. Keep only budgets still feasible. These repricings compare saved candidates.','small')
    b.page('A12  /  Independent challenge','Adversarial review and reproducibility','Four judging perspectives were used as a structured internal review. None represents an external judge or an independent professional endorsement.')
    b.table(['Reviewer / challenge','Correction or test','Remaining limit'],[
        ['Economist: Would spending less buy the same protection?','Solved at 16 cash ceilings, priced the extra hospital dollar and separated oil receipts from surplus.','Public-service and pollution valuations are unpublished.'],
        ['Statistician: Are the weights falsely precise?','Added six scored dimensions, log pooling, omission tests and separate sensitivity ranges. Published the raw MC interval missing the analytic value.','No resolved observations to calibrate event probabilities.'],
        ['Computer scientist: Can the proof or app be reproduced?','Enumerated a small independent instance, checked switch lines, sampled custom runs, compared a real local HTTP solve with the browser and tested CSV export.','Offline search is exact only within its displayed restricted scheduling menu.'],
        ['Policy reviewer: Is a closed asset or hospital transfer automatically justified?','Added a residual-value threshold, preserved the referendum, tested health prices, and flagged the 17 border readings.','An asset survey and a fresh public mandate may change decisions.']],[105,213,178])
    b.h('Seven official criteria and where a judge can see them')
    b.table(['Criterion','Evidence in the ten-slide entry'],[['Quantitative performance','Slides 4–6 reconcile the official planner total of $55.56039bn.'],['Risk management','Slides 8–10 show signal quality, adaptive finance and downside experiments.'],['Feasibility','Slides 5 and 6 identify the assets, commissioning date and five annual payments.'],['Communication skills','Slides 1 and 4 compare a simple decision rule and work through one region before scaling nationally.'],['Reasoning skills','Slides 2, 6 and 7 explain marginal value, patient opportunity cost, consent and externalities.'],['Technical skills','Slides 3–5 and 8–10 show pooling, registered maps, stochastic optimisation and simulation.'],['Creativity and innovation','Slides 1 and 5–9 show a live counterfactual, comparisons and the value of intelligence.']],[150,346])
    b.p('Run python reproduce.py from the project archive after installing the pinned requirements. The tests independently verify the data, full model, constrained decisions, tail outputs, numerical consistency and presentation. The browser suite checks the offline version and the full Python service. The README documents all commands.','small')
    b.page('A13  /  Provenance','Sources, inputs and economic interpretation','Dollar amounts in the regional CSV are millions. Model outputs and charts use billions. Display rounding never enters the optimisation.')
    b.table(['Status','Examples'],[['Official','Source forecasts and statements, mapped asset prices, damage zones, government budgets, catalogue prices and benefit rules, referendum and Northland offer.'],['Reconstructed','337 cell IDs, 37 revised overlaps, 17 edge flags, named asset footprints and conditional regional losses.'],['Policy judgements','Six grades per source, equally weighted dimensions, full hospital floor, referendum treated as a mandate.'],['Structural assumptions','Fully restored annual exposure, full mapped value lost on a hit, no annual budget carryover, zero base discount and completion by 2031.'],['Hypothetical stresses','Log-odds errors, alternative pooling, common damage shocks, persistent tensions, repair prices, recovery and social health valuations.']],[133,363])
    b.h('Competition sources')
    b.p('Economics World Cup. 2026 Finals Case Study, original viewer pp. 1–41. Forecasts pp. 10–13; maps pp. 15–19; national project p. 20; catalogue and finance pp. 23–34; oil p. 36; assignment and judging pp. 38–41. Official viewer: https://economicsworldcup.org/2026casestudy')
    b.p('The official case permits AI tools on p. 4 and sets the ten-slide limit on p. 39. The entrant directed the project, requested successive revisions and selected the submission approach. ChatGPT assisted substantially with the analysis, code, testing and writing. The Economics World Cup supplied the case inputs, and SciPy/HiGHS supplied the optimisation software. https://economicsworldcup.org/')
    b.h('Method references')
    b.p('Gneiting, T. and Ranjan, R. (2013). Combining predictive distributions. Electronic Journal of Statistics 7, 1747–1782. https://arxiv.org/abs/1106.1638')
    b.p('Rockafellar, R. T. and Uryasev, S. (2000). Optimization of Conditional Value-at-Risk. Journal of Risk 2(3), 21–41. https://doi.org/10.21314/JOR.2000.038')
    b.p('SciPy documentation. scipy.optimize.milp, mixed-integer linear programming. Solver version and environment are pinned in requirements.txt. https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.milp.html')
    b.p('The project archive includes the full graded evidence, primary data transcription and audit script, optional input checksum, solver, scenario source, interactive application, generated CSVs, 10-slide source and tests. No rule requires a public supplementary link. The main presentation stands alone.','small')
    research=json.loads((OUT/'information.json').read_text())
    b.page('A14  /  Benchmark and value of information','What the system adds','Expected values use the same map, annual appropriations and hospital floor. Signals and risk regimes are experimental assumptions.')
    b.table(['Fixed policy','Central cost ($bn)','Above best ($bn)'],[[x['name'],num(x['cost'],3),num(x['extra'],3)] for x in research['benchmarks']],[249,122,125])
    b.p('The cash ranking rule buys up to five profitable sites per year, in descending exposure. The finance rule buys the maximum number of top-ranked profitable sites on terms. The single-source and equal-weight tests instead run the same full civil optimiser with a different forecast. All realised costs are then scored under the common central forecast. These are policy benchmarks, with no empirical forecasting claim.')
    b.p('At half risk, the risk-aware finance rule selects the same top eight sites as the optimiser. Financing all eight costs $2.64bn over five years. Paying for four in cash saves $0.12bn in fees and keeps the first-year bill at $1.464bn. Identical physical benefits let us attribute the difference to financing.')
    b.table(['Signal accuracy','Value before 2027 ($m)','Low / high choice'],[[pct(x['accuracy'],0),num(max(0,x['value'])*1000,1),f"{x['branches'][0]['sites']} / {x['branches'][1]['sites']} sites"] for x in research['early']],[150,183,163])
    b.p('The low and high persistent regimes multiply central annual probabilities by 0.5 and 1.5. Each prior is 0.5 and each signal is correct with probability a in either regime. Bayes’ rule gives posterior multipliers 1.5 − a and 0.5 + a. We optimise each posterior, average the two optimal costs, and subtract from the optimum at the prior. This measures the maximum expected savings before the cost of obtaining the signal when its fee is funded separately. Appendix A19 tests what can be paid from the 2027 budget. A perfect signal reveals the risk regime. Actual war draws remain uncertain.')
    b.page('A15  /  Adaptive portfolio and scope','Contract-aware policy under a later signal','A two-branch stochastic integer problem identifies the best affordable policy within site works. Each run receives one signal in the named year.')
    b.p('For each exposure tier and year, choose a non-negative integer count for each payment mode. Use shared counts before the reveal and branch-specific counts at or after it. For each branch, each tier’s cumulative purchases may not exceed its site count. Each branch’s annual cash row includes the outstanding instalments from earlier shared purchases. Minimising the average of the two branch bills gives the ex-ante optimum. Before the signal, the decision is shared even when the underlying regimes would imply different losses.')
    b.p('In the wider stress, 2027 probabilities are identical and 2028–31 risk is either 0.2 or 1.8 times the central path, with equal priors. With a perfect January 2028 signal, buy 19 in 2027, one upfront and 18 on terms. The shared bill is $1.488bn in 2027. Pay $1.188bn in each remaining year in the low regime. In the high regime, finance three new sites and pay $1.4355bn in each remaining year. Gross option value is $40.832m. The same signal in 2029 gives no gain in this experiment.')
    b.p('Perfect January 2028 information has zero value in the half-versus-1.5-times experiment, even with flexible civil-works staging. After all 22 contracts have already been signed, the wider January 2028 signal also gives no savings from civil purchases. Other information benefits, additional signals and adjustment of talks or the national pass after a signal remain outside the adaptive model. The static full civil comparison independently selects the same 22.')
    b.h('What an omitted proposal must demonstrate')
    b.p('Five-year spend plus residual expected physical damage must be below $54.52723bn, subject to every cash ceiling and implementation constraint. A proposal costing $5.00bn over the horizon must leave under $49.52723bn in residual expected loss. This hurdle takes no position on overlapping coverage or the effectiveness of any unmodelled mix. Appropriate next evidence would include an independently checked aggregate expected benefit and complete cash obligations.')
    b.page('A16  /  Software implementation','How the Decision Desk computes a policy','The case inputs, browser interface, local or hosted Python process, and validation are separate parts of a single reproducible project.')
    b.table(['Component','Actual implementation'],[
        ['Data preparation','Python combines the audited 337 regional cells, five forecasts, cost rules and numerical experiments. The browser receives their generated case data.'],
        ['Browser','JavaScript evaluates 2027 starts and their payment choices, rebuilds the ledger and supports forecast, map and risk views. It works offline for that search.'],
        ['Python engine','The full annual endpoint uses SciPy/HiGHS to choose integer purchases while satisfying each year’s cash ceiling. The browser sends JSON and recomputes the returned objective.'],
        ['Simulation and adaptation','The Python research build generates 1,048,576 paired simulation paths and solves shared purchases before a signal plus conditional purchases after it. The web endpoint solves the annual plan.'],
        ['Validation','Browser and service checks cover changed assumptions and the exact solver. 41 data and model checks cover valuation, forecasts, fiscal constraints and the experiments.'],
    ],[120,376])
    b.h('Actual excerpt from src/information.py')
    b.p("for branch, forecast in enumerate(likelihood):\n    present = np.array([b in (-1, branch) for _, _, _, b in actions])\n    rows.extend(payments * present)\n    limits.extend([K['annual_budget_bn']] * T)","small")
    b.p('The mask keeps both previously shared contracts and that branch’s new purchases in its annual payment constraint. No branch can spend an instalment twice or ignore an existing commitment.')
    b.p('The dashboard can connect to the Python solver over an HTTP or HTTPS origin. The distribution carries both source and tests. The public Render service runs Python and SciPy. Its URL and the GitHub repository appear on A18. The case-data, loss and budget checks can also be run locally.')
    image=Image(str(ROOT/'assets/dashboard-full-python.png'),width=173,height=158)
    image.hAlign='LEFT'
    b.story.append(image)
    b.p('Actual dashboard after a Python solve. The controls are on the left and the returned plan and treasury ledger are on the right.','small')
    b.page('A17  /  Aggregate procurement checks','What a competing portfolio must improve','The fiscal screen covers every omitted cost family. It does not rank military placements or estimate effects from overlapping coverage.')
    audit=json.loads((OUT/'catalogue_screen.json').read_text())
    b.table(['Option','Purchase year with cash ($bn)','Annual 2027 terms + O&M ($bn)'],
       [[x['option'],num(x['upfront'],3),num(x['terms_per_year'],3)] for x in audit['rows']],[196,143,157])
    b.p('The financed column adds annual operations to 110% of principal divided across five years. A squadron alone exceeds the annual cap if paid upfront. Most omitted cost families also exceed the recommended plan’s remaining $48m per year under instalments. Unit prices exclude supporting works, and an affordable component alone does not establish a feasible or beneficial portfolio.')
    b.p('A feasible rival must beat $54.52723bn in spending plus expected damage. Every year must also fit the budget. The official equipment rules support an economic comparison, but this study has not jointly optimised equipment coverage, overlap and support costs.')
    b.h('A test across a continuous range of risks')
    b.p('For a fixed five-year rival with spending S and central residual physical damage D, its bill at common risk multiplier k is S + kD. The best civil bill C(k) is the lowest of the civil cost lines and is concave. The difference S + kD − C(k) is convex, so its maximum on [0.5, 1.5] occurs at an endpoint. Beating the best civil bill strictly at both ends is necessary and sufficient throughout this band, provided the rival is feasible and its damage scales with risk. Changing the years individually requires a new comparison.')
    b.table(['Spend ($bn)','Central loss limit¹','Avoidance needed²','All-band loss limit¹','Binding risk'],[
        [num(x['spend']),num(x['residual_limit'],3),num(x['avoidance_required'],3),num(x['central_loss_limit_entire_band'],3),f"{x['binding_multiplier']:.1f}×"] for x in audit['thresholds']],[77,113,110,116,80])
    b.p('¹ Maximum D in $bn for a tie. Strict improvement requires lower damage. ² Required central expected damage avoided versus no action. At $5bn the high-risk test binds. At $7.5bn the low-risk test binds. No omitted portfolio’s actual D is estimated.','small')
    b.page('A18  /  Final review and supplementary material','What a judge can verify from the deck','On 29 November the EWC AI Assistant replied that application and source links could be included in the appendix. This automated reply has no separate human sign-off. The official 2 December instructions allow an optional appendix.')
    b.table(['Official question','Answer location'],[
        ['1. Annual conflict probabilities and evidence','Slide 3'],
        ['2. Procurement, location and timing','Slides 2 and 5'],
        ['3. Diplomacy and refinery','Slide 7'],
        ['4. Financing, cash caps and instalments','Slides 5 and 6'],
        ['5. Economic exposure and mitigation','Slides 2, 4 and 5'],
        ['6. Risk and policy sensitivity','Slides 1 and 8–10'],
    ],[361,135])
    b.table(['Perspective','Final challenge and result'],[
        ['Economist','Matched the costs across alternatives, separated a fiscal receipt from welfare and checked the opportunity cost of using healthcare funds.'],
        ['Statistician','Verified the arithmetic and uncertainty statements. The scenarios and credibility grades remain conditional judgements.'],
        ['Software engineer','Recomputed both the 334-cell official and 337-cell image-based exposures and the treasury from raw fields. The browser and HTTP endpoint verify both central and half-risk cases.'],
        ['Competition judge','Reviewed each slide alone. Put the working application and fair ranking comparison first, added a common-risk challenge and aligned the private study guide with all ten slides.'],
    ],[123,373])
    link_path=DATA/'verified_public_links.json'
    if link_path.exists():
        links=json.loads(link_path.read_text())
        for title,key in [('Live Decision Desk','app'),('GitHub source','repository')]:
            if key in links:
                url=escape(links[key])
                b.story.append(Paragraph(f'{title} <link href="{url}" color="{TEAL}">{url}</link>',styles['body']))
    b.page('A19  /  Paid intelligence','Why the $205m gross value supports a $114m bid','Experiment only. A single report is bought before the signal in 2027. Both regimes have prior probability one half. The fee comes from the first annual appropriation, with the original hospital floor.')
    fees=official['intelligence_budget']
    b.p('Let C(p, B) denote the minimum expected civil bill at forecast p and annual spending limits B. Buying a report for F leaves $1.50bn − F for 2027 projects and $1.50bn for projects in each later year. The total is F plus the average of C in the two signal branches. Compare this total with the no-report bill of $55.560393bn. The fee enters the national cost once and the budget of each possible branch once.')
    b.table(['Symmetric accuracy','Gross value with free signal ($m)','Highest worthwhile 2027 bid ($m)'],[
       [pct(row['accuracy'],0),num(1000*row['gross'],3),num(1000*row['ceiling'],3)] for row in fees['results']],[126,188,182])
    b.h('Evidence at the discontinuity')
    perfect=fees['results'][-1]
    b.table(['Upfront fee','Low branch: starts in 2027 / 2028','High branch: starts in 2027 / 2028','Net gain vs no report'],[
       [f"${1000*row['fee']:.0f}m", *[' / '.join(str(v) for v in branch['new_sites'][:2]) for branch in row['branches']], f"{row['net_gain']*1000:+.2f}m"] for row in [perfect['at_ceiling'],perfect['next_grid']]],[87,140,146,123])
    b.p('At $114m the high branch has exactly $1.386bn left for 21 first-year instalments. It then buys the 22nd site in 2028. The low branch buys eight immediately, paying for three in cash. Each branch fulfils its contracts until 2031.')
    b.p('Every possible first-year civil payment is a multiple of $2m under the case prices. Any fee strictly above $114m and up to $116m therefore admits exactly the same portfolios as $116m. Even charging only $114m for those portfolios would leave an expected loss of $88.64m relative to no report. A larger fee can only raise total cost and shrink the feasible set. This establishes the ceiling despite the discrete jump.')
    b.box('At 90% accuracy the $23.309m gross value fits the free-signal plans in both states. At 80% both signals leave the original plan intact. The hypothetical report has no additional economic benefit in that experiment.')
    b.page('A20  /  Critical assessment','What could still change a judge’s assessment','Internal review against the seven EWC criteria on case pp. 40–41. Each judgement identifies evidence a reader can see in the ten slides and the strongest remaining objection.')
    b.table(['Official criterion','Strongest visible evidence','Remaining objection'],[
        ['Quantitative performance','4–6. $64.52bn without action and $55.56bn with protection, including financing.','The civil menu is certified. A feasible mixed catalogue proposal could do better.'],
        ['Risk management','3, 8–10. Source omissions, switches, simulated tails and signed commitments.','Five sources offer no resolved outcomes. Exact signal skill, recovery and joint shocks are assumed.'],
        ['Feasibility','5–6, 8–9. Commissioning, recurring payments and budget-paid information in each branch.','Only $48m annual margin. Timing and prices use the case rules.'],
        ['Communication skills','1. A working screen and a same-forecast control explain $120m of fee savings.','The ledger and forecast remain dense. Read the central row before the sensitivity rows.'],
        ['Reasoning skills','2, 6–8. Marginal returns, healthcare, consent and paying for information.','Direct physical losses omit lives and service disruption. No patient or pollution values are given.'],
        ['Technical skills','3–5, 8–10. Traceable maps, exact civil solves, million-path distribution and separate risk stresses.','On the official map the analytic mean lies within the raw interval. Tail estimates still depend on recovery and correlation.'],
        ['Creativity and innovation','1, 8–9. Same-result benchmark, report bids and the value of keeping room for later purchases.','These are case-specific experiments. The app establishes reproducibility, not forecasting superiority.']
    ],[109,190,197])
    b.h('How to read the recommendation')
    b.p('Economic performance is measured against alternatives evaluated on the same forecast. A simple financed ranking ties at the centre. The contribution is determining when that rule changes, how to fund the better decision and what price to pay to learn more. The case supplies no credible basis for a predicted placement among entrants.')
    b.page('A21 / Official planner cross-check','Two maps, one set of contracts','Sources: EWC Centerland Defence Planner, announced 29 November, and printed case pp. 15–19. The official register is the primary basis for the presentation and live application.')
    b.table(['Economic measure ($bn unless stated)','Printed map','Official planner'],[
        ['Regions / gross stock','337 / 169.10','334 / 172.10'],['Expected loss in a war year','64.5175','65.5675'],
        ['Five-year cost, no action','63.48298','64.51614'],['Five-year cost, central plan','54.52723','55.56039'],
        ['Five-year cost, half-risk optimum','30.48306','30.99964'],['Same-risk saving vs simple eight-site rule','0.12000','0.12000'],
        ['Largest worthwhile bid for a perfect report','0.11400','0.11400'],['Value of staged contracts, wide signal','0.04083','0.04083'],
        ['Oil fiscal opportunity, consent required','0.84','1.02'],['Fixed $5bn rival: damage ceiling across 0.5–1.5× risk','48.77390','49.80706']],[253,118,125])
    b.p('The planner adds $3.30bn of rural value in 22 cells and omits $0.30bn in three image-only border cells (AB12, M14 and W2). The $3.00bn stock increase adds $1.05bn to loss conditional on war. Expected damage rises by $1.03316bn over five years on either central policy. This cancels in the $8.95575bn net saving.')
    b.table(['Year','Defence cash','Healthcare kept','Expected damage','Total ($bn)'],[[str(yr),num(oc['annual']['cash'][t],3),'1.000',num(oc['annual']['damage'][t],3),num(oc['annual']['total'][t],3)] for t,yr in enumerate(oa['years'])],[60,96,110,123,107])
    mcrow=official['simulation']['rows'][0]
    b.p(f"Over 1,048,576 simulations, the mean is {cash(mcrow['mean'],3)}, with a raw 95% numerical interval of {cash(mcrow['lo'],3)} to {cash(mcrow['hi'],3)}. The analytic expectation is {cash(oc['total'],3)}. The average of the worst 5% is {cash(mcrow['cvar'],2)}. Simulation precision does not establish whether the assumed conflict process or recovery pattern is correct.")
    b.p('Required to beat the official civil reference: a $5bn rival needs residual central expected damage below $50.56039bn at baseline, or below $49.80706bn for all common risk scales from 0.5 to 1.5. Individual years must remain affordable. A17 gives the derivation with the printed-map comparator.')
    b.page('A22 / Competitive benchmarks','When timing beats an optimised early-start policy','Official 334-region map. Every row uses the same assumptions on both sides, preserves hospitals and minimises spending plus expected damage. Budget shocks are hypothetical.')
    rows=json.loads((OUT/'budget_benchmarks.json').read_text())
    b.table(['Case','Best early starts ($bn)','Full timing ($bn)','Gain ($m)'],[
        [v['name'],num(v['early']['cost'],3),num(v['full']['cost'],3),num(1000*v['gain'],1)] for v in rows],[194,112,105,85])
    b.p('Early-start control optimises the number of sites, cash versus instalments, every year of diplomacy and all eligible pass schedules. It differs from the full model only in requiring each site to start in 2027. Under the $250m first-year cut the control starts nine sites and funds four talks. Full timing starts 18 sites in 2027 and three in 2028. It pays $1.188bn in 2027 and $1.4355bn from 2028 through 2031.')
    b.p('The simple financed ranking ties both exact timing policies centrally. At half risk it chooses eight sites, but financing all eight costs $120m more than the four cash and four financed mix. The stronger early-start control already finds the same mix as the full solver. The $396.390m in the budget shock therefore isolates timing, whereas the $120m isolates payment terms.')
    b.h('Screen any competing mixed portfolio on incremental value')
    b.p('Start with its feasible civil subportfolio. Compare its total cost with $55.56039bn and add all incremental acquisition, fee and operating payments. The additional investment must avoid more damage than this combined hurdle. Measure that avoidance after existing protection, so overlapping benefits cannot be counted twice. The civil comparison supplies an upper bound on the unknown full-catalogue minimum. A17 and A21 give aggregate hurdles; they do not establish which omitted investments can clear them.')
    b.h('Three decisions the experiments change')
    b.p('With a tight first year, leave later starts open. Before buying intelligence, reserve its fee in both future ledgers. Before signing every contract, compare the cost of waiting with the chance it changes a purchase. The wide 2028 test values that flexibility at $41m; the narrow and locked tests value it at zero.')
    b.save()
def oral():
    b=Book('Centerland_Oral_Defence.pdf','Student study guide')
    for start in [0,3,6,9]:
        b.page('Private slide rehearsal  /  '+str(start+1)+'–'+str(min(start+3,10)),'Explain the slides in your own words','Private practice for a written submission. No speech or live demonstration accompanies the entry. Each explanation below follows the corresponding judged slide.')
        for i in range(start,min(start+3,10)):
            b.h(f'{i+1:02d}   {SPEECH[i][0]}');b.p(SPEECH[i][1])
        if start==9:
            b.h('Three numbers worth remembering');b.box('$1.452bn is the annual commitment. $8.96bn is the expected saving compared with no action. 69.9% is the risk scale below which the best civil plan becomes smaller.')
            b.h('If someone asks you to defend the forecast');b.p('Lead with the evidence and explain one source grade. Then show how the recommendation behaves when you remove that source. End by naming what is unknown. You can defend a robust choice without claiming to know the true future.')
    for k in range(0,len(GLOSS),6):
        b.page('Methods in plain English','How the mathematics works','The terms below correspond directly to calculations in the presentation and appendix.')
        for title,definition in GLOSS[k:k+6]:b.h(title);b.p(definition)
    for k in range(0,len(QUESTIONS),5):
        b.page('Judging questions  /  '+str(k+1)+'–'+str(min(k+5,len(QUESTIONS))),'Questions a judge could ask','Answer the question directly, then use the numbers or limitations that make the answer defensible.')
        for i,(q,ans) in enumerate(QUESTIONS[k:k+5],k+1):b.p(f'{i:02d}   {q}','qa');b.p(ans)
    b.save();(ROOT/'src/speaker_notes.json').write_text(json.dumps([v[1] for v in SPEECH],indent=2),encoding='utf-8')
def instructions():
    b=Book('Centerland_Submission_Instructions.pdf','Submission instructions')
    b.page('Competitor copy / 2 December 2026','How to submit the final entry','Source: the EWC’s 2 December email “Final Round Submission Information” and its two-page PDF. The detailed cut-off is Thursday 3 December 2026 at 11:59 am GMT, or 13:59 Athens time.')
    b.h('1. Open the Student Hub');b.p('Sign in at https://economicsworldcup.org/studenthub. On your team page open Submission. One person submits for the team. Allow 20–30 minutes for uploading; a file still uploading at the deadline may be rejected.')
    b.h('2. Select Presentation and attach one main file');b.p('Upload Centerland_Presentation.pdf for the verified fixed-layout ten slides. The organiser also accepts Centerland_Presentation.pptx. Either is the complete primary entry. Select one.')
    b.h('3. Attach the supporting appendix');b.p('Upload Centerland_Technical_Appendix.pdf separately. EWC permits a separate optional appendix outside the slide limit. Its A18 contains the supplementary app and repository links supported by the EWC AI Assistant’s 29 November reply. Optional official simulator screenshots may be uploaded in a clearly organised Word document. The case maps are already shown in the presentation and financial strategy.')
    b.h('4. Verify the submitted version');b.p('Choose Submit, then view or download the files in the Student Hub. Count ten slides and check that slide 5 gives $8.96bn of net saving. Appendix A1 gives $55.56039bn as the central five-year bill. All team members can inspect submitted files. The Update submission control lets you replace the entry before the deadline. Judges see the most recent version.')
    b.h('Optional five-point bonus');b.p('The 2 December email offers five points for replying with a clear team-at-work photo and an honest reflection, and for all members following EWC on LinkedIn, Instagram and Facebook. Include substantially different account names. The organiser says students unable to complete tasks because of age or other circumstances can explain this without disadvantage. This is separate from uploading the judged work.')
    b.box('The archive and personal study guide are for your own use. No speech or live software demonstration accompanies the entry. Slide 1 discloses substantial AI assistance; verify that its description of your own contribution is accurate before submitting.')
    b.save()
if __name__=='__main__':appendix();oral();instructions()
