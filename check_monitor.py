"""Checks that the monitor works. Run it after any change.

Part 1: every error planted in the made-up data is found, and nothing else is reported.
Part 2: each rule is tested on its own by changing one thing and looking at the answer.
"""
import csv
import sys

from run_monitor import HERE, TABLES, build

results = []


def check(name, got, want):
    ok = abs(got - want) < 0.005 if isinstance(want, (int, float)) and got is not None else got == want
    results.append(ok)
    print(("pass  " if ok else "FAIL  ") + name + ("" if ok else f"   got {got}, wanted {want}"))


def one(con, sql, *args):
    row = con.execute(sql, args).fetchone()
    return row[0] if row else None


def fresh(*changes):
    con = build(":memory:")
    for sql in changes:
        con.execute(sql)
    return con


def covered(con, trade, day="2026-10-20"):
    return one(con, "SELECT covered_amount FROM covered_trades WHERE trade_id = ? AND day = ?", trade, day)


def aff_status(con, entity, day="2026-10-20"):
    return one(con, "SELECT status FROM affiliate_limits WHERE entity_id = ? AND day = ?", entity, day)


print("1. Planted problems")
# problem, entity, trade or product, first day, last day, days seen, largest amount
expected = {
    ("10% limit: OVER LIMIT", "E01", "", "2026-10-30", "2026-11-05", 4, 14.0),
    ("10% limit: BREACH", "E01", "", "2026-11-02", "2026-11-02", 1, 14.0),
    ("20% limit: BREACH", "ALL", "", "2026-11-04", "2026-11-04", 1, 14.5),
    ("20% limit: OVER LIMIT", "ALL", "", "2026-11-05", "2026-11-05", 1, 14.75),
    ("Collateral too low", "E07", "T017", "2026-10-19", "2026-11-13", 19, 25.0),
    ("Collateral too low", "E01", "T005", "2026-10-27", "2026-10-27", 1, 12.0),
    ("Collateral too low", "E02", "T007", "2026-10-28", "2026-11-02", 4, 4.62),
    ("Low-quality asset bought", "E03", "T010", "2026-10-22", "2026-11-13", 16, 20.0),
    ("No market terms evidence", "E02", "T008", "2026-10-21", "2026-10-21", 1, 3.0),
    ("Unknown entity", "E99", "T024", "2026-10-26", "2026-11-13", 14, 14.0),
    ("Affiliate trade not marked as one", "E04", "T018", "2026-10-19", "2026-11-13", 19, 22.0),
    ("Duplicate row", "E01", "T004", "2026-10-21", "2026-10-21", 1, 48.0),
    ("Amount missing", "E02", "T007", "2026-10-23", "2026-10-23", 1, 60.0),
    ("Negative amount", "E03", "T009", "2026-10-29", "2026-10-29", 1, 70.0),
    ("Row missing", "E05", "T014", "2026-11-05", "2026-11-05", 1, 40.0),
    ("Past its end date", "E03", "T026", "2026-11-02", "2026-11-03", 2, 9.0),
    ("Old collateral price", "E04", "T011", "2026-10-19", "2026-11-13", 19, 80.0),
    ("Ledger difference", "E03", "LOAN", "2026-10-26", "2026-11-13", 14, 14.0),
    ("Ledger difference", "E04", "LOAN", "2026-11-04", "2026-11-04", 1, 60.0),
    ("Ledger difference", "E01", "CREDIT_LINE", "2026-11-09", "2026-11-10", 2, 9.0),
}
base = fresh()
found = {(r["problem"], r["entity_id"], r["trade_or_product"], r["first_day"], r["last_day"], r["days"],
          round(r["largest_amount"], 2)) for r in base.execute("SELECT * FROM exceptions")}
check("all planted problems found", sorted(expected - found), [])
check("no false alarms", sorted(found - expected), [])
check("no ledger difference left unexplained",
      one(base, "SELECT COUNT(*) FROM reconciliation WHERE likely_cause = 'Not explained'"), 0)

print("\n2. Data")
for table in TABLES:
    with open(HERE / "data" / f"{table}.csv", newline="", encoding="utf-8") as f:
        rows = sum(1 for _ in csv.reader(f)) - 1
    check(f"{table}: every CSV row loaded", one(base, f"SELECT COUNT(*) FROM {table}"), rows)
check("no blank balances after cleaning", one(base, "SELECT COUNT(*) FROM clean_positions WHERE balance IS NULL"), 0)
check("one clean row per trade per day",
      one(base, "SELECT COUNT(*) - COUNT(DISTINCT day || trade_id) FROM covered_trades"), 0)
check("affiliate amounts add up to the total",
      one(base, "SELECT (SELECT SUM(covered) FROM affiliate_limits) - (SELECT SUM(covered) FROM total_limits)"), 0)

print("\n3. What counts toward the limits")
check("loan counts in full", covered(base, "T001"), 200)
check("undrawn part of a credit line counts (150 agreed, 87 drawn)", covered(base, "T002"), 150)
check("part secured by US government bonds does not count (130 - 50)", covered(base, "T003"), 80)
check("loan fully secured by government bonds counts as zero", covered(base, "T025"), 0)
check("guarantee counts", covered(base, "T004"), 48)
check("intraday credit repaid by evening does not count", covered(base, "T005"), 0)
check("intraday credit left overnight counts", covered(base, "T005", "2026-10-27"), 12)
check("affiliate shares: cost 75 beats carrying value 70", covered(base, "T013"), 75)
check("loan to sister bank is exempt", covered(base, "T015"), 0)
check("ordinary deposit at affiliated bank is exempt", covered(base, "T016"), 0)
check("loan to outsider whose money goes to an affiliate counts", covered(base, "T018"), 22)
check("loan secured by affiliate shares: smaller of 30 - 18 and 20", covered(base, "T019"), 12)
check("ordinary customer loan does not count", covered(base, "T020"), 0)
check("operating subsidiary loan does not count", covered(base, "T021"), 0)

print("\n4. Limits")
sec = "UPDATE daily_positions SET balance = {} WHERE trade_id = 'T001'"   # other E01 trades add up to 278
check("exactly at the 10% limit is not over", aff_status(fresh(sec.format(222)), "E01"), "WARNING")
check("0.01 over is over", aff_status(fresh(sec.format(222.01)), "E01"), "OVER LIMIT")
check("exactly 80% gives a warning", aff_status(fresh(sec.format(122)), "E01"), "WARNING")
check("just under 80% is OK", aff_status(fresh(sec.format(121.99)), "E01"), "OK")
check("same amount with a trade dated that day is a breach", aff_status(
    fresh(sec.format(222.01), "UPDATE trades SET trade_date = '2026-10-20' WHERE trade_id = 'T001'"), "E01"), "BREACH")
check("financial subsidiary has no 10% test", aff_status(
    fresh("UPDATE daily_positions SET balance = 900 WHERE trade_id = 'T014'"), "E05"), "NO 10% TEST")
check("but it does count in the 20% total", one(
    fresh("UPDATE daily_positions SET balance = 900 WHERE trade_id = 'T014'"),
    "SELECT status FROM total_limits WHERE day = '2026-10-20'"), "OVER LIMIT")
check("day before the new capital report is filed uses the old one",
      one(base, "SELECT capital_base FROM capital_today WHERE day = '2026-10-29'"), 5000)
check("filing day uses the new one",
      one(base, "SELECT capital_base FROM capital_today WHERE day = '2026-10-30'"), 4700)

print("\n5. Collateral")
short = "SELECT shortfall FROM collateral_checks WHERE trade_id = ? AND day = '2026-10-20'"
for kind, pct in (("US_GOVT", 1.0), ("STATE_MUNI", 1.1), ("OTHER_DEBT", 1.2), ("STOCK_LEASE_PROPERTY", 1.3)):
    change = "UPDATE collateral SET collateral_type = '{}', market_value = {} WHERE collateral_id = 'C01'"
    check(f"{kind}: {pct:.0%} is just enough for a 200 loan", one(fresh(change.format(kind, 200 * pct)), short, "T001"), 0)
    check(f"{kind}: 13 less is not enough", one(fresh(change.format(kind, 200 * pct - 13)), short, "T001"), 13 / pct)
check("claims ahead of the bank are taken off (125 - 35 = 90, supports 69.23 of 80)",
      one(fresh("UPDATE collateral SET senior_claims = 35 WHERE collateral_id = 'C08'"), short, "T011"), 10.77)
check("credit line needs collateral on the drawn part only", one(
    base, "SELECT credit_to_secure FROM collateral_checks WHERE trade_id = 'T002' AND day = '2026-10-20'"), 87)
check("low-quality asset agreed beforehand is allowed", one(
    fresh("UPDATE trades SET agreed_before_affiliate_bought = 'Y' WHERE trade_id = 'T010'"),
    "SELECT COUNT(*) FROM exceptions WHERE problem = 'Low-quality asset bought'"), 0)

print(f"\n{sum(results)} of {len(results)} checks passed")
sys.exit(0 if all(results) else 1)
