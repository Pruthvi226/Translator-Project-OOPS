# Incremental utility and constrained allocation

Fix two translation systems L and H, a metric (Q(h,r)) on [0,100], and a finite population of requests. Let (Delta=Q(H(x),r)-Q(L(x),r)). The reference (r) is available only to offline label construction and scoring. A source-only feature vector observes x. The sequential feature vector additionally observes L(x). The squared-loss optimum given either information set is (mu(z)=mathbb{E}[Deltamid z]). This follows by decomposing conditional squared error into the conditional variance and the squared distance from the conditional mean. Ridge estimates this mean in a specified feature class.

With routing action (A) equal to one for H, quality is (Q(L,r)+ADelta). Mean loss relative to always-H is therefore (mathbb{E}[(1-A)Delta]), which can be negative when L is better. A positive-benefit probability is a different estimand. A gain of 25 with probability 0.4 has expected gain 10, while a gain of 2 with probability 0.9 has expected gain 1.8 even though its probability of improvement is larger.

## Fixed-count optimum

If exactly k of n inputs must use H, and all invocations have equal cost, maximize the sum of the k selected conditional means. If an included input has smaller conditional mean than an excluded input, exchanging them increases expected quality. Repeated exchanges produce the top-k rule. Ties are immaterial to the objective. Under an upper bound rather than an exact count, negative gains can be skipped. The reference oracle ranks realized gains and is diagnostic only.

With unequal costs, indivisible requests give a 0–1 knapsack. Sorting benefit per unit cost can fail. At capacity 4, an item with cost 3 and gain 5 outranks each of two items with cost 2 and gain 3 by the ratio rule. Choosing both smaller items gives gain 6. Fractionally divisible items admit the ratio rule under a single linear resource limit. A Lagrangian individual threshold selects H when predicted benefit exceeds incremental cost times the multiplier. This describes a relaxed or expected constraint and may miss an exact integer budget.

## Work, delay, and risk

Let (c_L,c_H) denote per-inference work in a chosen unit such as measured GPU energy and (c_z) feature work in the same unit. Source-only expected work is (mathbb{E}[c_z+(1-A)c_L+Ac_H]). Sequential expected work is (mathbb{E}[c_z+c_L+Ac_H]). The sequential latency has the analogous additive form in an isolated serial run; queue wait and provider overhead require separate terms in a service. Tail latency is a quantile of the resulting mixture, and is generally different from a weighted sum of component p95 values.

For accepted L outputs, let (D=mathbf{1}{Q(L,r)<q_0}). Conditional risk is (mathbb{E}[(1-A)D]/mathbb{E}[1-A]) at positive coverage. A Lagrangian with bounds on mean loss and p95 can use mean loss and an exceedance surrogate (mathbb{E}[mathbf{1}{T>t}]le .05) for a specified t. These constraints do not imply a guarantee at untested loads or languages. A feature model for incremental benefit does not estimate human adequacy.

Perturbing two means by at most (epsilon) each can reverse any ordering within (2epsilon). For a k-item selection, predicted optimality bounds true regret by (2kepsilon) through the triangle inequality summed over the selected sets. Changes to a language's gain distribution can also shift threshold utilization despite similar ranking. An intercept recalibration would require labeled target-language data and cannot in general repair ranking.

The implemented document-bootstrap ensemble supplies a dispersion diagnostic. A calibration residual radius uses the (lceil(m+1)(1-alpha)ceil)-th order statistic of m absolute residuals. Split conformal coverage needs exchangeable calibration and future units and a fixed fit. Sentence-level residuals can be dependent within documents and the external WMT domains differ from FLORES. Report observed coverage only. Predictive residual radius and bootstrap dispersion have different interpretations.

The non-inferiority analysis treats the trained policies as fixed. Document resampling preserves within-document pairing and assumes the document clusters represent exchangeable units for the target population. A lower endpoint above -2 points is the predeclared reference-metric criterion. Cross-language documents may overlap and the primary hypothesis is evaluated for English-to-Hindi only.
