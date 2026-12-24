-- Is every credit trade with an affiliate backed by enough good collateral?
-- $130 of shares supports $100 of credit, $120 of bonds supports $100, and so on.
-- Checked every day, because the law (12 USC 371c(c)(1)) says "at all times".

CREATE VIEW collateral_checks AS
SELECT day, trade_id, product, affiliate_id,
       CASE product WHEN 'CREDIT_LINE' THEN balance ELSE full_value END AS credit_to_secure,
       credit_supported,
       MAX(CASE product WHEN 'CREDIT_LINE' THEN balance ELSE full_value END - credit_supported, 0) AS shortfall,
       affiliate_securities,
       oldest_value,
       CAST(julianday(day) - julianday(oldest_value) AS INTEGER) AS value_age_days
FROM covered_trades
WHERE needs_collateral = 'Y'
  AND link IN ('DIRECT', 'PROCEEDS')
  AND kind <> 'SISTER_BANK';
