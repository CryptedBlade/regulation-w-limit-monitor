"""Loads the CSV files into SQLite, runs the SQL files in order and writes the Excel report."""
import csv
import sqlite3
from pathlib import Path

HERE = Path(__file__).parent
TABLES = ["business_days", "entities", "trades", "daily_positions", "general_ledger",
          "collateral", "capital", "product_rules", "collateral_rules", "settings"]


def build(db_path, data_dir=HERE / "data"):
    db_path = Path(db_path)
    if str(db_path) != ":memory:" and db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(str(db_path))
    con.row_factory = sqlite3.Row
    sql_files = sorted((HERE / "sql").glob("*.sql"))
    con.executescript(sql_files[0].read_text(encoding="utf-8"))
    for table in TABLES:
        with open(Path(data_dir) / f"{table}.csv", newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
        marks = ",".join("?" * len(rows[0]))
        # an empty cell becomes NULL, so SQL can tell "missing" from zero
        con.executemany(f"INSERT INTO {table} ({','.join(rows[0])}) VALUES ({marks})",
                        [[v if v != "" else None for v in r] for r in rows[1:]])
    for f in sql_files[1:]:
        con.executescript(f.read_text(encoding="utf-8"))
    con.commit()
    return con


if __name__ == "__main__":
    from excel_report import write_report

    out = HERE / "output"
    out.mkdir(exist_ok=True)
    con = build(out / "regw.db")
    write_report(con, out / "Regulation W Monitor - Harsh.xlsx")
    for r in con.execute("SELECT * FROM exceptions"):
        print(f"{r['priority']:<7}{r['problem']:<35}{r['entity_id']:<5}{r['trade_or_product']:<12}"
              f"{r['first_day']} to {r['last_day']}  {r['days']:>2}d  {r['largest_amount']:.2f}  {r['next_step']}")
