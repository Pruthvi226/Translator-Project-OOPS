# Mathematical formulation

For source x, candidate y and publisher DA z-score s, quality estimation targets Y = 1[s < −0.5]. A classifier predicts p = sigmoid(f(x,y)). Training minimizes mean binary cross-entropy. Classical L2 logistic regression adds a coefficient penalty. XLM-R applies its head to the first contextual token of the jointly encoded pair.

Temperature scaling chooses T > 0 on calibration data to minimize negative log-likelihood of sigmoid(f/T). The transformation preserves rank in exact arithmetic. Brier score is mean squared probability error. ECE estimates calibration discrepancy using occupancy-weighted absolute differences between empirical positive rates and mean scores in equal-frequency bins.

At cutoff t, coverage is P(p ≤ t), and selective risk is E[Y | p ≤ t]. The evaluator accumulates whole tied-score groups before integrating risk over coverage. Replay routes when the initial risk crosses a threshold, binary entropy crosses an uncertainty threshold, or expected incremental quality gain exceeds weighted cost and latency. An escalated result incurs both generations. The fallback candidate is scored before acceptance.

The objective is J = E[L] + λE[C] + μE[T_latency]. L is one for accepting a poor result, zero for accepting a satisfactory result, and a prespecified penalty for abstaining. Estimate the fallback prior on development pairs. Entropy measures predictive ambiguity and does not decompose model versus annotation uncertainty.

A future multitask estimator could minimize λ₁ Huber(s, ŝ) + λ₂ BCE(Y,p). Tune both weights on validation and calibrate the binary head separately. This experiment uses the binary objective.
