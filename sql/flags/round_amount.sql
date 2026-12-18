-- Round amount: the order is an exact multiple of :round_multiple (25,000.00, 50,000.00 ...).
-- Real invoices rarely land on round numbers; round values often mean an estimate or a
-- budget figure rather than a priced quote.
SELECT po_id
FROM orders
WHERE amount >= :round_multiple
  AND ABS(amount - ROUND(amount / :round_multiple) * :round_multiple) < 0.005;
