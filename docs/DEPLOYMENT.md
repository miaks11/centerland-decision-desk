# Deploy with a Python backend

This repository carries a Docker and Render configuration. Any provider running the included container behind HTTPS can serve the full app. A static host serves the JavaScript comparison only.

1. Push the contents of this repository to your GitHub account.
2. In Render, create a Blueprint connected to that repository and deploy the web service. Review the service plan before confirming. The configuration uses the free plan, which can sleep after idle periods.
3. Open the provider testing URL and run the full Python optimiser twice. For the second run, set the war probability multiplier to 0.5. Verify the results below before sharing the URL.

```bash
curl -fsS "$CENTERLAND_URL/api/status"
curl -fsS -H 'Content-Type: application/json' -d '{}' "$CENTERLAND_URL/api/optimise"
```

The first response reports Python and SciPy/HiGHS. The second returns `site_count: 22`, five budget-compliant payments and an objective near 55.560393. In the browser, rerunning at multiplier 0.5 returns eight sites and an objective near 30.999643. The status tab must show **Full annual Python solution** after each solve.

The first-party app and API use the same HTTPS origin. The container runs without root privileges and stops searches that exceed the configured time limit. The service does not need user credentials or a database.
