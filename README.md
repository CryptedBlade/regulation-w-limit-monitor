# 🛡️ Regulation W Limit Monitor

### A SQL and Excel tool that checks a bank's deals with its own affiliates against US limits, every business day

![SQL](https://img.shields.io/badge/SQL-SQLite-003B57?logo=sqlite&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Excel](https://img.shields.io/badge/Excel-Live%20formulas-217346)
![Checks](https://img.shields.io/badge/Checks-50-0A9EDC)
![Data](https://img.shields.io/badge/Data-Made%20up-4ECDC4)

**This is a learning project. The bank, its affiliates and all the numbers are made up.** It is not legal advice.

Regulation W (12 CFR Part 223) limits how much a US bank can lend to, or buy from, companies in its own group. This project loads a daily feed of trades, repairs the bad rows, works out how much counts toward the limits, and puts every problem in one Excel list with a next step.

![Summary sheet](docs/summary.png)

---

## 📊 At a Glance

Amounts in this README are in US$ million.

| | |
|---|---|
| Period checked | **19** business days, 19 October to 13 November 2026 |
| Trades and affiliates | 26 trades, 6 affiliates that count toward the limits |
| 10% limit breached | 2 November, Sample Securities: **484** against 470 |
| 20% limit breached | 4 November, all affiliates: **954.5** against 940 |
| Problems found | **20**: 9 high, 10 medium, 1 low |
| Ledger reconciliation | 377 lines compared, **35** differences, all with a likely cause |
| Excel against SQL | Same covered amount on every trade and every day |
| Checks | **50** |

---

## 📑 Table of Contents

1. [The Problem](#-the-problem)
2. [Key Findings](#-key-findings)
3. [How It Works](#-how-it-works)
4. [What Counts Toward the Limits](#-what-counts-toward-the-limits)
5. [The Limit Checks](#-the-limit-checks)
6. [Collateral](#-collateral)
7. [Reconciliation](#-reconciliation)
8. [Data Errors and Repairs](#-data-errors-and-repairs)
9. [SQL Used](#-sql-used)
10. [How to Run It](#-how-to-run-it)
11. [Repository Structure](#-repository-structure)
12. [Limitations](#-limitations)
13. [Next Steps](#-next-steps)
14. [Sources](#-sources)
15. [Author](#-author)

---

## 🎯 The Problem

A bank holds customers' insured deposits. If another company in its group is in trouble, the group might be tempted to have the bank lend it money or buy its bad assets. The rules limit that in four ways.

| Rule | What it says | Where |
|---|---|---|
| **Size limits** | At most 10% of the bank's capital with one affiliate, 20% with all of them | 223.11, 223.12 |
| **Collateral** | Credit to an affiliate must be backed by 100% to 130% of its value | 223.14 |
| **Low-quality assets** | The bank can't buy them from an affiliate, with a narrow exception | 223.15 |
| **Market terms** | Terms must be as good for the bank as a deal with an outside company | 223.51 |

---

## 🔍 Key Findings

1. **An affiliate can go over its limit without trading.** On 30 October a new capital report cut the 10% limit from 500 to 470. Sample Securities was already at 478.
2. **The next trade is the breach.** On 2 November it took a new loan of 6 while over the limit, which made 484.
3. **Each affiliate can pass while the group fails.** A loan of 60 to Sample Real Estate on 4 November left that affiliate at 162 of 470, but took the total to 954.5 against 940.
4. **Collateral can look fine and be worth nothing under the rule.** A letter of credit for 25 is backed by 33 of securities, but an affiliate issued them, so none of it counts.
5. **One unknown name matters.** A trade of 14 belongs to an entity that isn't in the list. If it's an affiliate, the last day's total goes from 924.75 to 938.75, just 1.25 under the limit.

---

## 🧭 How It Works

```mermaid
flowchart TD
    A["CSV files: trades, daily balances,<br/>collateral, capital, ledger"] --> B["Load into SQLite"]
    B --> C["Repair bad rows<br/>and record each repair"]
    C --> D["Work out how much<br/>of each trade counts"]
    D --> E["Check the 10% and<br/>20% limits"]
    D --> F["Check collateral, asset quality<br/>and market terms"]
    C --> G["Compare with the<br/>general ledger"]
    E --> H["One list of problems"]
    F --> H
    G --> H
    H --> I["Excel report"]
```

The product and collateral rules, the limits and the warning level are kept in CSV files, so they can be read and changed without touching the SQL.

---

## 🧮 What Counts Toward the Limits

The amount that counts is not always the balance.

| Trade | Deal | Counts | Why |
|---|---|---:|---|
| T001 | Loan of 200 | 200 | A plain loan counts in full |
| T002 | Credit line of 150, 87 used | 150 | The affiliate could draw the rest at any time |
| T003 | Repo of 130, with 50 backed by US government bonds | 80 | The part backed by government bonds is exempt |
| T013 | Affiliate shares bought for 75, now carried at 70 | 75 | The higher figure is used |
| T015 | Loan of 200 to a sister bank | 0 | Exempt |
| T018 | Loan of 22 to an outside customer, passed on to an affiliate | 22 | What matters is who ends up with the money |
| T019 | Loan of 30 to an outside customer, part-secured by affiliate shares | 12 | Only the part that relies on those shares counts |
| T021 | Loan of 45 to the bank's own operating subsidiary | 0 | Not treated as an affiliate |

---

## 🚦 The Limit Checks

Capital comes from the latest quarterly report the bank has **filed** by that day: 5,000 until 29 October, then 4,700.

```mermaid
flowchart TD
    A{"Over the limit?"} -- No --> B{"At 80% of it<br/>or more?"}
    B -- No --> C["OK"]
    B -- Yes --> D["WARNING"]
    A -- Yes --> E{"New covered trade<br/>that day?"}
    E -- No --> F["OVER LIMIT"]
    E -- Yes --> G["BREACH"]
```

The two red labels are separate because the rule stops a bank from entering into a trade that takes it over the limit. A fall in capital isn't a trade.

| Day | Sample Securities | 10% limit | Status | All affiliates | 20% limit | Status |
|---|---:|---:|---|---:|---:|---|
| 29 Oct | 478 | 500 | WARNING | 899.75 | 1,000 | WARNING |
| 30 Oct | 478 | 470 | OVER LIMIT | 900.00 | 940 | WARNING |
| 2 Nov | 484 | 470 | **BREACH** | 903.00 | 940 | WARNING |
| 3 Nov | 484 | 470 | OVER LIMIT | 903.25 | 940 | WARNING |
| 4 Nov | 484 | 470 | OVER LIMIT | 954.50 | 940 | **BREACH** |
| 5 Nov | 484 | 470 | OVER LIMIT | 954.75 | 940 | OVER LIMIT |
| 6 Nov | 454 | 470 | WARNING | 925.00 | 940 | WARNING |

---

## 🔒 Collateral

| Collateral | Needed for a loan of 100 |
|---|---:|
| US government bonds, or cash in a special deposit account | 100 |
| State or city bonds | 110 |
| Other bonds, loans and receivables | 120 |
| Shares, leases and property | 130 |
| Affiliate securities, low-quality assets, guarantees | Not accepted |

Example: a loan of 60 is backed by shares worth 84. That supports 84 / 1.30 = 64.6, so it passes. On 28 October the shares fall to 72, which supports only 55.4. The loan is 4.6 short until the collateral is topped up on 3 November.

---

## 🧾 Reconciliation

The trade system and the general ledger are compared by day, entity and product. The SQL suggests a cause for each of the 35 differences.

| Likely cause | Lines | How it is recognised |
|---|---:|---|
| Trade booked to an unknown entity | 28 | One entity is short by the amount the unknown one is over |
| Error in the daily feed | 4 | The difference is gone once the feed is repaired |
| Swapped digits, 87 typed as 78 | 2 | The difference divides exactly by 9 |
| Timing, posted a day late | 1 | The difference equals a trade done that day |

---

## 🔧 Data Errors and Repairs

These errors are planted in the made-up data by `make_data.py`, so the checks have something to find.

| # | Error | What the monitor does |
|---|---|---|
| 1 | A row sent twice | Counts it once |
| 2 | A blank balance | Uses the last good balance |
| 3 | A balance with the wrong sign | Uses the last good balance |
| 4 | A missing row | Uses the last good balance |
| 5 | An entity ID that isn't in the list | Shows the amount next to the total, not in it |
| 6 | An affiliate trade not marked as one | Counts it and asks for the marking to be corrected |
| 7 | A loan still reported after its end date | Keeps counting it and flags it |

A blank is stored as `NULL`, not zero. Treating it as zero would make a loan of 60 vanish from the limits for a day.

---

## 🧱 SQL Used

| File | What it does | SQL used |
|---|---|---|
| `1_tables.sql` | Creates the tables | `CREATE TABLE`, `PRIMARY KEY` |
| `2_clean_positions.sql` | Repairs the feed | `COALESCE`, `LEFT JOIN`, correlated subquery |
| `3_covered_amounts.sql` | Works out what counts | CTE, `CASE`, `ROW_NUMBER() OVER` |
| `4_limit_checks.sql` | Tests the limits | `CROSS JOIN`, `GROUP BY`, `ROW_NUMBER() OVER` |
| `5_collateral_checks.sql` | Finds shortfalls | `CASE`, date arithmetic |
| `6_reconciliation.sql` | Compares with the ledger | Several CTEs, `UNION`, `EXISTS` |
| `7_exceptions.sql` | Builds the list of problems | `UNION ALL`, `GROUP BY` |

The Excel report works out the covered amounts and totals again with `SUMIFS`, `VLOOKUP` and `IF`, then compares them with the SQL results.

---

## 💻 How to Run It

These steps are for Windows. Use Command Prompt, not PowerShell. To see the results without running anything, open the Excel file in `output`.

1. **Install** [Python](https://www.python.org/downloads/) and tick "Add python.exe to PATH". SQLite comes with it.
2. **Get the project**
   ```bat
   git clone https://github.com/CryptedBlade/regulation-w-limit-monitor.git
   cd regulation-w-limit-monitor
   ```
   No Git? Click Code, then Download ZIP, and open Command Prompt in the unzipped folder.
3. **Install the library**
   ```bat
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. **Run it**
   ```bat
   python run_monitor.py
   python check_monitor.py
   ```
5. **Open** `output\Regulation W Monitor - Harsh.xlsx` and change the yellow date on the Summary sheet to 2 November, then 4 November.

`run_monitor.py` replaces the Excel file each time, so close it first, and save a copy if you have typed notes in it.

On Mac or Linux, use `source venv/bin/activate` in place of `venv\Scripts\activate`.

<details>
<summary><b>If something goes wrong</b></summary>

| Message | Fix |
|---|---|
| `No module named 'xlsxwriter'` | Run `venv\Scripts\activate`, then the `pip install` line again |
| `Permission denied` on the Excel file | Close it in Excel, then run again |
| `PermissionError` on `regw.db` | Close DB Browser for SQLite, then run again |
| `python is not recognized` | Install Python again and tick "Add python.exe to PATH" |

</details>

---

## 📁 Repository Structure

```
regulation-w-limit-monitor/
├── data/                        # Trades, balances, collateral, capital, ledger, rules
├── sql/                         # Seven files, run in number order
├── output/
│   ├── Regulation W Monitor - Harsh.xlsx
│   └── regw.db                  # Opens in DB Browser for SQLite
├── docs/
│   ├── guide.md                 # Everything explained for a beginner
│   └── summary.png
├── make_data.py                 # Writes the made-up data
├── run_monitor.py               # Loads the data, runs the SQL, writes the report
├── excel_report.py              # Layout and formulas of the Excel file
├── check_monitor.py             # 50 checks
├── requirements.txt
└── README.md
```

New to this? Start with [docs/guide.md](docs/guide.md). It also has SQL queries to try.

---

## 🚧 Limitations

- **Made-up data.** Real feeds are much larger and messier.
- **Not every exemption is included.** Only 223.41 (sister bank) and 223.42(a), (c) and (l) are modelled.
- **Collateral is checked every day.** The law (12 USC 371c) says "at all times", while Regulation W says "at the time of the transaction". The stricter one is used.
- **Derivatives use the exposure given in the feed.** The project doesn't calculate it.
- **Loans secured by affiliate shares** assume that the price checks required by 223.24 were done.
- **Two settings are choices, not rules:** the 80% warning level and the 30-day limit on collateral prices.
- **Tested with Python 3.13 on Linux.** The Windows steps haven't been tested yet.

---

## 🚀 Next Steps

- Check a trade before it is done, not only at the end of the day.
- Add more of the exemptions in 223.42.
- Track how long each problem stays open.
- Run the checks automatically on every push with GitHub Actions.

---

## 📚 Sources

- [Regulation W, 12 CFR Part 223](https://www.ecfr.gov/current/title-12/chapter-II/subchapter-A/part-223)
- [Section 23A, 12 USC 371c](https://www.law.cornell.edu/uscode/text/12/371c)
- [Section 23B, 12 USC 371c-1](https://www.law.cornell.edu/uscode/text/12/371c-1)

---

## 👤 Author

**Harshvardhan Singh**
B.Tech, Electronics & Computer Engineering

[GitHub](https://github.com/CryptedBlade) · [LinkedIn](https://linkedin.com/in/harshhhhhh) · [Portfolio](https://harshhhhhdata.lovable.app)
