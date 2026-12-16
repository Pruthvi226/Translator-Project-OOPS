# Applied Scientist interview guide

Use the [65 project-specific questions and answers](../portfolio/INTERVIEW_PREPARATION.md) alongside the [research results](EXPERIMENTAL_RESULTS.md). Open with the difference between overall adequacy and incremental model benefit. Then give the measured result, its population and the strongest alternative explanation.

| Concept | Plain explanation and technical follow-up |
| --- | --- |
| Conditional probability and likelihood | Ask how likely low quality is for this input and candidate. A logistic model estimates $p=\sigma(w^Tx+b)$ by minimizing Bernoulli negative log likelihood plus a penalty. Linear regression instead fits a real-valued conditional mean with squared loss under the standard Gaussian error interpretation. |
| Gradient descent and regularization | Update parameters against the direction of increasing loss. For L2-regularized logistic regression, the gradient contains $X^T(p-y)$ plus a term proportional to $w$. Limiting flexibility can reduce variance at the cost of bias, especially with scarce quality labels. |
| Attention and tokenization | Subword units share useful components across words. A Transformer computes scaled dot-product attention with softmax over $QK^T/\sqrt{d_k}$. Encoder self-attention relates source positions, causal decoder self-attention conditions on the previous output, and decoder cross-attention retrieves source context. |
| Transfer and low-rank adaptation | Start from parameters learned on a broader task. A rank-$r$ adapter adds $BA$ to a frozen projection, training $r(d_{in}+d_{out})$ parameters. Initialization with one zero factor preserves the original model function before updates. |
| Uncertainty and calibration | Ranking asks which examples are riskier. Calibration asks whether events predicted at 30% actually happen about 30% of the time. Brier score is the mean squared outcome error. Platt scaling fits a sigmoid to scores. Ensemble spread is an empirical dispersion feature. |
| Selective prediction and routing | Accept some outputs and escalate or defer on others. The risk–coverage plot measures which examples remain. A cascade charges both model calls when it escalates. The two-stage p95 can rise even when fewer inputs reach the heavy model. |
| Experimental design | Separate source groups, model selection, calibration and held-out scoring. The same references support paired differences. Resample article groups to keep related segments together. A confidence interval estimates sampling variability under assumptions and gives context for practical effect size. |
| Inference systems | Separate weight load, first decode and steady-state batches. Batch throughput measures examples per elapsed time. GPU allocation excludes memory owned by drivers and other processes. Report token caps, batch size, precision, failures and model revision. |

## Additional defense questions

66. **Why train on gains?** A weak Marian candidate may also be weak under NLLB. The policy estimates a change under a specific next action.

67. **Why use a five-point boundary?** It specifies a meaningful proxy event before holdout evaluation and avoids learning whether any tiny metric fluctuation is positive.

68. **Why use corpus BLEU and mean segment chrF++ together?** Corpus BLEU summarizes reference overlap across whole model outputs. Segment chrF++ supports paired, additive per-input choices.

69. **Why report exact matched-count random in expectation?** Each source has the same selection probability under uniform sampling at a fixed count. The expectation removes Monte Carlo noise from the comparator's mean.

70. **What happens if a feature changes at serving time?** Freeze preprocessing, validate the artifact against its expected inputs and compare live and offline features on the same examples before promotion.

71. **What does an uncertainty coefficient of zero mean?** Validation selects the simpler score when the tested dispersion terms do not improve the objective under the available search budget.

72. **What is still needed to claim preserved user-perceived quality?** Independent bilingual assessments, a prespecified noninferiority margin and representative workload measurements.

## STAR examples grounded in the repository

| Leadership principle | Situation and task | Action and result |
| --- | --- | --- |
| Dive Deep | The old verification headline predated later research work. | Traced the benchmark and branch lineage into the saved COMTAIL and IndicQE evidence and corrected the release narrative. |
| Ownership | The requested repository was absent from the workspace. | Cloned the named project, identified the maintained research branch and isolated the work on the requested upgrade branch. |
| Learn and Be Curious | Candidate adequacy and fallback benefit could diverge. | Reviewed QE, calibration and cascade precedents, then specified a gain target for paired outputs. |
| Invent and Simplify | The strongest prior neural fit trailed the sparse model. | Rebuilt the classical fit and restored both model exports for a paired holdout check. |
| Customer Obsession | Frontend changes can break translation or account workflows. | Exercised the existing lint, test and build paths and ran the pinned browser configuration. |
| Deliver Results | Reproducing Hindi QE on Windows stopped at a code-page error. | Fixed JSON decoding and reran the full local classical fit on all four prepared partitions. |
| Insist on the Highest Standards | A target latency reduction could encourage undercounting expensive calls. | Recorded separate batch timings and counted both models on replay escalations. |
| Are Right, A Lot | Historical point estimates alone could obscure uncertainty. | Restored the sparse and structural exports and quantified a paired AP difference across 1,019 held-out source groups. |
