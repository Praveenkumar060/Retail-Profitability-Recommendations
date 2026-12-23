# Retail profitability · Task 4

**Request Office supplier quotes first.** Office had the lowest margin at 33.91%. A 2% cost reduction at unchanged prices and volumes would yield the most extra gross profit of the three proposals. Check quality, delivery and fees before changing suppliers.

[Decision memo](output/Decision_Memo.pdf) · [Seven slides](output/Margin_Recommendations.pdf) · [Speaker notes](output/speaker-notes.md) · [Results image](output/Task4_Results.png) · [Project explanation](output/project-explanation.txt)

## Reproduce the analysis

Extract the ZIP. In VS Code, open the folder containing `analyze.py`. Open **Terminal → New Terminal**. Use Python 3.10 or newer with its standard library. Run these commands one at a time.

```powershell
python analyze.py
python validate.py
```

The first command rebuilds six CSVs. The second rebuilds the [completed validation template](evidence/validation-results.csv), [test log](evidence/test-log.txt) and [30 dashboard comparisons](evidence/dashboard-check.csv). The supplied data passed all 11 tests, including missing and empty files and an invalid return flag of 2. Malformed test inputs exist only in a temporary folder. The PDFs, image and speaking notes show the default run.

## Observed results

The [original synthetic transactions](input/retail-sales-raw.csv) and [data dictionary](input/data-dictionary.csv) came from SWYNEX. The supplied templates guided the memo and slides. The [Task 3 reference](input/task3-reconciliation.csv) checks six measures for all orders and each category across all months and regions. CU means currency units.

1. The [cleaning routine](task1_cleaning.py) removed 25 exact copies across eight fields. Of 525 rows, 17 had invalid dates or missing prices. One row had both. Eight category labels needed spacing or case fixes. The [row log](output/row-decisions.csv) records every decision.
2. Among 483 valid orders, 444 kept orders contributed quantity times unit price and quantity times unit cost. The other 39 counted only toward the return rate of 8.07%.
3. [Net sales](output/baseline.csv) of 699,180.00 CU less cost of 454,517.12 CU gave gross profit of 244,662.88 CU. Dividing by sales gave a 34.99% gross margin.

## Ranked estimates

[Scenario calculations](output/recommendations.csv) cover 1 January to 30 May 2026. Rank reflects extra gross profit before test costs.

| Rank and action | Assumption and calculation | Extra profit (CU) | Overall margin |
|---|---|---:|---:|
| 1. Seek lower Office costs | 113,954.95 × 2% at unchanged volume and selling prices | 2,279.10 | 35.32% |
| 2. Test Accessories prices | 155,730 × 1% at unchanged volume and unit cost | 1,557.30 | 35.14% |
| 3. Reduce Electronics returns | Keep two average [returned orders](output/electronics-returns.csv), worth (20,090 − 11,806.74) × 2/13 | 1,274.35 | 35.02% |
| All three | Assume independent effects across categories | 5,110.75 | 35.49% |

The combined margin uses revised profit of 249,773.63 CU divided by revised sales of 703,828.07 CU. Changes in percentage points use unrounded totals.

## Demonstrate the risk

```powershell
python analyze.py --volume-loss 3
```

This leaves saved files unchanged. With a 1% price rise and the same product mix, a 2.83% fall in Accessories units erases the gain. A 3% fall costs 92.97 CU in gross profit. Compare more [assumptions](output/sensitivity.csv) or run `python analyze.py --help`.

In 20 of [78 possible pairs](output/electronics-pairs.csv), keeping both orders lowers overall margin even as profit rises. Actual return reasons, demand response and supplier terms are unknown. The data end before the last day of May. Test each change against a comparable group before expanding.
