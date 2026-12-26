# Predictive Maintenance and Equipment Analytics

Independent portfolio project using entirely synthetic equipment snapshots. No real employer telematics, assets, failures or financial savings.

## Business question
Which equipment should be prioritized for inspection over the next 14 days, given operating, condition and preventive-maintenance signals?

## Data and method
720 distinct assets, one snapshot each. Runtime over the prior 30 days, idle fraction, vibration, temperature, overdue preventive maintenance days and age are known at the snapshot. Failure in the subsequent 14 days is a simulated binary target. The fixture's latent failure process is designed to correlate with these features; this is not a real predictive-maintenance benchmark.

Chronological, disjoint asset cohorts: Jan 31 2025 (432 train), Mar 31 (144 validation), May 31 (144 holdout). Fit standardization on train only; implement L2-regularized binary logistic regression from scratch with gradient descent. Select alert threshold on validation only from 0.05 to 0.80, minimizing 4 × missed failures + unnecessary inspections. This illustrative cost ratio is not dollars, nor a measured company cost. No future label or asset ID enters features. Fixed overdue-PM baseline flags overdue ≥15 days.

Evaluate on the same 144 test assets, including 37 simulated failures:
- Rule: recall 56.76%, precision 36.21%, 16 missed failures, weighted error 101.
- Logistic model at validation-selected 0.20: recall 81.08%, precision 46.15%, 7 missed failures, weighted error 63; AUROC 0.795. These are held-out synthetic results, not measured real-world reliability.
- Model prioritizes 65/144 assets: 30 true positives and 35 false positives (53.85% of alerts); inspect rather than diagnose. Risk scores are not calibrated real-world probabilities. Feature coefficients are standardized model associations, not causal effects.

## Reproduce
Python 3.10+ standard library: `python -m unittest -v`, `python pipeline.py`, then `python -m http.server 8000`. Eight automated tests verify grain, chronology, feature/label separation, metrics, threshold trade-off and score range. Dashboard reads generated JSON. CSVs provide source observations and scored held-out results.

## Limitations
Synthetic outcomes, simple model, no censoring, repeated telemetry, actual duty cycles, OEM thresholds, maintenance interventions or cost data. A real deployment needs temporal event histories, service records, labelled failure modes, out-of-time validation, calibration, drift monitoring and safety/maintenance expert review. Never defer mandatory service based on this prototype.
