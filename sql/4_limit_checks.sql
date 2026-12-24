-- Compare each day's covered amounts with the 10% and 20% limits.

-- Capital comes from the latest report already filed on that day.
CREATE VIEW capital_today AS
SELECT day, report_date, capital_base,
       capital_base * (SELECT value FROM settings WHERE name = 'single_affiliate_limit') AS single_limit,
       capital_base * (SELECT value FROM settings WHERE name = 'all_affiliates_limit')   AS total_limit
FROM (
    SELECT d.day, c.report_date,
           c.tier1 + c.tier2 + c.allowance_not_in_tier2 + c.financial_subsidiary_addback AS capital_base,
           ROW_NUMBER() OVER (PARTITION BY d.day ORDER BY c.filed_on DESC) AS newest
    FROM business_days d
    JOIN capital c ON c.filed_on <= d.day
)
WHERE newest = 1;

-- BREACH     = over the limit, and a new covered trade was done that day
-- OVER LIMIT = over the limit with no new covered trade (for example, capital fell)
CREATE VIEW affiliate_limits AS
SELECT d.day, e.entity_id, e.entity_name, e.kind,
       COALESCE(SUM(c.covered_amount), 0) AS covered,
       d.single_limit,
       COALESCE(SUM(c.covered_amount), 0) / d.single_limit AS used,
       CASE
           WHEN e.kind = 'FINANCIAL_SUBSIDIARY' THEN 'NO 10% TEST'     -- 223.32(a)
           WHEN ROUND(COALESCE(SUM(c.covered_amount), 0) - d.single_limit, 6) > 0
                THEN CASE WHEN SUM(c.trade_date = c.day AND c.covered_amount > 0) > 0
                          THEN 'BREACH' ELSE 'OVER LIMIT' END
           WHEN COALESCE(SUM(c.covered_amount), 0) >= d.single_limit *
                (SELECT value FROM settings WHERE name = 'warning_level') THEN 'WARNING'
           ELSE 'OK'
       END AS status
FROM capital_today d
CROSS JOIN entities e
LEFT JOIN covered_trades c ON c.day = d.day AND c.affiliate_id = e.entity_id
WHERE e.kind IN ('AFFILIATE', 'FINANCIAL_SUBSIDIARY')
GROUP BY d.day, e.entity_id;

CREATE VIEW total_limits AS
SELECT d.day, d.capital_base, d.total_limit,
       SUM(c.covered_amount)                 AS covered,
       SUM(c.covered_amount) / d.total_limit AS used,
       SUM(CASE WHEN c.link = 'UNKNOWN' THEN c.full_value ELSE 0 END) AS not_mapped,
       CASE
           WHEN ROUND(SUM(c.covered_amount) - d.total_limit, 6) > 0
                THEN CASE WHEN SUM(c.trade_date = c.day AND c.covered_amount > 0) > 0
                          THEN 'BREACH' ELSE 'OVER LIMIT' END
           WHEN SUM(c.covered_amount) >= d.total_limit *
                (SELECT value FROM settings WHERE name = 'warning_level') THEN 'WARNING'
           ELSE 'OK'
       END AS status
FROM capital_today d
JOIN covered_trades c ON c.day = d.day
GROUP BY d.day;
