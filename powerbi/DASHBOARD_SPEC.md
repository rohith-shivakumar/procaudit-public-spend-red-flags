# Power BI dashboard spec

The pipeline writes flat files to `reports/powerbi/`. Build the dashboard in Power BI
Desktop from those files, save it as `powerbi/procurement_red_flags.pbix`, and export one
screenshot per page to `reports/figures/dashboard_1_overview.png`,
`dashboard_2_red_flags.png` and `dashboard_3_suppliers.png`.

## Data model

| Table | File | Key |
|---|---|---|
| `orders_scored` | `reports/powerbi/orders_scored.csv` | `po_id` (one row per order) |
| `order_flags` | `reports/powerbi/order_flags.csv` | `po_id`, `check` (one row per flag) |
| `flag_summary` | `reports/powerbi/flag_summary.csv` | `check` |
| `suppliers` | `reports/powerbi/suppliers.csv` | `supplier_id` |

Relationships (Model view):

- `order_flags[po_id]` many-to-one `orders_scored[po_id]`, single direction
- `orders_scored[supplier_id]` many-to-one `suppliers[supplier_id]`, single direction

In Power Query, set `amount` to Decimal number, `year`, `quarter`, `risk_score` and the six
flag columns to Whole number.

Calculated column on `orders_scored`:

```DAX
Period = IF ( ISBLANK ( orders_scored[quarter] ), BLANK (),
              orders_scored[year] & " Q" & orders_scored[quarter] )
```

Measures (put them in `orders_scored`):

```DAX
Total Spend = SUM ( orders_scored[amount] )
Orders = COUNTROWS ( orders_scored )
Flagged Orders = CALCULATE ( [Orders], orders_scored[risk_score] > 0 )
Flagged Spend = CALCULATE ( [Total Spend], orders_scored[risk_score] > 0 )
% Orders Flagged = DIVIDE ( [Flagged Orders], [Orders] )
Priority Orders (2+ flags) = CALCULATE ( [Orders], orders_scored[risk_score] >= 2 )
Suppliers = DISTINCTCOUNT ( orders_scored[supplier_id] )
```

## Page 1 - Overview

- Slicers in one row across the top: `department`, `year`.
- Four cards: Total Spend, Orders, Suppliers, % Orders Flagged.
- Line chart: Total Spend by `Period`, legend `department`.
- Bar chart: Total Spend by `department`.

## Page 2 - Red flags

- Same slicers, plus a slicer on `order_flags[check]`.
- Cards: Flagged Orders, Flagged Spend, Priority Orders (2+ flags).
- Bar chart: count of `order_flags[po_id]` by `check`.
- Column chart: Orders by `risk_score`.
- Table, sorted by `risk_score` then `amount` descending, filtered to `risk_score >= 2`:
  `po_id`, `department`, `Period`, `supplier`, `description`, `amount`, `risk_score`, `reasons`.

## Page 3 - Suppliers

- Bar chart: top 10 `supplier` by Total Spend (Top N filter).
- Table from `suppliers`: `supplier`, `departments`, `orders`, `total_value`, `spellings`,
  filtered to `departments >= 3` and titled "Suppliers used by 3+ departments (shared contract candidates)".
- Matrix: rows `department`, columns `year`, values Total Spend.

## Wording

Title page 2 "Orders for review", not "fraud". A flag means an order is worth checking.
