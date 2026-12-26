"""Load CSV sources, run SQL, validate reconciliation, export browser-ready results."""
import csv
from datetime import date, timedelta
import json
from pathlib import Path
import sqlite3

ROOT=Path(__file__).resolve().parent
REPORT_CUTOFF="2026-04-30"
def jde_to_date(jde):
    y=1900+jde//1000; day=jde%1000
    if day<1 or day>366: raise ValueError(f"Invalid JDE day: {jde}")
    d=date(y,1,1)+timedelta(days=day-1)
    if d.year!=y: raise ValueError(f"Invalid JDE day for year: {jde}")
    return d.isoformat()

def rows(file):
    with (ROOT/"data"/file).open(newline="",encoding="utf-8") as f:
        return list(csv.DictReader(f))

def load():
    con=sqlite3.connect(":memory:")
    con.row_factory=sqlite3.Row
    con.executescript((ROOT/"sql"/"schema.sql").read_text())
    for table,file,cols in [
        ("dim_project","projects.csv",("project_id","project_name","division")),
        ("dim_cost_code","cost_codes.csv",("cost_code","cost_category")),
        ("raw_revision","budget_revisions.csv",("project_id","revision","status","submitted_on","approved_on")),
        ("raw_budget","budget_lines.csv",("project_id","revision","cost_code","budget_cents")),
        ("raw_erp","erp_transactions.csv",("transaction_id","project_id","cost_code","jde_date","amount_cents"))]:
        batch=[]
        for row in rows(file):
            if table=="raw_erp": jde_to_date(int(row["jde_date"]))
            if table=="raw_revision":
                date.fromisoformat(row["submitted_on"])
                if row["approved_on"]: date.fromisoformat(row["approved_on"])
                else: row["approved_on"]=None
            batch.append(tuple(row[c] for c in cols))
        con.executemany(f"INSERT INTO {table}({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})",batch)
    con.executescript((ROOT/"sql"/"models.sql").read_text())
    return con
def scalar(con,q): return con.execute(q).fetchone()[0]
def validate(con):
    checks=[]
    def check(label, actual, expected):
        checks.append({"name":label,"actual":actual,"expected":expected,"passed":actual==expected})
    raw=sum(int(r["amount_cents"]) for r in rows("erp_transactions.csv") if jde_to_date(int(r["jde_date"]))<=REPORT_CUTOFF)
    check("Source actuals reconcile to mart (cents)",scalar(con,"SELECT SUM(actual_cents) FROM mart_project_cost"),raw)
    check("Daily fact reconciles to source (cents)",scalar(con,"SELECT SUM(actual_cents) FROM fact_actual_daily WHERE transaction_date<='2026-04-30'"),raw)
    # Independent Python reference for revision selection and approved snapshot total.
    approved=[r for r in rows("budget_revisions.csv") if r["status"]=="approved" and r["approved_on"] and r["approved_on"]<=REPORT_CUTOFF]
    latest={}
    for r in approved:
        key=(r["submitted_on"],int(r["revision"]))
        if r["project_id"] not in latest or key>latest[r["project_id"]]: latest[r["project_id"]]=key
    expected_budget=sum(int(r["budget_cents"]) for r in rows("budget_lines.csv") if r["project_id"] in latest and int(r["revision"])==latest[r["project_id"]][1])
    check("Approved snapshot reconciles (cents)",scalar(con,"SELECT SUM(budget_cents) FROM mart_project_cost"),expected_budget)
    check("Unique mart grain",scalar(con,"SELECT COUNT(*)-COUNT(DISTINCT project_id||'|'||cost_code) FROM mart_project_cost"),0)
    check("No foreign-key violations",len(con.execute("PRAGMA foreign_key_check").fetchall()),0)
    check("Draft, rejected and post-cutoff approvals excluded",scalar(con,"SELECT COUNT(*) FROM latest_approved_revision l JOIN raw_revision r USING(project_id,revision) WHERE r.status<>'approved' OR r.approved_on > '2026-04-30'"),0)
    check("All project revisions equal independent reference",dict(con.execute("SELECT project_id,revision FROM latest_approved_revision").fetchall()),{p:v[1] for p,v in latest.items()})
    check("Actual-only keys retained",scalar(con,"SELECT COUNT(*) FROM mart_project_cost WHERE match_status='actual_only'"),1)
    check("Budget-only keys retained",scalar(con,"SELECT COUNT(*) FROM mart_project_cost WHERE match_status='budget_only'"),1)
    check("Transaction counts reconcile",scalar(con,"SELECT SUM(transaction_count) FROM mart_project_cost"),sum(jde_to_date(int(r["jde_date"]))<=REPORT_CUTOFF for r in rows("erp_transactions.csv")))
    check("Every SQL-converted date matches Python reference",sum(r["transaction_date"]!=jde_to_date(r["jde_date"]) for r in con.execute("SELECT * FROM stg_actual")),0)
    if not all(c["passed"] for c in checks):
        raise AssertionError([c for c in checks if not c["passed"]])
    return checks
def records(con,q): return [dict(r) for r in con.execute(q)]
def export(con,check_results):
    out=ROOT/"output";out.mkdir(exist_ok=True)
    mart=records(con,"SELECT * FROM mart_project_cost ORDER BY project_id,cost_code")
    daily=records(con,"SELECT * FROM fact_actual_daily WHERE transaction_date<='2026-04-30' ORDER BY transaction_date,project_id,cost_code")
    revision=records(con,"SELECT * FROM latest_approved_revision ORDER BY project_id")
    for name,data in [("project_cost_mart.csv",mart),("actual_daily.csv",daily)]:
        with (out/name).open("w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=list(data[0]));writer.writeheader();writer.writerows(data)
    payload={"cutoff":REPORT_CUTOFF,"source_transaction_count":scalar(con,"SELECT COUNT(*) FROM raw_erp"),"source_budget_lines":scalar(con,"SELECT COUNT(*) FROM raw_budget"),"mart":mart,"daily":daily,"revisions":revision,"checks":check_results}
    (out/"dashboard.json").write_text(json.dumps(payload,indent=2)+"\n",encoding="utf-8")
    return payload
if __name__=="__main__":
    con=load(); checks=validate(con); data=export(con,checks)
    print(f"{len(checks)} reconciliation checks passed; {data['source_transaction_count']} transactions; {len(data['mart'])} project/cost rows.")
