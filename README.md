# Casualty Portfolio Lab

**Can a small portfolio forecast error hide a large miss in one business line?**

Parag Tiwari · Insurance analytics · Python · SQL · Power BI · scikit-learn

**[Open the live dashboard](https://parag-tiwari.github.io/casualty-portfolio-lab/)** · [Watch the walkthrough](docs/Walkthrough.mp4)  ·  [Read the report](docs/Claims-Review.pdf)  ·  [Explore the underlying data](outputs/portfolio.csv)  ·  [Power BI source](powerbi/Casualty.pbip)

[![Claims development review with a ten-year paid ratio comparison and six lines ranked by forecast gap](docs/overview.png)](https://parag-tiwari.github.io/casualty-portfolio-lab/)

A year-end 2007 forecast put ten-year payments at **68.46%** of net earned premium. Actual payments reached **69.03%**. That gap of **0.57 percentage points** hides a 25.45-point miss in medical malpractice, which accounted for 85.1% of the net shortfall.

**Decision:** retain chain ladder as the baseline and investigate medical malpractice separately. Review changes in settlement timing, reporting mix and large cases before applying a different model. [Read the committee brief](docs/brief.md).

## Try the analysis

[Launch the dashboard](https://parag-tiwari.github.io/casualty-portfolio-lab/) or open [dashboard.html](dashboard.html) via Download raw file and open the saved file in your browser. The dashboard runs offline.

1. Select **Medical malpractice** in the ranking. Compare its forecast with the observed payments.
2. Open **Loss triangle**, choose **Known in 2007**, then **Show outcomes**. Every green cell was available to the forecaster. Ochre cells are later observations.
3. Open **Model test**. Compare the one-year error for that line, then reset to see how the ranking changes across the book. Stress future payments using the slider.
4. In **Data & sources**, inspect the original-unit totals and export your selection.

## Analytical architecture

```mermaid
flowchart LR
 A[CAS Schedule P data] --> B[Python validation]
 B --> C[SQLite analytical model]
 C --> D[Development triangles]
 D --> E[Chain ladder baseline]
 D --> F[Random forest challenger]
 E --> G[Historical backtest]
 F --> G
 G --> H[Dashboard and Power BI]
 G --> I[Committee recommendations]
```

## Portfolio scorecard

| Measure | Result | Interpretation |
|---|---:|---|
| Forecast paid-to-premium ratio | 68.46% | Historical baseline |
| Observed paid-to-premium ratio | 69.03% | Realized outcome |
| Aggregate gap | 0.57 pp | Aggregate accuracy can conceal segment risk |
| Medical malpractice share of net shortfall | 85.1% | Priority for investigation |

## Limitations and decision guardrails

Historical aggregate development is not individual claim prediction. The sample is not a current market forecast; model comparisons must respect the historical information cutoff. A forecast gap alone does not establish its cause. Power BI source is provided; Desktop rendering has not been independently verified.

## Evidence and methodology

| Stage | What to inspect |
|---|---|
| Source | [CAS loss reserving sample](data/README.md) · 71,650 observations, 374 reporting codes, six lines |
| SQL | [Indexed snapshots, window functions and matched development pairs](sql/portfolio.sql) |
| Python | [Validation, historical forecast and rolling model evaluation](src/pipeline.py) |
| Development | [600 aggregate cells](outputs/development.csv) · [54 fitted link ratios](outputs/factors.csv) |
| Evaluation | [60 cohort results](outputs/portfolio.csv) · [270 one-year predictions](outputs/backtest.csv) |
| Power BI | [DAX measures](powerbi/measures.dax) · [Model and dashboard guide](docs/methods.md) |
| Quality | [Financial checks and leakage test](tests/test_project.py) · [Browser integration checks](tests/browser_check.py) |
| Automation | [Rebuild and validate](.github/workflows/analytics.yml) · [Publish dashboard](.github/workflows/pages.yml) |

The dataset contains actual historical summaries from US Schedule P filings, distributed as **clrd2025**. Accident years run from 1998 to 2007 and payment development through 2016. The release label does not describe the accident years. The sample does not represent today's entire market. No individual claim histories or simulated outcomes are used.

## Reproduce on Windows

Run in PowerShell with Python 3.12 from the repository root. All dashboard assets and precomputed results are already included.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.pipeline
.\.venv\Scripts\python.exe -m src.powerbi
.\.venv\Scripts\python.exe -m unittest -v
Start-Process .\dashboard.html
```

On macOS or Linux create the environment with `python3.12 -m venv .venv` and substitute `.venv/bin/python` for the interpreter above. For UI checks use the same interpreter to run `-m pip install playwright`, `-m playwright install chromium` and `tests/browser_check.py`. The test rebuilds the screenshot and print report.

Edit the HTML template, CSS and JavaScript under `src/` and rerun the pipeline. The root HTML is generated. DM Sans and Source Serif 4 are embedded with their [font licenses](src/fonts/). The local SQLite file includes the unaggregated source and is excluded from Git. The scheduled workflow repeats the historical backtest to detect regressions.
