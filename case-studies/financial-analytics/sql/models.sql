-- SQLite implementation. JDE CYYDDD: year = 1900 + CYY, day-of-year = DDD.
-- The loader rejects impossible ordinal dates before these views are used.
CREATE VIEW stg_actual AS
SELECT transaction_id, project_id, cost_code, jde_date, amount_cents,
       date(printf('%04d-01-01',1900 + jde_date/1000),
            printf('+%d days', jde_date%1000 - 1)) AS transaction_date
FROM raw_erp;

-- Aggregate FIRST to avoid fan-out if transactions and budget versions are joined.
CREATE VIEW fact_actual_daily AS
SELECT project_id,cost_code,transaction_date,COUNT(*) AS transaction_count,
       SUM(amount_cents) AS actual_cents
FROM stg_actual GROUP BY project_id,cost_code,transaction_date;

-- Revision is a project-wide snapshot, not the latest row for each cost code.
-- Draft and rejected estimates are excluded. The demo report cut-off is Apr 30.
CREATE VIEW latest_approved_revision AS
SELECT project_id,revision,submitted_on,approved_on FROM (
  SELECT project_id,revision,submitted_on,approved_on,
         ROW_NUMBER() OVER(PARTITION BY project_id ORDER BY submitted_on DESC,revision DESC) AS rn
  FROM raw_revision WHERE status='approved' AND approved_on <= '2026-04-30'
) WHERE rn=1;

CREATE VIEW fact_budget AS
SELECT b.project_id,b.cost_code,b.revision,b.budget_cents
FROM raw_budget b JOIN latest_approved_revision r
  ON b.project_id=r.project_id AND b.revision=r.revision;

-- UNION constructs a full set of keys, including actual-only and budget-only.
CREATE VIEW mart_project_cost AS
WITH a AS (
  SELECT project_id,cost_code,SUM(actual_cents) AS actual_cents,
         SUM(transaction_count) AS transaction_count
  FROM fact_actual_daily WHERE transaction_date <= '2026-04-30'
  GROUP BY project_id,cost_code
), keys AS (
  SELECT project_id,cost_code FROM a
  UNION SELECT project_id,cost_code FROM fact_budget
)
SELECT k.project_id,p.project_name,p.division,k.cost_code,c.cost_category,
       b.revision AS budget_revision,
       COALESCE(a.actual_cents,0) AS actual_cents,
       COALESCE(b.budget_cents,0) AS budget_cents,
       COALESCE(b.budget_cents,0)-COALESCE(a.actual_cents,0) AS variance_cents,
       CASE WHEN a.project_id IS NULL THEN 'budget_only'
            WHEN b.project_id IS NULL THEN 'actual_only' ELSE 'matched' END AS match_status,
       COALESCE(a.transaction_count,0) AS transaction_count
FROM keys k
JOIN dim_project p ON p.project_id=k.project_id
JOIN dim_cost_code c ON c.cost_code=k.cost_code
LEFT JOIN a ON a.project_id=k.project_id AND a.cost_code=k.cost_code
LEFT JOIN fact_budget b ON b.project_id=k.project_id AND b.cost_code=k.cost_code;
