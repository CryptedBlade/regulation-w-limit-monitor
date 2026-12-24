"""Writes the Excel report.

The limit figures in the workbook are Excel formulas, not pasted numbers. They work the
totals out a second time, so the "SQL check" columns compare two separate calculations.
"""
from datetime import date

import xlsxwriter

FONT = "Calibri"
MONEY = "#,##0.00;[Red]-#,##0.00;0.00"


def write_report(con, path):
    wb = xlsxwriter.Workbook(str(path))
    wb.set_calc_mode("auto")

    def fmt(**k):
        return wb.add_format({"font_name": FONT, "font_size": 11, "valign": "top", **k})

    title = fmt(bold=True, font_size=15)
    note = fmt(italic=True, font_color="#595959")
    text, wrap, bold = fmt(), fmt(text_wrap=True), fmt(bold=True)
    head = fmt(bold=True, bottom=1, bg_color="#E7E6E6", text_wrap=True)
    head_num = fmt(bold=True, bottom=1, bg_color="#E7E6E6", text_wrap=True, align="right")
    text_in = fmt(indent=1, align="left")               # text that sits right after a number column
    wrap_in = fmt(text_wrap=True, indent=1, align="left")
    money, pct = fmt(num_format=MONEY), fmt(num_format="0.0%")
    bold_in = fmt(bold=True, top=1, indent=1, align="left")
    money_b = fmt(num_format=MONEY, bold=True, top=1)
    pct_b, bold_t = fmt(num_format="0.0%", bold=True, top=1), fmt(bold=True, top=1)
    day_f = fmt(num_format="dd mmm yyyy", align="left")
    day_in = fmt(num_format="dd mmm yyyy", align="left", bg_color="#FFF2CC", border=1)
    typed = fmt(num_format=MONEY, font_color="#0000FF")
    typed_pct = fmt(num_format="0%", font_color="#0000FF")
    fill = fmt(bg_color="#FFF2CC", text_wrap=True)
    red = wb.add_format({"bg_color": "#F8CBAD", "font_color": "#7F1D1D"})
    amber = wb.add_format({"bg_color": "#FFE699", "font_color": "#5F4B00"})

    names = ["Summary", "Daily limits", "Exceptions", "Collateral", "Reconciliation",
             "Covered trades", "Capital", "Rules"]
    s = {n: wb.add_worksheet(n) for n in names}
    for ws in s.values():
        ws.hide_gridlines(2)
        ws.set_landscape()
        ws.set_paper(9)
        ws.fit_to_pages(1, 0)

    def q(sql):
        return con.execute(sql).fetchall()

    def d(value):
        return date.fromisoformat(value) if value else ""

    def headers(ws, row, labels, widths=None, numbers=()):
        for c, label in enumerate(labels):
            ws.write(row, c, label, head_num if c in numbers else head)
            if widths:
                ws.set_column(c, c, widths[c])

    def colour_status(ws, cells):
        for word, look in (("BREACH", red), ("OVER LIMIT", red), ("SHORT", red), ("WARNING", amber)):
            ws.conditional_format(cells, {"type": "cell", "criteria": "==", "value": f'"{word}"', "format": look})

    ents = q("SELECT * FROM entities WHERE kind IN ('AFFILIATE','FINANCIAL_SUBSIDIARY') ORDER BY entity_id")
    name_of = {r["entity_id"]: r["entity_name"] for r in q("SELECT * FROM entities")}
    totals = q("SELECT * FROM total_limits ORDER BY day")
    by_aff = {(r["day"], r["entity_id"]): r for r in q("SELECT * FROM affiliate_limits")}
    caps = {r["day"]: r for r in q("SELECT * FROM capital_today")}
    n_days = len(totals)

    # ---------------------------------------------------------------- Rules
    for n in ("Daily limits", "Exceptions", "Collateral", "Reconciliation", "Covered trades"):
        s[n].repeat_rows(3)
    ws = s["Rules"]
    ws.write(0, 0, "Rules used", title)
    ws.write(1, 0, "Regulation W is 12 CFR Part 223. The law behind it is 12 USC 371c (section 23A) and 371c-1 (section 23B).", note)
    headers(ws, 3, ["Setting", "Value", "Where it comes from"], [30, 16, 20])
    settings = q("SELECT * FROM settings")
    setting_cell = {}
    for i, r in enumerate(settings):
        ws.write(4 + i, 0, r["name"].replace("_", " ").capitalize(), text)
        ws.write(4 + i, 1, r["value"], typed_pct if r["value"] in (0.1, 0.2, 0.8) else fmt(font_color="#0000FF"))
        ws.write(4 + i, 2, r["note"], text_in)
        setting_cell[r["name"]] = f"Rules!$B${5 + i}"
    row = 6 + len(settings)
    headers(ws, row, ["Product", "Counts toward limits", "Needs collateral", "Needs market terms", "Rule"])
    ws.set_column(3, 3, 16)
    ws.set_column(4, 4, 90)
    products = q("SELECT * FROM product_rules")
    p_first = row + 2
    for i, r in enumerate(products):
        for c, v in enumerate(tuple(r)):
            ws.write(row + 1 + i, c, v, text)
    p_range = f"Rules!$A${p_first}:$C${p_first + len(products) - 1}"
    row += len(products) + 3
    headers(ws, row, ["Collateral", "Value needed per $1 of credit", "Reduces limit use", "", "Rule"])
    for i, r in enumerate(q("SELECT * FROM collateral_rules")):
        ws.write(row + 1 + i, 0, r["collateral_type"], text)
        ws.write(row + 1 + i, 1, r["required_pct"] if r["required_pct"] else "not eligible",
                 fmt(num_format="0.00", align="right"))
        ws.write(row + 1 + i, 2, r["reduces_limit_use"], text_in)
        ws.write(row + 1 + i, 4, r["rule"], text)

    # -------------------------------------------------------------- Capital
    ws = s["Capital"]
    ws.write(0, 0, "Capital stock and surplus (US$ million)", title)
    ws.write(1, 0, "The limits use the latest quarterly report already filed on the day being checked (223.3(d)).", note)
    headers(ws, 3, ["Report date", "Filed on", "Tier 1", "Tier 2", "Loan loss allowance not in tier 2",
                    "Financial subsidiary investment added back", "Capital stock and surplus"],
            [14, 14, 12, 12, 20, 24, 18], range(2, 7))
    cap_rows = q("SELECT * FROM capital ORDER BY filed_on")
    for i, r in enumerate(cap_rows):
        x = 5 + i
        ws.write_datetime(4 + i, 0, d(r["report_date"]), day_f)
        ws.write_datetime(4 + i, 1, d(r["filed_on"]), day_f)
        vals = [r["tier1"], r["tier2"], r["allowance_not_in_tier2"], r["financial_subsidiary_addback"]]
        for c, v in enumerate(vals):
            ws.write(4 + i, 2 + c, v, typed)
        ws.write_formula(4 + i, 6, f"=SUM(C{x}:F{x})", money, sum(vals))
    cap_last = 4 + len(cap_rows)

    # ------------------------------------------------------- Covered trades
    ws = s["Covered trades"]
    ws.write(0, 0, "Every live trade on every day, and how much of it counts (US$ million)", title)
    ws.write(1, 0, "Linked by: DIRECT = the other side is an affiliate. PROCEEDS = the money went to an affiliate. "
                   "COLLATERAL = secured by an affiliate's securities. NONE = not an affiliate trade.", note)
    headers(ws, 3, ["Day", "Trade", "Product", "Other side", "Affiliate", "Linked by", "Affiliate type",
                    "Trade date", "Agreed amount", "Balance", "Cash or govt collateral", "Other collateral",
                    "Affiliate securities held", "Full value", "Counts toward limits", "SQL check", "Data check"],
            [13, 8, 20, 10, 10, 13, 23, 13, 12, 12, 13, 12, 13, 12, 13, 10, 18], range(8, 15))
    cov = q("SELECT * FROM covered_trades ORDER BY day, trade_id")
    for i, r in enumerate(cov):
        x = 5 + i
        ws.write_datetime(4 + i, 0, d(r["day"]), day_f)
        for c, k in enumerate(["trade_id", "product", "counterparty_id", "affiliate_id", "link", "kind"], 1):
            ws.write(4 + i, c, r[k] or "", text)
        ws.write_datetime(4 + i, 7, d(r["trade_date"]), day_f)
        # "other collateral" in SQL includes cash and government bonds, so the same meaning is used here
        for c, k in enumerate(["agreed_amount", "balance", "cash_or_govt", "other_collateral", "affiliate_securities"], 8):
            ws.write(4 + i, c, r[k], money)
        ws.write_formula(4 + i, 13, f'=IF(OR(C{x}="CREDIT_LINE",C{x}="AFFILIATE_SHARES"),MAX(I{x},J{x}),J{x})',
                         money, r["full_value"])
        ws.write_formula(4 + i, 14,
            f'=IF(OR(F{x}="NONE",F{x}="UNKNOWN",G{x}="SISTER_BANK",VLOOKUP(C{x},{p_range},2,FALSE)="N"),0,'
            f'IF(F{x}="COLLATERAL",MIN(MAX(N{x}-L{x},0),M{x}),'
            f'IF(VLOOKUP(C{x},{p_range},3,FALSE)="Y",MAX(N{x}-K{x},0),N{x})))', money, r["covered_amount"])
        ws.write_formula(4 + i, 15, f'=IF(ABS(O{x}-{r["covered_amount"]!r})<0.005,"OK","CHECK")', text_in, "OK")
        ws.write(4 + i, 16, r["source"], text)
    last = 4 + len(cov)
    ws.freeze_panes(4, 2)
    ws.autofilter(3, 0, last - 1, 16)
    ct = {c: f"'Covered trades'!${c}$5:${c}${last}" for c in "AEFHNO"}

    # --------------------------------------------------------- Daily limits
    ws = s["Daily limits"]
    ws.write(0, 0, "Daily limit check (US$ million)", title)
    ws.write(1, 0, "Red = over the limit. Amber = 80% or more of it. BREACH means a new covered trade was done while over; "
                   "OVER LIMIT means no new trade that day.", note)
    n = len(ents)
    labels = (["Day", "Capital", "10% limit"] + [e["entity_name"] for e in ents] +
              ["Total", "20% limit", "Total used", "Total status", "Unknown entity, not counted", "SQL total", "Difference"])
    headers(ws, 3, labels, [13, 12, 11] + [15] * n + [12, 11, 10, 13, 15, 11, 11],
            [c for c in range(1, 10 + n) if c != 6 + n])
    ws.set_row(3, 48)
    L = xlsxwriter.utility.xl_col_to_name
    tot, lim, used, stat, unk, sqlc, diff = range(3 + n, 10 + n)
    for i, t in enumerate(totals):
        x, day = 5 + i, t["day"]
        c0 = caps[day]
        ws.write_datetime(4 + i, 0, d(day), day_f)
        ws.write_formula(4 + i, 1, f"=LOOKUP(A{x},Capital!$B$5:$B${cap_last},Capital!$G$5:$G${cap_last})", money, c0["capital_base"])
        ws.write_formula(4 + i, 2, f"=B{x}*{setting_cell['single_affiliate_limit']}", money, c0["single_limit"])
        for j, e in enumerate(ents):
            ws.write_formula(4 + i, 3 + j, f'=SUMIFS({ct["O"]},{ct["A"]},$A{x},{ct["E"]},"{e["entity_id"]}")',
                             money, by_aff[(day, e["entity_id"])]["covered"])
        ws.write_formula(4 + i, tot, f"=SUM(D{x}:{L(2 + n)}{x})", money, t["covered"])
        ws.write_formula(4 + i, lim, f"=B{x}*{setting_cell['all_affiliates_limit']}", money, t["total_limit"])
        T, M = f"{L(tot)}{x}", f"{L(lim)}{x}"
        ws.write_formula(4 + i, used, f"={T}/{M}", pct, t["used"])
        ws.write_formula(4 + i, stat,
            f'=IF(ROUND({T}-{M},6)>0,IF(COUNTIFS({ct["A"]},A{x},{ct["H"]},A{x},{ct["O"]},">0")>0,"BREACH","OVER LIMIT"),'
            f'IF({T}>={M}*{setting_cell["warning_level"]},"WARNING","OK"))', text_in, t["status"])
        ws.write_formula(4 + i, unk, f'=SUMIFS({ct["N"]},{ct["A"]},A{x},{ct["F"]},"UNKNOWN")', money, t["not_mapped"])
        ws.write(4 + i, sqlc, t["covered"], money)
        ws.write_formula(4 + i, diff, f"=ROUND({T}-{L(sqlc)}{x},6)", money, 0)
    end = 4 + n_days
    for j, e in enumerate(ents):
        if e["kind"] == "FINANCIAL_SUBSIDIARY":
            continue                       # the 10% test does not apply to it
        col = L(3 + j)
        ws.conditional_format(f"{col}5:{col}{end}", {"type": "formula", "criteria": f"=ROUND({col}5-$C5,6)>0", "format": red})
        ws.conditional_format(f"{col}5:{col}{end}", {"type": "formula",
                              "criteria": f"={col}5>=$C5*{setting_cell['warning_level']}", "format": amber})
    colour_status(ws, f"{L(stat)}5:{L(stat)}{end}")
    ws.write(end + 1, 0, "The 10% limit does not apply to Sample Underwriting Inc because it is a financial subsidiary "
                         "(223.32(a)). It still counts in the 20% total.", note)
    ws.freeze_panes(4, 1)

    # -------------------------------------------------------------- Summary
    ws = s["Summary"]
    ws.set_column(0, 0, 34)
    ws.set_column(1, 1, 16)
    ws.set_column(2, 5, 14)
    ws.set_column(6, 6, 16)
    ws.write(0, 0, "Regulation W limit monitor", title)
    ws.write(1, 0, "Learning project. The bank, its affiliates and every number are made up. Amounts in US$ million.", note)
    ws.write(3, 0, "Pick a day (yellow cell)", bold)
    ws.write_datetime(3, 1, d(totals[-1]["day"]), day_in)
    ws.data_validation(3, 1, 3, 1, {"validate": "list", "source": f"='Daily limits'!$A$5:$A${end}"})
    headers(ws, 5, ["Affiliate", "Counts toward limits", "Limit", "Used", "Room left", "Status"], numbers=range(1, 5))
    ld = totals[-1]["day"]
    m = f"MATCH($B$4,'Daily limits'!$A$5:$A${end},0)"
    for j, e in enumerate(ents):
        r, x = by_aff[(ld, e["entity_id"])], 7 + j
        col = L(3 + j)
        fin = e["kind"] == "FINANCIAL_SUBSIDIARY"
        ws.write(6 + j, 0, e["entity_name"], text)
        ws.write_formula(6 + j, 1, f"=INDEX('Daily limits'!${col}$5:${col}${end},{m})", money, r["covered"])
        if fin:
            ws.write(6 + j, 5, "NO 10% TEST", text_in)
            continue
        ws.write_formula(6 + j, 2, f"=INDEX('Daily limits'!$C$5:$C${end},{m})", money, r["single_limit"])
        ws.write_formula(6 + j, 3, f"=B{x}/C{x}", pct, r["used"])
        ws.write_formula(6 + j, 4, f"=C{x}-B{x}", money, r["single_limit"] - r["covered"])
        ws.write_formula(6 + j, 5,
            f'=IF(ROUND(B{x}-C{x},6)>0,IF(COUNTIFS({ct["A"]},$B$4,{ct["H"]},$B$4,{ct["E"]},"{e["entity_id"]}",{ct["O"]},">0")>0,'
            f'"BREACH","OVER LIMIT"),IF(B{x}>=C{x}*{setting_cell["warning_level"]},"WARNING","OK"))', text_in, r["status"])
    x, t = 7 + n, totals[-1]
    ws.write(6 + n, 0, "All affiliates together", bold_t)
    ws.write_formula(6 + n, 1, f"=SUM(B7:B{6 + n})", money_b, t["covered"])
    ws.write_formula(6 + n, 2, f"=INDEX('Daily limits'!${L(lim)}$5:${L(lim)}${end},{m})", money_b, t["total_limit"])
    ws.write_formula(6 + n, 3, f"=B{x}/C{x}", pct_b, t["used"])
    ws.write_formula(6 + n, 4, f"=C{x}-B{x}", money_b, t["total_limit"] - t["covered"])
    ws.write_formula(6 + n, 5, f"=INDEX('Daily limits'!${L(stat)}$5:${L(stat)}${end},{m})", bold_in, t["status"])
    colour_status(ws, f"F7:F{x}")
    ws.write(7 + n, 0, "Unknown entity, not in the total", text)
    ws.write_formula(7 + n, 1, f"=INDEX('Daily limits'!${L(unk)}$5:${L(unk)}${end},{m})", money, t["not_mapped"])

    exc = q("SELECT * FROM exceptions")
    recon = q("SELECT * FROM reconciliation ORDER BY day, entity_id, product")
    breaks = [r for r in recon if r["likely_cause"] != "Matched"]
    chk = q("SELECT * FROM collateral_checks ORDER BY day, trade_id")
    exc_end = 4 + len(exc)
    r0 = 10 + n
    ws.write(r0, 0, "Whole period", bold)
    ws.write_datetime(r0, 1, d(totals[0]["day"]), day_f)
    ws.write_datetime(r0, 2, d(ld), day_f)
    prio = lambda p: sum(e["priority"] == p for e in exc)
    lines = [
        ("Business days checked", f"=COUNT('Daily limits'!A5:A{end})", n_days),
        ("Problems found: high priority", f'=COUNTIF(Exceptions!A5:A{exc_end},"High")', prio("High")),
        ("Problems found: medium", f'=COUNTIF(Exceptions!A5:A{exc_end},"Medium")', prio("Medium")),
        ("Problems found: low", f'=COUNTIF(Exceptions!A5:A{exc_end},"Low")', prio("Low")),
        ("Ledger lines compared", f"={len(recon)}", len(recon)),
        ("Ledger lines that did not match", f"=COUNTA(Reconciliation!H5:H{4 + len(breaks)})", len(breaks)),
        ("Days where Excel and SQL totals differ", f"=COUNTIF('Daily limits'!{L(diff)}5:{L(diff)}{end},\"<>0\")", 0),
        ("Trades where Excel and SQL differ", f"=COUNTIF('Covered trades'!P5:P{last},\"CHECK\")", 0),
    ]
    whole = fmt(num_format="#,##0")
    for i, (label, f, v) in enumerate(lines):
        ws.write(r0 + 1 + i, 0, label, text)
        ws.write_formula(r0 + 1 + i, 1, f, whole, v)

    def line_chart(heading, col, limit_col, low, high, at):
        ch = wb.add_chart({"type": "line"})
        cat = f"='Daily limits'!$A$5:$A${end}"
        ch.add_series({"name": "Counts toward limit", "categories": cat, "values": f"='Daily limits'!${col}$5:${col}${end}",
                       "line": {"color": "#2A78D6", "width": 2.25}})
        ch.add_series({"name": "Limit", "categories": cat, "values": f"='Daily limits'!${limit_col}$5:${limit_col}${end}",
                       "line": {"color": "#595959", "width": 1.5, "dash_type": "dash"}})
        ch.set_title({"name": heading, "overlay": False, "name_font": {"size": 11, "bold": True, "name": FONT}})
        ch.set_x_axis({"num_format": "d mmm", "text_axis": True, "interval_unit": 3, "num_font": {"size": 9},
                       "line": {"color": "#BFBFBF"}})
        ch.set_y_axis({"min": low, "max": high, "num_format": "#,##0", "num_font": {"size": 9},
                       "major_gridlines": {"visible": True, "line": {"color": "#E7E6E6"}}, "line": {"none": True}})
        ch.set_legend({"position": "bottom"})
        ch.set_size({"width": 470, "height": 270})
        ws.insert_chart(at, ch)

    line_chart("All affiliates against the 20% limit (axis starts at 800)", L(tot), L(lim), 800, 1050, "H3")
    line_chart("Sample Securities against the 10% limit (axis starts at 400)", "D", "C", 400, 525, "H18")

    # ----------------------------------------------------------- Exceptions
    ws = s["Exceptions"]
    ws.write(0, 0, "Problems found", title)
    ws.write(1, 0, "One row per problem. Yellow columns are for tracking the investigation. "
                   "Days = business days on which it was seen.", note)
    headers(ws, 3, ["Priority", "Problem", "Rule", "Entity", "Trade or product", "First day", "Last day", "Days",
                    "Largest amount", "Next step", "Status", "Owner", "Notes"],
            [9, 32, 15, 30, 15, 13, 13, 7, 12, 56, 13, 14, 34], (7, 8))
    for i, r in enumerate(exc):
        ws.write(4 + i, 0, r["priority"], wrap)
        ws.write(4 + i, 1, r["problem"], wrap)
        ws.write(4 + i, 2, r["rule"], wrap)
        ws.write(4 + i, 3, {"ALL": "All affiliates"}.get(r["entity_id"], name_of.get(r["entity_id"], f"{r['entity_id']} (not in list)")), wrap)
        ws.write(4 + i, 4, r["trade_or_product"], wrap)
        ws.write_datetime(4 + i, 5, d(r["first_day"]), day_f)
        ws.write_datetime(4 + i, 6, d(r["last_day"]), day_f)
        ws.write(4 + i, 7, r["days"], text)
        ws.write(4 + i, 8, r["largest_amount"], money)
        ws.write(4 + i, 9, r["next_step"], wrap_in)
        ws.write(4 + i, 10, "Open", fill)
        ws.write(4 + i, 11, "", fill)
        ws.write(4 + i, 12, "", fill)
    ws.data_validation(4, 10, exc_end - 1, 10, {"validate": "list", "source": ["Open", "In progress", "Closed"]})
    ws.conditional_format(f"A5:A{exc_end}", {"type": "cell", "criteria": "==", "value": '"High"', "format": red})
    ws.autofilter(3, 0, exc_end - 1, 12)
    ws.freeze_panes(4, 2)

    # ----------------------------------------------------------- Collateral
    ws = s["Collateral"]
    ws.write(0, 0, "Collateral check for credit to affiliates (US$ million)", title)
    ws.write(1, 0, "Credit supported = collateral value divided by the percentage the rule asks for. "
                   "Example: 84 of shares / 1.30 supports 64.62 of credit.", note)
    headers(ws, 3, ["Day", "Trade", "Product", "Affiliate", "Credit to secure", "Credit supported", "Shortfall",
                    "Status", "Oldest price from", "Price age (days)"], [13, 8, 20, 32, 13, 13, 12, 10, 14, 11], (4, 5, 6, 9))
    for i, r in enumerate(chk):
        x = 5 + i
        ws.write_datetime(4 + i, 0, d(r["day"]), day_f)
        ws.write(4 + i, 1, r["trade_id"], text)
        ws.write(4 + i, 2, r["product"], text)
        ws.write(4 + i, 3, name_of[r["affiliate_id"]], text)
        ws.write(4 + i, 4, r["credit_to_secure"], money)
        ws.write(4 + i, 5, r["credit_supported"], money)
        ws.write_formula(4 + i, 6, f"=MAX(E{x}-F{x},0)", money, r["shortfall"])
        ws.write_formula(4 + i, 7, f'=IF(ROUND(G{x},6)>0,"SHORT","OK")', text_in, "SHORT" if round(r["shortfall"], 6) > 0 else "OK")
        if r["oldest_value"]:
            ws.write_datetime(4 + i, 8, d(r["oldest_value"]), day_f)
            ws.write_formula(4 + i, 9, f"=A{x}-I{x}", whole, r["value_age_days"])
        else:
            ws.write(4 + i, 8, "none held", text)
    colour_status(ws, f"H5:H{4 + len(chk)}")
    ws.autofilter(3, 0, 3 + len(chk), 9)
    ws.freeze_panes(4, 2)

    # ------------------------------------------------------- Reconciliation
    ws = s["Reconciliation"]
    ws.write(0, 0, "Trade system against general ledger: lines that did not match (US$ million)", title)
    ws.write(1, 0, f"{len(recon)} lines compared, {len(recon) - len(breaks)} matched. \"After repair\" uses the last good "
                   "balance where the feed was wrong. Zero there means the feed error explains the difference.", note)
    headers(ws, 3, ["Day", "Entity", "Product", "Trade system as received", "Ledger", "Difference", "Difference after repair",
                    "Likely cause"], [13, 32, 20, 14, 12, 12, 14, 50], range(3, 7))
    for i, r in enumerate(breaks):
        x = 5 + i
        ws.write_datetime(4 + i, 0, d(r["day"]), day_f)
        ws.write(4 + i, 1, name_of.get(r["entity_id"], f"{r['entity_id']} (not in list)"), text)
        ws.write(4 + i, 2, r["product"], text)
        ws.write(4 + i, 3, r["trade_system"], money)
        ws.write(4 + i, 4, r["ledger"], money)
        ws.write_formula(4 + i, 5, f"=D{x}-E{x}", money, r["raw_difference"])
        ws.write(4 + i, 6, r["clean_difference"], money)
        ws.write(4 + i, 7, r["likely_cause"], text_in)
    ws.autofilter(3, 0, 3 + len(breaks), 7)
    ws.freeze_panes(4, 0)

    wb.set_properties({"title": "Regulation W limit monitor", "author": "Harsh",
                       "comments": "Learning project. All data is made up."})
    wb.close()
