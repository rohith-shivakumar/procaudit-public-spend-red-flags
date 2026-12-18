# Audit findings memo (draft)

*Generated from the data by `scripts/run_all.py`. Review and rewrite in your own words before sharing.*

**Scope:** published purchase orders of €20,000 or more from Children, Justice, Taoiseach, Transport, 2023 Q1 to 2024 Q4; 18,777 orders, €3,485,685,742.

**Approach:** the files were cleaned and combined, supplier name variants were matched, and six rule-based checks were run in SQL. Each order's risk score is the number of checks it met.

## Key findings

- 4,703 of 18,777 orders (25.0 %), worth €1,776,365,311, meet at least one review criterion. 308 orders meet two or more and should be reviewed first.
- The check that flagged the most orders was 'possible duplicate' (3,626 orders).
- The most concentrated department-year was Transport in 2023: CHC (Ireland) Ltd received 64.0 % of its published spend.
- The largest year-end increase was Taoiseach in 2023, where Q4 spend was 2.12 times the Q1-Q3 average.
- 10 suppliers were used by three or more departments, with combined spend of €49,737,462.

## Recommendations

- Review the 20 highest-scoring orders listed in `review_top20.csv`, starting with those that met several criteria. For possible duplicates, match each pair against the invoice and payment records.
- Where one supplier receives a large share of a department's spend, confirm that the contract was competitively tendered and check when it is due for renewal.
- Where Q4 spend is far above the rest of the year, sample Q4 orders to confirm the goods or services were needed and delivered in that year.
- For suppliers used by several departments, assess whether a central framework agreement would reduce cost.
- Ask departments to publish more specific descriptions, so orders can be understood without follow-up.

## Limitations

- Only orders of €20,000 or more are published, so split orders below the threshold cannot be tested.
- Some orders may be withheld under Freedom of Information rules.
- A purchase order is not a payment; amounts may differ from what was finally paid.
- Supplier name matching is automatic and may join or split some names incorrectly.
- The checks are simple rules. A flag means 'worth a look', not 'wrong'.
