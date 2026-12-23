# Retail margin recommendations

Use these notes with [the seven slides](Margin_Recommendations.pdf). CU means currency units. All figures come from the simulated retail case.

## 1. Retail margin recommendations

Which of three small experiments could raise gross profit most on the sales mix we actually observed? I will start with the decision, then explain how to check it.

**Evidence**

- SWYNEX Task 4 brief and presentation outline. The supplied reference sheet provides the logo.
- The covered dates come from the valid records in input/retail-sales-raw.csv.

## 2. Which margin test should management fund first?

Ask for approval to collect Office supplier quotes. Negotiating a better quote does not commit the business to changing suppliers.

Rank the options by extra gross profit in the observed period. Each one also increases the overall gross margin under its main assumptions.

**Evidence**

- output/recommendations.csv, rows 2 to 4, extra_profit_cu. Each row changes a separate category.
- output/sensitivity.csv, Office case with a 1% saving.

## 3. 483 of 525 records qualified for analysis

The 17 exclusions comprise ten invalid dates plus eight missing prices, with one overlapping row. We kept the first copy of each identical row before fixing labels.

The eight category label fixes change the grouping only. No sales amount was imputed.

**Evidence**

- input/retail-sales-raw.csv, all 525 source rows. See output/row-decisions.csv and test T04 in evidence/validation-results.csv.

## 4. Gross profit reached 244,662.88 CU

Compute the margin from the overall totals so that a small order has less weight than a large one. The 39 returns count toward the return rate once each.

The validation compares order count, returns, net sales, gross profit, gross margin and return rate for the business and for each of its four categories.

**Evidence**

- output/baseline.csv, row 2. See evidence/dashboard-check.csv for the 30 comparisons with the Task 3 dashboard.

## 5. Office had the lowest margin at 33.91%

The gap between Home and Office is 2.11 percentage points. This suggests checking Office costs. The data do not identify an expensive supplier.

Accessories earned less gross profit per CU than the business overall, so test demand before changing prices everywhere. The return rate alone cannot establish which Electronics returns were avoidable.

**Evidence**

- output/baseline.csv, rows 2 to 6. The gross margins use unrounded sales and cost. Task 3 values appear in evidence/dashboard-check.csv.

## 6. Together, the proposals could lift margin to 35.49%

Each of the first three rows changes just one category against the same baseline. The portfolio margin uses the new total sales. Do not add rounded percentages.

For Electronics, the 13 returned orders had a total potential profit of 8,283.26 CU. Retaining two at the average would add 1,274.35 CU after accounting for product costs.

The combined sales increase is 4,648.07 CU and the cost decrease is 462.68 CU. Gross profit would reach 249,773.63 CU on 703,828.07 CU of sales.

**Evidence**

- output/recommendations.csv, rows 2 to 5. See output/electronics-returns.csv, rows 2 to 14. Unit costs, volumes and the number of retained orders are illustrative assumptions.

## 7. Request Office quotes and approve two limited tests

Ask Procurement for comparable quotes in week one. A cost reduction below approximately 1.37% would earn less than the main Accessories scenario. Check quality, delivery and any extra fees.

For four weeks, compare the price test with a control group. Stop if volume loss reaches the 2.83% break-even point. At a 3% loss gross profit falls by 92.97 CU even though the margin rises.

Review returns for the full return window. Only 13 Electronics returns inform the estimate. Of 78 possible order pairs, 20 would reduce the overall margin. The pair comparison shows how much the result depends on which orders customers keep. The actual likelihood is unknown.

**Evidence**

- output/sensitivity.csv, rows 2 to 7. output/electronics-pairs.csv, all 78 pairs. Tests T09 and T10 document the checks.
