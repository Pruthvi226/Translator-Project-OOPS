# Mathematical formulation

For source x, candidate y and publisher DA z-score s, quality estimation targets Y = 1[s < −0.5]. A classifier predicts p = sigmoid(f(x,y)). Training minimizes mean binary cross-entropy. Classical L2 logistic regression adds a coefficient penalty. XLM-R applies its head to the first contextual token of the jointly encoded pair.

Temperature scaling chooses T > 0 on calibration data to minimize negative log-likelihood of sigmoid(f/T). The transformation preserves rank in exact arithmetic. Brier score is mean squared probability error. ECE estimates calibration discrepancy using occupancy-weighted absolute differences between empirical positive rates and mean scores in equal-frequency bins.

At cutoff t, coverage is P(p ≤ t), and selective risk is E[Y | p ≤ t]. The evaluator accumulates whole tied-score groups before integrating risk over coverage. Replay routes when the initial risk crosses a threshold, binary entropy crosses an uncertainty threshold, or expected incremental quality gain exceeds weighted cost and latency. An escalated result incurs both generations. The fallback candidate is scored before acceptance.

The objective is J = E[L] + λE[C] + μE[T_latency]. L is one for accepting a poor result, zero for accepting a satisfactory result, and a prespecified penalty for abstaining. Estimate the fallback prior on development pairs. Entropy measures predictive ambiguity and does not decompose model versus annotation uncertainty.

A future multitask estimator could minimize λ₁ Huber(s, ŝ) + λ₂ BCE(Y,p). Tune both weights on validation and calibrate the binary head separately. This experiment uses the binary objective.

## Shift-aware extension

Under stable class-conditional feature distributions, Bayes' rule gives target odds equal to source odds times the ratio of target and source prior odds. The soft BBSE moment follows from total expectation: set target mean score to target prevalence times the mean score among source positives plus the remaining mass times the negative-class mean. Divide the difference between target mean and negative mean by the difference in source class means. Small separation makes this estimate ill-conditioned. EM averages posterior expectations after repeatedly reweighting source posterior odds.

The dynamic gate is a convex probability mixture with a sigmoid weight learned by penalized log loss on the dedicated meta groups. A separate Platt fit adjusts gate logits. The cutoff maximizes coverage over a fixed grid subject to a multiplicity-adjusted binomial upper bound on accepted low-DA risk. See [selection assumptions](SELECTIVE_PREDICTION.md).
