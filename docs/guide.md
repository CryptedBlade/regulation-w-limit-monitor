# Guide: how this project works, from zero

All amounts are in US$ million. Everything is made up.

## 1. The problem

A big financial group owns many companies: a bank, a securities firm, a leasing company and so on. The bank holds customers' deposits, and the US government insures them.

Suppose the leasing company is in trouble. The group might be tempted to have the bank lend it a lot of money. If the leasing company then fails, the bank's depositors carry the loss.

Regulation W limits this. The bank's sister companies are called **affiliates**, and deals that put the bank's money at risk with them are called **covered transactions**. The rule has four main parts:

| Part | In plain words |
|---|---|
| Size limits | At most 10% of the bank's capital with one affiliate, and 20% with all of them together |
| Collateral | Loans to affiliates must be backed by assets worth 100% to 130% of the loan |
| No bad assets | The bank can't take poor-quality assets off an affiliate's hands |
| Market terms | Deals must be on terms an outside company would also get |

The first three come from section 23A of the Federal Reserve Act, and the last from section 23B.

## 2. The data

Open the `data` folder. Each CSV is a table, like one Excel sheet.

| File | What it holds |
|---|---|
| `entities.csv` | Every company, and whether it is an affiliate |
| `trades.csv` | One row per deal: type, who with, dates, amount |
| `daily_positions.csv` | The balance of each deal at the end of each day |
| `collateral.csv` | What backs each loan, and its value |
| `capital.csv` | The bank's capital from its quarterly reports |
| `general_ledger.csv` | The accounting records for the same deals |
| `product_rules.csv`, `collateral_rules.csv` | The rules, kept as data so they can be read and changed easily |

`daily_positions.csv` has mistakes in it on purpose: a row sent twice, a blank, a minus sign, a missing row.

## 3. Load it into a database (`sql/1_tables.sql`)

SQL is a language for asking questions of tables. `CREATE TABLE` makes an empty table, and `run_monitor.py` fills it from the CSV.

An empty cell is stored as `NULL`, which means "not known". That is different from zero. A blank balance treated as zero would make a loan disappear from the limits.

## 4. Repair the feed (`sql/2_clean_positions.sql`)

SQL lists every trade that should be there each day, then looks for its balance. If the balance is missing, blank or negative, it uses the last good one. A duplicate is counted once.

**Example.** Trade T007 is a loan of 60. On 23 October its balance arrived blank. The day before it was 60, so 60 is used, and the row is marked "Amount missing" so that someone follows it up.

A `VIEW` in SQL is a saved question. It holds no data of its own, so it always gives an up-to-date answer.

## 5. How much counts? (`sql/3_covered_amounts.sql`)

This is the heart of the project. The amount that counts is not always the balance.

| Trade | Deal | Counts | Why |
|---|---|---|---|
| T001 | Loan of 200 | 200 | A plain loan counts in full |
| T002 | Credit line of 150, 87 used | 150 | The affiliate could draw the rest at any time |
| T003 | Repo of 130, 50 of it backed by US government bonds | 80 | The part backed by government bonds is exempt |
| T013 | Shares bought for 75, now carried at 70 | 75 | The higher figure is used |
| T015 | Loan of 200 to a sister bank | 0 | Exempt |
| T018 | Loan of 22 to an outside customer who passes the money to an affiliate | 22 | What matters is who ends up with the money |
| T021 | Loan of 45 to the bank's own ordinary subsidiary | 0 | It is treated as part of the bank |

A repo is a purchase with an agreement to sell back, so it works like a loan.

## 6. Check the limits (`sql/4_limit_checks.sql`)

Capital here means "capital stock and surplus". It comes from the latest quarterly report the bank has **filed**. On 29 October that was still the June report: 5,000. The September report was filed on 30 October: 4,700.

- 10% limit: 500, then 470
- 20% limit: 1,000, then 940

Sample Securities on 30 October: 478 / 470 = 101.7%. It is over the limit, but it did nothing that day; the limit moved. The rule stops a bank from **entering into** a covered transaction that takes it over the limit. So the monitor uses two labels:

- **OVER LIMIT:** over, with no new trade that day. No new covered trades are allowed.
- **BREACH:** over, and a new covered trade was done. This is what happened on 2 November.

Sample Underwriting has no 10% test because it is a "financial subsidiary". It still counts in the 20% total.

## 7. Check the collateral (`sql/5_collateral_checks.sql`)

| Collateral | Needed for a loan of 100 |
|---|---|
| US government bonds, or cash in a special deposit account | 100 |
| State or city bonds | 110 |
| Other bonds, loans and receivables | 120 |
| Shares, leases, property | 130 |
| An affiliate's own securities, low-quality assets, guarantees | Not accepted |

**Example.** T007 is a loan of 60 backed by shares worth 84. 84 / 1.30 = 64.6, so 60 is covered. On 28 October the shares fell to 72. 72 / 1.30 = 55.4, so the loan was 4.6 short until more shares were added on 3 November.

T017 looks safe: 25 of credit backed by 33 of securities. But an affiliate issued them, so none of it counts and the shortfall is the full 25.

## 8. Compare with the ledger (`sql/6_reconciliation.sql`)

The trade system and the accounting ledger should agree. Checking that is called a **reconciliation**, and a difference is called a **break**. 377 lines were compared and 35 did not match. The causes:

| Break | How the SQL recognises it |
|---|---|
| Feed error | The difference goes away once the feed is repaired |
| Timing | The difference equals a trade done that same day |
| Swapped digits (87 typed as 78) | The difference divides exactly by 9. This is only a hint, so check it by hand |
| Wrong entity | One entity is short by the same amount an unknown entity is over |

28 of the 35 lines come from one cause: a trade of 14 booked to "E99", which is not in the entity list. The ledger has it under Sample Leasing. It shows up twice a day for 14 days.

## 9. One list of problems (`sql/7_exceptions.sql`)

`UNION ALL` stacks the results of all the checks into one list. `GROUP BY` then turns "the same problem on 19 days" into one row with a first day, a last day and a count. That gives 20 problems to look into instead of more than a hundred daily alerts.

## 10. The Excel report (`excel_report.py`)

Change the yellow date on the Summary sheet to 2 November, then to 4 November, and watch the status column.

The main formulas:

- `SUMIFS` adds up the covered amounts for one affiliate on one day
- `VLOOKUP` finds the rule for a product
- `LOOKUP` finds the latest capital report filed by that day
- `IF` picks the status

Excel and SQL each work out the totals. Two methods giving one answer is a good sign, and the Summary counts any day or trade where they differ. It shows 0.

On the Exceptions sheet, the yellow columns are for tracking each problem: status, owner and notes. Running `run_monitor.py` again overwrites the file, so save a copy under another name first.

## 11. Checking the work (`check_monitor.py`)

There are 50 checks. Some confirm that every planted problem is found and that nothing else is reported. The others change one number and look at the result. For example, an affiliate at exactly 500.00 is allowed, and at 500.01 it is over.

## Try some SQL

Install [DB Browser for SQLite](https://sqlitebrowser.org), open `output/regw.db`, and go to the "Execute SQL" tab.

```sql
-- 1. All trades with Sample Securities
SELECT trade_id, product, agreed_amount FROM trades WHERE counterparty_id = 'E01';

-- 2. Total that counts for each affiliate on the last day
SELECT affiliate_id, SUM(covered_amount) AS total
FROM covered_trades
WHERE day = '2026-11-13' AND affiliate_id IS NOT NULL
GROUP BY affiliate_id
ORDER BY total DESC;

-- 3. The same, with names from another table
SELECT e.entity_name, SUM(c.covered_amount) AS total
FROM covered_trades c
JOIN entities e ON e.entity_id = c.affiliate_id
WHERE c.day = '2026-11-13'
GROUP BY e.entity_name;

-- 4. Rows that arrived twice
SELECT as_of_date, trade_id, COUNT(*) AS times
FROM daily_positions
GROUP BY as_of_date, trade_id
HAVING COUNT(*) > 1;

-- 5. Trades whose entity is not in the list
SELECT t.trade_id, t.counterparty_id
FROM trades t
LEFT JOIN entities e ON e.entity_id = t.counterparty_id
WHERE e.entity_id IS NULL;
```

Then try writing this one yourself: which days was the total above 95% of the 20% limit? (Hint: look at `total_limits`.)

## Words to know

| Word | Meaning |
|---|---|
| Affiliate | A company under the same owner as the bank |
| Covered transaction | A deal with an affiliate that counts toward the limits |
| Collateral | Something of value the lender can take if the loan isn't repaid |
| Exposure | How much the bank could lose |
| Exception | Anything that fails a check and needs a person to look at it |
| Reconciliation | Comparing two records of the same thing |
| Tier 1 and tier 2 capital | The bank's own funds that can absorb losses |
