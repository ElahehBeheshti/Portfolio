# Multi-Agent Data Quality Validation and Statistical Anomaly Detection

Independent research-oriented prototype, using synthetic construction cost transactions. No company data or secrets. **Not an LLM, autonomous production agent, or multi-agent framework integration.** Four specialized Python validation components (role-based agents) run sequentially and produce structured evidence; a deterministic coordinator selects a recommended disposition. No agent-to-agent communication or autonomous planning. The anomaly agent learns an unsupervised category-conditioned robust statistical model.

## Reproduce
Python 3.10+ standard library. Run `python -m unittest -v`, `python pipeline.py`, then `python -m http.server 8000` and open localhost:8000.

## Architecture
- Schema agent: required cost category and positive quantity.
- Integrity agent: recognized project keys and repeated source business keys (first observed record retained, later record flagged).
- Reconciliation agent: amount = quantity × price; amount matches independent source amount.
- Anomaly agent: learns median and median absolute deviation (scaled by 1.4826) of unit costs per category from 360 normal training records. Threshold = max(3, 99th percentile robust deviation score on 150 independent clean calibration records). Scores absolute deviation from median / robust scale; unusual prices are review signals, not proven mistakes.
- Coordinator: quarantine if any critical rule fails; review if anomaly only; pass otherwise. No mutation, repair or external calls.

## Evaluation
180 disjoint evaluation records, 24 injected faults; separate labels never passed to agents. Six price faults are internally consistent so arithmetic and source checks cannot identify them. Some legitimate unusual values are deliberately included. Rules-only baseline and combined agent approach use the same held-out rows. Any review or quarantine is a positive detection for evaluation purposes. Precision/recall/F1 compare detections against injected faults; no claim about real-data performance.
- Rules-only: TP 18, FP 0, TN 156, FN 6; precision 100%, recall 75%, F1 85.71%.
- Combined: TP 24, FP 4, TN 152, FN 0; precision 85.71%, recall 100%, F1 92.31%.
- Increased sensitivity trades off against review effort; false positives show why statistical signals must not be treated as confirmed errors.

## Outputs
Separate training, calibration, evaluation, truth CSVs; decision CSV; JSON report with record-level agent messages and confusion-matrix metrics. Eight unit tests cover disjoint data, rules, anomaly model, coordinator priority, source immutability, counts and a valid outlier.

## Next experiments
Compare strong single-model and multi-agent architectures under equal budgets on real or public quality benchmarks, add missingness/drift, stress test adversarial and unseen types, implement safer human-in-the-loop feedback and audit logs. An LLM-assisted investigation agent could be evaluated separately with authorization constraints and a deterministic validation layer.
