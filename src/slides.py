"""Ten decision slides built from the audited numerical outputs; all quantities in $bn."""
import csv
import json
import numpy as np
from graphics import Page,INK,TEAL,MUTED,GOLD,LIGHT,LINE,PAPER,WHITE,RUST,LAND,ZONES,width
from model import ROOT,OUT
from reportlab.lib.utils import ImageReader
def load():
    return tuple(json.loads((OUT/f).read_text()) for f in ['analysis.json','simulation.json','comparisons.json'])
def num(n,d=2):return f'{n:,.{d}f}'
def cash(n,d=2):return '$'+num(n,d)+'bn'
def pct(v,d=2):return num(100*v,d)+'%'
def txt(pg,x,y,s,size=14,face='Body',color=INK,align='left'):pg.txt(x,y,s,size,face,color,align)
def new(pg,tag,title,sub):
    pg.new(PAPER);txt(pg,40,31,tag.upper(),10,'Bold',TEAL);txt(pg,38,77,title,36,'Times-Roman');pg.para(40,107,sub,885,15,21,'Body',MUTED)
def bottom(pg,n,ref):
    pg.rule(39,507,920,507,LINE,.8);txt(pg,40,525,ref,9,'Body',MUTED);txt(pg,920,525,f'{n} / 10',9,'Bold',MUTED,'right')
def take(pg,s,y=450):
    pg.rect(40,y,880,47,LIGHT);pg.para(54,y+20,s,852,14,19,'Bold',INK)
def legend(pg,x,y,color,label):
    pg.rect(x,y-8,9,9,color);txt(pg,x+13,y,label,9,'Body',MUTED)
def pic(pg,path,x,y,w,h):
    pg.c.drawImage(ImageReader(str(ROOT/path)),x,pg.h-y-h,w,h,mask='auto')
    pg.scene.append(dict(kind='image',path=str(path),x=x,y=y,w=w,h=h))
def grid(pg,regs,x,y,p,mode):
    cols=[chr(65+j) for j in range(26)]+['A'+chr(65+j) for j in range(6)]
    for r in regs:
        col=(LAND[r['land']] if mode=='land' else ZONES[r['zone']]);pg.rect(x+cols.index(r['column'])*p,y+(r['row']-1)*p,p-.45,p-.45,col)
    for j in [0,7,15,23,31]:txt(pg,x+(j+.35)*p,y-3,cols[j],7,'Body',MUTED,'center')
    for j in [0,7,15]:txt(pg,x-3,y+(j+.85)*p,str(j+1),7,'Body',MUTED,'right')
def mk():
    canonical=json.loads((OUT/'planner_reference.json').read_text())
    R=canonical['analysis'];MC=canonical['simulation'];info=canonical['information']
    P=R['plans'];C=P['Central'];a=C['annual'];F=R['forecast'];L=MC['rows'][0]
    pg=Page(ROOT/'files/Centerland_Presentation.pdf',960,540,'Centerland | Five-year investment decision',True)
    chosen=C['sites'];funds=canonical['intelligence_budget'];catalogue=canonical['catalogue']
    pg.new(INK)
    txt(pg,41,28,'BARTLEY & ASSOCIATES   /   ECONOMICS WORLD CUP FINALS   /   2027–31',10,'Bold','#B9DBCA')
    txt(pg,39,76,'Centerland Decision Desk',45,'Times-Roman',WHITE)
    pg.para(41,104,'How can Centerland limit war damage on $1.50bn a year? Our Python tool uses the official 334-region map to compare where to invest, when work starts and how to pay.',876,15.2,19,'Body',WHITE)
    txt(pg,41,155,'The working application after a Python solve',15,'Bold','#B9DBCA')
    pic(pg,'assets/dashboard-public.png',41,168,446,314)
    for dx,dy,n in [(93,169,'1'),(172,88,'2'),(390,271,'3')]:
        pg.rect(41+dx,168+dy,13,13,GOLD)
        txt(pg,47.5+dx,177.7+dy,n,8.5,'Bold',INK,'center')
    txt(pg,41,499,'1  Set risk and budgets     2  Solve in Python     3  Read the ledger',10.7,'Bold','#D3E5DB')
    txt(pg,515,155,'RECOMMENDATION AT THE OFFICIAL BUDGET',10.6,'Bold','#B9DBCA')
    txt(pg,514,199,'$8.96bn',39,'Times-Roman',WHITE)
    pg.para(515,219,'Expected five-year net saving versus no action. Finance 22 sites in 2027 and keep the hospital budget intact.',399,12.4,16,'Body',WHITE)
    pg.rule(515,250,908,250,'#4D7470',.8)
    shock=json.loads((OUT/'budget_benchmarks.json').read_text())[3]
    txt(pg,515,270,'FINDING 1 OF 3   /   WHEN TIMING PAYS',10.6,'Bold','#B9DBCA')
    txt(pg,514,309,f"${round(shock['gain']*1000)}m less",34,'Times-Roman',GOLD)
    pg.para(515,329,'If the 2027 budget falls to $1.25bn and returns to $1.50bn, allowing later starts lowers cost at the same risk and hospital funding.',399,12.4,16,'Body',WHITE)
    cols=[257,136]
    pg.rect(515,362,sum(cols),66,PAPER)
    pg.table(515,362,['Civil policy','Five-year cost'],[
        ['Best with all site starts in 2027',cash(shock['early']['cost'],3)],
        ['Decision Desk can start sites later',cash(shock['full']['cost'],3)]],cols,22,12,highlight=(1,),right=(1,))
    txt(pg,515,444,'Five-year cost = public spending + expected damage',10.2,'Body','#D3E5DB')
    pg.para(515,467,'Start 18 sites in 2027 and three in 2028 under the cut. At the official budget the two methods tie.',399,12.3,16,'Body',WHITE)
    pg.rule(41,509,918,509,'#4D7470',.8)
    txt(pg,41,527,'EWC case inputs. Entrant set the research priorities and requested revisions. ChatGPT assisted substantially with analysis, code, tests and writing.',9.5,'Body','#D3E5DB')
    txt(pg,920,527,'1 / 10',9,'Bold','#D3E5DB','right')
    new(pg,'Q2 & Q5   /   Investment trade-offs','The last $330m buys $472m of expected protection',
        'At each spending ceiling the software minimises public spending plus expected damage. Every plan must also fit the $1.50bn budget in each year.')
    txt(pg,43,150,'Best affordable combinations of spending and damage',19,'Times-Roman')
    left,floor,w,h=104,380,430,175
    for v in (48,52,56,60,64):
        y=floor-(v-46)/19*h
        pg.rule(left,y,left+w,y,LINE,.7)
        txt(pg,left-8,y+3,str(v),10,'Body',MUTED,'right')
    for v in (0,2,4,6,7.5):
        txt(pg,left+v/7.5*w,floor+17,num(v,1),10,'Body',MUTED,'center')
    points=[(left+r['spend']/7.5*w,floor-(r['damage']-46)/19*h) for r in R['frontier']]
    for first,last in zip(points,points[1:]):pg.rule(*first,*last,TEAL,2)
    for x,y in points:pg.rect(x-2.4,y-2.4,4.8,4.8,TEAL)
    txt(pg,71,180,'Expected five-year physical damage ($bn)',11,'Body',MUTED)
    txt(pg,315,420,'Five-year programme spending ($bn)',12,'Body',MUTED,'center')
    txt(pg,573,150,'What the next dollar buys',19,'Times-Roman')
    for y,head,body in [(191,'$2.23 avoided per $1 spent','Across 22 sites, $7.26bn prevents $16.22bn of expected damage. The 22nd site alone prevents $472m for $330m, a $142m net gain.'),
                         (284,'$0.83 saved per $1 diverted','Diverting $770m saves $636m after programme costs. If $1 taken from hospitals costs more than $0.83 in patient benefit, this transfer reduces public welfare.'),
                         (387,'$48m annual room left','The next financed site needs $66m each year. The annual cap binds even though some of the five-year appropriation remains.')]:
        txt(pg,573,y,head,17,'Times-Roman',TEAL)
        pg.para(573,y+20,body,342,11.5,15)
    take(pg,'The 22-site plan sits on the spending frontier and minimises spending plus expected damage while preserving hospital funding.',456)
    bottom(pg,2,'The dots are efficient plans at 16 spending ceilings. The line guides the eye. Each project must be purchased whole. Five-year nominal totals.')
    new(pg,'Q1   /   Conflict forecast','The plan survives the loss of any one source','The case supplies five opinions. We grade the evidence behind each one and test how much the funding decision depends on those judgements.')
    txt(pg,41,149,'How much should each source count?',20,'Times-Roman')
    pg.table(41,168,['Source','Acc.','Exp.','Ind.','Evd.','Bias','Time','Weight'],
             [[v['source']]+v['scores']+[pct(R['weights'][i],1)] for i,v in enumerate(R['rubric']['sources'])],
             [96,41,41,41,41,41,49,66],25,11,right=(1,2,3,4,5,6,7))
    pg.para(42,335,'Our 0–4 grades cover access, expertise, independence, evidence, bias checks and timing. Add one to each grade, multiply and take the sixth root. Low grades reduce the weight. The five weights sum to 100%.',413,11.5,15)
    pg.para(42,394,'The public cites 30 peaceful years. The general sees a 45,000-person exercise. Trade with neighbours (58%) restrains escalation. Intelligence flags 2029. Industry cites 35% higher spending and benefits from orders.',413,12.5,16)
    txt(pg,489,149,'Chance of war beginning in each year',20,'Times-Roman')
    pg.table(489,168,['Model','2027','2028','2029','2030','2031'],
      [['Mean']+[pct(f['linear'],1) for f in F],['Log odds']+[pct(f['log'],1) for f in F],
       ['90% range']+[f"{f['joint_low']*100:.0f}–{f['joint_high']*100:.0f}%" for f in F]],
      [91,68,68,68,68,68],29,11.4,highlight=(0,),right=(1,2,3,4,5))
    pg.para(489,309,'The first row averages the five probabilities with those weights. Averaging the log of the odds gives the lower second row. Both select 22 sites.',423,12.5,17)
    pg.para(489,386,'In 65,536 sensitivity draws, varying grades alone gives a 2029 range of 19.4–21.9%. Adding shared and source-specific forecast error widens it to 13.2–30.5%.',423,12.5,17)
    take(pg,'Excluding the supplier lowers the 2027 estimate from 19.63% to 12.88%, a 6.75 percentage point change. All five single-source omissions still select 22 sites.',451)
    bottom(pg,3,'Case pp. 10–13. The uncertainty ranges use assumed errors. They are sensitivity results, with no historical calibration.')
    new(pg,'Q5   /   Regional exposure','Two versions of the map agree on the same 22 sites','The official planner gives the primary figures. We independently read the printed maps and ran both budgets to see whether the differences change what Centerland should buy.')
    txt(pg,45,159,'Economic land use',20,'Times-Roman');txt(pg,490,159,'Damage probability, conditional on war',20,'Times-Roman')
    grid(pg,R['regions'],50,179,12.1,'land');grid(pg,R['regions'],495,179,12.1,'zone')
    for x,c,t in [(50,LAND['Capital'],'Capital'),(111,LAND['Industrial'],'Industry'),(181,LAND['Rural'],'Rural'),(236,LAND['Forest'],'Forest'),(300,LAND['Mountain'],'Mountain')]:legend(pg,x,387,c,t)
    for x,k,v in [(50,'City','City'),(111,'Bridge','Bridge'),(181,'Airport','Airport'),(248,'Reservoir','Reservoir'),(329,'River','River')]:legend(pg,x,399,LAND[k],v)
    for x,k,v in [(495,'Very low','10%'),(552,'Low','15%'),(609,'Medium','25%'),(666,'High','40%'),(724,'Very high','80%'),(782,'Water overlay','Water')]:legend(pg,x,387,ZONES[k],v)
    pg.para(43,417,'The planner treats 22 more mountain cells as rural and omits three thin edges. National asset value rises from $169.10bn on our map to $172.10bn.',416,11.8,15.2)
    pg.para(490,411,'D13 holds $3.2bn of assets. A 40% chance of damage gives $1.28bn of expected loss if war begins. Multiply again by that year’s war probability to obtain annual expected loss.',415,12,15)
    take(pg,'Loss in a war year is $65.57bn across 334 official regions. Our 337-cell reading gives $64.52bn. Independent solves choose the same 22 sites and the same payment terms.',456)
    bottom(pg,4,'EWC Centerland Defence Planner and case pp. 15–19. The two maps shown above use official planner records on the same A–AF, 1–16 grid.')
    new(pg,'Q2 & Q5   /   Procurement and policy checks','The lowest-cost civil plan buys 22 sites in 2027',
        'Reinforcement halves the damage at a site. The search compares where and when to buy, payment terms, diplomacy and the Eastern Mountain Pass project.')
    txt(pg,43,148,'Where the 22 civilian sites go',19,'Times-Roman')
    grid(pg,R['regions'],43,168,12.3,'land')
    for site in chosen:
        cell=site['cell']
        letters=''.join(c for c in cell if c.isalpha())
        row=int(cell[len(letters):])
        col=ord(letters[-1])-65+(26 if len(letters)==2 else 0)
        x=43+12.3*col;y=168+12.3*(row-1)
        pg.rect(x+1.5,y+1.5,9.2,9.2,INK);pg.rect(x+3.8,y+3.8,4.6,4.6,GOLD)
    legend(pg,44,379,GOLD,'Civilian work that halves expected loss at its site')
    pg.para(43,399,'10 capital, 8 steel/data/power, 3 Border Town and 1 closed refinery cell (D9). Commission all 22 in January 2027.',404,12,16)
    txt(pg,468,148,'Same forecast, same annual budget ($bn)',19,'Times-Roman')
    benchmarks={x['name']:x['cost'] for x in info['benchmarks']}
    rows=[
        ('No action',P['No action']['total']),
        ('National pass alone',P['Pass']['total']),
        ('Five paid rounds of talks',P['Diplomacy']['total']),
        ('Pass plus two rounds of talks',P['National mix']['total']),
        ('Rank sites and pay cash',benchmarks['Rank sites and pay cash']),
        ('Cash sites plus talks',P['Cash only']['total']),
        ('Use only the intelligence director’s forecast',benchmarks['Intelligence director alone']),
        ('Decision Desk or financed ranking',C['total'])]
    pg.table(468,158,['Strategy','Five-year cost'],[[lab,num(v)] for lab,v in rows],
             [320,129],20,10.8,highlight=(7,),right=(1,))
    txt(pg,469,363,'What could beat this plan?',18,'Times-Roman',TEAL)
    hurdle=next(row for row in catalogue['thresholds'] if row['spend']==5.)
    pg.para(469,382,f'A fixed $5bn rival must leave less than {cash(hurdle["residual_limit"])} of central expected damage to win at central risk. Below {cash(hurdle["central_loss_limit_entire_band"])} it wins throughout 0.5–1.5× risk, if its damage scales with risk and it meets each annual cap.',445,11.8,15.5)
    take(pg,'Expected damage falls from $64.52bn to $48.30bn. With $7.26bn of spending, net expected savings are $8.96bn.',456)
    bottom(pg,5,'Case pp. 20 and 23–32. The proof covers civil options. Equipment rules are published, but joint protection and support costs have not been optimised.')
    new(pg,'Q4   /   Financing and hospitals','The plan fits every year and protects healthcare','The $6.60bn purchase would breach the $1.50bn first-year cap if paid in cash. Instalments bring all 22 works forward to 2027.')
    pg.table(42,145,['Year','Budget','Instalment','Operations','Hospital kept','Damage','Cash + damage'],[
        [str(y),num(a['core_budget'][i],3),num(a['cash'][i],3),'0.000','1.000',num(a['damage'][i],3),num(a['total'][i],3)] for i,y in enumerate(R['years'])]+[
        ['Five years','7.500','7.260','0.000','5.000',num(C['damage'],3),num(C['total'],3)]],
        [94,108,116,110,142,145,156],27,11.4,highlight=(5,),right=(1,2,3,4,5,6))
    txt(pg,44,363,'Financing the 22 sites',19,'Times-Roman')
    txt(pg,491,363,'How much is one more site worth?',19,'Times-Roman')
    pg.para(44,388,'$6.60bn principal and $0.66bn in fees give five payments of $1.452bn. Operations cost $0 and annual headroom is $48m. No additional funding is required.',412,12.5,17)
    pg.para(491,388,'The 23rd site needs $66m a year. After using the $48m surplus, it takes $18m a year from hospitals. Diverting $90m saves $142m in case costs, or $1.58 per hospital dollar.',415,12.5,17)
    take(pg,'Keep the full $1bn annual hospital allocation as a policy choice. The case gives no patient outcomes with which to price the services forgone.',456)
    bottom(pg,6,'Case pp. 27 and 31–34. Ledger in $bn. Slide 2 prices a larger $770m transfer. Its average return differs from the return on the 23rd site.')
    new(pg,'Q3   /   Diplomacy and the refinery','Defer paid talks and decline the oil contract','Talks could pay for themselves with spare funds. Oil receipts could expand the budget, but reopening the refinery would reverse a public mandate.')
    for x,head,val,lab,body,small in [(43,'Diplomacy','$1.00bn','per year of talks','Talks reduce war probability by 15% of its starting value. After civil works, this pays for itself above 13.58% if there is a spare $1bn. The central forecasts all clear that threshold.','Only $48m a year is free. Substituting talks for sites raises five-year cost. Defer paid talks in every year from 2027 to 2031.'),
        (492,'Northland’s oil offer','$1.75bn','additional five-year revenue','The $350m annual receipts let the ministry choose a portfolio with $1.02bn lower expected case cost. This quantifies the value of extra budget room.','In 2025, 83% voted to end production. Decline the contract. Reconsider only with fresh consent and evidence that the benefits exceed restart, pollution and production costs.')]:
        txt(pg,x,160,head,23,'Times-Roman');txt(pg,x,207,val,37,'Times-Roman',TEAL);txt(pg,x,232,lab,13,'Bold',MUTED)
        pg.para(x,267,body,409,13.5,19);pg.para(x,366,small,409,13.5,19)
    pg.rule(464,145,464,430,LINE,1)
    take(pg,'Reinforcing the closed refinery is a separate choice. If both refinery cells retain less than 83.3% of mapped industrial value, a bridge gives the higher marginal return.',450)
    bottom(pg,7,'Case pp. 13, 15–19, 27, 34 and 36. The fiscal oil comparison excludes unpriced environmental and restart effects.')
    new(pg,'Q1 & Q6   /   Finding 2 of 3   /   Buying better information','A perfect risk report is worth at most $114m from the budget',
        'Before contracts are signed, a report identifies a low- or high-risk future. These two scenarios are equally likely, with half or 1.5 times the central war probabilities.')
    txt(pg,42,154,'Value of a report before the 2027 decision',19,'Times-Roman')
    txt(pg,44,178,'Report accuracy',10.5,'Bold',MUTED)
    for x,col,lab in [(146,TEAL,'Value if the report is free'),(303,RUST,'Maximum fee in 2027')]:
        pg.rect(x,169,10,9,col);txt(pg,x+15,178,lab,10.4,'Body',MUTED)
    xx,span=152,294
    for i,rec in enumerate(funds['results']):
        y=215+i*63
        txt(pg,46,y+12,pct(rec['accuracy'],0),17,'Times-Roman')
        for j,(key,col) in enumerate([('gross',TEAL),('ceiling',RUST)]):
            amount=1000*rec[key];length=span*amount/220
            pg.rect(xx,y+j*17,max(length,1),10,col)
            txt(pg,xx+length+5,y+9+j*17,f'${amount:.0f}m',10.4,'Bold',col)
    txt(pg,44,409,'The free-report value assumes no purchases have been made.',10.6,'Body',MUTED)
    txt(pg,505,154,'Why the price changes',20,'Times-Roman')
    pg.para(505,182,'At 80% accuracy, even a low signal leaves risk at 70% of central. The plan changes just below 69.9%, so the report changes no purchase.',404,12.9,17)
    pg.para(505,249,'A perfect low signal saves $411m by switching to eight sites. A high signal changes nothing. With equal chances, gross value is $205m.',404,12.9,17)
    pg.para(505,316,'At a $114m fee, the high-risk plan can start 21 sites now and one next year. A higher fee delays another site. The lost protection makes buying the report uneconomic.',404,12.9,17)
    take(pg,'A 90%-accurate report can justify a $23m fee from the existing budget. Even perfect identification of the risk scenario justifies at most $114m from that budget.',450)
    bottom(pg,8,'Hypothetical signal accuracy applies to the risk scenario. Actual war remains uncertain. Each branch pays the fee up front and keeps the hospital allocation.')
    new(pg,'Q4 & Q6   /   Finding 3 of 3   /   Keeping options open','Leaving room to buy later can save $41m','In 2027 the ministry must make one decision before learning which future it faces. In 2028 it can revise new purchases. Existing instalments remain due in both futures.')
    txt(pg,42,155,'What to buy before and after the report',19,'Times-Roman')
    pg.para(42,180,'With a perfect January 2028 signal and later risk at 0.2× or 1.8× central, the model stages the purchases below.',435,12.5,17)
    pg.rect(42,222,432,60,LIGHT)
    txt(pg,54,243,'2027   /   Before the signal',13.5,'Bold')
    txt(pg,54,267,'Start 19 sites. Pay cash for one, finance 18.',12,'Body')
    pg.rule(255,282,255,305,TEAL,1.3);pg.rule(146,305,365,305,TEAL,1.3)
    pg.rule(146,305,146,324,TEAL,1.3);pg.rule(365,305,365,324,TEAL,1.3)
    for x,signal,action,bill in [(42,'LOW RISK','Add 0 sites','$1.188bn / yr'),(261,'HIGH RISK','Finance 3 more sites','$1.436bn / yr')]:
        pg.rect(x,324,213,92,'#E8F2EB')
        txt(pg,x+12,345,signal,11,'Bold',TEAL)
        txt(pg,x+12,370,action,16,'Times-Roman')
        txt(pg,x+12,394,bill+' in 2028–31',10.9,'Body')
    txt(pg,511,155,'What waiting is worth',19,'Times-Roman')
    pg.table(511,172,['One perfect signal arrives','Expected savings'],[
        ['2028, half vs 1.5× risk','$0m'],
        ['2028, 0.2× vs 1.8× later risk','$41m'],
        ['2029, same wide risk spread','$0m'],
        ['2028, all 22 already signed','$0m'],
    ],[258,144],30,11.1,highlight=(1,),right=(1,))
    txt(pg,511,353,'$41m',27,'Times-Roman',TEAL)
    pg.para(511,375,'Expected gain from staging in the wide-risk test. If the spread is narrower, buying all 22 now wins even with a perfect 2028 signal.',396,12,17)
    take(pg,'If instalments are already signed, keep paying them. With only $48m free each year, the model cannot add another civil site within the existing budget.',450)
    bottom(pg,9,'Exact two-branch search over civilian works. Broad 2028 shock leaves 2027 risk unchanged. Pass and talks are included in the static comparison.')
    new(pg,'Q6   /   Decision and downside','Commit to 22 sites. Keep a rule for revisiting it.','One in three simulated futures has no war. The government still pays the instalments. Other futures bring repeated damage, especially when tensions persist.')
    txt(pg,42,150,'Simulated five-year cost',18,'Times-Roman')
    counts=np.array(MC['hist_counts'])[:52];mx=max(counts);xx,yy,w,h=60,284,382,99
    for j in [0,.5,1]:
        pg.rule(xx,yy-j*h,xx+w,yy-j*h,LINE,.6)
        txt(pg,xx-4,yy-j*h+3,f'{100*j*mx/MC["n"]:.0f}%',9,'Body',MUTED,'right')
    for j,c in enumerate(counts):
        hh=h*c/mx
        pg.rect(xx+j*w/52,yy-hh,w/52-1,hh,TEAL if j*5<L['p95'] else RUST)
    for j in [0,50,100,150,200,250]:txt(pg,xx+j/260*w,302,str(j),9.5,'Body',MUTED,'center')
    txt(pg,250,319,'Five-year public spending plus damage ($bn)',10,'Body',MUTED,'center')
    pg.para(43,342,f"About 5% of runs exceed {cash(L['p95'])}. At 1.5× risk, 22 sites save $17.06bn vs no action. At half risk they still save $0.85bn, but eight sites do better.",432,11.25,15)
    txt(pg,490,150,'Average cost in the worst 5% of runs',18,'Times-Roman')
    stress={r['scenario']:r['cvar'] for r in MC['stress'] if r['policy']=='Central'}
    for idx,(label,value) in enumerate([('One conflict onset',stress['Single onset']),('50% annual recovery',stress['Half recovery']),
                                        ('Central simulation',L['cvar']),('Persistent tensions',stress['Persistent tensions']),
                                        ('Tensions and dearer repairs',stress['Tensions and repair prices'])]):
        y=170+26*idx
        txt(pg,491,y+8,label,9.6,'Bold' if idx in (2,4) else 'Body')
        pg.rect(648,y,165*value/375,9,RUST if idx==4 else TEAL)
        txt(pg,911,y+8,cash(value),10,'Bold',INK,'right')
    pg.para(490,319,'No action averages $237.64bn in the worst 5%. Across nine forecasts, 19 sites cut the largest gap to that forecast’s best plan from $4.62bn to $3.88bn. This costs $0.71bn at central risk.',422,11.25,15)
    pg.rule(40,385,920,385,LINE,.8)
    for x,head,body in [
        (42,'$8.96bn','Expected net saving vs no action. Finance 22 sites in 2027 and keep $1bn a year for hospitals. Defer talks and decline the oil offer.'),
        (344,'69.9%','If the five annual risks fall together below this share of central risk, replan before signing. At 90% accuracy the early report is worth $23m.'),
        (638,'$41m','Value of staging when a perfect 2028 report can distinguish very different risks. Once all 22 contracts are signed, that option is gone.')]:
        txt(pg,x,416,head,25,'Times-Roman',TEAL)
        pg.para(x,438,body,274,11.2,14.5)
    bottom(pg,10,'1,048,576 runs. Base case uses independent annual war draws, full asset recovery and 25% shared regional shocks. Histogram shown to $260bn.')
    pg.finish();(OUT/'slide_scene.json').write_text(json.dumps(pg.pages,separators=(',',':'),default=lambda v:v.item()),encoding='utf-8')
if __name__=='__main__':mk()
