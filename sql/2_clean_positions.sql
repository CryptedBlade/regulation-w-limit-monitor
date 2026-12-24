-- Turn the raw feed into one usable balance per live trade per day.
-- Bad rows are not hidden: the "source" column says what was done.

CREATE VIEW good_rows AS
SELECT as_of_date, trade_id, MAX(balance) AS balance
FROM daily_positions
WHERE balance >= 0                       -- also drops blanks
GROUP BY as_of_date, trade_id;

CREATE VIEW raw_rows AS
SELECT as_of_date, trade_id,
       COUNT(*)                                        AS rows_received,
       SUM(CASE WHEN balance IS NULL THEN 1 ELSE 0 END) AS blanks,
       SUM(CASE WHEN balance < 0 THEN 1 ELSE 0 END)     AS negatives
FROM daily_positions
GROUP BY as_of_date, trade_id;

CREATE VIEW clean_positions AS
SELECT d.day, t.trade_id,
       COALESCE(
           g.balance,
           (SELECT p.balance FROM good_rows p          -- last good balance
            WHERE p.trade_id = t.trade_id AND p.as_of_date < d.day
            ORDER BY p.as_of_date DESC LIMIT 1),
           t.agreed_amount) AS balance,
       CASE
           WHEN r.trade_id IS NULL  THEN 'Row missing'
           WHEN r.negatives > 0     THEN 'Negative amount'
           WHEN r.blanks > 0        THEN 'Amount missing'
           WHEN r.rows_received > 1 THEN 'Duplicate row'
           ELSE 'OK'
       END AS source
FROM business_days d
JOIN trades t ON t.trade_date <= d.day
LEFT JOIN raw_rows  r ON r.as_of_date = d.day AND r.trade_id = t.trade_id
LEFT JOIN good_rows g ON g.as_of_date = d.day AND g.trade_id = t.trade_id
WHERE t.maturity_date IS NULL            -- no end date
   OR t.maturity_date >= d.day           -- still running
   OR r.trade_id IS NOT NULL;            -- past its end date but still being reported
