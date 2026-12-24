"""Writes the made-up bank data into the data folder.

Nothing here is real. The errors near the bottom are put in on purpose,
so that the monitor has something to find.
"""
import csv
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).parent / "data"
START, END = date(2026, 10, 19), date(2026, 11, 13)
HOLIDAYS = {date(2026, 11, 11)}  # Veterans Day


def write(name, header, rows):
    with open(DATA / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


days = []
d = START
while d <= END:
    if d.weekday() < 5 and d not in HOLIDAYS:
        days.append(d.isoformat())
    d += timedelta(days=1)

entities = [
    ("E01", "Sample Securities LLC", "AFFILIATE"),
    ("E02", "Sample Asset Management Inc", "AFFILIATE"),
    ("E03", "Sample Leasing Corp", "AFFILIATE"),
    ("E04", "Sample Real Estate Finance LLC", "AFFILIATE"),
    ("E05", "Sample Underwriting Inc", "FINANCIAL_SUBSIDIARY"),
    ("E06", "Sample Savings Bank", "SISTER_BANK"),
    ("E07", "Sample International Bank", "AFFILIATE"),
    ("E08", "Sample Card Services Inc", "OPERATING_SUBSIDIARY"),
    ("X01", "Outside Customer 1", "OUTSIDE"),
    ("X02", "Outside Customer 2", "OUTSIDE"),
    ("X03", "Outside Customer 3", "OUTSIDE"),
]

# trade, product, counterparty, who gets the money, trade date, maturity,
# amount agreed, low quality?, agreed before affiliate bought it?,
# market terms checked?, booked as affiliate?
trades = [
    ("T001", "LOAN", "E01", "E01", "2026-03-02", "2027-03-02", 200, "N", "", "Y", "Y"),
    ("T002", "CREDIT_LINE", "E01", "E01", "2026-01-15", "2027-01-15", 150, "N", "", "Y", "Y"),
    ("T003", "REPO", "E01", "E01", "2026-10-01", "2026-12-31", 130, "N", "", "Y", "Y"),
    ("T004", "GUARANTEE", "E01", "E01", "2026-05-11", "2027-05-11", 48, "N", "", "Y", "Y"),
    ("T005", "INTRADAY", "E01", "E01", "2026-01-02", "2026-12-31", 0, "N", "", "Y", "Y"),
    ("T006", "LOAN", "E01", "E01", "2026-11-02", "2027-02-02", 6, "N", "", "Y", "Y"),
    ("T007", "LOAN", "E02", "E02", "2026-06-15", "2027-06-15", 60, "N", "", "Y", "Y"),
    ("T008", "SERVICE_FEE", "E02", "E02", "2026-10-21", "2026-10-21", 3, "N", "", "", "Y"),
    ("T009", "ASSET_PURCHASE", "E03", "E03", "2026-07-20", "2028-07-20", 74, "N", "", "Y", "Y"),
    ("T010", "ASSET_PURCHASE", "E03", "E03", "2026-10-22", "2028-10-22", 20, "Y", "N", "Y", "Y"),
    ("T011", "LOAN", "E04", "E04", "2026-02-10", "2028-02-10", 80, "N", "", "Y", "Y"),
    ("T012", "LOAN", "E04", "E04", "2026-11-04", "2027-11-04", 60, "N", "", "Y", "Y"),
    ("T013", "AFFILIATE_SHARES", "E05", "E05", "2025-09-01", "", 75, "N", "", "Y", "Y"),
    ("T014", "LOAN", "E05", "E05", "2026-08-03", "2027-08-03", 40, "N", "", "Y", "Y"),
    ("T015", "LOAN", "E06", "E06", "2026-04-01", "2027-04-01", 200, "N", "", "Y", "Y"),
    ("T016", "DEPOSIT", "E07", "E07", "2026-01-02", "", 35, "N", "", "Y", "Y"),
    ("T017", "LETTER_OF_CREDIT", "E07", "E07", "2026-09-14", "2027-03-14", 25, "N", "", "Y", "Y"),
    ("T018", "LOAN", "X01", "E04", "2026-08-24", "2027-08-24", 22, "N", "", "Y", "N"),
    ("T019", "LOAN", "X02", "X02", "2026-07-06", "2027-07-06", 30, "N", "", "Y", "Y"),
    ("T020", "LOAN", "X03", "X03", "2026-05-04", "2027-05-04", 50, "N", "", "", "N"),
    ("T021", "LOAN", "E08", "E08", "2026-03-16", "2027-03-16", 45, "N", "", "", "N"),
    ("T022", "DERIVATIVE", "E07", "E07", "2026-06-30", "2027-06-30", 8, "N", "", "Y", "Y"),
    ("T023", "ASSET_SALE", "E03", "E03", "2026-10-28", "2026-10-28", 15, "N", "", "Y", "Y"),
    ("T024", "LOAN", "E99", "E99", "2026-10-26", "2027-10-26", 14, "N", "", "Y", "N"),
    ("T025", "LOAN", "E02", "E02", "2026-09-01", "2027-03-01", 10, "N", "", "Y", "Y"),
    ("T026", "LOAN", "E03", "E03", "2026-04-30", "2026-10-30", 9, "N", "", "Y", "Y"),
]

# collateral id, trade, type, issuer (only for affiliate securities),
# valued on, market value, claims that rank ahead of the bank
collateral = [
    ("C01", "T001", "OTHER_DEBT", "", "2026-10-16", 246, 0),
    ("C02", "T002", "STATE_MUNI", "", "2026-10-16", 104, 0),
    ("C03", "T003", "US_GOVT", "", "2026-10-16", 50, 0),
    ("C04", "T003", "OTHER_DEBT", "", "2026-10-16", 100, 0),
    ("C05", "T004", "STOCK_LEASE_PROPERTY", "", "2026-10-16", 65, 0),
    ("C06", "T006", "STOCK_LEASE_PROPERTY", "", "2026-11-02", 8, 0),
    ("C07", "T007", "STOCK_LEASE_PROPERTY", "", "2026-10-16", 84, 0),
    ("C07", "T007", "STOCK_LEASE_PROPERTY", "", "2026-10-28", 72, 0),  # price falls
    ("C07", "T007", "STOCK_LEASE_PROPERTY", "", "2026-11-03", 80, 0),  # topped up
    ("C08", "T011", "STOCK_LEASE_PROPERTY", "", "2026-09-01", 125, 15),
    ("C09", "T012", "STOCK_LEASE_PROPERTY", "", "2026-11-04", 80, 0),
    ("C10", "T014", "OTHER_DEBT", "", "2026-10-16", 50, 0),
    ("C11", "T017", "AFFILIATE_SECURITY", "E02", "2026-10-16", 33, 0),
    ("C12", "T018", "STOCK_LEASE_PROPERTY", "", "2026-10-16", 30, 0),
    ("C13", "T019", "STOCK_LEASE_PROPERTY", "", "2026-10-16", 18, 0),
    ("C14", "T019", "AFFILIATE_SECURITY", "E02", "2026-10-16", 20, 0),
    ("C15", "T022", "OTHER_DEBT", "", "2026-10-16", 12, 0),
    ("C16", "T024", "OTHER_DEBT", "", "2026-10-26", 17, 0),
    ("C17", "T025", "US_GOVT", "", "2026-10-16", 10.5, 0),
    ("C18", "T026", "OTHER_DEBT", "", "2026-10-16", 11, 0),
]

capital = [
    ("2026-06-30", "2026-07-30", 4270, 600, 60, 70),
    ("2026-09-30", "2026-10-30", 3990, 580, 60, 70),
]


def true_balance(t, day):
    """The correct balance, before any errors are added. None = no position."""
    tid, traded, matures, amount = t[0], t[4], t[5], t[6]
    if day < traded:
        return None
    if tid == "T026":  # due 30 Oct, really repaid after 3 Nov
        return 9 if day <= "2026-11-03" else None
    if matures and day > matures:
        return None
    if tid == "T001":
        return 200 if day < "2026-11-06" else 170
    if tid == "T002":
        return 87
    if tid == "T005":  # normally back to zero by the end of the day
        return 12 if day == "2026-10-27" else 0
    if tid == "T009":
        return 70 if day < "2026-11-02" else 68
    if tid == "T013":
        return 70
    if tid == "T022":
        return round(8 + 0.25 * (days.index(day) % 5), 2)
    return amount


feed, ledger = [], defaultdict(float)
for day in days:
    for t in trades:
        bal = true_balance(t, day)
        if bal is None:
            continue
        feed.append([day, t[0], bal])
        # the ledger knows who T024 really belongs to
        who = "E03" if t[0] == "T024" else t[2]
        ledger[(day, who, t[1])] += bal

# ---- errors put in on purpose: trade system feed ----
broken = []
for day, tid, bal in feed:
    if (day, tid) == ("2026-11-05", "T014"):
        continue                                # row missing
    if (day, tid) == ("2026-10-23", "T007"):
        bal = ""                                # amount missing
    if (day, tid) == ("2026-10-29", "T009"):
        bal = -bal                              # wrong sign
    broken.append([day, tid, bal])
    if (day, tid) == ("2026-10-21", "T004"):
        broken.append([day, tid, bal])          # row sent twice

# ---- errors put in on purpose: general ledger ----
for day in ("2026-11-09", "2026-11-10"):
    ledger[(day, "E01", "CREDIT_LINE")] = 78    # 87 typed as 78
ledger[("2026-11-04", "E04", "LOAN")] -= 60     # T012 posted a day late

DATA.mkdir(exist_ok=True)
write("business_days.csv", ["day"], [[x] for x in days])
write("entities.csv", ["entity_id", "entity_name", "kind"], entities)
write("trades.csv", ["trade_id", "product", "counterparty_id", "proceeds_to_id", "trade_date",
                     "maturity_date", "agreed_amount", "low_quality", "agreed_before_affiliate_bought",
                     "market_terms_checked", "booked_as_affiliate"], trades)
write("collateral.csv", ["collateral_id", "trade_id", "collateral_type", "issuer_id", "valued_on",
                         "market_value", "senior_claims"], collateral)
write("capital.csv", ["report_date", "filed_on", "tier1", "tier2", "allowance_not_in_tier2",
                      "financial_subsidiary_addback"], capital)
write("daily_positions.csv", ["as_of_date", "trade_id", "balance"], broken)
write("general_ledger.csv", ["as_of_date", "entity_id", "product", "gl_balance"],
      [[*k, round(v, 2)] for k, v in sorted(ledger.items())])
print(f"{len(days)} business days, {len(trades)} trades, {len(broken)} position rows, {len(ledger)} ledger rows")
