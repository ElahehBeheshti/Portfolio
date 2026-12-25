# Inventory and Demand Forecasting

Independent case study with synthetic bakery demand and inventory. No employer data.

## Question
Which product/location combinations need replenishment, given historical demand, lead time, on-hand stock and incoming orders?

## Reproduce
Python 3.10+ standard library only. Run `python -m unittest -v` then `python pipeline.py`. Serve the folder via `python -m http.server 8000` and open localhost:8000.

## Data and method
- 5 products × 5 locations × 48 monthly observations (January 2022–December 2025).
- Demand is unconstrained by stock availability in the synthetic fixture. A real sales history may underestimate demand when stockouts occur.
- Train: January 2022–December 2024 (36 months). Validation: January–June 2025 (6 months). Holdout: July–December 2025 (6 months).
- Three candidates: trailing 3-month mean, seasonal naïve (same month last year), and seasonal naïve plus the mean annual change. Select one per series by validation WAPE; refit on all 42 pre-holdout observations to forecast all six test months. Forecast January–March 2026 from all 48 observed months after evaluation.
- WAPE = sum absolute errors / sum actual demand; portfolio WAPE pools errors and volumes, rather than averaging percentages.
- Inventory position = on hand + on order − backorders. Lead time is 1 or 2 months. Safety stock = ceiling(1.645 × sample SD of rolling one-step historical errors × sqrt(lead time)). Reorder point = forecast lead-time demand + safety stock. When position ≤ reorder point, order to target (lead time + one review month forecast + same buffer). This is a simple heuristic, not a proven service level; ignores perishability, lot sizes, capacity, price breaks, varying lead time and order timing.
- The fixture favors seasonal methods by design. Selected 4.19% holdout WAPE versus moving-average 19.01%, seasonal-naïve 8.20%, and seasonal-trend 4.14%; the global seasonal-trend candidate slightly beat the validation-selected policy. No holdout-based retuning.

## Outputs
- data/demand.csv: monthly demand, one SKU/store/month.
- data/inventory.csv: stock snapshots, one SKU/store.
- output/replenishment.csv: decisions, selected model, test WAPE.
- output/dashboard.json: historical, holdout prediction, forward forecast, evaluation, decision inputs and outputs.

Seven automated tests check grain, seasonal alignment, leakage, WAPE and reorder calculations. For production use, incorporate daily sales, shelf life, stockout adjustments, rolling-origin evaluation and a supply simulation.
