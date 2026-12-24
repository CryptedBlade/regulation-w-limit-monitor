-- Compare the trade system with the general ledger, by day, entity and product.
-- raw_difference uses the feed exactly as it arrived.
-- clean_difference uses the repaired balances. If it is zero, the repair explains the break.

CREATE VIEW reconciliation AS
WITH raw AS (
    SELECT p.as_of_date AS day, t.counterparty_id AS entity_id, t.product, SUM(COALESCE(p.balance, 0)) AS amount
    FROM daily_positions p JOIN trades t USING (trade_id)
    GROUP BY 1, 2, 3
),
clean AS (
    SELECT p.day, t.counterparty_id AS entity_id, t.product, SUM(p.balance) AS amount,
           MAX(CASE WHEN p.source <> 'OK' THEN p.source || ' (' || p.trade_id || ')' END) AS repaired,
           SUM(CASE WHEN t.trade_date = p.day THEN p.balance ELSE 0 END) AS new_today,
           MAX(CASE WHEN t.trade_date = p.day THEN p.trade_id END)       AS new_trade
    FROM clean_positions p JOIN trades t USING (trade_id)
    GROUP BY 1, 2, 3
),
all_keys AS (
    SELECT day, entity_id, product FROM raw
    UNION SELECT day, entity_id, product FROM clean
    UNION SELECT as_of_date, entity_id, product FROM general_ledger
),
compared AS (
    SELECT k.day, k.entity_id, k.product,
           COALESCE(r.amount, 0)     AS trade_system,
           COALESCE(g.gl_balance, 0) AS ledger,
           ROUND(COALESCE(r.amount, 0) - COALESCE(g.gl_balance, 0), 6) AS raw_difference,
           ROUND(COALESCE(c.amount, 0) - COALESCE(g.gl_balance, 0), 6) AS clean_difference,
           c.repaired, c.new_today, c.new_trade,
           (SELECT value FROM settings WHERE name = 'recon_tolerance') AS tolerance,
           EXISTS (SELECT 1 FROM entities e WHERE e.entity_id = k.entity_id) AS known
    FROM all_keys k
    LEFT JOIN raw   r USING (day, entity_id, product)
    LEFT JOIN clean c USING (day, entity_id, product)
    LEFT JOIN general_ledger g ON g.as_of_date = k.day AND g.entity_id = k.entity_id AND g.product = k.product
)
SELECT day, entity_id, product, trade_system, ledger, raw_difference, clean_difference,
       CASE
           WHEN ABS(raw_difference) <= tolerance AND ABS(clean_difference) <= tolerance THEN 'Matched'
           WHEN ABS(clean_difference) <= tolerance THEN 'Trade system: ' || repaired
           WHEN NOT known THEN 'Entity ID not in the entity list'
           WHEN new_today > 0 AND ABS(clean_difference - new_today) <= tolerance
               THEN 'Timing: ' || new_trade || ' not in the ledger yet'
           WHEN EXISTS (SELECT 1 FROM compared x          -- same amount, opposite sign, unknown entity
                        WHERE x.day = compared.day AND x.product = compared.product AND NOT x.known
                          AND ABS(x.clean_difference + compared.clean_difference) <= tolerance)
               THEN 'Offsets a trade booked to an unknown entity'
           WHEN ABS(clean_difference / 9 - ROUND(clean_difference / 9)) < 0.000001
               THEN 'Divides by 9: check for swapped digits'
           ELSE 'Not explained'
       END AS likely_cause
FROM compared;
