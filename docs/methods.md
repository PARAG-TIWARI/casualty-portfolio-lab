# Forecast design and controls

## Historical replay

Build a six-line panel at ten development ages. Each line has ten accident years. At the December 2007 cutoff, 330 cells are available and the other 270 remain hidden. Grouping insurers within a line gives a volume-weighted view but masks differences among individual entities.

For each age from 1 to 9, divide the sum paid at the next age by the sum paid at the current age over the same cohorts. Both ages must be observable at the cutoff. Multiply the latest visible cumulative paid amount by all remaining age factors and round to the nearest source unit. The 1998 cohort is already at age ten and needs no projection. Later ages have fewer matched cohorts, including only one pair for the final link.

The gap in percentage points is 100 × (observed payments − forecast payments) / net earned premium. We sum the amounts before dividing. The sensitivity slider changes only projected future payments. No tail beyond ten years is assumed. Payments at age ten can still differ from ultimate losses.

## Rolling validation

For each cutoff from 2007 to 2015, train on transitions ending on or before that date. Predict the next year for every eligible line and accident year. The test has 54 cells in its first fold, falling by six per year to six in 2015. No model uses a posted reserve or a future outcome as an input.

The random forest has 160 trees, at least three observations per leaf and seed 15. It predicts incremental payments divided by net earned premium, using line, development age, paid ratio and incurred ratio. The comparator multiplies current cumulative paid by the historical age factor and subtracts current paid. Both predict the same payment increment. Weighted absolute percentage error divides total absolute deviation by total absolute observed increments. Large payment streams carry more weight. Scores overlap across cohorts and are descriptive, not independent statistical trials.

## Reconciliation

The pipeline checks the source checksum, unique keys, complete ages, premium stability, valuation arithmetic and positive aggregate denominators. The sum of incremental payments must reconcile to age-ten payments. Tests perturb future observations and require unchanged historical forecasts. SQL tables are available locally in outputs/book.sqlite.

## Power BI

Open powerbi/Casualty.pbip in Power BI Desktop and refresh. The Power Query partition embeds 60 aggregate records and requires no local absolute path. Three slicers control accident year, business line and development age at the cutoff. Age and year are linked by the common cutoff. Four cards and two charts compare the projection with observed payments.

With all filters cleared expect 58.53% paid by the cutoff, 68.46% forecast, 69.03% actual and 0.57 percentage points gap. Source JSON and field references were checked programmatically. Desktop rendering has not been verified. To reconstruct the model manually, import outputs/portfolio.csv as Book and add the measures in powerbi/measures.dax individually.
