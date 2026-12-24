-- Every problem in one list: one row per problem, with the first and last day it was seen.

CREATE VIEW exceptions AS
WITH found AS (
    SELECT day, 'High' AS priority, '10% limit: ' || status AS problem, '223.11' AS rule,
           entity_id AS entity_id, '' AS trade_id, covered - single_limit AS amount,
           CASE status WHEN 'BREACH' THEN 'New trade done while over the limit. Escalate, then cut exposure.'
                       ELSE 'No new covered trades until back under the limit.' END AS next_step
    FROM affiliate_limits WHERE status IN ('BREACH', 'OVER LIMIT')

    UNION ALL
    SELECT day, 'High', '20% limit: ' || status, '223.12', 'ALL', '', covered - total_limit,
           CASE status WHEN 'BREACH' THEN 'New trade took the total over the limit. Escalate, then cut exposure.'
                       ELSE 'No new covered trades with any affiliate until back under the limit.' END
    FROM total_limits WHERE status IN ('BREACH', 'OVER LIMIT')

    UNION ALL
    SELECT day, 'High', 'Collateral too low', '223.14', affiliate_id, trade_id, shortfall,
           CASE WHEN affiliate_securities > 0 THEN 'Affiliate securities do not count. Get eligible collateral.'
                ELSE 'Get more collateral or reduce the credit.' END
    FROM collateral_checks WHERE ROUND(shortfall, 6) > 0

    UNION ALL
    SELECT c.day, 'High', 'Low-quality asset bought', '223.15', c.affiliate_id, c.trade_id, c.full_value,
           'Not allowed unless agreed before the affiliate bought it. Send to Compliance.'
    FROM covered_trades c JOIN trades t USING (trade_id)
    WHERE c.product = 'ASSET_PURCHASE' AND c.link IN ('DIRECT', 'PROCEEDS')
      AND t.low_quality = 'Y' AND COALESCE(t.agreed_before_affiliate_bought, 'N') <> 'Y'

    UNION ALL
    SELECT c.day, 'Medium', 'No market terms evidence', '223.51', c.affiliate_id, c.trade_id, c.full_value,
           'Ask the desk for proof that the price matches what an outside party would get.'
    FROM covered_trades c JOIN trades t USING (trade_id)
    WHERE c.needs_market_terms = 'Y' AND c.link IN ('DIRECT', 'PROCEEDS') AND c.kind <> 'SISTER_BANK'
      AND COALESCE(t.market_terms_checked, 'N') <> 'Y'

    UNION ALL
    SELECT day, 'High', 'Unknown entity', 'Data check', counterparty_id, trade_id, full_value,
           'Find out who this is. The amount is NOT in the limit totals yet.'
    FROM covered_trades WHERE link = 'UNKNOWN'

    UNION ALL
    SELECT c.day, 'Medium', 'Affiliate trade not marked as one', '223.16', c.affiliate_id, c.trade_id, c.covered_amount,
           'Counted here. Correct the marking in the trade system.'
    FROM covered_trades c JOIN trades t USING (trade_id)
    WHERE c.covered_amount > 0 AND COALESCE(t.booked_as_affiliate, 'N') <> 'Y'

    UNION ALL
    SELECT day, 'Medium', source, 'Data check', counterparty_id, trade_id, balance,
           CASE source WHEN 'Duplicate row' THEN 'Counted once. Ask the system owner to resend the file.'
                       ELSE 'Last good balance used. Ask the system owner for the right figure.' END
    FROM covered_trades WHERE source <> 'OK'

    UNION ALL
    SELECT p.day, 'Medium', 'Past its end date', 'Data check', t.counterparty_id, p.trade_id, p.balance,
           'Still counted. Check whether it was repaid, extended or is overdue.'
    FROM clean_positions p JOIN trades t USING (trade_id)
    WHERE t.maturity_date < p.day AND p.balance > 0

    UNION ALL
    SELECT day, 'Low', 'Old collateral price', 'Own rule', affiliate_id, trade_id, credit_to_secure,
           'Get a new valuation.'
    FROM collateral_checks
    WHERE value_age_days > (SELECT value FROM settings WHERE name = 'collateral_max_age_days')

    UNION ALL
    SELECT day, 'Medium', 'Ledger difference', 'Reconciliation', entity_id, product, ABS(clean_difference),
           likely_cause
    FROM reconciliation
    WHERE likely_cause <> 'Matched' AND likely_cause NOT LIKE 'Trade system:%'   -- those are listed above
      AND likely_cause NOT IN ('Entity ID not in the entity list')
)
SELECT priority, problem, rule, entity_id, trade_id AS trade_or_product,
       MIN(day) AS first_day, MAX(day) AS last_day, COUNT(*) AS days,
       MAX(amount) AS largest_amount, next_step
FROM found
GROUP BY priority, problem, rule, entity_id, trade_id, next_step
ORDER BY CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, first_day, problem;
