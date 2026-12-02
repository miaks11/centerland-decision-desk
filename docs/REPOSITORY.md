# Centerland Decision Desk

The default uses the organiser’s **334-region planner**. The map selector also reproduces our independent **337-region printed-map transcription**. See [map source reconciliation](docs/MAP_SOURCES.md). The primary machine-readable results are `outputs/planner_reference.json`, with `files/Centerland_Planner_Finance.csv` and `files/Centerland_Planner_Regions.csv`. The remaining analytical snapshots preserve the printed-map experiment. The programme, net saving and signed annual commitments agree on both maps.


A reproducible economics and computer science project for the fictional Economics World Cup 2026 finals case. Change the annual conflict forecast or funding assumptions to compare procurement schedules, expected physical damage and the five-year treasury ledger.

[Open the live Python-backed application](https://centerland-decision-desk.onrender.com). Under **Decision & finance**, choose **Run full annual Python optimiser**. The first request on the free hosting plan can take time while the service starts.

| Verification scenario | Sites | Spending plus expected damage |
| --- | ---: | ---: |
| Central forecast | 22 | $55.560393bn |
| Half the annual probabilities | 8 | $30.999643bn |

The $24.56bn difference across the two rows combines a change of forecast with a change of policy. Keeping 22 sites under the same half-risk forecast would cost $31.410196bn. Replanning saves $410.553m at that fixed risk.

At the same half-risk forecast a simple rule already chooses eight sites. Financing all eight costs $120m more than paying cash for four. That is the incremental saving against the stronger benchmark.

## What the experiments establish

- In a hypothetical equal-prior low/high scenario, a perfect report before the 2027 decision has $205.277m of gross value. If its fee must come from the first-year budget, its highest worthwhile bid is $114m. At 90% accuracy the corresponding bid is $23.309m. The research script re-solves each signal branch after reserving the fee.
- If an accurate 2028 signal separates sufficiently different risk paths and the government has left room for later contracts, staged site purchases can save $40.832m in the wide stress. Committing to all 22 first removes that opportunity. These are labelled reference experiments on the dashboard.
- The complete mixed military and civil catalogue has no optimality certificate here. For a fixed $5bn rival, its expected damage at central risk would need to be below $49.80706bn to beat the best civil plan at every common risk multiplier from 0.5 to 1.5. Both endpoints and each annual budget must pass. The model does not estimate an omitted rival’s actual damage.

## Run

Use Python 3.12.

```bash
python -m pip install -r requirements-web.txt
python serve.py
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). Select **Run full annual Python optimiser** to invoke the actual solver. For deployment and a post-deployment smoke test, see [Deployment](docs/DEPLOYMENT.md).

## Architecture

```mermaid
flowchart LR
    Data["Reviewed case inputs"] --> Build["Python data build"]
    Build --> App["Browser controls and charts"]
    App -->|JSON assumptions| Solver["Python and HiGHS"]
    Solver -->|Schedule and cash flows| App
```

- The JavaScript in `src/dashboard.html` enumerates its 2027-start menu and renders the charts and ledger. The standalone HTML includes the audited case data, so this mode runs offline.
- `serve.py` exposes `POST /api/optimise`. Each request starts an isolated `src/decision.py` process. `src/model.py` searches annual integer purchase schedules with SciPy/HiGHS. The browser independently checks the returned objective before presenting it.
- `src/information.py` runs separate experiments on the value of intelligence and branch-specific purchases. `src/simulation.py` generates paired loss paths. The dashboard displays reference Monte Carlo results and a separately identified live browser distribution. The web endpoint solves the annual portfolio.

## Method and scope

The objective combines public expenditure and expected physical damage. Each year has its own budget. The central model protects the hospital allocation and compares civilian works, paid talks and the national pass. The forecast grades five case sources on six dimensions. The grades and hypothetical signal accuracy are modelling judgements. Exact solver results apply within the civilian menu and chosen assumptions. Simulation results depend on the stated recovery and dependence assumptions. The data directory contains transcribed case inputs and audit decisions. It excludes the original organiser PDF and map images.

## Validation

```bash
python tests/web_service_qa.py
python tests/final_audit.py
python tests/review_qa.py
python -m pip install -r requirements-browser.txt
python -m playwright install chromium
python tests/dashboard_qa.py
```

The first suite hits the real endpoint for both scenarios, checks the annual cash limit and verifies rejection of invalid inputs. The browser suite checks editable assumptions, the exact result, the regional map, downloads and mobile layout. GitHub Actions runs these validation suites on pushes and pull requests. The `outputs/` directory records model and experiment results independently of the web UI.

## Reproduce the analytical results

Install the pinned dependencies with `python -m pip install -r requirements.txt`.
From the repository root, run these commands in order.

```bash
PYTHONPATH=src python -c "from analysis import generate; from comparisons import run; run(generate())"
python src/information.py
python src/intelligence_budget.py
PYTHONPATH=src python -c "import json; import simulation; from model import OUT; simulation.run(json.loads((OUT/'analysis.json').read_text()))"
python src/catalogue_screen.py
python tests/final_audit.py
python src/build_dashboard.py
```

## Rebuild the presentation and supporting documents

With the Python requirements installed, run `python reproduce.py` from the repository root. This also rebuilds the data, simulation, software, slide PDF, technical appendix and private study guide. For the editable PowerPoint, install Node.js, run `npm install` and then `python reproduce.py --pptx`. Test with `python tests/slides_qa.py`. The two included application captures are authentic software output. The original organiser scans and private correspondence are excluded. The optional scan-based check requires the entrant’s original attachment.

### Research code

| File | Question it answers |
| --- | --- |
| [Forecasts](src/forecast.py) | How do source judgements, pooling and uncertainty change annual war probabilities? |
| [Annual model](src/model.py) | How do purchase dates and outstanding commitments affect feasible policies? |
| [Pooling and policy experiments](src/analysis.py) | Which civil plan minimises cost, worst-case cost or maximum regret? |
| [Signals and adaptive policy](src/information.py) | When would information or staged purchases change the plan? |
| [Budget-paid information](src/intelligence_budget.py) | How much can the treasury pay for a signal that displaces first-year investment? |
| [Catalogue thresholds](src/catalogue_screen.py) | What public spending and aggregate damage would another feasible portfolio need to beat? |
| [Loss simulation](src/simulation.py) | What happens when conflict, damage and repair prices cluster? |
| [Independent checks](tests/review_qa.py) | Do the branch ledgers and all-risk catalogue thresholds reconcile? |

## Attribution and AI use

The entrant set the project direction, set the research priorities and requested revisions. ChatGPT assisted substantially with the analysis, code, testing and writing. Economic inputs and competition rules are credited to the Economics World Cup 2026 case. SciPy supplies the optimisation interface, and HiGHS supplies the solver. This is a competition entry using the fictional case, separate from the organiser’s map simulator.


## Temporary budget shock

Enter 0.25 in **2027-only budget cut** to test a $1.25bn first-year cap followed by four $1.50bn caps. Recalculate to solve the early-start menu, then run the annual Python optimiser. Both preserve the hospital budget. In the official map the result moves from $56.476043bn to $56.079653bn. Run `python src/budget_benchmarks.py` to reproduce this and the matched scenarios. The scenario is a stress test, not a change to the case appropriation.
