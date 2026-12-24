-- How much of each trade counts toward the limits?

-- Latest collateral value known on each day, after claims that rank ahead of the bank.
CREATE VIEW collateral_today AS
SELECT day, collateral_id, trade_id, collateral_type, issuer_id, valued_on,
       MAX(market_value - senior_claims, 0) AS usable_value
FROM (
    SELECT d.day, c.*,
           ROW_NUMBER() OVER (PARTITION BY d.day, c.collateral_id ORDER BY c.valued_on DESC) AS newest
    FROM business_days d
    JOIN collateral c ON c.valued_on <= d.day
)
WHERE newest = 1;

CREATE VIEW collateral_totals AS
SELECT c.day, c.trade_id,
       SUM(CASE WHEN r.required_pct IS NOT NULL THEN c.usable_value / r.required_pct ELSE 0 END) AS credit_supported,
       SUM(CASE WHEN r.reduces_limit_use = 'Y' THEN c.usable_value ELSE 0 END)                   AS cash_or_govt,
       SUM(CASE WHEN c.collateral_type = 'AFFILIATE_SECURITY' THEN c.usable_value ELSE 0 END)     AS affiliate_securities,
       SUM(CASE WHEN c.collateral_type <> 'AFFILIATE_SECURITY' THEN c.usable_value ELSE 0 END)    AS other_collateral,
       MAX(CASE WHEN c.collateral_type = 'AFFILIATE_SECURITY' THEN c.issuer_id END)               AS security_issuer,
       MIN(c.valued_on) AS oldest_value
FROM collateral_today c
JOIN collateral_rules r USING (collateral_type)
GROUP BY c.day, c.trade_id;

-- Work out which affiliate each trade belongs to, and why.
CREATE VIEW trade_links AS
SELECT p.day, p.trade_id, t.product, t.trade_date, p.balance, t.agreed_amount, p.source,
       t.counterparty_id,
       CASE
           WHEN cp.kind IN ('AFFILIATE', 'FINANCIAL_SUBSIDIARY', 'SISTER_BANK') THEN 'DIRECT'
           WHEN pr.kind IN ('AFFILIATE', 'FINANCIAL_SUBSIDIARY')                THEN 'PROCEEDS'
           WHEN si.kind IN ('AFFILIATE', 'FINANCIAL_SUBSIDIARY') AND k.affiliate_securities > 0 THEN 'COLLATERAL'
           WHEN cp.entity_id IS NULL THEN 'UNKNOWN'
           ELSE 'NONE'
       END AS link,
       CASE
           WHEN cp.kind IN ('AFFILIATE', 'FINANCIAL_SUBSIDIARY', 'SISTER_BANK') THEN cp.entity_id
           WHEN pr.kind IN ('AFFILIATE', 'FINANCIAL_SUBSIDIARY')                THEN pr.entity_id
           WHEN k.affiliate_securities > 0                                      THEN si.entity_id
       END AS affiliate_id,
       COALESCE(k.credit_supported, 0)     AS credit_supported,
       COALESCE(k.cash_or_govt, 0)         AS cash_or_govt,
       COALESCE(k.affiliate_securities, 0) AS affiliate_securities,
       COALESCE(k.other_collateral, 0)     AS other_collateral,
       k.oldest_value
FROM clean_positions p
JOIN trades t USING (trade_id)
LEFT JOIN collateral_totals k ON k.day = p.day AND k.trade_id = p.trade_id
LEFT JOIN entities cp ON cp.entity_id = t.counterparty_id
LEFT JOIN entities pr ON pr.entity_id = t.proceeds_to_id
LEFT JOIN entities si ON si.entity_id = k.security_issuer;

CREATE VIEW covered_trades AS
WITH valued AS (
    SELECT l.*, e.kind, r.counts_toward_limits, r.needs_collateral, r.needs_market_terms,
           CASE l.product
               WHEN 'CREDIT_LINE'      THEN MAX(l.agreed_amount, l.balance)  -- undrawn part counts too
               WHEN 'AFFILIATE_SHARES' THEN MAX(l.agreed_amount, l.balance)  -- higher of cost and carrying value
               ELSE l.balance
           END AS full_value
    FROM trade_links l
    JOIN product_rules r USING (product)
    LEFT JOIN entities e ON e.entity_id = l.affiliate_id
)
SELECT *,
       CASE
           WHEN link IN ('NONE', 'UNKNOWN')  THEN 0
           WHEN kind = 'SISTER_BANK'         THEN 0      -- 223.41
           WHEN counts_toward_limits = 'N'   THEN 0
           WHEN link = 'COLLATERAL'                      -- 223.24
               THEN MIN(MAX(full_value - other_collateral, 0), affiliate_securities)
           WHEN needs_collateral = 'Y'                   -- 223.42(c)
               THEN MAX(full_value - cash_or_govt, 0)
           ELSE full_value
       END AS covered_amount
FROM valued;
