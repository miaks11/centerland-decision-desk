"""Price a pre-2027 intelligence report paid from the first defence appropriation.

Units are billions of dollars. Only the timing of the intelligence fee changes
relative to the two-state, equal-prior experiment in information.py.
"""
import json
from functools import reduce
from math import gcd

import numpy as np

from information import posterior, records
from model import CENTRAL, K, OUT, T, annual, hard_cash, optimise


def first_year_cash_grid():
    """All allowed first-year civil purchase and operating payments are on this grid."""
    amounts = [hard_cash(0, "cash")[0], hard_cash(0, "terms")[0],
               K["diplomacy_annual_bn"], K["pass_price_bn"],
               K["pass_financed_bn"] / K["pass_duration"]]
    millions = [round(1000 * value) for value in amounts]
    if not np.allclose(millions, np.array(amounts) * 1000, atol=1e-8, rtol=0):
        raise ValueError("This certificate requires first-year prices in whole millions.")
    return reduce(gcd, millions) / 1000


def price_report(accuracy, no_report_cost):
    probabilities = posterior(accuracy)
    budget = K["annual_budget_bn"]
    quantum = first_year_cash_grid()
    if abs(budget / quantum - round(budget / quantum)) > 1e-8:
        raise ValueError("The first appropriation must be aligned with the payment grid.")

    def evaluate(fee):
        caps = np.full(T, budget)
        caps[0] -= fee
        branches = []
        for path in probabilities:
            plan, objective = optimise("Intelligence paid in 2027", path, cap=caps)
            branch = records(plan, path)
            assert abs(branch["total"] - objective) < 1e-7
            assert np.all(annual(plan, path)["cash"] <= caps + 1e-7)
            branches.append(branch)
        policy_cost = sum(row["total"] for row in branches) / 2
        return dict(fee=fee, portfolio_cost=policy_cost,
                    net_gain=no_report_cost - policy_cost - fee, branches=branches)

    free = evaluate(0.)
    gross = max(0., free["net_gain"])
    spare = min(budget - row["cash"][0] for row in free["branches"])
    if gross <= spare + 1e-9:
        chosen = evaluate(gross)
        return dict(accuracy=accuracy, gross=gross, ceiling=gross,
                    binding="economic value", at_ceiling=chosen, next_grid=None)

    # Increasing the fee raises expenditure and shrinks both feasible sets.
    # Between adjacent grid points the same first-year portfolios are feasible
    # as at the upper fee, since the base appropriation is on the cash grid.
    lo, hi = 0, min(round(budget / quantum), int(np.ceil(gross / quantum)))
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if evaluate(mid * quantum)["net_gain"] >= -1e-9:
            lo = mid
        else:
            hi = mid
    upper = evaluate(hi * quantum)
    interior_ceiling = no_report_cost - upper["portfolio_cost"]
    ceiling = max(lo * quantum, min(hi * quantum, interior_ceiling))
    chosen = evaluate(ceiling)
    return dict(accuracy=accuracy, gross=gross, ceiling=ceiling,
                binding="first-year appropriation", at_ceiling=chosen, next_grid=upper)


def run():
    _, no_report_cost = optimise("No purchased report", CENTRAL)
    return dict(first_year=2027, budget=K["annual_budget_bn"],
                grid=first_year_cash_grid(), no_report_cost=no_report_cost,
                results=[price_report(q, no_report_cost) for q in (.8, .9, 1.)])


if __name__ == "__main__":
    result = run()
    (OUT / "intelligence_budget.json").write_text(json.dumps(result, indent=2) + "\n")
    for row in result["results"]:
        print(f'{row["accuracy"]:.0%}: gross ${1000*row["gross"]:.3f}m, '
              f'2027 fee ceiling ${1000*row["ceiling"]:.3f}m')
