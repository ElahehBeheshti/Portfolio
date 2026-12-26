"""Generate deterministic, fictional construction ERP and estimate extracts."""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
PROJECTS = [
    ("P100", "Highway resurfacing", "Roads"),
    ("P200", "Bridge rehabilitation", "Structures"),
    ("P300", "Asphalt plant upgrade", "Materials"),
    ("P400", "Quarry expansion", "Aggregates"),
]
CODES = [("LAB", "Labor"), ("MAT", "Materials"), ("EQU", "Equipment"), ("SUB", "Subcontractors"), ("OTH", "Other")]
# Dollar values, intentionally including budget-only and actual-only combinations.
BUDGETS = {
    "P100": {"LAB": 220000, "MAT": 465000, "EQU": 160000, "SUB": 95000},
    "P200": {"LAB": 200000, "MAT": 260000, "EQU": 110000, "SUB": 320000},
    "P300": {"LAB": 90000, "MAT": 240000, "EQU": 180000, "SUB": 65000},
    "P400": {"LAB": 120000, "MAT": 205000, "EQU": 95000, "SUB": 80000},
}
ACTUALS = {
    "P100": {"LAB": 215000, "MAT": 482000, "EQU": 153000, "SUB": 66500, "OTH": 12500},
    "P200": {"LAB": 213000, "MAT": 283000, "EQU": 125000, "SUB": 340000},
    "P300": {"LAB": 83000, "MAT": 213000, "EQU": 162000},
    "P400": {"LAB": 113000, "MAT": 198000, "EQU": 88000, "SUB": 73000},
}
def write(name, fields, rows):
    with (DATA / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f); writer.writerow(fields); writer.writerows(rows)
def jde(d):
    return (d.year - 1900) * 1000 + d.timetuple().tm_yday
def main():
    DATA.mkdir(exist_ok=True)
    write("projects.csv", ["project_id","project_name","division"], PROJECTS)
    write("cost_codes.csv", ["cost_code","cost_category"], CODES)
    revisions, budgets, actuals = [], [], []
    rng = random.Random(47); n=0
    for p, _, _ in PROJECTS:
        for revision, status, submitted, factor in [(1,"approved","2026-01-02",90),(2,"approved","2026-02-15",100),(3,"draft","2026-04-01",112)]:
            approved = (date.fromisoformat(submitted)+timedelta(days=3)).isoformat() if status=="approved" else ""
            revisions.append((p,revision,status,submitted,approved))
            for code, dollars in BUDGETS[p].items():
                budgets.append((p,revision,code,dollars*factor))
        # Split target integer cents into dated transaction installments. Two per day
        # on some dates, and a separate credit adjustment on the last day.
        for code, dollars in ACTUALS[p].items():
            target=dollars*100; credit=-25000
            weights=[rng.randint(1,10) for _ in range(12)]
            parts=[(target-credit)*w//sum(weights) for w in weights]
            parts[-1]+=(target-credit)-sum(parts)
            for i, amount in enumerate(parts+[credit]):
                d=date(2026,1,5)+timedelta(days=min(i,11)//2*14 + (i%2)*0)
                n+=1; actuals.append((f"TX{n:05}",p,code,jde(d),amount))
    write("budget_revisions.csv",["project_id","revision","status","submitted_on","approved_on"], revisions)
    write("budget_lines.csv",["project_id","revision","cost_code","budget_cents"],budgets)
    write("erp_transactions.csv",["transaction_id","project_id","cost_code","jde_date","amount_cents"],actuals)
if __name__ == "__main__": main()
