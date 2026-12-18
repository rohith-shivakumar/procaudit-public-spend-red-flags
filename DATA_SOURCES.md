# Data sources

Irish Government departments publish every purchase order of €20,000 or more, quarterly
in arrears, on gov.ie (a Programme for Government commitment since 2011). The files are
public. They are not stored in this repo (`data/` is git-ignored); this page records
exactly which files were used so the analysis can be repeated.

Target period: **2023 Q1 - 2024 Q4** (two full years, so year-end patterns can be compared).

## Departments used

| Folder in `data/raw/` | Department | Publication page | Files used | Format | Downloaded |
|---|---|---|---|---|---|
| `Justice` | Department of Justice | https://www.gov.ie/en/collection/822d7c-department-of-justice-and-equality-purchase-orders-issued-over-20000 | `purchase-orders-issued-over-20000-in-value-2023.pdf`, `Purchase_Orders_issued_over_20000_in_value_-_2024.pdf` (annual files; no spreadsheet or quarterly version for 2023-2024) | PDF | 2026-12-13 |
| `Transport` | Department of Transport | https://www.gov.ie/en/department-of-transport/organisation-information/departmental-purchase-orders-greater-than-20000 | `Transport PO over 20k Q1/Q2/Q3/Q4 2023.pdf`, `Transport PO over 20k Q2/Q3/Q4 2024.pdf` (renamed: original names do not give the year). 2024 Q1 missing: the page's 2024 Q1 link serves the 2025 Q1 file | PDF | 2026-12-13 |
| `Taoiseach` | Department of the Taoiseach | https://www.gov.ie/en/department-of-the-taoiseach/collections/purchase-orders-in-excess-of-20000-in-2023 and https://www.gov.ie/en/department-of-the-taoiseach/collections/purchase-orders-in-excess-of-20000-in-2024 | `report-of-pos-in-excess-of-20000-q1..q4-2023.pdf`, `report-of-pos-with-value-in-excess-of-20000-q1..q3-2024.pdf`, `Report_of_P.Os_with_value_in_excess_of_20K_-_Q4_2024.pdf` | PDF | 2026-12-13 |
| `Children` | Department of Children, Disability and Equality | https://www.gov.ie/en/collection/dfdadb-department-of-children-and-youth-affairs-purchase-orders-for-20000-o | `Children PO over 20k Q1-Q4 2023.pdf`, `Children PO over 20k Q1-Q4 2024.pdf` (renamed: original names do not give the period). Q2 2024 does not load (header row read as one cell) | PDF | 2026-12-13 |

Fallbacks if one of the above has no usable files for the period:

- Department of Defence: https://www.gov.ie/en/department-of-defence/collections/purchase-orders-over-20000
- Office of the Attorney General: https://www.gov.ie/en/office-of-the-attorney-general/organisation-information/purchase-orders
- Chief State Solicitor's Office: https://www.gov.ie/en/chief-state-solicitors-office/publications/purchase-orders

## Notes on the data

- Department of Justice and Department of Children pages have moved; the old links above redirect to the current pages (Department of Justice, Home Affairs and Migration; Department of Children, Disability and Equality).
- Every 2023-2024 file for these four departments is a PDF; Justice and Children only started publishing Excel files in 2025; Transport and Taoiseach publish PDF only.
- Department of Children and Department of Transport files list payments/drawdowns against purchase orders (with payment dates), not the orders themselves.

- Amounts are usually inclusive of VAT.
- Some orders may be withheld where publication is precluded under Freedom of Information legislation.
- A purchase order is a commitment to buy, not a payment.
- Department names change over time; the folder name is used as the department label.
