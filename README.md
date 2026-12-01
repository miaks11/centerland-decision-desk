# Centerland Decision Desk

A reproducible economics and computer science project for the fictional Economics World Cup 2026 finals case. Change the annual conflict forecast or funding assumptions to compare procurement schedules, expected physical damage and the five-year treasury ledger.

| Verification scenario | Sites | Spending plus expected damage |
| --- | ---: | ---: |
| Central forecast | 22 | $54.527229bn |
| Half the annual probabilities | 8 | $30.483061bn |

The $24.04bn difference across the two rows combines a change of forecast with a change of policy. Keeping 22 sites under the same half-risk forecast would cost $30.893615bn. Replanning saves $410.553m at that fixed risk.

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
python -m pip install -r requirements-browser.txt
python -m playwright install chromium
python tests/dashboard_qa.py
```

The first suite hits the real endpoint for both scenarios, checks the annual cash limit and verifies rejection of invalid inputs. The browser suite checks editable assumptions, the exact result, the regional map, downloads and mobile layout. GitHub Actions runs the two suites on pushes and pull requests. The `outputs/` directory records model and experiment results independently of the web UI.

## Reproduce the analytical results

Install the pinned dependencies with `python -m pip install -r requirements.txt`.
From the repository root, run these commands in order.

```bash
PYTHONPATH=src python -c "from analysis import generate; from comparisons import run; run(generate())"
python src/information.py
PYTHONPATH=src python -c "import json; import simulation; from model import OUT; simulation.run(json.loads((OUT/'analysis.json').read_text()))"
python src/catalogue_screen.py
python tests/final_audit.py
python src/build_dashboard.py
```

## Attribution and AI use

The entrant set the project direction, commissioned the decision tool and reviewed successive submission versions. ChatGPT assisted substantially with the analysis, code, testing and writing. Economic inputs and competition rules are credited to the Economics World Cup 2026 case. SciPy supplies the optimisation interface, and HiGHS supplies the solver. This is a competition entry using the fictional case, separate from the organiser’s map simulator.
