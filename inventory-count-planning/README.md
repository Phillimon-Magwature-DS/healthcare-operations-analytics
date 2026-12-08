# Hospital inventory count planning

**Which 20 of 100 supply items should a hospital stores team count each week?** In a simulated 26-week evaluation, counting the 20 items with the largest historical discrepancies uncovered **48.96%** of all discrepancy value. Counting the highest-value stock uncovered **35.85%**. Rotating through the full roster uncovered **21.91%**.

[Download the interactive dashboard](https://raw.githubusercontent.com/Phillimon-Magwature-DS/healthcare-operations-analytics/main/inventory-count-planning/output/dashboard.html) and open the HTML file in a browser. If it opens as text, save the page as `dashboard.html`. The [results table](output/summary.csv) can be viewed directly on GitHub.

## The operating decision

A full count provides the most complete inventory picture, but staff time is limited. This study measures what each selection policy would have found at the same number of counts. All 100 items have a simulated physical count every week, so the denominator includes the discrepancies a policy would miss.

| Weekly policy | Discrepancy value found at 20 counts | Share of total | Unique items checked over 26 weeks |
|---|---:|---:|---:|
| Largest historical discrepancy | $32,796.17 | 48.96% | 20 |
| Highest average stock value | $24,013.87 | 35.85% | 20 |
| Rotating roster | $14,675.78 | 21.91% | 100 |

**Decision.** A supervisor seeking discrepancy value would start with historical ranking. It identified $8,782.30 more than the stock-value rule over 520 counts. Coverage changes that decision. The fixed list leaves 80 items unchecked throughout the evaluation. A pilot could reserve some slots for rotation, then measure both value found per count and the longest time any item goes unchecked. The mixed policy has yet to be evaluated here.

## How sensitive is the result to staff capacity?

| Items per week | Historical gap | Stock value | Rotation |
|---:|---:|---:|---:|
| 10 | 34.49% | 24.21% | 8.36% |
| 20 | 48.96% | 35.85% | 21.91% |
| 30 | 69.56% | 48.42% | 28.44% |
| 40 | 77.63% | 58.57% | 46.55% |

Under historical ranking, increasing capacity from 20 to 30 adds 20.60 percentage points of capture. The next ten slots add 8.07 points. A staffing decision would also need count time and the cost of investigating each exception.

## Method and metric definitions

- **Grain.** One item per week, 100 non-clinical supply items, 52 weeks and 5,200 simulated audits. Each SKU has a fixed USD unit cost.
- **Training.** Weeks 1–26 set two rankings. Historical gap uses the mean weekly absolute discrepancy in cents. Stock value uses mean recorded units times unit cost. Ties use ascending SKU. Both lists are frozen before evaluation.
- **Evaluation.** Weeks 27–52 provide 2,600 unseen item-week outcomes. The rotation starts at SKU 1, advances by the count budget each week and wraps around the roster.
- **Capture.** Sum of selected absolute unit differences times unit cost divided by the same sum across all items and evaluation weeks. The denominator is $66,987.35. Using absolute differences prevents overages from cancelling shortages. This measures the value flagged for reconciliation. It does not establish cash savings, theft or preventable loss.
- **Data quality.** SQLite enforces item keys, nonnegative quantities, a positive unit cost and a unique item-week. Python verifies foreign keys, complete training histories, evaluation cardinality and capture bounds.

## Reproduce

From this directory, run the following with Python 3.11 or newer. The project uses Python's standard library and its bundled SQLite engine.

```sh
python analyze.py
```

Open `output/dashboard.html` locally and change the weekly budget. To review the ranking logic, open [policies.sql](policies.sql).

| Generated file in output/ | Fields and use |
|---|---|
| items.csv | SKU, supply group and unit cost in integer US cents |
| audits.csv | Week, SKU, recorded units and physical count |
| priorities.csv | SKU and its two training-period priority ranks |
| weekly.csv | Weekly numerator and denominator in cents for each budget and policy |
| summary.csv | Evaluation-period totals in USD and pooled capture percentage |
| dashboard.html | Self-contained interactive report, usable offline |

The generator uses seed 2407 and Python 3.12 for the published run. The dashboard and summary are checked in. The remaining CSVs are rebuilt by the same command and can be imported into Excel or Power BI.

## Where the result may change

The simulation assigns each item a discrepancy frequency and typical discrepancy size. A subset changes frequency after week 26. Persistent differences favour a history-based rule. This is one simulated year, and a stockroom with rapid product turnover may behave differently. The replay assumes equal count effort and no effect of counting on future discrepancies. A live pilot would need observed count times, periodic full counts for comparison, and a policy for critical supplies that must always be checked.
