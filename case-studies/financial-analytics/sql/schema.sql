PRAGMA foreign_keys = ON;
CREATE TABLE dim_project(project_id TEXT PRIMARY KEY, project_name TEXT NOT NULL, division TEXT NOT NULL);
CREATE TABLE dim_cost_code(cost_code TEXT PRIMARY KEY, cost_category TEXT NOT NULL);
CREATE TABLE raw_erp(
  transaction_id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL REFERENCES dim_project(project_id),
  cost_code TEXT NOT NULL REFERENCES dim_cost_code(cost_code),
  jde_date INTEGER NOT NULL CHECK (jde_date BETWEEN 1 AND 199366),
  amount_cents INTEGER NOT NULL CHECK(typeof(amount_cents)='integer')
);
CREATE TABLE raw_revision(
  project_id TEXT NOT NULL REFERENCES dim_project(project_id),
  revision INTEGER NOT NULL CHECK(revision>0),
  status TEXT NOT NULL CHECK(status IN ('approved','draft','rejected')),
  submitted_on TEXT NOT NULL CHECK(length(submitted_on)=10),
  approved_on TEXT CHECK(approved_on IS NULL OR (length(approved_on)=10 AND approved_on>=submitted_on)),
  CHECK((status='approved' AND approved_on IS NOT NULL) OR (status<>'approved' AND approved_on IS NULL)),
  PRIMARY KEY(project_id,revision)
);
CREATE TABLE raw_budget(
  project_id TEXT NOT NULL, revision INTEGER NOT NULL,
  cost_code TEXT NOT NULL REFERENCES dim_cost_code(cost_code),
  budget_cents INTEGER NOT NULL CHECK(typeof(budget_cents)='integer' AND budget_cents>=0),
  PRIMARY KEY(project_id,revision,cost_code),
  FOREIGN KEY(project_id,revision) REFERENCES raw_revision(project_id,revision)
);
