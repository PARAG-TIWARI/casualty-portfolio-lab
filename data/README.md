# Data provenance

The study uses the Casualty Actuarial Society loss reserving data derived from NAIC Schedule P filings, distributed in the [chainladder 0.10.1 package](https://pypi.org/project/chainladder/0.10.1/). The [sample catalog](https://chainladder-python.readthedocs.io/stable/user_guide/utilities.html) and [2007 cutoff example](https://chainladder-python.readthedocs.io/main/gallery/plot_next_diagonal_backtest.html) describe the data and valuation approach.

The pipeline locates `chainladder/utils/data/clrd2025.csv` in the installed distribution. It validates the file before loading it. SHA-256 digest:

```
045f10559ec9ed2bb0b4e5f74f9d611e20723ce51c7192a30b0dabcb75111456
```

The source contains 71,650 cumulative snapshots, not 71,650 distinct claims. There are 7,165 unique reporting code × line × accident year combinations, each observed at ten ages. The number of contributing codes changes across cohorts. No source rows are removed. Negative adjustments are retained. The raw file remains with the package. This repository ships aggregated analytical results.

| Source field | Use |
|---|---|
| GRCODE, LOB | Reporting entity code and business line. Names are not used as keys. |
| AccidentYear | Year in which losses arose, 1998–2007 |
| DevelopmentLag | Age from 1 through 10, with age one in the accident year |
| DevelopmentYear | Accident year plus age minus one |
| EarnedPremNet | Earned premium net of reinsurance. Count once per entity, line and year. |
| CumPaidLoss | Cumulative payments through the valuation year |
| IncurredLosses | Reported incurred losses at the same age, used in the forest |

All amount columns preserve the numeric scale in the source. Ratios are expressed per 100 units of net premium. Do not interpret raw counts as individual dollars. No external industry benchmark is mixed into the forecast.

## Output grain

- [development.csv](../outputs/development.csv) contains one row per line, accident year and age. Incremental payments are the first difference of cumulative payments. For age one the prior amount is zero.
- [factors.csv](../outputs/factors.csv) contains one line and starting age per row. Pairs counts the cohorts available to estimate each factor.
- [portfolio.csv](../outputs/portfolio.csv) contains one line and accident year per row. Age, paid and incurred refer to December 2007. Forecast and actual refer to age ten. Gap is actual minus forecast.
- [backtest.csv](../outputs/backtest.csv) uses a valuation year, line and accident year per row. Actual, forest and ladder are additional payments over the following year.
