# Statistical Experimentation and Business Decision-Making

Independent synthetic A/B experiment. All customers, rental outcomes and intervention effects are simulated. No employer data.

## Business question
Does an automated rental-return reminder improve on-time returns, without creating an unacceptable increase in customer support contacts?

## Predefined design
One eligible synthetic customer per row, 3,200 customers across four regions. Randomly assign exactly 400 customers per variant within each region; 1,600 per arm. Intent-to-treat (analyze by assignment), no missing outcomes, fixed sample and no optional stopping. Simulated baseline on-time rates vary by region; the generator adds 5 percentage points to treatment and 0.4 pp to contact probability. The realized differences vary.

Primary: on-time return, two-sided pooled two-proportion z test at alpha 0.05; unpooled approximate Wald 95% confidence interval. Guardrail: support contacts, unpooled one-sided 95% upper bound; tolerated increase <2 percentage points. Stage rollout only if primary p <0.05, primary CI lower bound >= +2 pp, and guardrail upper bound < +2 pp. Otherwise hold and investigate. These thresholds are illustrative decisions, not real business requirements.

Power planning: approximate equal-arm sample size, assumed baseline 68%, target 73%, 80% power and two-sided 5% alpha, gives 1,305 per arm; actual 1,600. This is powered for testing against zero, not necessarily the stricter joint practical/guardrail decision. Allocation audit confirms 1:1 by construction; sample ratio mismatch statistic is descriptive for fixed allocation. Region comparisons are descriptive (no subgroup hypothesis tests or claims). Pooled intervals are approximate for equal regional allocation; a production analysis could pre-specify block-adjusted estimates and robust variance.

## Results
On-time returns: 1,039/1,600 control (64.94%), 1,165/1,600 reminder (72.81%). Absolute lift +7.875 pp, 95% CI [4.678, 11.072] pp, p≈0.00000150. Support contacts: 8.06% control vs 8.75% reminder; change +0.6875 pp; one-sided 95% upper bound +2.301 pp. Since it exceeds the +2 pp limit, decision is HOLD and investigate. A nonsignificant guardrail difference does not demonstrate non-inferiority. Do not claim real business impact.

## Reproduce
Python 3.10+ standard library: `python -m unittest -v`, `python pipeline.py`, then `python -m http.server 8000`. Eight tests validate allocation, unique customers, binary outcomes, effect calculations, sample size and decision gates. Source fixture and effect CSVs are generated; dashboard consumes JSON.

## Next step
Run a larger pre-registered real experiment powered for both practical benefit and non-inferiority; verify assignment logging, missingness, interference, exposure and support-channel definitions. Estimate economic impact only using validated cost and revenue inputs.
