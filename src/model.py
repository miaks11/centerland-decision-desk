"""Exact public-investment comparison for the five-year Centerland case. Money in $bn."""
from __future__ import annotations
import csv
import json
import os
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = Path(os.environ.get("CENTERLAND_RESULTS_DIR", ROOT / "outputs"))
MAP_BASIS = os.environ.get("CENTERLAND_MAP_BASIS", "printed")
A = json.loads((DATA / "assumptions.json").read_text())
K = A["official"]
J = A["judgement"]
YEARS = A["years"]
T = len(YEARS)
KEY = json.loads((DATA / "map_key.json").read_text())
with (DATA / "stakeholders.csv").open() as stream:
    STAKE = list(csv.DictReader(stream))
P = np.array([[float(s[str(y)]) for y in YEARS] for s in STAKE])
from forecast import weights
WEIGHTS = weights()
CENTRAL = WEIGHTS @ P

def write_csv(path, rows):
    rows = list(rows)
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

def digitise():
    with (DATA/"map_review.csv").open() as f:
        reviewed={a["cell"]:a for a in csv.DictReader(f)}
    names = {cell: label for label, cells in KEY["site_groups"].items() for cell in cells.split()}
    rows = []
    with (DATA / "map_transcription.csv").open() as f:
        for line in csv.DictReader(f):
            land, zone = line["land_A_to_AF"], line["zone_A_to_AF"]
            assert len(land) == len(zone) == 32
            for col, l, z in zip(KEY["columns"], land, zone):
                if l == ".":
                    assert z == "."
                    continue
                cell = col + line["row"]
                kind, v = KEY["land_codes"][l]
                rec=reviewed[cell]
                if rec["reviewed_land"] != kind:
                    kind,v=KEY["land_codes"]["r"]
                threat, q = KEY["zones"].get(z, ("Water overlay", None))
                assert (q is None) == (v == 0)
                rows.append(dict(cell=cell, column=col, row=int(line["row"]), land=kind,
                                 site=names.get(cell, ""), value_m=v, zone=threat,
                                 prior_land=rec["previous_land"], rural_patch_centres=int(rec["rural_patch_centres"]),
                                 valuation_note=rec["valuation_rationale"],
                                 damage_probability_if_war="" if q is None else q,
                                 conditional_loss_m=round(v * (q or 0), 6),
                                 map_review="thin border / inferred" if cell in KEY["review_edges"] else "mapped"))
    return rows

def planner_cells():
    """Economic values and geographic IDs read from the organiser's published planner."""
    with (DATA / "planner_regions.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    for record in rows:
        record['row'] = int(record['row'])
        record['value_m'] = int(record['value_m'])
        record['conditional_loss_m'] = float(record['conditional_loss_m'])
        if record['damage_probability_if_war'] != '':
            record['damage_probability_if_war'] = float(record['damage_probability_if_war'])
        record.update(prior_land=record['land'], rural_patch_centres=0, map_review='mapped',
                      valuation_note='EWC planner economic classification and terrain fields')
    return rows

if MAP_BASIS not in ('printed', 'planner'):
    raise ValueError('Choose the printed or planner economic map.')
CELLS = planner_cells() if MAP_BASIS == 'planner' else digitise()
LOOK = {c["cell"]: c for c in CELLS}
# Row, then west-to-east column, breaks financially immaterial ties within each value group.
ORDERED = sorted(CELLS, key=lambda c: (-c["conditional_loss_m"], c["row"], KEY["columns"].index(c["column"])))
B = sum(c["conditional_loss_m"] for c in CELLS) / 1000
V = sum(c["value_m"] for c in CELLS) / 1000

@dataclass
class Plan:
    name: str
    diplomacy: list
    pass_start: int | None
    pass_terms: str
    sites: list  # Records contain a cell ID, index of the purchase year, and cash/terms.
    def export(self):
        return vars(self).copy()

def no_action(name="No action"):
    return Plan(name, [0]*T, None, "cash", [])

def pass_vectors(start, terms):
    cash, reduction = np.zeros(T), np.zeros(T)
    if start is not None:
        rates = K["pass_reductions"]
        reduction[start:] = [rates[min(i, len(rates)-1)] for i in range(T-start)]
        if terms == "cash":
            cash[start] = K["pass_price_bn"]
        else:
            cash[start:start+3] = K["pass_financed_bn"]/3
    return cash, 1 - reduction

def hard_cash(year, terms):
    cash = np.zeros(T)
    if terms == "cash":
        cash[year] = K["hardening_unit_bn"]
    else:
        cash[year:] = K["hardening_unit_bn"]*(1+K["instalment_fee"])/(T-year)
    return cash

def annual(plan, p=CENTRAL, fiscal_budget=None, oil=False, damage_scale=1.0):
    p = np.asarray(p, dtype=float)
    if p.shape != (T,) or np.any((p<0)|(p>1)):
        raise ValueError("Specify five probabilities in [0,1].")
    d = np.array(plan.diplomacy, dtype=int)
    pass_cash, pass_factor = pass_vectors(plan.pass_start, plan.pass_terms)
    purchased, instalments, avoided = np.zeros(T), np.zeros(T), np.zeros(T)
    for s in plan.sites:
        when, mode = s["year"], s["mode"]
        (purchased if mode == "cash" else instalments)[:] += hard_cash(when, mode)
        avoided[when:] += K["hardening_loss_reduction"]*LOOK[s["cell"]]["conditional_loss_m"]/1000
    dp = K["diplomacy_annual_bn"] * d
    opex = np.zeros(T)  # The selected civil works have no stated annual operating charge.
    cash = dp + pass_cash + purchased + instalments + opex
    risk = p * (1 - d*K["diplomacy_reduction"])
    cond = (B - avoided)*pass_factor*damage_scale
    damage = risk*cond
    budget = (K["annual_budget_bn"] if fiscal_budget is None else fiscal_budget)
    oil_revenue = np.repeat(K["oil_annual_revenue_bn"] if oil else 0., T)
    gap = np.maximum(0, cash-budget-oil_revenue)
    healthcare = np.minimum(K["health_allocation_bn"], gap)
    site_fee = instalments * K["instalment_fee"] / (1 + K["instalment_fee"])
    return dict(year=np.array(YEARS), probability=p, after_diplomacy=risk,
                baseline_damage=p*B*damage_scale, conditional_damage=cond, damage=damage,
                diplomacy_cash=dp, pass_cash=pass_cash, site_upfront=purchased,
                site_instalments=instalments, operating=opex, cash=cash, total=cash+damage,
                core_budget=np.broadcast_to(budget, (T,)).copy(), oil_revenue=oil_revenue,
                healthcare_transfer=healthcare, healthcare_retained=K["health_allocation_bn"]-healthcare,
                site_principal_paid=purchased+instalments-site_fee, site_finance_fee_paid=site_fee,
                unfunded=np.maximum(0,gap-K["health_allocation_bn"]),
                headroom=budget+oil_revenue-cash)
def cost(plan, p=CENTRAL):
    return float(annual(plan, p)["total"].sum())

def optimise(name, paths, cap=1.5, benchmarks=None, allow_sites=True,
             allow_pass=True, allow_dip=True, allow_terms=True, max_spend=None, health_price=0., stability_price=0., core_budget=1.5, site_years=range(T)):
    """Exact MILP in the documented civilian menu. Minimise expected cost or maximum regret.

    Enumerate the single national project's feasible start and financing mode. Group identical
    site values. A single binary per year linearises the joint benefit of diplomacy and hardening.
    """
    paths = np.atleast_2d(np.asarray(paths))
    robust = benchmarks is not None
    if not robust and len(paths)!=1:
        raise ValueError("Multiple paths require per-path regret benchmarks.")
    can = np.broadcast_to(np.asarray(cap, dtype=float), (T,))
    # A unit costing 0.30 cannot earn more than this upper bound in any scenario.
    group = {}
    for cell in ORDERED:
        e = cell["conditional_loss_m"]/1000
        if allow_sites and e > 0 and (stability_price > 0 or e*K["hardening_loss_reduction"]*paths.sum(axis=1).max() >= K["hardening_unit_bn"]-1e-10):
            group.setdefault(e,[]).append(cell["cell"])
    levels = list(group)
    purchase = [(e,t,m) for e in levels for t in site_years for m in
                (("cash","terms") if allow_terms and t<T-1 else ("cash",))]
    n = len(purchase)
    ds, zs, obj = n, n+T, n+2*T
    hs,peak,trough=n+2*T+1,n+3*T+1,n+3*T+2
    nv=trough+1
    eye = np.eye(nv)
    cash = np.zeros((T,nv)); saved = np.zeros((T,nv))
    caps = np.zeros(nv); caps[obj] = np.inf
    for j,(e,t,m) in enumerate(purchase):
        cash[:,j]=hard_cash(t,m)
        saved[t:,j] = K["hardening_loss_reduction"]*e
        caps[j]=len(group[e])
    bound = sum(K["hardening_loss_reduction"]*e*len(ids) for e,ids in group.items())
    cash[:,ds:zs] = np.eye(T)*K["diplomacy_annual_bn"]
    caps[ds:zs]=int(allow_dip);caps[zs:obj]=bound
    caps[hs:peak]=max(can) if health_price else 0.
    caps[peak:]=max(can) if stability_price else 0.
    integrality=np.zeros(nv);integrality[:zs]=1
    static=[]
    def le(matrix, maximum):
        static.append((np.asarray(matrix).reshape(-1,nv),np.atleast_1d(maximum)))
    for e in levels:
        v=np.zeros(nv);v[:n]=[int(g==e) for g,t,m in purchase];le(v,len(group[e]))
    for t in range(T):
        d,z=eye[ds+t],eye[zs+t]
        le(z-saved[t],0);le(z-bound*d,0);le(saved[t]-z+bound*d,bound)
    options=[(None,"cash")]
    if allow_pass:
        options += [(t,m) for t in range(T-K["pass_duration"]+1) for m in ("cash","terms")]
    best=None; best_value=np.inf
    for start,terms in options:
        pc,fac=pass_vectors(start,terms)
        if np.any(pc>can+1e-10):continue
        rows=list(static)+[(cash,can-pc)]
        if health_price or stability_price:
            for t in range(T):
                if health_price:rows.append(((cash[t]-eye[hs+t])[None,:],np.array([np.broadcast_to(core_budget, (T,))[t]-pc[t]])))
                if stability_price:
                    rows.append(((cash[t]-eye[peak])[None,:],np.array([-pc[t]])))
                    rows.append(((eye[trough]-cash[t])[None,:],np.array([pc[t]])))
        if max_spend is not None:
            if pc.sum()>max_spend+1e-9:continue
            rows.append((cash.sum(axis=0,keepdims=True),np.array([max_spend-pc.sum()])))
        for i,p in enumerate(paths):
            q=p*fac
            constant=pc.sum()+B*q.sum()
            co=cash.sum(axis=0)-q@saved
            co[ds:zs]-=K["diplomacy_reduction"]*B*q
            co[zs:obj]+=K["diplomacy_reduction"]*q
            co[hs:peak]=health_price;co[peak]=stability_price;co[trough]=-stability_price
            co[obj]=-1
            reference=benchmarks[i] if robust else 0
            rows.append((co[None,:],np.array([reference-constant])))
        mat=np.vstack([a for a,b in rows]); upper=np.concatenate([b for a,b in rows])
        ans=milp(eye[obj],integrality=integrality,bounds=Bounds(np.zeros(nv),caps),
                 constraints=LinearConstraint(mat,-np.inf,upper),options={"mip_rel_gap":0.0})
        if not ans.success:
            raise RuntimeError(f"Solver failed for {name}: {ans.message}")
        if ans.fun >= best_value-1e-8:continue
        xs=np.rint(ans.x[:n]).astype(int);d=np.rint(ans.x[ds:zs]).astype(int).tolist()
        records=[];used={e:0 for e in levels}
        for amount,(e,t,m) in zip(xs,purchase):
            for cell in group[e][used[e]:used[e]+amount]:
                records.append(dict(cell=cell,year=t,mode=m))
            used[e]+=amount
        plan=Plan(name,d,start,terms,records)
        realised=(max(cost(plan,p)-b for p,b in zip(paths,benchmarks)) if robust else cost(plan,paths[0]))
        actual_cash=annual(plan,paths[0])['cash']
        realised+=health_price*np.maximum(0,actual_cash-core_budget).sum()+stability_price*np.ptp(actual_cash)
        if abs(ans.fun-realised)>1e-6:raise AssertionError((name,ans.fun,realised))
        best,best_value=plan,realised
    return best,best_value
